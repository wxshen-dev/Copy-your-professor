import {
  useEffect,
  useMemo,
  useRef,
  useState,
  type FormEvent,
  type PointerEvent,
} from "react";
import { Link, useSearchParams } from "react-router";
import {
  api,
  type Concept,
  type ConceptGroup,
  type Course,
  type Graph,
  type GraphNode,
  type GraphRelation,
} from "../../shared/api";
import { Locator } from "../../shared/ui/Locator";
import { NewConceptDialog } from "./NewConceptDialog";
import { RouteEditor } from "./RouteEditor";
import { GraphMetadataEditor } from "./GraphMetadataEditor";
import { ConceptLearningFields } from "./ConceptLearningFields";
import "./knowledge-graph.css";

type View = "map" | "outline" | "reference";

function nameOf(group: ConceptGroup | undefined): string {
  return group?.title.replace(/^[①-⑳\d\s.]+/, "").trim() || "Course concepts";
}

export function KnowledgeGraphPage({ course }: { course: Course | null }) {
  const [searchParams, setSearchParams] = useSearchParams();
  const [adding, setAdding] = useState(false);
  const requestedRouteId = Number(searchParams.get("route")) || null;
  const requestedGroupId = Number(searchParams.get("group")) || null;
  const [graph, setGraph] = useState<Graph | null>(null);
  const [detail, setDetail] = useState<Concept | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const hasReference = graph?.nodes.some(
    (node) => node.provenance === "reference_fixture",
  );
  const views: View[] = hasReference
    ? ["map", "outline", "reference"]
    : ["map", "outline"];
  const [view, setView] = useState<View>("map");
  const [routeId, setRouteId] = useState<number | null>(null);
  const [routeStep, setRouteStep] = useState(0);
  const [focused, setFocused] = useState(true);
  const [search, setSearch] = useState("");
  const [level, setLevel] = useState("All");
  const [zoom, setZoom] = useState(1);
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState("");
  const [summary, setSummary] = useState("");
  const [groupId, setGroupId] = useState("");
  const [newGroup, setNewGroup] = useState("");
  const [relationTarget, setRelationTarget] = useState("");
  const [relationType, setRelationType] = useState("leads_to");
  const [relationLabel, setRelationLabel] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [revision, setRevision] = useState(0);
  const mapRef = useRef<HTMLDivElement>(null);
  const dragRef = useRef<{
    x: number;
    y: number;
    left: number;
    top: number;
  } | null>(null);

  useEffect(() => {
    if (!course) {
      setGraph(null);
      return;
    }
    let live = true;
    setError("");
    api
      .graph(course.id)
      .then((value) => {
        if (!live) return;
        setGraph(value);
        setRouteId((current) =>
          requestedRouteId &&
          value.routes.some((route) => route.id === requestedRouteId)
            ? requestedRouteId
            : value.routes.some((route) => route.id === current)
              ? current
              : (value.routes[0]?.id ?? null),
        );
        if (requestedRouteId) setFocused(true);
        if (
          requestedGroupId &&
          value.groups.some((group) => group.id === requestedGroupId)
        ) {
          setFocused(false);
          setView("map");
        }
        const requestedStep = value.routes.find(
          (route) => route.id === requestedRouteId,
        )?.steps[0]?.concept_id;
        const requestedGroupConcept =
          requestedGroupId &&
          value.nodes.find((node) => node.group_id === requestedGroupId)?.id;
        setSelectedId(
          (current) =>
            requestedGroupConcept ??
            requestedStep ??
            (value.nodes.some((node) => node.id === current)
              ? current
              : (value.routes[0]?.steps[0]?.concept_id ??
                value.nodes[0]?.id ??
                null)),
        );
      })
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [course?.id, requestedRouteId, requestedGroupId, revision]);

  useEffect(() => {
    if (
      !requestedGroupId ||
      !graph ||
      focused ||
      view !== "map" ||
      !mapRef.current
    )
      return;
    const index = graph.groups.findIndex(
      (group) => group.id === requestedGroupId,
    );
    if (index >= 0) mapRef.current.scrollLeft = Math.max(0, index * 200 - 16);
  }, [requestedGroupId, graph, focused, view]);

  useEffect(() => {
    if (!course || !selectedId) {
      setDetail(null);
      return;
    }
    let live = true;
    api
      .concept(course.id, selectedId)
      .then((value) => {
        if (live) {
          setDetail(value);
          setTitle(value.title);
          setSummary(value.summary);
          setGroupId(value.group_id?.toString() ?? "");
        }
      })
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [course?.id, selectedId, revision]);

  const route = graph?.routes.find((item) => item.id === routeId) ?? null;
  const selected = graph?.nodes.find((node) => node.id === selectedId) ?? null;
  const nodeById = useMemo(
    () => new Map(graph?.nodes.map((node) => [node.id, node]) ?? []),
    [graph],
  );
  const matched = (node: GraphNode) =>
    (!search ||
      `${node.title} ${node.summary}`
        .toLowerCase()
        .includes(search.toLowerCase())) &&
    (level === "All" || node.evidence_level === level);
  const connected = new Set(
    (graph?.relations ?? [])
      .filter(
        (edge) =>
          edge.source_id === selectedId || edge.target_id === selectedId,
      )
      .flatMap((edge) => [edge.source_id, edge.target_id]),
  );

  const layout = useMemo(() => {
    if (!graph)
      return {
        lanes: [] as {
          id: number | null;
          name: string;
          nodes: GraphNode[];
          x: number;
        }[],
        points: new Map<number, { x: number; y: number }>(),
        width: 0,
        height: 0,
      };
    const groups = graph.groups.map((group) => ({
      id: group.id as number | null,
      name: nameOf(group),
    }));
    if (
      graph.nodes.some((node) => node.group_id === null) ||
      groups.length === 0
    )
      groups.push({ id: null, name: "Course concepts" });
    const points = new Map<number, { x: number; y: number }>();
    const lanes = groups.map((group, groupIndex) => {
      const nodes = graph.nodes
        .filter((node) => node.group_id === group.id)
        .sort((a, b) => (a.map_order ?? a.id) - (b.map_order ?? b.id));
      nodes.forEach((node, index) =>
        points.set(node.id, { x: 16 + groupIndex * 200, y: 66 + index * 68 }),
      );
      return { ...group, nodes, x: 8 + groupIndex * 200 };
    });
    return {
      lanes,
      points,
      width: Math.max(260, lanes.length * 200 + 8),
      height: Math.max(
        330,
        76 + Math.max(...lanes.map((lane) => lane.nodes.length), 0) * 68,
      ),
    };
  }, [graph]);

  function chooseRoute(value: number) {
    const next = graph?.routes.find((item) => item.id === value);
    setRouteId(value);
    setRouteStep(0);
    if (next?.steps[0]) setSelectedId(next.steps[0].concept_id);
  }
  function moveStep(index: number) {
    if (!route) return;
    const bounded = Math.max(0, Math.min(route.steps.length - 1, index));
    setRouteStep(bounded);
    setSelectedId(route.steps[bounded].concept_id);
  }
  function startDrag(event: PointerEvent<HTMLDivElement>) {
    if (
      event.target !== event.currentTarget &&
      !(event.target instanceof SVGElement)
    )
      return;
    const element = mapRef.current;
    if (!element) return;
    dragRef.current = {
      x: event.clientX,
      y: event.clientY,
      left: element.scrollLeft,
      top: element.scrollTop,
    };
    element.setPointerCapture(event.pointerId);
  }
  function drag(event: PointerEvent<HTMLDivElement>) {
    const origin = dragRef.current,
      element = mapRef.current;
    if (origin && element) {
      element.scrollLeft = origin.left - (event.clientX - origin.x);
      element.scrollTop = origin.top - (event.clientY - origin.y);
    }
  }
  function fitMap() {
    const element = mapRef.current;
    if (!element || !layout.width) return;
    setZoom(
      Math.max(0.5, Math.min(1, (element.clientWidth - 18) / layout.width)),
    );
    element.scrollTo(0, 0);
  }
  async function saveConcept(event: FormEvent) {
    event.preventDefault();
    if (!course || !selectedId) return;
    setError("");
    try {
      await api.updateConcept(course.id, selectedId, {
        title,
        summary,
        group_id: groupId ? Number(groupId) : null,
      });
      setEditing(false);
      setRevision((value) => value + 1);
      setNotice("Concept saved.");
    } catch (issue) {
      setError((issue as Error).message);
    }
  }
  async function addGroup(event: FormEvent) {
    event.preventDefault();
    if (!course || !newGroup.trim()) return;
    try {
      await api.createGroup(course.id, {
        position: (graph?.groups.length ?? 0) + 1,
        title: newGroup.trim(),
      });
      setNewGroup("");
      setRevision((value) => value + 1);
      setNotice("Group added.");
    } catch (issue) {
      setError((issue as Error).message);
    }
  }
  async function addRelation(event: FormEvent) {
    event.preventDefault();
    if (!course || !selectedId || !relationTarget) return;
    try {
      await api.createRelation(course.id, {
        source_id: selectedId,
        target_id: Number(relationTarget),
        relation_type: relationType,
        label: relationLabel.trim(),
      });
      setRelationTarget("");
      setRelationLabel("");
      setRevision((value) => value + 1);
      setNotice("Directed relation saved.");
    } catch (issue) {
      setError((issue as Error).message);
    }
  }
  async function removeRelation(edge: GraphRelation) {
    if (!course) return;
    try {
      await api.deleteRelation(course.id, edge.id);
      setRevision((value) => value + 1);
      setNotice("Relation removed.");
    } catch (issue) {
      setError((issue as Error).message);
    }
  }

  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow" title={course?.name}>
            {course?.code || course?.name}
          </div>
          <h1>Knowledge</h1>
        </div>
        {course && (
          <div className="heading-actions graph-heading-actions">
            <button className="link-button" onClick={() => setAdding(true)}>
              Add concept
            </button>
            {adding && (
              <NewConceptDialog
                key={course.id}
                courseId={course.id}
                onClose={() => setAdding(false)}
                onSaved={(id) => {
                  setAdding(false);
                  setEditing(false);
                  setFocused(false);
                  setView("map");
                  setSearch("");
                  setLevel("All");
                  setSelectedId(id);
                  setSearchParams({}, { replace: true });
                  setNotice("Concept saved with its original citation.");
                  setRevision((n) => n + 1);
                }}
              />
            )}
            {graph?.routes.length ? (
              <Link
                className="primary graph-practice-link"
                to={
                  selectedId ? `/practice?concept=${selectedId}` : "/practice"
                }
              >
                Practice route
              </Link>
            ) : null}
          </div>
        )}
      </div>
      {!course ? (
        <section className="panel learning-empty">
          <h2>Choose a course first</h2>
          <p>Knowledge belongs to a specific course.</p>
          <Link className="link-button" to="/courses">
            Open courses
          </Link>
        </section>
      ) : (
        <>
          {error && (
            <div className="error-banner" role="alert">
              {error}{" "}
              <button onClick={() => setRevision((value) => value + 1)}>
                Retry
              </button>
            </div>
          )}
          {notice && (
            <div className="learning-notice" role="status">
              {notice}
            </div>
          )}
          {hasReference && (
            <div className="learning-notice">
              Reference dataset · {graph?.nodes.length} concepts from the
              supplied IST501A map. Imported lecture claims and exam signals are
              not independently verified. Mastery is unassessed.
            </div>
          )}
          {graph && !graph.nodes.length ? (
            <section className="panel learning-empty">
              <h2>No concepts yet</h2>
              <p>Use Add concept to link a course idea to its source.</p>
            </section>
          ) : (
            graph && (
              <>
                <div
                  className="graph-tabs"
                  role="tablist"
                  aria-label="Knowledge views"
                >
                  {views.map((item) => (
                    <button
                      key={item}
                      role="tab"
                      aria-selected={view === item}
                      className={view === item ? "active" : ""}
                      onClick={() => setView(item)}
                    >
                      {item === "map"
                        ? "Map"
                        : item === "outline"
                          ? "Outline"
                          : "Original reference"}
                    </button>
                  ))}
                </div>
                {view === "reference" && hasReference ? (
                  <div className="graph-original-reference">
                    <p>
                      Supplied IST501A reference map · original interactions.
                      Lecture and assessment claims inside remain unverified.
                    </p>
                    <iframe
                      title="Original IST501A knowledge map"
                      src="/reference/IST501A_Final_Concept_Map_v4.html"
                      sandbox="allow-scripts"
                      referrerPolicy="no-referrer"
                    />
                  </div>
                ) : (
                  <div className="knowledge-workspace">
                    <section className="panel graph-main">
                      <div className="graph-tools">
                        <input
                          aria-label="Find a concept"
                          placeholder="Find a concept…"
                          value={search}
                          onChange={(event) => setSearch(event.target.value)}
                        />
                        <select
                          aria-label="Filter by evidence level"
                          value={level}
                          onChange={(event) => setLevel(event.target.value)}
                        >
                          <option>All</option>
                          <option>E3</option>
                          <option>E2</option>
                          <option>E1</option>
                          <option>E0</option>
                        </select>
                        {view === "map" && (
                          <div className="zoom-tools">
                            <button
                              aria-label="Zoom out"
                              onClick={() =>
                                setZoom((value) =>
                                  Math.max(
                                    0.5,
                                    Math.round((value - 0.1) * 10) / 10,
                                  ),
                                )
                              }
                            >
                              −
                            </button>
                            <button
                              aria-label="Zoom in"
                              onClick={() =>
                                setZoom((value) =>
                                  Math.min(
                                    1.4,
                                    Math.round((value + 0.1) * 10) / 10,
                                  ),
                                )
                              }
                            >
                              +
                            </button>
                            <button onClick={fitMap}>Fit</button>
                          </div>
                        )}
                      </div>
                      {route && (
                        <div className="graph-route-select">
                          <label htmlFor="reasoning-route">
                            REASONING ROUTE
                          </label>
                          <div>
                            <select
                              id="reasoning-route"
                              value={routeId ?? ""}
                              onChange={(event) =>
                                chooseRoute(Number(event.target.value))
                              }
                            >
                              {graph?.routes.map((item) => (
                                <option key={item.id} value={item.id}>
                                  {item.title}
                                </option>
                              ))}
                            </select>
                            <button
                              onClick={() => setFocused((value) => !value)}
                            >
                              {focused ? "Show all" : "Focus route"}
                            </button>
                          </div>
                        </div>
                      )}
                      {view === "map" && route && focused && (
                        <div className="route-progress">
                          <b>
                            {routeStep + 1}/{route.steps.length} ·{" "}
                            {
                              nodeById.get(route.steps[routeStep]?.concept_id)
                                ?.title
                            }
                          </b>
                          <p>{route.steps[routeStep]?.guidance}</p>
                          <div>
                            {route.steps.map((step, index) => (
                              <button
                                key={step.id}
                                aria-label={`Route step ${index + 1}`}
                                aria-current={
                                  routeStep === index ? "step" : undefined
                                }
                                className={routeStep === index ? "current" : ""}
                                onClick={() => moveStep(index)}
                              >
                                {index + 1}
                              </button>
                            ))}
                            <span className="route-spacer" />
                            <button
                              onClick={() => moveStep(routeStep - 1)}
                              disabled={routeStep === 0}
                            >
                              Previous
                            </button>
                            <button
                              onClick={() => moveStep(routeStep + 1)}
                              disabled={routeStep === route.steps.length - 1}
                            >
                              Next
                            </button>
                          </div>
                        </div>
                      )}
                      {view === "map" &&
                        (focused && route ? (
                          <div className="route-sequence">
                            <div className="graph-section-title">
                              EXAM REASONING SEQUENCE
                            </div>
                            <div className="route-sequence-heading">
                              <h3>Connect the concepts in order</h3>
                              <button onClick={() => setFocused(false)}>
                                Full concept map
                              </button>
                            </div>
                            {route.steps.map((step, index) => {
                              const node = nodeById.get(step.concept_id);
                              if (!node) return null;
                              return (
                                <div key={step.id} className="route-node-wrap">
                                  <button
                                    className={`route-node ${selectedId === node.id ? "selected" : ""}`}
                                    title={node.title}
                                    onClick={() => {
                                      setSelectedId(node.id);
                                      setRouteStep(index);
                                    }}
                                  >
                                    <span>
                                      {String(index + 1).padStart(2, "0")}
                                    </span>
                                    <span>
                                      <small className="indicator-meta">
                                        {nameOf(
                                          graph?.groups.find(
                                            (group) =>
                                              group.id === node.group_id,
                                          ),
                                        )}
                                      </small>
                                      <strong className="indicator-label">
                                        {node.title}
                                      </strong>
                                      <em>{node.summary.split("\n")[0]}</em>
                                    </span>
                                    <b
                                      className={`evidence-level ${node.evidence_level.toLowerCase()}`}
                                    >
                                      {node.evidence_level}
                                    </b>
                                  </button>
                                  {index < route.steps.length - 1 && (
                                    <div className="route-arrow">↓</div>
                                  )}
                                </div>
                              );
                            })}
                          </div>
                        ) : (
                          <div
                            className="graph-viewport"
                            ref={mapRef}
                            onPointerDown={startDrag}
                            onPointerMove={drag}
                            onPointerUp={() => {
                              dragRef.current = null;
                            }}
                          >
                            <div
                              className="graph-scaled"
                              style={{
                                width: layout.width * zoom,
                                height: layout.height * zoom,
                              }}
                            >
                              <div
                                className="graph-canvas"
                                style={{
                                  width: layout.width,
                                  height: layout.height,
                                  transform: `scale(${zoom})`,
                                }}
                              >
                                <svg
                                  className="graph-edges"
                                  width={layout.width}
                                  height={layout.height}
                                  aria-hidden="true"
                                >
                                  <defs>
                                    <marker
                                      id="graph-arrow"
                                      markerWidth="7"
                                      markerHeight="7"
                                      refX="6"
                                      refY="3.5"
                                      orient="auto"
                                    >
                                      <path
                                        d="M0 0 L7 3.5 L0 7"
                                        fill="none"
                                        stroke="currentColor"
                                      />
                                    </marker>
                                  </defs>
                                  {graph?.relations.map((edge) => {
                                    const from = layout.points.get(
                                        edge.source_id,
                                      ),
                                      to = layout.points.get(edge.target_id);
                                    if (!from || !to) return null;
                                    const selectedEdge =
                                      edge.source_id === selectedId ||
                                      edge.target_id === selectedId;
                                    const x1 = from.x + 172,
                                      y1 = from.y + 29,
                                      x2 = to.x,
                                      y2 = to.y + 29;
                                    const bend = Math.max(
                                      35,
                                      Math.abs(x2 - x1) / 2,
                                    );
                                    return (
                                      <g
                                        key={edge.id}
                                        className={
                                          selectedEdge
                                            ? "edge-active"
                                            : "edge-muted"
                                        }
                                      >
                                        <path
                                          d={`M${x1},${y1} C${x1 + bend},${y1} ${x2 - bend},${y2} ${x2},${y2}`}
                                          markerEnd="url(#graph-arrow)"
                                        />
                                        <title>
                                          {edge.label || edge.relation_type}
                                        </title>
                                        {selectedEdge && edge.label && (
                                          <text
                                            x={(x1 + x2) / 2}
                                            y={(y1 + y2) / 2 - 5}
                                          >
                                            {edge.label}
                                          </text>
                                        )}
                                      </g>
                                    );
                                  })}
                                </svg>
                                {layout.lanes.map((lane, groupIndex) => (
                                  <div
                                    className="graph-lane"
                                    key={lane.id ?? "ungrouped"}
                                    style={{
                                      left: lane.x,
                                      top: 8,
                                      width: 188,
                                      height: layout.height - 16,
                                    }}
                                  >
                                    <small>
                                      {String(groupIndex + 1).padStart(2, "0")}
                                    </small>
                                    <strong>{lane.name}</strong>
                                  </div>
                                ))}
                                {layout.lanes.flatMap((lane) =>
                                  lane.nodes.map((node) => {
                                    const point = layout.points.get(node.id)!;
                                    const dim = !matched(node);
                                    return (
                                      <button
                                        key={node.id}
                                        className={`graph-node ${node.id === selectedId ? "selected" : ""} ${dim ? "dim" : ""} ${connected.has(node.id) && node.id !== selectedId ? "neighbor" : ""} ${node.evidence_level === "E3" ? "e3" : ""}`}
                                        style={{ left: point.x, top: point.y }}
                                        title={node.title}
                                        onClick={() => setSelectedId(node.id)}
                                      >
                                        <small>{node.evidence_level}</small>
                                        <span>{node.title}</span>
                                      </button>
                                    );
                                  }),
                                )}
                              </div>
                            </div>
                          </div>
                        ))}
                      {view === "outline" && (
                        <div className="graph-outline">
                          {layout.lanes.map((lane, index) => (
                            <div key={lane.id ?? "ungrouped"}>
                              <h3>
                                {index + 1} · {lane.name.toUpperCase()}
                              </h3>
                              {lane.nodes.filter(matched).map((node) => (
                                <button
                                  key={node.id}
                                  className={
                                    node.id === selectedId ? "selected" : ""
                                  }
                                  title={node.title}
                                  onClick={() => setSelectedId(node.id)}
                                >
                                  <span>
                                    <strong className="indicator-label">
                                      {node.title}
                                    </strong>
                                    <small className="indicator-meta">
                                      {node.summary.split("\n")[0]}
                                    </small>
                                  </span>
                                  <b
                                    className={`evidence-level ${node.evidence_level.toLowerCase()}`}
                                  >
                                    {node.evidence_level}
                                  </b>
                                </button>
                              ))}
                            </div>
                          ))}
                          {!graph?.nodes.length && (
                            <div className="empty-state">
                              Choose Add concept to link an idea to a course
                              reading.
                            </div>
                          )}
                        </div>
                      )}
                    </section>
                    <aside className="panel graph-inspector">
                      <div className="graph-inspector-head">
                        <h3>Concept inspector</h3>
                        <b>{selected?.evidence_level || "E0"}</b>
                      </div>
                      {selected && detail ? (
                        <div className="graph-inspector-body" key={selectedId}>
                          <div className="graph-section-title">
                            {nameOf(
                              graph?.groups.find(
                                (group) => group.id === selected.group_id,
                              ),
                            ).toUpperCase()}
                          </div>
                          <h2>{detail.title}</h2>
                          <div className="graph-badges">
                            <span>
                              {selected.evidence_level} ·{" "}
                              {selected.evidence_level === "E3"
                                ? "Exam-related signal"
                                : selected.evidence_level === "E2"
                                  ? "Lecture emphasis"
                                  : selected.evidence_level === "E1"
                                    ? "Reading-based"
                                    : "No evidence grade"}
                            </span>
                            <span>Scope: {selected.assessment_scope}</span>
                          </div>
                          {selected.provenance === "reference_fixture" && (
                            <div className="graph-source-warning">
                              <strong>WHY THIS MATTERS · UNVERIFIED</strong>
                              <p>
                                {detail.why_matters ||
                                  "Imported map analysis; check the original course source."}
                              </p>
                              <small>
                                Imported analysis, verify against source.
                              </small>
                            </div>
                          )}
                          <div className="graph-section-title">
                            CORE CONCEPT
                          </div>
                          <p className="graph-summary">{detail.summary}</p>
                          <ConceptLearningFields
                            course={course}
                            concept={detail}
                            onSaved={() => setRevision((value) => value + 1)}
                          />
                          <div className="graph-section-title">
                            SOURCE ANCHOR
                          </div>
                          <div className="graph-source">
                            <b>{detail.source_title}</b>
                            <Link
                              to={`/materials?material=${detail.material_id}&passage=${detail.source_passage_id}&locator=${detail.locator_index}`}
                            >
                              <Locator
                                kind={detail.locator_kind}
                                index={detail.locator_index}
                              />{" "}
                              · View in context
                            </Link>
                            <p>{detail.source_text}</p>
                            <a
                              href={`/api/courses/${course.id}/materials/${detail.material_id}/original`}
                              target="_blank"
                              rel="noreferrer"
                            >
                              Open local original ↗
                            </a>
                          </div>
                          <div className="graph-section-title">RELATIONS</div>
                          <div className="graph-neighbors">
                            {graph?.relations
                              .filter(
                                (edge) =>
                                  edge.source_id === selectedId ||
                                  edge.target_id === selectedId,
                              )
                              .map((edge) => {
                                const other = nodeById.get(
                                  edge.source_id === selectedId
                                    ? edge.target_id
                                    : edge.source_id,
                                );
                                return (
                                  <button
                                    key={edge.id}
                                    onClick={() =>
                                      setSelectedId(other?.id ?? null)
                                    }
                                  >
                                    {edge.source_id === selectedId ? "→" : "←"}{" "}
                                    {other?.title}{" "}
                                    <small>
                                      {edge.label || edge.relation_type}
                                    </small>
                                  </button>
                                );
                              })}
                            {!graph?.relations.some(
                              (edge) =>
                                edge.source_id === selectedId ||
                                edge.target_id === selectedId,
                            ) && <p>No relations recorded yet.</p>}
                          </div>
                          <div className="graph-inspector-actions">
                            <Link
                              className="primary"
                              to={`/study?concept=${selectedId}`}
                            >
                              Study concept
                            </Link>
                            <button
                              onClick={() => setEditing((value) => !value)}
                            >
                              {editing ? "Close editor" : "Edit concept"}
                            </button>
                          </div>
                          {editing && (
                            <form
                              className="graph-edit"
                              onSubmit={(event) => void saveConcept(event)}
                            >
                              <label>
                                Title
                                <input
                                  value={title}
                                  required
                                  onChange={(event) =>
                                    setTitle(event.target.value)
                                  }
                                />
                              </label>
                              <label>
                                Explanation
                                <textarea
                                  value={summary}
                                  required
                                  rows={5}
                                  onChange={(event) =>
                                    setSummary(event.target.value)
                                  }
                                />
                              </label>
                              <label>
                                Group
                                <select
                                  value={groupId}
                                  onChange={(event) =>
                                    setGroupId(event.target.value)
                                  }
                                >
                                  <option value="">Unsorted</option>
                                  {graph?.groups.map((group) => (
                                    <option key={group.id} value={group.id}>
                                      {nameOf(group)}
                                    </option>
                                  ))}
                                </select>
                              </label>
                              <button className="primary">Save concept</button>
                            </form>
                          )}
                        </div>
                      ) : (
                        <div className="empty-state">
                          Choose a concept in the map or outline.{" "}
                          <Link to="/materials">
                            Add concepts from a source
                          </Link>
                          .
                        </div>
                      )}
                    </aside>
                  </div>
                )}
              </>
            )
          )}
          <details className="panel graph-editor">
            <summary>Edit course map</summary>
            <div className="graph-editor-grid">
              <form onSubmit={(event) => void addGroup(event)}>
                <h3>Add a group</h3>
                <p>Organize concepts into the course's reasoning structure.</p>
                <input
                  aria-label="New group title"
                  placeholder="Group title"
                  value={newGroup}
                  onChange={(event) => setNewGroup(event.target.value)}
                />
                <button disabled={!newGroup.trim()}>Add group</button>
              </form>
              <form onSubmit={(event) => void addRelation(event)}>
                <h3>Add a directed relation</h3>
                <p>The selected concept is the starting point.</p>
                <select
                  aria-label="Target concept"
                  value={relationTarget}
                  onChange={(event) => setRelationTarget(event.target.value)}
                >
                  <option value="">Choose target concept</option>
                  {graph?.nodes
                    .filter((node) => node.id !== selectedId)
                    .map((node) => (
                      <option key={node.id} value={node.id}>
                        {node.title}
                      </option>
                    ))}
                </select>
                <select
                  aria-label="Relation type"
                  value={relationType}
                  onChange={(event) => setRelationType(event.target.value)}
                >
                  <option value="leads_to">Leads to</option>
                  <option value="prerequisite">Prerequisite</option>
                  <option value="supports">Supports</option>
                  <option value="contrasts">Contrasts</option>
                  <option value="applies_to">Applies to</option>
                </select>
                <input
                  aria-label="Relation label"
                  placeholder="Optional relation label"
                  value={relationLabel}
                  onChange={(event) => setRelationLabel(event.target.value)}
                />
                <button disabled={!selectedId || !relationTarget}>
                  Save relation
                </button>
              </form>
              <div>
                <h3>Relations for selected concept</h3>
                {graph?.relations
                  .filter(
                    (edge) =>
                      edge.source_id === selectedId ||
                      edge.target_id === selectedId,
                  )
                  .map((edge) => (
                    <div className="graph-edit-relation" key={edge.id}>
                      <span>
                        {nodeById.get(edge.source_id)?.title} →{" "}
                        {nodeById.get(edge.target_id)?.title}
                      </span>
                      <button onClick={() => void removeRelation(edge)}>
                        Remove
                      </button>
                    </div>
                  ))}
              </div>
            </div>
          </details>
          {graph && graph.nodes.length > 0 && course && (
            <details className="panel graph-editor">
              <summary>Edit reasoning routes</summary>
              <RouteEditor
                course={course}
                graph={graph}
                selectedConceptId={selectedId}
                onSaved={(id) => {
                  setRouteId(id);
                  setRouteStep(0);
                  setRevision((value) => value + 1);
                  setNotice(id ? "Route saved." : "Route deleted.");
                }}
              />
            </details>
          )}
          {graph &&
            (graph.groups.length > 0 || graph.nodes.length > 0) &&
            course && (
              <GraphMetadataEditor
                course={course}
                graph={graph}
                selectedId={selectedId}
                onSaved={() => setRevision((value) => value + 1)}
              />
            )}
        </>
      )}
    </>
  );
}
