"""Graph use cases and query behavior."""

from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import UseCaseError
from app.services.courses import require_course
from app.persistence.models import ConceptGroup, KnowledgePoint, KnowledgeRelation, ReasoningRoute, RelationEvidence, RouteStep
from app.persistence.graph_queries import load_graph, week_sources
from app.services.class_schedule import schedule



def checked_concepts(db: Session, course_id: int, ids: set[int]) -> None:
    actual = set(db.scalars(select(KnowledgePoint.id).where(KnowledgePoint.course_id == course_id, KnowledgePoint.id.in_(ids))).all())
    if actual != ids:
        raise UseCaseError("invalid", "Every concept must belong to this course")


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
        raise UseCaseError("conflict", "Conflicting position or relationship") from error


def review_scope(key: str | None) -> str | None:
    """Saved reviews use a course-unique review:<overview or ISO date>:<local key>."""
    prefix, _, tail = (key or "").partition(":")
    scope, _, identity = tail.partition(":")
    if prefix != "review" or not identity:
        return None
    if scope == "overview":
        return scope
    try:
        return scope if date.fromisoformat(scope).isoformat() == scope else None
    except ValueError:
        return None


def review_weeks(course_id, scopes, db):
    ids = [key for key, scope in scopes.items() if not scope]
    links = db.execute(week_sources(course_id, ids)).all() if ids else []
    meetings = defaultdict(set)
    if any(link.module_id for link in links):
        for slot in schedule([course_id], db)["slots"]:
            if slot["module_id"]:
                meetings[slot["module_id"]].add(slot["start"].date())
    entries = defaultdict(set)
    days = {}
    for link in links:
        dates = [link.started_at.astimezone().date()] if link.started_at else meetings.get(link.module_id, ())
        for day in dates:
            monday = day - timedelta(days=day.weekday())
            days[monday] = min(days.get(monday, day), day)
            entries[monday].add(link.concept)
    # An analyzed class replaces only the inferred slice for its date.
    result = {days[week].isoformat(): entries[week] for week in entries}
    saved = defaultdict(set)
    for key, scope in scopes.items():
        if scope and scope != "overview":
            saved[scope].add(key)
    result.update(saved)
    return [{"day": day, "ids": sorted(result[day])} for day in sorted(result)]


def get_graph(course_id, limit, db, weeks=False):
    require_course(db, course_id)
    snapshot = load_graph(db, course_id, limit)
    scopes = {n.id: review_scope(n.reference_key) for n in snapshot.nodes}
    route_steps: dict[int, list[dict[str, object]]] = {route.id: [] for route in snapshot.routes}
    for step in snapshot.steps:
        route_steps[step.route_id].append({"id": step.id, "concept_id": step.concept_id,
                                           "position": step.position, "guidance": step.guidance})
    return {
        "weeks": review_weeks(course_id, scopes, db) if weeks else [],
        "groups": [group_read(group) for group in snapshot.groups],
        "nodes": [{"id": node.id, "group_id": node.group_id, "map_order": node.map_order, "review_scope": scopes[node.id],
                   "title": node.title, "summary": node.summary, "source_passage_id": node.source_passage_id,
                   "evidence_level": node.evidence_level, "assessment_scope": node.assessment_scope,
                   "signal": snapshot.signals.get(node.id), "guide": snapshot.guides.get(node.id),
                   "provenance": node.provenance} for node in snapshot.nodes],
        "relations": [relation_read(r) for r in snapshot.relations if r.relation_type != "review_link"],
        "review_links": [{"source_id": r.source_id, "target_id": r.target_id}
                         for r in snapshot.relations if r.relation_type == "review_link"],
        "routes": [{"id": route.id, "position": route.position, "title": route.title,
                    "question": route.question, "provenance": route.provenance,
                    "steps": route_steps[route.id]} for route in snapshot.routes],
        "truncated": {"nodes": snapshot.nodes_truncated, "relations": snapshot.relations_truncated,
                      "routes": snapshot.routes_truncated},
    }


def create_group(course_id, payload, db):
    require_course(db, course_id)
    row = ConceptGroup(course_id=course_id, **payload.model_dump())
    db.add(row)
    save(db)
    db.refresh(row)
    return group_read(row)


def update_group(course_id, group_id, payload, db):
    row = db.scalar(select(ConceptGroup).where(ConceptGroup.id == group_id, ConceptGroup.course_id == course_id))
    if row is None:
        raise UseCaseError("not_found", "Group not found in this course")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    save(db)
    return group_read(row)


def create_relation(course_id, payload, db):
    require_course(db, course_id)
    if payload.source_id == payload.target_id:
        raise UseCaseError("invalid", "A relation needs two distinct concepts")
    checked_concepts(db, course_id, {payload.source_id, payload.target_id})
    row = KnowledgeRelation(course_id=course_id, **payload.model_dump())
    db.add(row)
    save(db)
    db.refresh(row)
    return relation_read(row)


def update_relation(course_id, relation_id, payload, db):
    row = db.scalar(select(KnowledgeRelation).where(KnowledgeRelation.id == relation_id, KnowledgeRelation.course_id == course_id))
    if row is None:
        raise UseCaseError("not_found", "Relation not found in this course")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    save(db)
    return relation_read(row)


def delete_relation(course_id, relation_id, db):
    row = db.scalar(select(KnowledgeRelation).where(KnowledgeRelation.id == relation_id, KnowledgeRelation.course_id == course_id))
    if row is None:
        raise UseCaseError("not_found", "Relation not found in this course")
    db.execute(delete(RelationEvidence).where(RelationEvidence.relation_id == relation_id))
    db.delete(row)
    db.commit()


def create_route(course_id, payload, db):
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


def update_route(course_id, route_id, payload, db):
    route = db.scalar(select(ReasoningRoute).where(ReasoningRoute.id == route_id, ReasoningRoute.course_id == course_id))
    if route is None:
        raise UseCaseError("not_found", "Route not found in this course")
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


def delete_route(course_id, route_id, db):
    route = db.scalar(select(ReasoningRoute).where(ReasoningRoute.id == route_id, ReasoningRoute.course_id == course_id))
    if route is None:
        raise UseCaseError("not_found", "Route not found in this course")
    db.execute(delete(RouteStep).where(RouteStep.route_id == route_id))
    db.delete(route)
    db.commit()
