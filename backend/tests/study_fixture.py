"""Synthetic, unverified lesson shared by graph tests and the browser checks."""

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.persistence.models import (
    ConceptGroup, Course, EvidenceRecord, KnowledgePoint, KnowledgeRelation,
    ProfessorSignal, ReasoningRoute, RouteStep, SourcePassage,
)
from app.services.materials import add_prepared_material, prepare_material


# Each entry supplies one passage and one step of the reasoning route.
LESSON = (
    ("Sample proportion", "80 of 100 library visitors want longer hours.", "Compute the proportion.", "E3"),
    ("Sampling frame", "Interviewers only approach library visitors.", "Identify who can respond.", "E2"),
    ("Selection bias", "Nonvisitors may prefer different hours.", "Explain who is missing.", "E2"),
    ("Scope of inference", "The poll describes respondents.", "Limit the claim to this sample.", "E1"),
)


def seed_lesson(db: Session) -> int:
    course = Course(code="TEST-REVIEW", name="TEST FIXTURE — Library survey")
    db.add(course)
    db.flush()
    notes = "\n\n".join(text for _, text, _, _ in LESSON)
    material = add_prepared_material(db, course.id, prepare_material(
        course.id, "TEST FIXTURE — Survey notes", notes.encode(), "manual_text", None,
    ))
    groups = [ConceptGroup(course_id=course.id, position=i, title=title)
              for i, title in enumerate(("Survey design", "Interpreting results"), 1)]
    route = ReasoningRoute(course_id=course.id, position=1, title="From survey to claim",
                           question="Can we conclude that 80% of all students want longer hours?",
                           provenance="reference_fixture")
    db.add_all([*groups, route])
    db.flush()
    passages = db.scalars(select(SourcePassage).where(SourcePassage.material_id == material.id)
                          .order_by(SourcePassage.locator_index)).all()
    points, evidence = [], []
    for i, ((title, text, step, level), passage) in enumerate(zip(LESSON, passages, strict=True)):
        points.append(KnowledgePoint(
            course_id=course.id, source_passage_id=passage.id, group_id=groups[i // 2].id,
            reference_key=f"example-{i}", map_order=i + 1, title=title, summary=text,
            evidence_level=level, provenance="reference_fixture", assessment_scope="unknown",
            explanation_parts=[dict(title=title, what=text, why=step, example=text, english=title)],
        ))
        evidence.append(EvidenceRecord(course_id=course.id, passage_id=passage.id, claim_text=text,
                                       claim_kind="reference_analysis", verification="unverified"))
    db.add_all([*points, *evidence])
    db.flush()
    signals = {"E1": "reading_based", "E2": "lecture_emphasis", "E3": "exam_related"}
    for i, (point, record) in enumerate(zip(points, evidence, strict=True)):
        db.add(ProfessorSignal(course_id=course.id, concept_id=point.id, evidence_id=record.id,
                               signal_type=signals[point.evidence_level], title=point.title,
                               rationale=point.summary, evidence_level=point.evidence_level))
        db.add(RouteStep(route_id=route.id, position=i + 1, concept_id=point.id, guidance=LESSON[i][2]))
        if i:
            db.add(KnowledgeRelation(course_id=course.id, source_id=points[i - 1].id, target_id=point.id,
                                     relation_type="reference_relation", label="leads to",
                                     provenance="reference_fixture"))
    return course.id


if __name__ == "__main__":
    url = settings.test_database_url
    if not url or not url.endswith("/saidtwice_test"):
        raise SystemExit("Set TEST_DATABASE_URL to an isolated saidtwice_test database.")
    with Session(create_engine(url)) as session, session.begin():
        course_id = seed_lesson(session)
    print(course_id)
