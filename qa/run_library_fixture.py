"""Run with Vite on 5173. Use a new, disposable PostgreSQL schema and local files."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from uuid import uuid4

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateSchema, DropSchema
import uvicorn


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


def seed(app, engine):
    from app.persistence.models import CanvasResource, CourseModule, ModuleItem, Course, CanvasLink
    from app.services.canvas_sync import sync_metadata

    # A repeated prefix, a bilingual title and an unbroken filename stress different breaks.
    names = ["A", "Weekly reading " * 12, "Weekly reading " * 12 + " Part II",
             "学习资料与检索 Methods " * 12, "W" * 200]

    with TestClient(app) as client:
        for count in (10, 100):
            cid = client.post("/courses", json={
                "name": f"QA fixture {count}", "code": f"TEST-{count}"
            }).json()["id"]
            paragraphs = [f"This fixture tests the correct location of paragraph {i}." for i in range(1, 24)]
            response = client.post(f"/courses/{cid}/materials/text", json={
                "title": "QA evidence", "text": "\n\n".join(paragraphs),
            })
            response.raise_for_status()
            with Session(engine) as session, session.begin():
                files = [CanvasResource(
                    course_id=cid, resource_type="files", external_id=str(i), status="discovered",
                    title=f"Lecture {i:03d} " + names[i % len(names)] + ".pptx",
                ) for i in range(count)]
                modules = [CourseModule(
                    course_id=cid, position=i, external_id=i+1,
                    title="A" if i == 0 else f"Module {i+1} · " + names[i % len(names)],
                ) for i in range(count)]
                session.add_all(files + modules)
                session.flush()
                session.add_all(ModuleItem(
                    module_id=m.id, external_id=i, canvas_resource_id=files[i].id,
                    position=1, title=files[i].title, item_type="File",
                ) for i, m in enumerate(modules))


    with TestClient(app) as client:
        for w in (1440,1024,390):
            cid = client.post("/courses",json={"code":f"TEST-CAT-{w}","name":"Synthetic categorization"}).json()["id"]
            for title in ("A Workshop","B Exercise","C Reflection"):
                response = client.post(f"/courses/{cid}/materials/text",json={"title":title,"text":"Synthetic content for category review."})
                response.raise_for_status()

    with Session(engine) as session:
        course = Course(code="TEST-WORK", name="Synthetic status layout")
        session.add(course)
        session.flush()
        session.add(CanvasLink(course_id=course.id, external_course_id=725))
        assignments = []
        for i, (method, state, submitted) in enumerate((
            ("online_upload", "unsubmitted", False),
            ("online_upload", "graded", True),
            ("not_graded", "unsubmitted", False),
            ("online_text_entry", "graded", False),
            ("online_upload", "submitted", True),
        ), 1):
            assignments.append({
                "id": i, "name": f"Fixture {i}", "submission_types": [method],
                "due_at": "2026-12-19T07:59:00Z",
                "submission": {"workflow_state": state, "submitted_at": "2026-12-14T01:00:00Z" if submitted else None},
            })
        sync_metadata(session, course.id, [], {"assignments": assignments}, [])


def run_browser(app):
    server = uvicorn.Server(uvicorn.Config(
        app, host="127.0.0.1", port=18942, access_log=False, log_level="error",
    ))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        for _ in range(60):
            if server.started:
                break
            time.sleep(0.1)
        if not server.started:
            raise RuntimeError("Isolated QA server did not start")
        subprocess.run(["node", "qa/check_materials_library.cjs"], cwd=ROOT, check=True, timeout=135)
        subprocess.run(["node", "qa/check_categories.cjs"], cwd=ROOT, check=True, timeout=110)
    finally:
        server.should_exit = True
        thread.join(timeout=5)


def main():
    os.chdir(ROOT / "backend")
    from app.core.config import settings

    settings.canvas_base_url = settings.canvas_token = None
    if not settings.test_database_url or not settings.test_database_url.endswith("/saidtwice_test"):
        raise RuntimeError("Requires saidtwice_test")
    settings.database_url = settings.test_database_url
    schema = "libraryqa_" + uuid4().hex
    admin = create_engine(settings.database_url)
    with admin.begin() as connection:
        connection.execute(CreateSchema(schema))
    try:
        os.environ["PGOPTIONS"] = "-c search_path=" + schema
        with tempfile.TemporaryDirectory() as tmp:
            from app.services import materials
            materials.DATA_ROOT = Path(tmp)
            from app.main import app
            from app.persistence.database import engine

            with engine.connect() as connection:
                if connection.scalar(text("SELECT current_schema()")) != schema:
                    raise RuntimeError("Unexpected PostgreSQL schema")
            command.upgrade(Config("alembic.ini"), "head")
            seed(app, engine)
            # Synthetic responses only, inside this disposable process. Never launch a provider.
            from app.integrations import category_inference, llm
            from app.services import categories
            from app.contracts.categories import Proposal

            def simulate(request, context, items):
                assert context["course"] == "Synthetic categorization"
                assert all(i["title"] != "B Exercise" for i in items)
                return [Proposal(source_key=i["source_key"], category_id=None, family_only=None, reason="Synthetic suggestion",
                                 new_category={"name":"Seminar","family":"class","definition":"Fixture for class work"})
                        for i in items]

            def no_provider(*args, **kwargs):
                raise AssertionError("External model calls forbidden in the fixture")

            llm.official_cli_json = category_inference.official_cli_json = no_provider
            category_inference.suggest = simulate
            categories.inference_status = lambda: {"cloud_llm_enabled":True,"codex_cli_found":True,"claude_cli_found":False}
            settings.cloud_llm_enabled = True
            run_browser(app)
    finally:
        with admin.begin() as connection:
            connection.execute(DropSchema(schema, cascade=True))


if __name__ == "__main__":
    main()
