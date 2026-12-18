"""Bounded, batched PostgreSQL read for one course knowledge graph."""

from dataclasses import dataclass

from sqlalchemy import select, func, cast, String, or_
from sqlalchemy.orm import Session, load_only, aliased

from app.persistence.models import CanvasResource, CourseModule, ModuleItem, LectureSession, ConceptReference
from app.persistence.models import EvidenceRecord, ProfessorSignal, SourcePassage, Material
from app.persistence.models import ConceptGroup, KnowledgePoint, KnowledgeRelation, ReasoningRoute, RouteStep


@dataclass(frozen=True)
class GraphSnapshot:
    groups: list[ConceptGroup]
    nodes: list[KnowledgePoint]
    relations: list[KnowledgeRelation]
    routes: list[ReasoningRoute]
    steps: list[RouteStep]
    signals: dict[int, dict]
    guides: dict[int, dict]
    nodes_truncated: bool
    relations_truncated: bool
    routes_truncated: bool


def map_signals(course_id, ids):
    # One lead per displayed concept. Verified evidence wins. Never infer exam scope here.
    s, e, p, m = ProfessorSignal, EvidenceRecord, SourcePassage, Material
    rank = func.row_number().over(partition_by=s.concept_id, order_by=(
        (e.verification == "verified").desc(), s.evidence_level.desc(),
        (s.signal_type == "exam_related").desc(), (s.signal_type == "reading_based").asc(), s.id.desc()))
    rows = (select(s.concept_id, s.title, func.left(s.rationale, 500).label("rationale"),
                   s.signal_type, s.evidence_level, e.verification, e.claim_kind, e.passage_id,
                   m.id.label("material_id"), m.title.label("source_title"), p.locator_index,
                   func.left(e.claim_text, 280).label("quote"), rank.label("n"),
                   func.coalesce(func.substring(p.text, r"^AI review [^\n]* • ([0-9]{2}:[0-9]{2}:[0-9]{2})"),
                                 func.substring(p.text, r"^\[([0-9]{2}:[0-9]{2}:[0-9]{2})\]")).label("timestamp"))
            .join(e, e.id == s.evidence_id).join(p, p.id == e.passage_id).join(m, m.id == p.material_id)
            .where(s.course_id == course_id, e.course_id == course_id, m.course_id == course_id,
                   s.concept_id.in_(ids), e.verification != "conflicted")
            .subquery())
    return select(*(col for col in rows.c if col.name != "n")).where(rows.c.n == 1)


def load_graph(db: Session, course_id: int, limit: int) -> GraphSnapshot:
    groups = list(db.scalars(select(ConceptGroup).where(ConceptGroup.course_id == course_id)
                             .order_by(ConceptGroup.position, ConceptGroup.id)).all())
    guide = KnowledgePoint.study_guide
    rows = db.execute(select(KnowledgePoint, guide["depth"].astext, guide["basis"].astext, guide["reason"]).options(load_only(
                            KnowledgePoint.id, KnowledgePoint.group_id, KnowledgePoint.map_order,
                            KnowledgePoint.title, KnowledgePoint.summary, KnowledgePoint.source_passage_id,
                            KnowledgePoint.evidence_level, KnowledgePoint.assessment_scope,
                            KnowledgePoint.provenance, KnowledgePoint.reference_key, raiseload=True)).where(KnowledgePoint.course_id == course_id)
                            .order_by(KnowledgePoint.group_id.nulls_last(), KnowledgePoint.map_order.nulls_last(), KnowledgePoint.id)
                            .limit(limit + 1)).all()
    nodes = [row[0] for row in rows]
    guides = {n.id: dict(depth=depth, basis=basis, reason=reason)
              for n, depth, basis, reason in rows if depth}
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
    signals = {r.concept_id: dict(r._mapping) for r in db.execute(map_signals(course_id, ids))} if ids else {}
    return GraphSnapshot(groups, nodes, relations, routes, steps, signals, guides,
                         nodes_truncated, relations_truncated, routes_truncated)


def week_sources(course_id, ids):
    """Resolve primary and supplementary sources, including files linked from module pages."""
    k, p, m = KnowledgePoint, SourcePassage, Material
    r, parent = CanvasResource, aliased(CanvasResource)
    lecture = LectureSession
    refs = (select(k.id.label("concept"), k.source_passage_id.label("passage"))
            .where(k.course_id == course_id, k.id.in_(ids))
            .union(select(k.id, ConceptReference.passage_id).join(ConceptReference, ConceptReference.concept_id == k.id)
                   .where(k.course_id == course_id, k.id.in_(ids))).subquery())
    files = (select(parent.course_id, parent.id, func.unnest(parent.file_ids).label("file_id"))
             .where(parent.course_id == course_id, parent.file_ids.is_not(None),
                    parent.status == "ready").subquery())
    return (select(refs.c.concept, CourseModule.id.label("module_id"), lecture.started_at)
            .select_from(refs).join(p, p.id == refs.c.passage).join(m, m.id == p.material_id)
            .outerjoin(r, (r.material_id == m.id) & (r.course_id == course_id))
            .outerjoin(files, (r.resource_type == "files") & (cast(files.c.file_id, String) == r.external_id))
            .outerjoin(ModuleItem, or_(ModuleItem.canvas_resource_id == r.id,
                                       ModuleItem.canvas_resource_id == files.c.id))
            .outerjoin(CourseModule, (CourseModule.id == ModuleItem.module_id) & (CourseModule.course_id == course_id))
            .outerjoin(lecture, (lecture.course_id == course_id) & (m.source_kind == "lecture_transcript") &
                       (lecture.recap["material_id"].astext == cast(m.id, String)))
            .where(m.course_id == course_id, m.is_current,
                   or_(CourseModule.id.is_not(None), lecture.id.is_not(None))).distinct())
