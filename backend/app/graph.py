"""Course-scoped knowledge graph and reasoning routes."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.learning import require_course
from app.models import ConceptGroup, KnowledgePoint, KnowledgeRelation, ReasoningRoute, RelationEvidence, RouteStep


router = APIRouter(prefix="/courses/{course_id}")
RelationType = Literal["prerequisite", "supports", "contrasts", "leads_to", "applies_to", "reference_relation"]


class GroupInput(BaseModel):
    position: int = Field(ge=0)
    title: str = Field(min_length=1, max_length=240)
    subtitle: str | None = Field(default=None, max_length=240)


class GroupPatch(BaseModel):
    position: int | None = Field(default=None, ge=0)
    title: str | None = Field(default=None, min_length=1, max_length=240)
    subtitle: str | None = Field(default=None, max_length=240)


class RelationInput(BaseModel):
    source_id: int
    target_id: int
    relation_type: RelationType
    label: str = Field(default="", max_length=160)


class RelationPatch(BaseModel):
    relation_type: RelationType | None = None
    label: str | None = Field(default=None, max_length=160)


class StepInput(BaseModel):
    concept_id: int
    guidance: str = Field(default="", max_length=4000)


class RouteInput(BaseModel):
    position: int = Field(ge=0)
    title: str = Field(min_length=1, max_length=240)
    question: str | None = Field(default=None, max_length=2000)
    steps: list[StepInput] = Field(min_length=2, max_length=30)


class RoutePatch(BaseModel):
    position: int | None = Field(default=None, ge=0)
    title: str | None = Field(default=None, min_length=1, max_length=240)
    question: str | None = Field(default=None, max_length=2000)
    steps: list[StepInput] | None = Field(default=None, min_length=2, max_length=30)


def checked_concepts(db: Session, course_id: int, ids: set[int]) -> None:
    actual = set(db.scalars(select(KnowledgePoint.id).where(KnowledgePoint.course_id == course_id, KnowledgePoint.id.in_(ids))).all())
    if actual != ids:
        raise HTTPException(422, "Every concept must belong to this course")


def group_read(row: ConceptGroup) -> dict[str, object]:
    return {"id": row.id, "position": row.position, "title": row.title, "subtitle": row.subtitle}


def relation_read(row: KnowledgeRelation) -> dict[str, object]:
    return {"id": row.id, "source_id": row.source_id, "target_id": row.target_id,
            "relation_type": row.relation_type, "label": row.label, "provenance": row.provenance}


def save(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(409, "Conflicting position or relationship") from error


@router.get("/graph")
def get_graph(course_id: int, limit: int = Query(250, ge=1, le=250), db: Session = Depends(get_db)) -> dict[str, object]:
    require_course(db, course_id)
    groups = db.scalars(select(ConceptGroup).where(ConceptGroup.course_id == course_id).order_by(ConceptGroup.position, ConceptGroup.id)).all()
    nodes = db.scalars(select(KnowledgePoint).where(KnowledgePoint.course_id == course_id)
                       .order_by(KnowledgePoint.group_id.nulls_last(), KnowledgePoint.map_order.nulls_last(), KnowledgePoint.id)
                       .limit(limit + 1)).all()
    truncated = len(nodes) > limit
    nodes = nodes[:limit]
    ids = {node.id for node in nodes}
    relations = db.scalars(select(KnowledgeRelation).where(KnowledgeRelation.course_id == course_id,
                       KnowledgeRelation.source_id.in_(ids), KnowledgeRelation.target_id.in_(ids))
                       .order_by(KnowledgeRelation.id).limit(1001)).all() if ids else []
    edges_truncated = len(relations) > 1000
    relations = relations[:1000]
    routes = db.scalars(select(ReasoningRoute).where(ReasoningRoute.course_id == course_id)
                        .order_by(ReasoningRoute.position, ReasoningRoute.id).limit(101)).all()
    routes_truncated = len(routes) > 100
    routes = routes[:100]
    steps = db.scalars(select(RouteStep).where(RouteStep.route_id.in_([route.id for route in routes]))
                       .order_by(RouteStep.route_id, RouteStep.position)).all() if routes else []
    route_steps: dict[int, list[dict[str, object]]] = {route.id: [] for route in routes}
    for step in steps:
        route_steps[step.route_id].append({"id": step.id, "concept_id": step.concept_id,
                                           "position": step.position, "guidance": step.guidance})
    return {
        "groups": [group_read(group) for group in groups],
        "nodes": [{"id": node.id, "group_id": node.group_id, "map_order": node.map_order,
                   "title": node.title, "summary": node.summary, "source_passage_id": node.source_passage_id,
                   "evidence_level": node.evidence_level, "assessment_scope": node.assessment_scope,
                   "provenance": node.provenance} for node in nodes],
        "relations": [relation_read(relation) for relation in relations],
        "routes": [{"id": route.id, "position": route.position, "title": route.title,
                    "question": route.question, "provenance": route.provenance,
                    "steps": route_steps[route.id]} for route in routes],
        "truncated": {"nodes": truncated, "relations": edges_truncated, "routes": routes_truncated},
    }


@router.post("/groups", status_code=201)
def create_group(course_id: int, payload: GroupInput, db: Session = Depends(get_db)) -> dict[str, object]:
    require_course(db, course_id)
    row = ConceptGroup(course_id=course_id, **payload.model_dump())
    db.add(row)
    save(db)
    db.refresh(row)
    return group_read(row)


@router.patch("/groups/{group_id}")
def update_group(course_id: int, group_id: int, payload: GroupPatch, db: Session = Depends(get_db)) -> dict[str, object]:
    row = db.scalar(select(ConceptGroup).where(ConceptGroup.id == group_id, ConceptGroup.course_id == course_id))
    if row is None:
        raise HTTPException(404, "Group not found in this course")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    save(db)
    return group_read(row)


@router.post("/relations", status_code=201)
def create_relation(course_id: int, payload: RelationInput, db: Session = Depends(get_db)) -> dict[str, object]:
    require_course(db, course_id)
    if payload.source_id == payload.target_id:
        raise HTTPException(422, "A relation needs two distinct concepts")
    checked_concepts(db, course_id, {payload.source_id, payload.target_id})
    row = KnowledgeRelation(course_id=course_id, **payload.model_dump())
    db.add(row)
    save(db)
    db.refresh(row)
    return relation_read(row)


@router.patch("/relations/{relation_id}")
def update_relation(course_id: int, relation_id: int, payload: RelationPatch, db: Session = Depends(get_db)) -> dict[str, object]:
    row = db.scalar(select(KnowledgeRelation).where(KnowledgeRelation.id == relation_id, KnowledgeRelation.course_id == course_id))
    if row is None:
        raise HTTPException(404, "Relation not found in this course")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    save(db)
    return relation_read(row)


@router.delete("/relations/{relation_id}", status_code=204)
def delete_relation(course_id: int, relation_id: int, db: Session = Depends(get_db)) -> None:
    row = db.scalar(select(KnowledgeRelation).where(KnowledgeRelation.id == relation_id, KnowledgeRelation.course_id == course_id))
    if row is None:
        raise HTTPException(404, "Relation not found in this course")
    db.execute(delete(RelationEvidence).where(RelationEvidence.relation_id == relation_id))
    db.delete(row)
    db.commit()


@router.post("/routes", status_code=201)
def create_route(course_id: int, payload: RouteInput, db: Session = Depends(get_db)) -> dict[str, object]:
    require_course(db, course_id)
    checked_concepts(db, course_id, {step.concept_id for step in payload.steps})
    route = ReasoningRoute(course_id=course_id, position=payload.position, title=payload.title, question=payload.question)
    db.add(route)
    db.flush()
    db.add_all(RouteStep(route_id=route.id, concept_id=step.concept_id, position=index, guidance=step.guidance)
               for index, step in enumerate(payload.steps, 1))
    save(db)
    return {"id": route.id, "position": route.position, "title": route.title,
            "question": route.question, "steps": [{"concept_id": step.concept_id, "position": index,
                                                     "guidance": step.guidance} for index, step in enumerate(payload.steps, 1)]}


@router.patch("/routes/{route_id}")
def update_route(course_id: int, route_id: int, payload: RoutePatch, db: Session = Depends(get_db)) -> dict[str, object]:
    route = db.scalar(select(ReasoningRoute).where(ReasoningRoute.id == route_id, ReasoningRoute.course_id == course_id))
    if route is None:
        raise HTTPException(404, "Route not found in this course")
    changes = payload.model_dump(exclude_unset=True)
    if "steps" in changes:
        checked_concepts(db, course_id, {step["concept_id"] for step in changes["steps"]})
        db.execute(delete(RouteStep).where(RouteStep.route_id == route_id))
        db.add_all(RouteStep(route_id=route_id, concept_id=step["concept_id"], position=index,
                             guidance=step["guidance"]) for index, step in enumerate(changes.pop("steps"), 1))
    for key, value in changes.items():
        setattr(route, key, value)
    save(db)
    steps = db.scalars(select(RouteStep).where(RouteStep.route_id == route_id).order_by(RouteStep.position)).all()
    return {"id": route.id, "position": route.position, "title": route.title, "question": route.question,
            "steps": [{"id": step.id, "concept_id": step.concept_id, "position": step.position,
                       "guidance": step.guidance} for step in steps]}


@router.delete("/routes/{route_id}", status_code=204)
def delete_route(course_id: int, route_id: int, db: Session = Depends(get_db)) -> None:
    route = db.scalar(select(ReasoningRoute).where(ReasoningRoute.id == route_id, ReasoningRoute.course_id == course_id))
    if route is None:
        raise HTTPException(404, "Route not found in this course")
    db.execute(delete(RouteStep).where(RouteStep.route_id == route_id))
    db.delete(route)
    db.commit()
