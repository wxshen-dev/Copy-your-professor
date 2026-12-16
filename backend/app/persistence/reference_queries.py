"""Course-scoped, bounded retrieval for a single on-demand CLI call."""

from sqlalchemy import or_, select, text

from app.persistence.models import CanvasResource, Material, ModuleItem


def linked_originals(course: int, file_ids: list[str], urls: list[str]):
    r = CanvasResource
    return (
        select(Material, r.resource_type, r.external_id, r.html_url)
        .join(r, r.material_id == Material.id)
        .where(
            Material.course_id == course,
            Material.is_current,
            r.course_id == course,
            r.status.in_(["ready", "saved", "needs_ocr"]),
            ~select(ModuleItem.id).where(ModuleItem.canvas_resource_id == r.id, ModuleItem.locked).exists(),
            or_((r.resource_type == "files") & r.external_id.in_(file_ids), r.html_url.in_(urls)),
        )
    )


# Short slide headings are often absent from the two longer excerpts shown to Codex.
# Search locally, including only previously indexed transcript excerpts, never raw audio.
HEADINGS = text("""
    WITH hits AS (
        SELECT m.id, m.content_sha256, p.locator_index AS page, p.id AS pid,
               (regexp_match(left(p.text,105), :pattern, 'i'))[1] AS phrase
        FROM material m JOIN source_passage p ON p.material_id=m.id
        WHERE m.course_id=:course AND m.is_current AND
             ((m.source_kind='pdf' AND m.id=ANY(CAST(:ids AS int[])) AND length(p.text)<1200)
               OR (m.source_kind='lecture_transcript' AND m.original_name <> 'fixture'))
    )
    SELECT id,content_sha256,(array_agg(phrase ORDER BY page))[1] AS phrase,
           (array_agg(page ORDER BY page))[1:5] AS pages, (array_agg(pid ORDER BY page))[1] AS pid
    FROM hits WHERE phrase IS NOT NULL GROUP BY id,content_sha256
    ORDER BY count(*) DESC,id LIMIT 16
""")

PAGES = text("""
    SELECT p.id, p.material_id, p.locator_kind, p.locator_index
    FROM source_passage p JOIN material m ON m.id=p.material_id
    WHERE m.course_id=:course AND p.id=ANY(CAST(:ids AS int[]))
""")

ASSIGNMENT = text("""
    SELECT m.title, m.content_sha256, r.file_ids, a.ai_policy, a.activity_kind, a.submission_locked,
           m.storage_path, m.original_name, m.source_kind, r.html_url, a.due_at, a.points_possible,
           a.submission_types, a.canvas_rubric, a.rubric_text,
           coalesce(mc.family_only, c.family) AS purpose_family,
           (SELECT left(string_agg(part.body, E'\\n' ORDER BY part.pos), 12000)
              FROM (SELECT left(p.text, 3500) body, p.locator_index pos
                    FROM source_passage p WHERE p.material_id=m.id
                    ORDER BY p.locator_index, p.id LIMIT 100) part) AS body
    FROM material m
    JOIN canvas_resource r ON r.material_id=m.id AND r.course_id=m.course_id
    JOIN assessment_event a ON a.course_id=m.course_id AND a.origin='canvas_assignment'
                           AND a.external_id::text=r.external_id
    LEFT JOIN material_category mc ON mc.course_id=m.course_id AND mc.source_key='r'||r.id
    LEFT JOIN course_category c ON c.course_id=mc.course_id AND c.id=mc.category_id
    WHERE m.course_id=:course AND m.id=:mid AND m.is_current AND r.resource_type='assignments'
      AND r.status='ready' AND m.status='ready'
      AND NOT EXISTS (SELECT FROM module_item i WHERE i.canvas_resource_id=r.id AND i.locked)
""")

# The ranking pass only loads page fragments. Retain up to two relevant passages per
# file and 150 candidates across the course. This on-demand catalog must fit
# ordinary courses with ~70 files plus ~50 announcements without a second CLI run.
CANDIDATES = text("""
WITH eligible AS MATERIALIZED (
    SELECT m.id, m.title, m.content_sha256, r.resource_type,
           (r.resource_type='files' AND r.external_id=ANY(CAST(:links AS text[]))) AS attached
    FROM material m JOIN canvas_resource r ON r.material_id=m.id AND r.course_id=m.course_id
    WHERE m.course_id=:course AND m.is_current AND r.status IN ('ready','saved','needs_ocr')
      AND r.resource_type IN ('files','announcements','pages','syllabus')
      AND m.source_kind IN ('pdf','canvas_html','attachment','uploaded_text')
      AND lower(coalesce(m.original_name,'')) !~ '\\.(jpg|jpeg|png|gif|webp|svg)$'
      AND NOT EXISTS (SELECT FROM module_item i WHERE i.canvas_resource_id=r.id AND i.locked)
), pages AS MATERIALIZED (
    SELECT p.material_id,p.id,p.locator_index,
           to_tsvector('english',left(p.text,1800)) AS words
    FROM eligible e JOIN source_passage p ON p.material_id=e.id
), hits AS (
    SELECT p.id, term, count(*) OVER (PARTITION BY term) AS frequency
    FROM pages p CROSS JOIN LATERAL unnest(tsvector_to_array(p.words)) term
    WHERE term = ANY(tsvector_to_array(to_tsvector('english', :terms)))
), scores AS (
    SELECT id, sum(1.0::float / sqrt(frequency)) AS weight FROM hits GROUP BY id
), ranked AS (
    SELECT e.*, p.id AS pid, p.locator_index, coalesce(s.weight,0) AS score
    FROM eligible e LEFT JOIN pages p ON p.material_id=e.id LEFT JOIN scores s ON s.id=p.id
), numbered AS (
    SELECT *,row_number() OVER (PARTITION BY id ORDER BY score DESC,locator_index,pid) AS seq
    FROM ranked
), top_hits AS (
    SELECT id,title,content_sha256,resource_type,attached,
           array_agg(pid ORDER BY seq) AS ids, max(score) AS relevance
    FROM numbered WHERE seq<=2
    GROUP BY id,title,content_sha256,resource_type,attached
    ORDER BY attached DESC, relevance DESC, id LIMIT 151
)
SELECT h.*, (SELECT json_agg(json_build_object('id',p.id,'excerpt',left(p.text,340))
                            ORDER BY array_position(h.ids,p.id))
              FROM source_passage p WHERE p.id=ANY(h.ids)
                 AND (h.attached OR h.relevance>=0.4 OR (h.resource_type='files' AND h.relevance>0))) AS passages
FROM top_hits h ORDER BY h.attached DESC, h.relevance DESC, h.id
""")
