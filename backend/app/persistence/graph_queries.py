"""Bounded, batched PostgreSQL read for one course knowledge graph."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.persistence.models import ConceptGroup, KnowledgePoint, KnowledgeRelation, ReasoningRoute, RouteStep


@dataclass(frozen=True)
class GraphSnapshot:
    groups: list[ConceptGroup]
    nodes: list[KnowledgePoint]
    relations: list[KnowledgeRelation]
    routes: list[ReasoningRoute]
    steps: list[RouteStep]
    nodes_truncated: bool
    relations_truncated: bool
    routes_truncated: bool


def load_graph(db: Session, course_id: int, limit: int) -> GraphSnapshot:
    groups = list(db.scalars(select(ConceptGroup).where(ConceptGroup.course_id == course_id)
                             .order_by(ConceptGroup.position, ConceptGroup.id)).all())
    nodes = list(db.scalars(select(KnowledgePoint).where(KnowledgePoint.course_id == course_id)
                            .order_by(KnowledgePoint.group_id.nulls_last(), KnowledgePoint.map_order.nulls_last(), KnowledgePoint.id)
                            .limit(limit + 1)).all())
    nodes_truncated = len(nodes) > limit
    nodes = nodes[:limit]
    ids = {node.id for node in nodes}
    relations = list(db.scalars(select(KnowledgeRelation).where(KnowledgeRelation.course_id == course_id,
                            KnowledgeRelation.source_id.in_(ids), KnowledgeRelation.target_id.in_(ids))
                            .order_by(KnowledgeRelation.id).limit(1001)).all()) if ids else []
    relations_truncated = len(relations) > 1000
    relations = relations[:1000]
    routes = list(db.scalars(select(ReasoningRoute).where(ReasoningRoute.course_id == course_id)
                             .order_by(ReasoningRoute.position, ReasoningRoute.id).limit(101)).all())
    routes_truncated = len(routes) > 100
    routes = routes[:100]
    steps = list(db.scalars(select(RouteStep).where(RouteStep.route_id.in_([route.id for route in routes]))
                            .order_by(RouteStep.route_id, RouteStep.position)).all()) if routes else []
    return GraphSnapshot(groups, nodes, relations, routes, steps,
                         nodes_truncated, relations_truncated, routes_truncated)
