import { useEffect, useState, type FormEvent } from "react";
import {
  api,
  type Course,
  type Graph,
  type GraphRoute,
} from "../../shared/api";

type DraftStep = { concept_id: number; guidance: string };

export function RouteEditor({
  course,
  graph,
  selectedConceptId,
  onSaved,
}: {
  course: Course;
  graph: Graph;
  selectedConceptId: number | null;
  onSaved: (id: number | null) => void;
}) {
  const [routeId, setRouteId] = useState<number | null>(null);
  const [title, setTitle] = useState("");
  const [question, setQuestion] = useState("");
  const [steps, setSteps] = useState<DraftStep[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  function load(route: GraphRoute | null) {
    setRouteId(route?.id ?? null);
    setTitle(route?.title ?? "");
    setQuestion(route?.question ?? "");
    setSteps(
      route?.steps.map((step) => ({
        concept_id: step.concept_id,
        guidance: step.guidance,
      })) ??
        (selectedConceptId
          ? [
              { concept_id: selectedConceptId, guidance: "" },
              { concept_id: selectedConceptId, guidance: "" },
            ]
          : []),
    );
    setError("");
  }

  useEffect(() => {
    load(null);
  }, [course.id]);

  function changeStep(index: number, patch: Partial<DraftStep>) {
    setSteps((current) =>
      current.map((step, position) =>
        position === index ? { ...step, ...patch } : step,
      ),
    );
  }

  async function save(event: FormEvent) {
    event.preventDefault();
    if (
      !title.trim() ||
      steps.length < 2 ||
      steps.some((step) => !step.concept_id)
    )
      return;
    setBusy(true);
    setError("");
    try {
      const payload = {
        title: title.trim(),
        question: question.trim() || null,
        steps,
      };
      const saved = routeId
        ? await api.updateRoute(course.id, routeId, payload)
        : await api.createRoute(course.id, {
            ...payload,
            question: payload.question ?? undefined,
            position: graph.routes.length + 1,
          });
      setRouteId(saved.id);
      onSaved(saved.id);
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (routeId === null) return;
    setBusy(true);
    setError("");
    try {
      await api.deleteRoute(course.id, routeId);
      load(null);
      onSaved(null);
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="graph-route-editor" aria-label="Reasoning route editor">
      <h3>Reasoning routes</h3>
      <p>
        Build a question-led path through at least two course concepts. Changes
        are saved to this course.
      </p>
      <label>
        Route to edit
        <select
          value={routeId ?? ""}
          onChange={(event) =>
            load(
              graph.routes.find(
                (route) => route.id === Number(event.target.value),
              ) ?? null,
            )
          }
        >
          <option value="">New route</option>
          {graph.routes.map((route) => (
            <option key={route.id} value={route.id}>
              {route.title}
            </option>
          ))}
        </select>
      </label>
      <form onSubmit={(event) => void save(event)}>
        <label>
          Route title
          <input
            required
            maxLength={240}
            value={title}
            onChange={(event) => setTitle(event.target.value)}
          />
        </label>
        <label>
          Question or goal
          <textarea
            rows={2}
            maxLength={2000}
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
          />
        </label>
        <div className="graph-section-title">ORDERED STEPS</div>
        {steps.map((step, index) => (
          <div className="route-edit-step" key={index}>
            <b>{index + 1}</b>
            <select
              aria-label={`Concept for step ${index + 1}`}
              value={step.concept_id || ""}
              onChange={(event) =>
                changeStep(index, { concept_id: Number(event.target.value) })
              }
              required
            >
              <option value="">Choose concept</option>
              {graph.nodes.map((node) => (
                <option key={node.id} value={node.id}>
                  {node.title}
                </option>
              ))}
            </select>
            <input
              aria-label={`Guidance for step ${index + 1}`}
              placeholder="Reasoning guidance"
              maxLength={4000}
              value={step.guidance}
              onChange={(event) =>
                changeStep(index, { guidance: event.target.value })
              }
            />
            <button
              type="button"
              onClick={() =>
                setSteps((current) =>
                  current.filter((_, position) => position !== index),
                )
              }
              disabled={steps.length <= 2}
            >
              Remove
            </button>
            <button
              type="button"
              onClick={() =>
                setSteps((current) => {
                  const next = [...current];
                  [next[index - 1], next[index]] = [
                    next[index],
                    next[index - 1],
                  ];
                  return next;
                })
              }
              disabled={index === 0}
            >
              ↑
            </button>
          </div>
        ))}
        <div className="route-edit-actions">
          <button
            type="button"
            onClick={() =>
              setSteps((current) => [
                ...current,
                {
                  concept_id: selectedConceptId ?? graph.nodes[0]?.id ?? 0,
                  guidance: "",
                },
              ])
            }
            disabled={steps.length >= 30 || !graph.nodes.length}
          >
            Add step
          </button>
          <button className="primary" disabled={busy || steps.length < 2}>
            Save route
          </button>
          {routeId !== null && (
            <button type="button" onClick={() => void remove()} disabled={busy}>
              Delete route
            </button>
          )}
        </div>
      </form>
      {error && (
        <div role="alert" className="error">
          {error}
        </div>
      )}
    </section>
  );
}
