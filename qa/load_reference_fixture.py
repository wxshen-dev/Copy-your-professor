"""Load the unverified IST501A map into the isolated browser QA database."""

import json
from pathlib import Path

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.services.materials import add_prepared_material, prepare_material
from app.persistence.models import ConceptGroup, Course, EvidenceRecord, KnowledgePoint, KnowledgeRelation, ProfessorSignal, ReasoningRoute, RouteStep, SourcePassage


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    assert settings.test_database_url and settings.test_database_url.endswith("/cyp_test")
    fixture = json.loads((ROOT / "qa" / "fixtures" / "ist501a_map.json").read_text(encoding="utf-8"))
    if fixture["verification"] != "unverified":
        raise ValueError("Reference fixture must remain unverified")
    engine = create_engine(settings.test_database_url)
    sessions = sessionmaker(engine, expire_on_commit=False)
    with sessions() as db:
        existing = db.scalar(select(Course).where(Course.code == "FIX501A"))
        if existing:
            count = db.scalar(select(func.count(KnowledgePoint.id)).where(KnowledgePoint.course_id == existing.id))
            print(f"Reference fixture already present: course {existing.id}, {count} concepts")
            return
        course = Course(code="FIX501A", name="REFERENCE FIXTURE — IST501A map (unverified)", instructor=None, term=None)
        db.add(course)
        db.flush()
        text = "\n\n".join(
            f"{node['title']} · {node['subtitle']}\n{node['body']}\nImported map claim, not source-verified: {node['reference_claim']}"
            for node in fixture["nodes"]
        )
        prepared = prepare_material(course.id, "REFERENCE FIXTURE — supplied map, not lecture originals",
                                    text.encode("utf-8"), "manual_text", "IST501A_Final_Concept_Map_v4.html (derived)")
        material = add_prepared_material(db, course.id, prepared)
        db.flush()
        passages = db.scalars(select(SourcePassage).where(SourcePassage.material_id == material.id).order_by(SourcePassage.locator_index)).all()
        if len(passages) != len(fixture["nodes"]):
            raise ValueError("Reference passages must match concept count")
        groups = [ConceptGroup(course_id=course.id, position=group["position"], title=group["title"], subtitle=group["subtitle"])
                  for group in fixture["groups"]]
        db.add_all(groups)
        db.flush()
        groups_by_position = {group.position: group.id for group in groups}
        concepts = [KnowledgePoint(course_id=course.id, source_passage_id=passage.id,
                                   group_id=groups_by_position[node["group_position"]], map_order=node["original_y"],
                                   reference_key=node["external_key"], evidence_level=node["evidence_level"],
                                   assessment_scope="unknown", provenance="reference_fixture",
                                   title=node["title"], summary=node["prototype_explanation"]["core"],
                                   what_text=node["prototype_explanation"]["parts"][0]["what"] if node["prototype_explanation"]["parts"] else node["subtitle"],
                                   why_text=node["prototype_explanation"]["parts"][0]["why"] if node["prototype_explanation"]["parts"] else None,
                                   example_text=node["prototype_explanation"]["example"],
                                   english_text=node["prototype_explanation"]["core_en"],
                                   traps_text=node["prototype_explanation"]["trap"],
                                   why_matters=node["prototype_explanation"]["why_matters"],
                                   explanation_parts=node["prototype_explanation"]["parts"])
                    for node, passage in zip(fixture["nodes"], passages, strict=True)]
        db.add_all(concepts)
        db.flush()
        evidences = [EvidenceRecord(course_id=course.id, passage_id=passage.id,
                                    claim_text=node["body"], claim_kind="reference_analysis",
                                    verification="unverified", source_note=node["reference_claim"])
                     for node, passage in zip(fixture["nodes"], passages, strict=True)]
        db.add_all(evidences)
        db.flush()
        signal_types = {"E1": "reading_based", "E2": "lecture_emphasis", "E3": "exam_related"}
        db.add_all(ProfessorSignal(course_id=course.id, concept_id=concept.id, evidence_id=evidence.id,
                                   signal_type=signal_types[node["evidence_level"]], title=node["title"],
                                   rationale=node["body"], evidence_level=node["evidence_level"])
                   for node, concept, evidence in zip(fixture["nodes"], concepts, evidences, strict=True))
        hypotheses = [
            ("Define → distinguish → apply → qualify",
             "Proposed practice rubric: name the relevant distinction, explain the mechanism, apply it to the scenario, then qualify the conclusion. This is an inference from the example routes, not an official grading rubric.",
             "gen"),
            ("Course framing vs general knowledge",
             "Show the course-specific account first; keep general textbook explanations separate if they differ. Never present a model inference as the professor’s statement.",
             "cr"),
        ]
        hypothesis_text = "\n\n".join(f"{title}\n{body}" for title, body, _ in hypotheses)
        hypothesis_prepared = prepare_material(course.id, "REFERENCE FIXTURE — prototype practice hypotheses",
                                               hypothesis_text.encode("utf-8"), "manual_text",
                                               "Copy_Your_Professor_Prototype_v0.4.html (answer expectations excerpt)")
        hypothesis_material = add_prepared_material(db, course.id, hypothesis_prepared)
        db.flush()
        hypothesis_passages = db.scalars(select(SourcePassage).where(SourcePassage.material_id == hypothesis_material.id)
                                         .order_by(SourcePassage.locator_index)).all()
        for (title, body, concept_key), passage in zip(hypotheses, hypothesis_passages, strict=True):
            evidence = EvidenceRecord(course_id=course.id, passage_id=passage.id, claim_text=body,
                                      claim_kind="reference_analysis", verification="unverified",
                                      source_note="v0.4 prototype · Answer expectations · practice hypothesis")
            db.add(evidence)
            db.flush()
            concept = next(item for item in concepts if item.reference_key == concept_key)
            db.add(ProfessorSignal(course_id=course.id, concept_id=concept.id, evidence_id=evidence.id,
                                   signal_type="answer_expectation", title=title, rationale=body,
                                   evidence_level="E0"))
        concept_ids = {concept.reference_key: concept.id for concept in concepts}
        db.add_all(KnowledgeRelation(course_id=course.id, source_id=concept_ids[edge["from"]],
                                     target_id=concept_ids[edge["to"]], relation_type="reference_relation",
                                     label=edge["label"], provenance="reference_fixture")
                   for edge in fixture["edges"])
        for position, route_data in enumerate(fixture["routes"], 1):
            route = ReasoningRoute(course_id=course.id, position=position, title=route_data["title"],
                                   question=route_data.get("question"), provenance="reference_fixture")
            db.add(route)
            db.flush()
            db.add_all(RouteStep(route_id=route.id, concept_id=concept_ids[step["node_key"]],
                                 position=index, guidance=step["guidance"])
                       for index, step in enumerate(route_data["steps"], 1))
        db.commit()
        print(f"Loaded unverified reference fixture: course {course.id}, 53 concepts, 79 relations, 6 groups, 7 routes")
    engine.dispose()


if __name__ == "__main__":
    main()
