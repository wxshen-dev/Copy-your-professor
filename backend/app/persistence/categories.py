"""Bounded queries for the same canonical sources used in the Materials browser."""

from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.persistence.category_models import MaterialCategory
from app.persistence.library import INVENTORY


def params(course: int):
    return {"course": course, "search": "", "pattern": "", "use_legacy": False}


# The journal suppresses re-analysis of a version even after dismissal or undo.
CURRENT = (
    INVENTORY
    + """
, latest AS (
    SELECT DISTINCT ON (source_key) source_key, id, fingerprint, state
    FROM classification_suggestion WHERE course_id=:course
    ORDER BY source_key, id DESC
), current_items AS (
    SELECT s.source_key, s.title, s.fingerprint, s.purpose_id, s.purpose_origin,
           s.purpose_locked, s.material_id, s.resource_type, s.file_format, s.modules,
           j.id AS last_id, j.state AS last_state, j.fingerprint AS last_version,
           s.reviewable, s.family, s.family_only,
           (s.reviewable AND NOT coalesce(s.module_locked,false)) AS eligible
    FROM sources s LEFT JOIN latest j USING(source_key)
)
"""
)

STATS = text(
    CURRENT
    + """
SELECT count(*) FILTER (WHERE eligible AND fingerprint IS DISTINCT FROM last_version) AS eligible,
       count(*) FILTER (WHERE eligible AND NOT coalesce(last_state='pending' AND fingerprint=last_version,false)) AS unlocked,
       count(*) FILTER (WHERE last_state='pending' AND fingerprint=last_version AND reviewable) AS pending
FROM current_items
"""
)

SNAPSHOT = text(
    CURRENT
    + """
SELECT source_key, title, fingerprint, purpose_id, purpose_origin, purpose_locked, last_id,
       resource_type, file_format, modules[1:3] AS modules, material_id, family, family_only
FROM current_items WHERE eligible
  AND (fingerprint IS DISTINCT FROM last_version OR (:full AND last_state IS DISTINCT FROM 'pending'))
ORDER BY (resource_type='syllabus') DESC NULLS LAST, source_key
LIMIT 501
"""
)

TARGETS = text(
    CURRENT
    + """
SELECT * FROM current_items WHERE source_key=ANY(:keys)
"""
)

EXCERPTS = text("""
SELECT m.id AS material_id,
       left(p.text, CASE WHEN m.id=:syllabus THEN 900 ELSE 180 END) AS excerpt
FROM material m CROSS JOIN LATERAL (
    SELECT text FROM source_passage WHERE material_id=m.id ORDER BY id LIMIT 1
) p
WHERE m.course_id=:course AND m.source_kind<>'lecture_transcript' AND m.id=ANY(:ids)
""")

EXAMPLES = text(
    CURRENT
    + """
SELECT purpose_id, (array_agg(left(title,80) ORDER BY source_key))[1:2] AS titles
FROM current_items WHERE purpose_id IS NOT NULL AND eligible
GROUP BY purpose_id
"""
)

CONTEXT = text(
    CURRENT
    + """
SELECT (SELECT material_id FROM current_items WHERE resource_type='syllabus' AND eligible LIMIT 1) AS syllabus,
       ARRAY(SELECT left(title,100) FROM course_module WHERE course_id=:course ORDER BY position,id LIMIT 80) AS modules,
       CASE WHEN NOT EXISTS (SELECT 1 FROM classification_suggestion WHERE course_id=:course AND provider <> 'user')
            THEN ARRAY(SELECT left(title,100) FROM current_items WHERE eligible ORDER BY resource_type,source_key LIMIT 100)
       END AS outline
"""
)

REVIEW = text(
    CURRENT
    + """
, reviews AS (
    SELECT j.id, j.source_key, j.title, old.name AS before, j.previous_family AS before_family,
           coalesce(new.name,j.proposed_name) AS after,
           CASE WHEN new.id IS NOT NULL THEN new.family ELSE j.proposed_family END AS after_family,
           coalesce(new.definition,j.definition) AS definition, j.reason, j.provider, j.model, j.prompt_version,
           j.created_at, j.batch,
           CASE WHEN j.state='pending' AND (i.last_id IS DISTINCT FROM j.id OR i.fingerprint IS DISTINCT FROM j.fingerprint
                     OR NOT i.reviewable) THEN 'superseded' ELSE j.state END AS state,
           (j.state='accepted' AND j.id=i.last_id AND i.purpose_id IS NOT DISTINCT FROM j.category_id) IS TRUE AS can_undo
    FROM classification_suggestion j LEFT JOIN current_items i ON j.source_key=i.source_key
    LEFT JOIN course_category old ON old.course_id=j.course_id AND old.id=j.previous_id
    LEFT JOIN course_category new ON new.course_id=j.course_id AND
        (new.id=j.category_id OR (j.category_id IS NULL AND lower(new.name)=lower(j.proposed_name)))
    WHERE j.course_id=:course
), filtered AS (
    SELECT * FROM reviews WHERE (state='pending')=:pending
)
SELECT rows.*, counts.total FROM (SELECT count(*) AS total FROM filtered) counts
LEFT JOIN (SELECT * FROM filtered ORDER BY id DESC LIMIT :limit OFFSET :offset) rows ON true
ORDER BY id DESC
"""
)


def targets(db: Session, course: int, keys: list[str]):
    result = db.execute(TARGETS, {**params(course), "keys": keys}).mappings()
    return {row.source_key: row for row in result}


def save_choices(db: Session, rows: list[dict]):
    if not rows:
        return
    stmt = insert(MaterialCategory).values(rows)
    db.execute(
        stmt.on_conflict_do_update(
            index_elements=["course_id", "source_key"],
            set_={
                **{
                    k: getattr(stmt.excluded, k) for k in ("category_id", "family_only", "locked", "origin")
                },
                "updated_at": text("now()"),
            },
        )
    )
