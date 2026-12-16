"""Deterministic mock exams from explicitly included, source-linked questions."""

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.contracts.mock_exam import MockExamPage, MockExamRead, MockExamSummary, MockQuestion
from app.core.errors import UseCaseError
from app.persistence.models import AssessmentEvent, ExamTopic, Material, MockExamRun, PracticeQuestion, SourcePassage


def _run(run_id: int, db: Session) -> MockExamRun:
    run = db.get(MockExamRun, run_id)
    if run is None:
        raise UseCaseError("not_found", "Mock exam not found")
    return run


def _read(run: MockExamRun) -> MockExamRead:
    return MockExamRead(
        id=run.id, course_id=run.course_id, assessment_id=run.assessment_id,
        status=run.status, rules_note=run.rules_note,
        questions=[MockQuestion(**{**question, "rubric": question["rubric"] if run.status == "submitted" else None})
                   for question in run.questions],
        answers=run.answers, created_at=run.created_at, submitted_at=run.submitted_at,
    )


def create(assessment_id: int, question_count: int, db: Session) -> MockExamRead:
    exam = db.scalar(select(AssessmentEvent).where(AssessmentEvent.id == assessment_id,
                                                   AssessmentEvent.kind == "exam"))
    if exam is None:
        raise UseCaseError("not_found", "Exam not found")
    if not exam.rules_source or not exam.rules_source.strip():
        raise UseCaseError("invalid", "Record where the exam rules came from or mark them as user-set first")
    included = set(db.scalars(select(ExamTopic.concept_id).where(ExamTopic.assessment_id == assessment_id,
                                                                   ExamTopic.scope == "in")).all())
    if not included:
        raise UseCaseError("invalid", "Explicitly include source-linked topics before starting a mock exam")
    # The course question list is bounded; each rubric is checked before it can enter a run.
    candidates = db.scalars(select(PracticeQuestion).where(PracticeQuestion.course_id == exam.course_id)
                            .order_by(PracticeQuestion.id).limit(100)).all()
    eligible = [question for question in candidates if question.rubric and
                all(step.get("concept_id") in included and step.get("source_passage_id") for step in question.rubric)]
    if eligible:
        source_ids = {step["source_passage_id"] for question in eligible for step in question.rubric}
        current = set(db.scalars(select(SourcePassage.id).join(Material, Material.id == SourcePassage.material_id)
                                 .where(SourcePassage.id.in_(source_ids), Material.course_id == exam.course_id,
                                        Material.is_current.is_(True), Material.status == "ready")).all())
        eligible = [question for question in eligible if all(step["source_passage_id"] in current
                                                      for step in question.rubric)]
    if not eligible:
        raise UseCaseError("invalid", "No published question is fully within included topics and current sources")
    selected = eligible[:question_count]
    snapshot = [dict(id=question.id, title=question.title, prompt=question.prompt,
                     question_type=question.question_type, provenance=question.provenance,
                     rubric=question.rubric) for question in selected]
    run = MockExamRun(course_id=exam.course_id, assessment_id=assessment_id,
                      status="in_progress", rules_note=exam.rules_source.strip(),
                      questions=snapshot, answers={}, question_count=len(snapshot), answered_count=0)
    db.add(run)
    db.commit()
    db.refresh(run)
    return _read(run)


def get(run_id: int, db: Session) -> MockExamRead:
    return _read(_run(run_id, db))


def answer(run_id: int, question_id: int, answer_text: str, db: Session) -> MockExamRead:
    run = _run(run_id, db)
    if run.status != "in_progress":
        raise UseCaseError("invalid", "This mock exam has already been submitted")
    if not any(question["id"] == question_id for question in run.questions):
        raise UseCaseError("not_found", "Question is not in this mock exam")
    answers = dict(run.answers)
    if answer_text.strip():
        answers[str(question_id)] = answer_text.strip()
    else:
        answers.pop(str(question_id), None)
    run.answers = answers
    run.answered_count = len(answers)
    db.commit()
    return _read(run)


def submit(run_id: int, db: Session) -> MockExamRead:
    run = _run(run_id, db)
    if run.status != "in_progress":
        raise UseCaseError("invalid", "This mock exam has already been submitted")
    if run.answered_count != run.question_count:
        raise UseCaseError("invalid", "Answer every question before submitting")
    run.status = "submitted"
    run.submitted_at = datetime.now(timezone.utc)
    db.commit()
    return _read(run)


def list_runs(assessment_id: int, db: Session) -> MockExamPage:
    if db.scalar(select(AssessmentEvent.id).where(AssessmentEvent.id == assessment_id,
                                                    AssessmentEvent.kind == "exam")) is None:
        raise UseCaseError("not_found", "Exam not found")
    total = db.scalar(select(func.count(MockExamRun.id)).where(MockExamRun.assessment_id == assessment_id)) or 0
    rows = db.execute(select(MockExamRun.id, MockExamRun.status, MockExamRun.question_count,
                             MockExamRun.answered_count, MockExamRun.created_at, MockExamRun.submitted_at)
                      .where(MockExamRun.assessment_id == assessment_id)
                      .order_by(MockExamRun.created_at.desc(), MockExamRun.id.desc()).limit(50)).all()
    return MockExamPage(items=[MockExamSummary(id=row[0], status=row[1], question_count=row[2],
                                               answered_count=row[3], created_at=row[4], submitted_at=row[5])
                               for row in rows], total=total)
