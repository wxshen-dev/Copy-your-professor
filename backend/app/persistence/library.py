"""PostgreSQL inventory. A source has one identity and zero or more module positions."""

from sqlalchemy import text

# Classify by explicit Canvas kind or format, never by perceived academic importance.
# Unparsed Canvas entries have no material_id. A linked material must appear only once.
INVENTORY = r"""
WITH activities AS MATERIALIZED (
    SELECT r.id AS primary_id, a.due_at, a.submission_types, a.submission_state, a.checked_at,
           a.submitted_at, a.submission_late, a.submission_locked, a.activity_kind,
           a.submission_rule, a.grading_type, a.grading_note, a.grade_recorded, a.instruction_excerpt,
           a.points_possible, a.related_canvas_id
    FROM assessment_event a JOIN canvas_resource r
      ON r.course_id=a.course_id AND r.resource_type='assignments' AND r.external_id=a.external_id::text
    WHERE a.course_id=:course AND a.origin='canvas_assignment' AND a.checked_at IS NOT NULL
), aliases AS MATERIALIZED (
    -- Only coalesce a verified reference with no separate local body or the exact same bytes.
    SELECT peer.id AS alias_id, min(a.primary_id) AS primary_id, peer.html_url, peer.status
    FROM activities a JOIN canvas_resource main ON main.id=a.primary_id
    JOIN canvas_resource peer ON peer.course_id=:course AND peer.external_id=a.related_canvas_id::text
        AND peer.resource_type=CASE a.activity_kind WHEN 'quiz' THEN 'quizzes' WHEN 'discussion' THEN 'Discussion' END
    WHERE peer.material_id IS NULL OR (
        peer.content_hash=main.content_hash AND coalesce(peer.file_ids, '{}') <@ coalesce(main.file_ids, '{}')
    )
    GROUP BY peer.id HAVING count(*)=1
), direct_refs AS MATERIALIZED (
    SELECT coalesce(link.primary_id,i.canvas_resource_id) AS resource_id, i.id AS item_id, i.title AS alias,
           i.position AS item_pos, i.locked, i.html_url AS item_url,
           m.id AS module_id, m.title AS module, m.position AS module_pos
    FROM course_module m JOIN module_item i ON i.module_id=m.id
    LEFT JOIN aliases link ON link.alias_id=i.canvas_resource_id
    WHERE m.course_id=:course AND i.canvas_resource_id IS NOT NULL
), refs AS (
    SELECT * FROM direct_refs
    UNION ALL
    -- A linked original follows its first readable parent in each module.
    -- Preserve direct Canvas positions and never infer weeks from filenames.
    SELECT * FROM (
        SELECT DISTINCT ON (d.module_id,f.id)
               f.id AS resource_id, NULL::integer AS item_id, NULL::text AS alias,
               d.item_pos, false AS locked, NULL::text AS item_url, d.module_id,d.module,d.module_pos
        FROM direct_refs d
        JOIN canvas_resource parent ON parent.id=d.resource_id AND parent.course_id=:course
        CROSS JOIN LATERAL unnest(parent.file_ids) AS link(file_id)
        JOIN canvas_resource f ON f.course_id=:course AND f.resource_type='files'
                              AND f.external_id=link.file_id::text
        WHERE NOT d.locked AND parent.status <> 'needs_access'
          AND NOT EXISTS (SELECT 1 FROM direct_refs x WHERE x.module_id=d.module_id AND x.resource_id=f.id)
        ORDER BY d.module_id,f.id,d.item_pos,d.item_id
    ) linked_files
), base AS (
    SELECT m.id AS material_id, r.id AS resource_id, coalesce(r.title,m.title) AS title, m.source_kind, m.status,
           m.created_at AS added, m.byte_size, r.html_url, r.resource_type,
           m.processing_error AS error, r.external_id, coalesce(cardinality(r.file_ids),0) AS file_count,
           m.content_sha256 AS digest, coalesce(m.original_name, m.title) AS filename
    FROM material m LEFT JOIN canvas_resource r
      ON r.material_id=m.id AND r.course_id=m.course_id
    WHERE m.course_id=:course AND m.is_current AND NOT EXISTS (SELECT 1 FROM aliases WHERE alias_id=r.id)
    UNION ALL
    SELECT NULL, r.id, r.title, NULL, r.status, r.updated_at, NULL,
           r.html_url, r.resource_type, r.error, r.external_id, coalesce(cardinality(r.file_ids),0), r.content_hash, r.title
    FROM canvas_resource r WHERE r.course_id=:course AND r.material_id IS NULL
      AND NOT EXISTS (SELECT 1 FROM aliases WHERE alias_id=r.id)
-- Keep the assignment join outside per-file loops when a module bucket is underestimated.
), sources AS MATERIALIZED (
    SELECT b.*, coalesce('r'||b.resource_id, 'm'||b.material_id) AS source_key,
      md5(b.title || chr(31) || coalesce(b.digest,'')) AS fingerprint,
      mc.category_id AS purpose_id, c.name AS purpose, mc.origin AS purpose_origin, mc.family_only,
      -- Only files in an explicitly designated category. Keep all source identities for citations.
      (c.page_assets AND b.resource_type='files') IS TRUE AS page_asset,
      -- A browsing fallback is never written to the student's category or submission record.
      coalesce(mc.family_only, c.family, CASE
        WHEN b.resource_type='syllabus' THEN 'syllabus'
        WHEN b.resource_type='files' AND b.external_id IN (
            SELECT unnest(s.file_ids)::text FROM canvas_resource s
            WHERE s.course_id=:course AND s.resource_type='syllabus' AND s.status<>'needs_access'
        ) THEN 'syllabus'
        WHEN b.resource_type='announcements' THEN 'updates'
        WHEN b.resource_type='quizzes' OR a.activity_kind='quiz' THEN 'exams'
        WHEN b.resource_type='Discussion' OR b.source_kind='lecture_transcript'
             OR a.activity_kind IN ('discussion','class','appointment','preparation','activity') THEN 'class'
        WHEN a.activity_kind='reading' THEN 'reading'
        WHEN b.resource_type='assignments' THEN 'assignments'
        ELSE 'reading' END) AS family,
      coalesce(mc.locked,false) AS purpose_locked,
      (NOT coalesce(mc.locked,false) AND source_kind IS DISTINCT FROM 'lecture_transcript'
       AND b.status <> 'needs_access' AND NOT coalesce(a.submission_locked,false)
       AND (NOT coalesce(refs.module_locked,false) OR
            (b.resource_type='assignments' AND b.status='ready' AND paired.status='needs_access') IS TRUE)
      ) AS reviewable,
      CASE WHEN source_kind='pdf' THEN 'pdf'
           WHEN source_kind='uploaded_text' THEN 'txt'
           WHEN resource_type='files' OR source_kind='attachment' THEN
             coalesce(lower(substring(filename from '\.([a-zA-Z0-9]{1,12})$')), 'other') END AS file_format,
      coalesce(a.due_at,quiz.due_at) AS due_at, a.submission_types, a.submission_state, a.submitted_at,
      a.checked_at, a.submission_late, a.submission_locked,
      a.activity_kind, a.submission_rule, a.grading_type, a.grading_note, a.grade_recorded,
      a.instruction_excerpt, a.points_possible, paired.html_url AS related_url,
      (paired.status='needs_access') IS TRUE AS related_locked,
      (a.checked_at IS NOT NULL AND a.submission_state IS DISTINCT FROM 'no_online') AS in_work,
      CASE WHEN b.resource_id IS NOT NULL THEN 'canvas'
           WHEN source_kind='lecture_transcript' THEN 'classroom' ELSE 'manual' END AS origin,
      CASE WHEN resource_type='syllabus' THEN 'Syllabus'
           WHEN :use_legacy AND a.activity_kind='reading' THEN 'Readings'
           WHEN :use_legacy AND a.activity_kind IN ('class','appointment') THEN 'Class activities'
           WHEN :use_legacy AND a.activity_kind='preparation' THEN 'Preparation'
           WHEN :use_legacy AND a.activity_kind='activity' THEN 'Other activities'
           WHEN :use_legacy AND a.activity_kind='discussion' THEN 'Discussions'
           WHEN :use_legacy AND a.activity_kind='quiz' THEN 'Quizzes'
           WHEN resource_type='assignments' THEN 'Assignments'
           WHEN resource_type='quizzes' THEN 'Quizzes'
           WHEN resource_type='announcements' THEN 'Announcements'
           WHEN resource_type='pages' THEN 'Pages'
           WHEN resource_type='Discussion' THEN 'Discussions'
           WHEN resource_type IN ('ExternalUrl','ExternalTool') THEN 'Links & tools'
           WHEN source_kind='lecture_transcript' THEN 'Lecture transcripts'
           WHEN source_kind='manual_text' THEN 'Notes'
           WHEN source_kind='pdf' THEN 'PDFs'
           WHEN source_kind='uploaded_text' THEN 'Text files'
           WHEN (resource_type='files' OR source_kind='attachment') AND b.title ~* '\.pdf$' THEN 'PDFs'
           WHEN (resource_type='files' OR source_kind='attachment') AND b.title ~* '\.(txt|md)$' THEN 'Text files'
           WHEN (resource_type='files' OR source_kind='attachment') AND b.title ~* '\.(pptx?|key|odp)$' THEN 'Slides'
           WHEN (resource_type='files' OR source_kind='attachment') AND b.title ~* '\.(docx?|odt|rtf)$' THEN 'Documents'
           WHEN (resource_type='files' OR source_kind='attachment') AND b.title ~* '\.(xlsx?|csv|tsv|ods)$' THEN 'Spreadsheets'
           WHEN (resource_type='files' OR source_kind='attachment') AND b.title ~* '\.(mp4|mov|mp3|wav|m4a|webm|avi|jpg|jpeg|png|gif)$' THEN 'Media'
           WHEN (resource_type='files' OR source_kind='attachment') AND b.title ~* '\.(srt|vtt)$' THEN 'Captions'
           WHEN resource_type='files' OR source_kind='attachment' THEN 'Other files'
           ELSE 'Other sources' END AS category,
      b.status IN ('needs_access','needs_ocr','failed') AS attention,
      coalesce(refs.modules, ARRAY[]::text[]) AS modules,
      refs.first_module, refs.first_item, refs.alias_match, refs.module_locked
    FROM base b
    LEFT JOIN material_category mc ON mc.course_id=:course
      AND mc.source_key=coalesce('r'||b.resource_id, 'm'||b.material_id)
    LEFT JOIN course_category c ON c.course_id=:course AND c.id=mc.category_id
    LEFT JOIN activities a ON a.primary_id=b.resource_id
    LEFT JOIN assessment_event quiz ON b.resource_type='quizzes' AND quiz.course_id=:course
      AND quiz.origin='canvas_quiz' AND quiz.external_id::text=b.external_id
    LEFT JOIN aliases paired ON paired.primary_id=b.resource_id
    LEFT JOIN (
        SELECT resource_id, array_agg(module ORDER BY module_pos,module_id,item_pos,item_id) AS modules,
               min(module_pos) AS first_module, bool_and(locked) FILTER (WHERE item_id IS NOT NULL) AS module_locked,
               (array_agg(item_pos ORDER BY module_pos,module_id,item_pos,item_id))[1] AS first_item,
               bool_or(:search<>'' AND (module ILIKE :pattern OR alias ILIKE :pattern)) AS alias_match
        FROM refs GROUP BY resource_id
    ) refs ON refs.resource_id=b.resource_id
)
"""

