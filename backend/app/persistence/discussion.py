"""Bounded retrieval for one selected classroom turn."""
import re
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.persistence.models import KnowledgePoint, TranscriptSegment


def recent_turns(db: Session, lecture_id: int, sequence: int) -> list[str]:
    rows = db.scalars(
        select(func.right(TranscriptSegment.text, 450))
        .where(TranscriptSegment.lecture_id == lecture_id, TranscriptSegment.sequence < sequence)
        .order_by(TranscriptSegment.sequence.desc()).limit(6)
    ).all()
    return list(reversed(rows))


def related_concepts(course_id: int, question: str):
    # Only alphanumeric tokens enter the tsquery. English stemming discards stop words.
    terms = list(dict.fromkeys(re.findall(r"[^\W_]{2,48}", question.lower())))[:32]
    if not terms:
        return None
    query = func.to_tsquery("english", " | ".join(terms))
    vector = func.to_tsvector("english", KnowledgePoint.title + " " + KnowledgePoint.summary)
    return (
        select(KnowledgePoint.title, func.left(KnowledgePoint.summary, 500))
        .where(KnowledgePoint.course_id == course_id, vector.op("@@")(query))
        .order_by(func.ts_rank(vector, query).desc(), KnowledgePoint.id)
        .limit(3)
    )
