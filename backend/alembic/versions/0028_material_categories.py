"""Course-specific categories, stable assignments and review history."""

from alembic import op

revision = "0028_material_categories"
down_revision = "0027_activity_context"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE TABLE course_category (
            id serial PRIMARY KEY,
            course_id integer NOT NULL REFERENCES course(id) ON DELETE CASCADE,
            name varchar(80) NOT NULL CHECK (btrim(name) <> ''),
            definition varchar(400) NOT NULL,
            origin varchar(10) NOT NULL CHECK (origin IN ('imported','ai','user')),
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (course_id, id)
        );
        CREATE UNIQUE INDEX uq_category_name ON course_category (course_id, lower(name));
        CREATE TABLE material_category (
            course_id integer NOT NULL REFERENCES course(id) ON DELETE CASCADE,
            source_key varchar(32) NOT NULL CHECK (source_key ~ '^[rm][0-9]+$'),
            category_id integer,
            locked boolean NOT NULL DEFAULT false,
            origin varchar(10) NOT NULL CHECK (origin IN ('imported','ai','user')),
            updated_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (course_id,source_key),
            FOREIGN KEY (course_id,category_id) REFERENCES course_category(course_id,id)
        );
        CREATE INDEX ix_material_category_browse ON material_category(course_id,category_id);
        CREATE TABLE classification_suggestion (
            id serial PRIMARY KEY,
            course_id integer NOT NULL REFERENCES course(id) ON DELETE CASCADE,
            source_key varchar(32) NOT NULL,
            fingerprint varchar(64) NOT NULL,
            title varchar(240) NOT NULL,
            previous_id integer,
            previous_origin varchar(10),
            previous_lock boolean NOT NULL DEFAULT false,
            category_id integer,
            proposed_name varchar(80),
            definition varchar(400),
            reason varchar(320) NOT NULL,
            provider varchar(24) NOT NULL,
            model varchar(100),
            prompt_version varchar(32),
            state varchar(15) NOT NULL CHECK (state IN ('pending','accepted','dismissed','undone','superseded','unchanged')),
            batch varchar(36),
            created_at timestamptz NOT NULL DEFAULT now(),
            decided_at timestamptz,
            FOREIGN KEY (course_id,category_id) REFERENCES course_category(course_id,id),
            FOREIGN KEY (course_id,previous_id) REFERENCES course_category(course_id,id)
        );
        CREATE INDEX ix_classification_source ON classification_suggestion(course_id,source_key,id DESC);
        CREATE INDEX ix_classification_review ON classification_suggestion(course_id,state,id DESC);
        CREATE UNIQUE INDEX uq_classification_pending ON classification_suggestion(course_id,source_key)
            WHERE state='pending';
    """)
    # Freeze only previously observed activity labels. Future syncs never populate these tables.
    op.execute("""
        WITH old AS (
          SELECT a.course_id, 'r'||r.id AS source_key,
            CASE a.activity_kind WHEN 'reading' THEN 'Readings'
              WHEN 'preparation' THEN 'Preparation' ELSE 'Class activities' END AS name
          FROM assessment_event a JOIN canvas_resource r ON r.course_id=a.course_id
            AND r.resource_type='assignments' AND r.external_id=a.external_id::text
          WHERE a.origin='canvas_assignment' AND a.checked_at IS NOT NULL
            AND a.activity_kind IN ('reading','preparation','class','appointment')
        ), created AS (
          INSERT INTO course_category(course_id,name,definition,origin)
          SELECT DISTINCT course_id,name,CASE name
            WHEN 'Readings' THEN 'Assigned course reading and reading lists.'
            WHEN 'Preparation' THEN 'Preparation before a class or activity.'
            ELSE 'Participation, class meetings and appointments.' END,'imported' FROM old
          RETURNING course_id,name,id
        )
        INSERT INTO material_category(course_id,source_key,category_id,origin)
        SELECT old.course_id,source_key,created.id,'imported' FROM old JOIN created USING(course_id,name)
    """)


def downgrade():
    op.drop_table("classification_suggestion")
    op.drop_table("material_category")
    op.drop_table("course_category")