_SOURCES = (
    INVENTORY
    + """
, pending_versions AS MATERIALIZED (
    SELECT source_key, fingerprint FROM classification_suggestion WHERE course_id=:course AND state='pending'
), week_modules AS (
    SELECT DISTINCT d.module_id
    FROM sources s JOIN direct_refs d ON d.resource_id=s.resource_id
    WHERE :view='week' AND s.due_at>=:week_start AND s.due_at<:week_end
      AND NOT d.locked
), week_items AS (
    -- Only direct module placements can bring an undated item into this week.
    -- A document with its own date in a different week never inherits a date.
    SELECT s.resource_id FROM sources s
    WHERE :view='week' AND (
        (s.due_at>=:week_start AND s.due_at<:week_end)
        OR (s.due_at IS NULL AND s.resource_id IN (
            SELECT d.resource_id FROM direct_refs d JOIN week_modules w USING (module_id)
            WHERE NOT d.locked
        ))
    )
), scoped AS (
    SELECT s.*, j.source_key IS NOT NULL AS pending_review
    FROM sources s LEFT JOIN pending_versions j ON s.reviewable
      AND j.source_key=s.source_key AND j.fingerprint=s.fingerprint
    WHERE (:view<>'week' OR s.resource_id IN (SELECT resource_id FROM week_items)
        OR (s.resource_type='files' AND s.external_id IN (
            SELECT unnest(r.file_ids)::text FROM canvas_resource r JOIN week_items w ON w.resource_id=r.id
            WHERE r.course_id=:course AND r.status<>'needs_access'
        )))
), available AS (
    SELECT * FROM scoped WHERE :include_page_assets OR NOT page_asset
), attached_files AS (
    -- A readable parent already offers these originals in the inspector.
    -- Match by Canvas identity, never by the link label or filename.
    SELECT unnest(r.file_ids)::text AS file_id,
           CASE WHEN :view='category' THEN p.family ELSE '' END AS scope
    FROM available p JOIN canvas_resource r ON r.id=p.resource_id AND r.course_id=:course
    WHERE :view IN ('category','module','week') AND :search='' AND :format='' AND :canvas_type=''
      AND :review='all' AND :purpose=0 AND :status='all' AND :attached='any' AND :module=0
      AND p.source_kind='canvas_html' AND p.status='ready' AND p.file_count>0
      AND NOT coalesce(p.module_locked,false) AND NOT coalesce(p.submission_locked,false)
      AND (:view<>'module' OR p.first_module IS NOT NULL)
), browsable AS (
    SELECT s.* FROM available s
    WHERE s.resource_type IS DISTINCT FROM 'files' OR s.material_id IS NULL
      OR s.status NOT IN ('ready','saved','needs_ocr')
      OR (s.external_id, CASE WHEN :view='category' THEN s.family ELSE '' END) NOT IN (
          SELECT file_id, scope FROM attached_files WHERE file_id IS NOT NULL
      )
      -- Keep a file explicitly placed by the teacher in a module.
      OR (:view='module' AND s.resource_id IN (SELECT resource_id FROM direct_refs))
), matched AS (
    SELECT * FROM browsable
    WHERE (:origin='all' OR origin=:origin)
      AND (:review='all' OR pending_review)
      AND (:purpose=0 OR purpose_id=:purpose OR (:purpose=-1 AND purpose_id IS NULL))
      AND (:canvas_type='' OR resource_type=:canvas_type)
      AND (:format='' OR file_format=:format)
      AND (:module=0 OR resource_id IN (SELECT resource_id FROM refs WHERE module_id=:module))
      AND (:attached='any' OR (:attached='yes')=(file_count>0))
      AND (:submission='all' OR (:submission='work' AND in_work)
           OR (:submission='activities' AND submission_state='no_online')
           OR (:submission='submitted' AND submission_state IN ('submitted','graded'))
           OR (:submission='online' AND in_work AND submission_types && CAST(:online AS text[]))
           OR submission_state=:submission)
      AND (:requirement='all' OR submission_rule=:requirement)
      AND (:activity='' OR activity_kind=:activity)
      AND (:grading='all'
           OR (:grading='recorded' AND grade_recorded AND grading_type IS DISTINCT FROM 'not_graded'
               AND grading_note IS DISTINCT FROM 'not_scored' AND NOT ('not_graded'=ANY(submission_types)))
           OR (:grading='excluded' AND grading_note='excluded')
           OR (:grading='not_scored' AND (grading_type='not_graded' OR 'not_graded'=ANY(submission_types) OR grading_note='not_scored'))
           OR (:grading='points' AND points_possible>0 AND grading_type IS DISTINCT FROM 'not_graded'
               AND grading_note IS DISTINCT FROM 'not_scored'))
      AND (:status='all' OR status=:status OR (:status='attention' AND attention)
           OR (:status='needs_access' AND (related_locked OR submission_locked))
           OR (:status='activities' AND submission_state='no_online')
           OR (:status='work' AND in_work)
           OR (:status='linked' AND file_count>0)
           OR (:status='files' AND source_kind IN ('pdf','uploaded_text','attachment')))
      AND (:view<>'work' OR checked_at IS NOT NULL)
      AND (:method='all' OR (in_work AND :method=ANY(submission_types)))
          AND (:deadline='all' OR (:deadline='past' AND due_at<now())
               OR (:deadline='week' AND due_at BETWEEN now() AND now()+interval '7 days')
               OR (:deadline='upcoming' AND due_at>=now())
               OR (:deadline='undated' AND due_at IS NULL))
      AND (:search='' OR title ILIKE :pattern OR category ILIKE :pattern OR purpose ILIKE :pattern OR alias_match)
), entries AS (
    SELECT s.*, r.item_id, r.module_pos, r.item_pos, r.module_id,
           CASE WHEN :view='category' AND purpose_id IS NULL THEN
             'auto:' || coalesce(activity_kind, CASE
               WHEN resource_type IN ('Discussion','ExternalUrl','ExternalTool') THEN lower(resource_type)
               WHEN resource_type IN ('assignments','announcements','syllabus','files','pages','quizzes') THEN resource_type
               WHEN source_kind IN ('lecture_transcript','manual_text') THEN source_kind
               ELSE 'files' END)
           END AS auto_detail,
           coalesce(r.alias,s.title) AS display_title, CASE WHEN s.related_url IS NOT NULL THEN s.html_url ELSE coalesce(r.item_url,s.html_url) END AS link,
           coalesce(r.locked,false) AS locked,
           CASE WHEN :view='work' THEN work.title
                WHEN :view='category' THEN family
                WHEN :view IN ('all','week') THEN :view
                WHEN r.module_id IS NOT NULL THEN concat('module-',r.module_id)
                ELSE category END AS bucket,
           CASE WHEN :view='work' THEN work.title WHEN :view='category' THEN family
                WHEN :view='week' THEN 'This week'
                WHEN :view='all' THEN 'All sources' ELSE coalesce(r.module,category) END AS label
    FROM matched s LEFT JOIN refs r ON :view='module' AND r.resource_id=s.resource_id
        AND (:module=0 OR r.module_id=:module)
    LEFT JOIN LATERAL unnest(CASE WHEN :view='work' THEN array_remove(ARRAY[
      CASE WHEN s.submission_state='missing' THEN 'Missing'
           WHEN s.submission_state='unsubmitted' THEN 'Unsubmitted'
           WHEN s.submission_state IN ('submitted','graded') THEN 'Submitted'
           WHEN s.submission_state='graded_only' THEN 'Grade recorded'
           WHEN s.submission_state='optional' THEN 'Optional'
           WHEN s.submission_state='excused' THEN 'Excused'
           WHEN s.submission_state='no_online' THEN 'No online submission'
           ELSE 'Check instructions' END,
      CASE WHEN s.in_work AND s.submission_types && CAST(:online AS text[])
           THEN 'All online work' END
    ], NULL) END) work(title) ON true
)
"""
)

