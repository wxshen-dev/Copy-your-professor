import { useEffect, useState, type FormEvent } from "react";
import {
  api,
  type Concept,
  type Course,
  type ExplanationPart,
} from "../../shared/api";

const fields = [
  ["what_text", "WHAT"],
  ["why_text", "WHY"],
  ["example_text", "EXAMPLE"],
  ["english_text", "ENGLISH PHRASING"],
  ["traps_text", "COMMON TRAPS"],
] as const;
type FieldKey = (typeof fields)[number][0];
const blankPart = (): ExplanationPart => ({
  title: "",
  what: "",
  why: "",
  example: "",
  english: "",
});

export function ConceptLearningFields({
  course,
  concept,
  onSaved,
}: {
  course: Course;
  concept: Concept;
  onSaved: () => void;
}) {
  const [values, setValues] = useState<Record<FieldKey, string>>({
    what_text: concept.what_text ?? "",
    why_text: concept.why_text ?? "",
    example_text: concept.example_text ?? "",
    english_text: concept.english_text ?? "",
    traps_text: concept.traps_text ?? "",
  });
  const [whyMatters, setWhyMatters] = useState(concept.why_matters ?? "");
  const [parts, setParts] = useState<ExplanationPart[]>(
    concept.explanation_parts ?? [],
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  useEffect(() => {
    setValues({
      what_text: concept.what_text ?? "",
      why_text: concept.why_text ?? "",
      example_text: concept.example_text ?? "",
      english_text: concept.english_text ?? "",
      traps_text: concept.traps_text ?? "",
    });
    setWhyMatters(concept.why_matters ?? "");
    setParts(concept.explanation_parts ?? []);
    setError("");
    setNotice("");
  }, [concept]);
  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await api.updateConcept(course.id, concept.id, {
        ...Object.fromEntries(
          fields.map(([key]) => [key, values[key].trim() || null]),
        ),
        why_matters: whyMatters.trim() || null,
        explanation_parts: parts
          .filter((part) => part.title.trim())
          .map((part) => ({
            title: part.title.trim(),
            what: part.what.trim(),
            why: part.why.trim(),
            example: part.example.trim(),
            english: part.english.trim(),
          })),
      });
      setNotice("Course-specific study fields saved.");
      onSaved();
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }
  function editPart(index: number, key: keyof ExplanationPart, value: string) {
    setParts((current) =>
      current.map((part, position) =>
        position === index ? { ...part, [key]: value } : part,
      ),
    );
  }
  return (
    <div className="graph-learning-fields">
      {concept.english_text && (
        <p className="graph-core-english">{concept.english_text}</p>
      )}
      {concept.explanation_parts?.length
        ? concept.explanation_parts.map((part, index) => (
            <details
              key={`${concept.id}-${index}`}
              open={index === 0 ? true : undefined}
              className="graph-explanation-part"
            >
              <summary>{part.title}</summary>
              {(["what", "why", "example", "english"] as const).map(
                (key) =>
                  part[key] && (
                    <p key={key}>
                      <b>
                        {key === "english"
                          ? "English"
                          : key[0].toUpperCase() + key.slice(1)}
                      </b>{" "}
                      · {part[key]}
                    </p>
                  ),
              )}
            </details>
          ))
        : fields
            .filter(([key]) => key !== "english_text" && key !== "traps_text")
            .map(([key, label]) => (
              <div key={key}>
                <div className="graph-section-title">{label}</div>
                <p>
                  {concept[key] || "Not recorded from a course source yet."}
                </p>
              </div>
            ))}
      <details className="graph-explanation-part">
        <summary>Common traps / exam technique</summary>
        <p>{concept.traps_text || "Not recorded from a course source yet."}</p>
      </details>
      {concept.example_text && (
        <div>
          <div className="graph-section-title">OVERALL EXAMPLE</div>
          <p>{concept.example_text}</p>
        </div>
      )}
      <div className="graph-section-title">MASTERY</div>
      <p>Not assessed. Viewing this concept does not change mastery.</p>
      <details className="graph-learning-editor">
        <summary>Edit course-specific explanation</summary>
        <form onSubmit={(event) => void save(event)}>
          <label>
            WHY THIS MATTERS
            <textarea
              rows={3}
              maxLength={5000}
              value={whyMatters}
              onChange={(event) => setWhyMatters(event.target.value)}
            />
          </label>
          {fields.map(([key, label]) => (
            <label key={key}>
              {label}
              <textarea
                rows={3}
                maxLength={5000}
                value={values[key]}
                onChange={(event) =>
                  setValues((current) => ({
                    ...current,
                    [key]: event.target.value,
                  }))
                }
              />
            </label>
          ))}
          <div className="graph-section-title">EXPLANATION PARTS</div>
          {parts.map((part, index) => (
            <fieldset key={index}>
              <legend>Part {index + 1}</legend>
              {(["title", "what", "why", "example", "english"] as const).map(
                (key) => (
                  <label key={key}>
                    {key.toUpperCase()}
                    <textarea
                      rows={key === "title" ? 1 : 2}
                      maxLength={key === "title" ? 240 : 5000}
                      value={part[key]}
                      onChange={(event) =>
                        editPart(index, key, event.target.value)
                      }
                    />
                  </label>
                ),
              )}
              <button
                type="button"
                onClick={() =>
                  setParts((current) =>
                    current.filter((_, position) => position !== index),
                  )
                }
              >
                Remove part
              </button>
            </fieldset>
          ))}
          <div className="graph-learning-actions">
            <button
              type="button"
              disabled={parts.length >= 10}
              onClick={() => setParts((current) => [...current, blankPart()])}
            >
              Add explanation part
            </button>
            <button className="primary" disabled={busy}>
              Save study fields
            </button>
          </div>
        </form>
      </details>
      {error && (
        <div className="form-error" role="alert">
          {error}
        </div>
      )}
      {notice && (
        <div className="notice" role="status">
          {notice}
        </div>
      )}
    </div>
  );
}
