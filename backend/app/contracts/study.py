from pydantic import BaseModel
from app.contracts.schemas import KnowledgeRead


class StudySignal(BaseModel):
    id: int
    title: str
    rationale: str
    evidence_level: str
    claim_kind: str
    claim_text: str
    verification: str
    source_passage_id: int


class RelatedConcept(BaseModel):
    id: int
    title: str
    relation: str
    direction: str


class StudyContext(BaseModel):
    concept: KnowledgeRead
    signals: list[StudySignal]
    related: list[RelatedConcept]
    practice_route_id: int | None


class StudyOption(BaseModel):
    id: int
    title: str