GROUPS = text(
    _SOURCES
    + """
, buckets AS (
    SELECT bucket AS key, label AS title, count(*) AS count,
           count(*) FILTER (WHERE attention) AS attention, module_pos, module_id
    FROM entries GROUP BY bucket,label,module_pos,module_id
    UNION ALL
    SELECT 'syllabus','syllabus',0,0,NULL,NULL
    WHERE :view='category' AND NOT EXISTS (SELECT 1 FROM entries WHERE bucket='syllabus')
    UNION ALL
    SELECT concat('module-',m.id),m.title,0,0,m.position,m.id FROM course_module m
    WHERE :view='module' AND m.course_id=:course AND :search='' AND :origin='all' AND :status='all'
      AND :purpose=0 AND :module=0 AND :canvas_type='' AND :format='' AND :grading='all'
      AND :submission='all' AND :attached='any' AND :deadline='all' AND :method='all'
      AND :requirement='all' AND :activity='' AND :review='all'
      AND NOT EXISTS (SELECT 1 FROM refs WHERE module_id=m.id)
), details AS (
    SELECT bucket, jsonb_agg(jsonb_build_object('id',coalesce(to_jsonb(purpose_id),to_jsonb(auto_detail)),
                                                'title',purpose,'count',n)
                             ORDER BY lower(purpose) NULLS LAST,purpose_id,auto_detail) AS children
    FROM (
        SELECT bucket, purpose_id, purpose, auto_detail, count(*) AS n FROM entries
        WHERE :view='category' GROUP BY bucket,purpose_id,purpose,auto_detail
    ) grouped GROUP BY bucket HAVING count(purpose_id) >= 2
), counts AS (
    SELECT count(*) AS total,
           (SELECT count(*) FROM scoped WHERE page_asset) AS page_asset_count,
           ARRAY(SELECT DISTINCT resource_type FROM available WHERE resource_type IS NOT NULL ORDER BY 1) AS canvas_types,
           ARRAY(SELECT DISTINCT file_format FROM available WHERE file_format IS NOT NULL ORDER BY 1) AS formats,
           (SELECT count(*) FROM course_category WHERE course_id=:course) AS category_count,
           count(*) FILTER (WHERE status='saved') AS saved,
           (SELECT count(*) FROM sources WHERE checked_at IS NOT NULL) AS work_count,
           (SELECT count(*) FROM sources s JOIN pending_versions j USING (source_key,fingerprint)
             WHERE s.reviewable) AS review_count,
           ARRAY(SELECT DISTINCT activity_kind FROM activities WHERE activity_kind IS NOT NULL ORDER BY 1) AS activities,
           ARRAY(SELECT DISTINCT unnest(submission_types) FROM activities WHERE submission_state<>'no_online') AS methods,
            max(checked_at) AS work_checked_at, count(*) FILTER (WHERE status='ready') AS ready,
           count(*) FILTER (WHERE status='discovered') AS discovered,
           count(*) FILTER (WHERE attention) AS attention,
           (SELECT count(*) FROM matched) AS matched,
           (SELECT count(*) FROM course_module WHERE course_id=:course) AS module_count,
           (SELECT count(*) FROM buckets) AS group_count
    FROM browsable
)
SELECT c.*, g.key, g.title, g.count, g.attention AS group_attention, g.children
FROM counts c LEFT JOIN (
    SELECT b.*, d.children FROM buckets b LEFT JOIN details d ON d.bucket=b.key
    ORDER BY module_pos NULLS LAST, module_id,
      array_position(ARRAY['Missing','Unsubmitted','Check instructions','Optional','Submitted','Grade recorded','Excused',
        'syllabus','assignments','exams','reading','class','updates','info',
        'No online submission','All online work','Syllabus','Readings','Preparation','Class activities','Other activities',
        'Assignments','Quizzes','Discussions','Pages','Announcements','PDFs','Slides','Documents',
        'Text files','Spreadsheets','Lecture transcripts','Notes','Media','Captions','Other files',
        'Links & tools','Other sources'], key), key
    LIMIT 100 OFFSET :group_offset
) g ON true
"""
)

