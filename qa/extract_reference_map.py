"""Convert the supplied IST501A reference map literals into a labeled fixture.

This reads only array/object literals with ast.literal_eval. It never runs the
HTML's JavaScript and does not verify the map's imported lecture claims.
"""

import ast
import html
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "IST501A_Final_Concept_Map_v4.html"
PROTOTYPE = ROOT / "Copy_Your_Professor_Prototype_v0.4.html"
DESTINATION = ROOT / "qa" / "fixtures" / "ist501a_map.json"


def literal(source: str, name: str, opening: str, closing: str):
    match = re.search(rf"const {name}=\{opening}(.*?)\{closing};", source, flags=re.S)
    if match is None:
        raise ValueError(f"Cannot find {name} literal")
    body = re.sub(r"(?m)^\s*//.*$", "", match.group(1))
    expression = opening + body + closing
    if name in {"TIER", "COLS", "TOURS"}:
        expression = re.sub(r"([,{])\s*([A-Za-z_][A-Za-z_0-9]*):", lambda item: f'{item.group(1)}"{item.group(2)}":', expression)
    return ast.literal_eval(expression)


def plain(value: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", value)).strip()


def main() -> None:
    source = SOURCE.read_text(encoding="utf-8")
    prototype = PROTOTYPE.read_text(encoding="utf-8")
    match = re.search(r"const conceptData=(\{.*?\});", prototype, flags=re.S)
    if match is None:
        raise ValueError("Cannot find the prototype's reference concept data")
    prototype_nodes = {item["id"]: item for item in json.loads(match.group(1))["nodes"]}
    nodes = literal(source, "N", "[", "]")
    edges = literal(source, "E", "[", "]")
    groups = literal(source, "COLS", "[", "]")
    routes = literal(source, "TOURS", "[", "]")
    practice_questions = literal(prototype, "practiceQuestions", "[", "]")
    tier = literal(source, "TIER", "{", "}")
    pre_match = re.search(r"const PRE=new Set\((\[.*?\])\);", source)
    if pre_match is None:
        raise ValueError("Cannot find PRE literal")
    pre = set(ast.literal_eval(pre_match.group(1)))
    assert (len(nodes), len(edges), len(groups), len(routes)) == (53, 79, 6, 7)
    assert len(prototype_nodes) == 53 and {node[0] for node in nodes} == set(prototype_nodes)
    fixture = {
        "fixture_label": "REFERENCE FIXTURE — imported map claims are unverified",
        "source_file": SOURCE.name,
        "verification": "unverified",
        "groups": [{"position": index, "title": item["h"], "subtitle": item["s"]} for index, item in enumerate(groups)],
        "nodes": [{"external_key": item[0], "group_position": item[1], "original_y": item[2],
                   "title": item[3], "subtitle": item[4], "body": plain(item[7]),
                   "reference_claim": item[8], "evidence_level": f"E{tier.get(item[0], [1])[0]}",
                   "pre_midterm": item[0] in pre, "assessment_scope": "unknown",
                   "prototype_explanation": {
                       "why_matters": plain(prototype_nodes[item[0]]["reason"]),
                       "core": plain(prototype_nodes[item[0]]["explanation"]["core"]),
                       "core_en": plain(prototype_nodes[item[0]]["explanation"]["coreEn"]),
                       "example": plain(prototype_nodes[item[0]]["explanation"]["ex"]),
                       "trap": plain(prototype_nodes[item[0]]["explanation"]["trap"]),
                       "parts": [{"title": plain(part[0]), "what": plain(part[1]), "why": plain(part[2]),
                                  "example": plain(part[3]), "english": plain(part[4])}
                                 for part in prototype_nodes[item[0]]["explanation"]["parts"]],
                   }} for item in nodes],
        "edges": [{"from": item[0], "to": item[1], "label": item[2], "kind": "reference_relation"} for item in edges],
        "routes": [{"title": route["name"],
                    "question": practice_questions[0] if index == 0 else None,
                    "steps": [{"node_key": step[0], "guidance": plain(step[1])} for step in route["steps"]]}
                   for index, route in enumerate(routes)],
    }
    node_keys = {item["external_key"] for item in fixture["nodes"]}
    assert all(edge["from"] in node_keys and edge["to"] in node_keys for edge in fixture["edges"])
    assert all(step["node_key"] in node_keys for route in fixture["routes"] for step in route["steps"])
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    DESTINATION.write_text(json.dumps(fixture, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {DESTINATION.relative_to(ROOT)}: {len(nodes)} nodes, {len(edges)} edges, {len(groups)} groups, {len(routes)} routes")


if __name__ == "__main__":
    main()