_PROJECTION = """
SELECT source_key,resource_type,file_format,purpose_id,purpose,purpose_origin,purpose_locked,pending_review,family_only,family,
       material_id,resource_id,item_id,display_title AS title,category,origin,status,
       source_kind,modules,link AS html_url,byte_size,error,locked,file_count,
       activity_kind,submission_rule,grading_type,grading_note,grade_recorded,instruction_excerpt,
       points_possible,related_url,related_locked,
       due_at,submission_types,submission_state,submitted_at,checked_at,submission_late,submission_locked
FROM entries
"""
# A citation may open a different type from the first group in the inventory.
FOCUSED = text(_SOURCES + _PROJECTION + " WHERE material_id=:focus_id LIMIT 1")

PAGE = text(
    _SOURCES
    + _PROJECTION
    + """
WHERE bucket=:active AND (CAST(:detail AS text)='0' OR coalesce(purpose_id::text,auto_detail)=CAST(:detail AS text))
ORDER BY CASE WHEN :sort='due' THEN due_at END NULLS LAST,
         CASE WHEN :sort='course' AND :view='category' AND bucket='syllabus' THEN resource_type='syllabus' END DESC NULLS LAST,
         CASE WHEN :sort='title' THEN lower(display_title) END,
         CASE WHEN :sort='recent' THEN added END DESC,
         CASE WHEN :sort='course' THEN coalesce(module_pos,first_module) END NULLS LAST,
         CASE WHEN :sort='course' THEN coalesce(item_pos,first_item) END NULLS LAST,
         CASE WHEN :sort='course' AND :view='module' THEN item_id IS NULL END,
         CASE WHEN :sort='course' AND category='Announcements' THEN resource_id END DESC NULLS LAST,
         lower(display_title),material_id,resource_id,item_id
LIMIT :limit OFFSET :offset
"""
)
