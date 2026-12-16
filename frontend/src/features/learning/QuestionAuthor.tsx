import { useEffect, useState, type FormEvent } from "react";
import {
  api,
  type ManualQuestionInput,
  type PracticeQuestion,
  type StudyOption,
} from "../../shared/api";

export function QuestionAuthor({
  courseId,
  onCreated,
}: {
  courseId: number;
  onCreated: (question: PracticeQuestion) => void;
}) {
  const [open, setOpen] = useState(false);
  const [options, setOptions] = useState<StudyOption[]>([]);
  const [title, setTitle] = useState("");
  const [prompt, setPrompt] = useState("");
  const [kind, setKind] =
    useState<ManualQuestionInput["question_type"]>("recall");
  const [criteria, setCriteria] = useState<ManualQuestionInput["criteria"]>([
    { concept_id: 0, criterion: "" },
  ]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setOpen(false);
    setOptions([]);
    setError("");
  }, [courseId]);

  async function show() {
    if (open) {
      setOpen(false);
      return;
    }
    setOpen(true);
    setError("");
    try {
      const items = await api.studyOptions(courseId);
      setOptions(items);
      setCriteria((old) =>
        old.map((item) => ({
          ...item,
          concept_id: item.concept_id || items[0]?.id || 0,
        })),
      );
    } catch (issue) {
      setError((issue as Error).message);
    }
  }

  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const created = await api.createPracticeQuestion(courseId, {
        title: title.trim(),
        prompt: prompt.trim(),
        question_type: kind,
        criteria: criteria.map((item) => ({
          concept_id: item.concept_id,
          criterion: item.criterion.trim(),
        })),
      });
      onCreated(created);
      setTitle("");
      setPrompt("");
      setCriteria([{ concept_id: options[0]?.id || 0, criterion: "" }]);
      setOpen(false);
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel practice-author">
      <button type="button" onClick={() => void show()}>
        {open ? "Close editor" : "Create question"}
      </button>
      {open && (
        <form onSubmit={(event) => void save(event)}>
          <p>
            Student-authored practice. Your criteria apply to this question
            only.
          </p>
          {error && (
            <div className="error-banner" role="alert">
              {error}
            </div>
          )}
          {!options.length ? (
            <p>
              Add a source-linked concept in Knowledge before writing a
              question.
            </p>
          ) : (
            <>
              <label>
                Question type
                <select
                  value={kind}
                  onChange={(event) =>
                    setKind(
                      event.target
                        .value as ManualQuestionInput["question_type"],
                    )
                  }
                >
                  <option value="recall">Recall</option>
                  <option value="comparison">Comparison</option>
                  <option value="case">Case application</option>
                </select>
              </label>
              <label>
                Title
                <input
                  required
                  maxLength={240}
                  value={title}
                  onChange={(event) => setTitle(event.target.value)}
                />
              </label>
              <label>
                Question prompt
                <textarea
                  required
                  rows={4}
                  maxLength={4000}
                  value={prompt}
                  onChange={(event) => setPrompt(event.target.value)}
                />
              </label>
              <h3>Reasoning criteria</h3>
              {criteria.map((item, index) => (
                <div className="practice-author-criterion" key={index}>
                  <label>
                    Source concept
                    <select
                      value={item.concept_id}
                      onChange={(event) =>
                        setCriteria((old) =>
                          old.map((row, position) =>
                            position === index
                              ? {
                                  ...row,
                                  concept_id: Number(event.target.value),
                                }
                              : row,
                          ),
                        )
                      }
                    >
                      {options.map((option) => (
                        <option key={option.id} value={option.id}>
                          {option.title}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Step to check
                    <textarea
                      required
                      rows={2}
                      maxLength={4000}
                      value={item.criterion}
                      onChange={(event) =>
                        setCriteria((old) =>
                          old.map((row, position) =>
                            position === index
                              ? { ...row, criterion: event.target.value }
                              : row,
                          ),
                        )
                      }
                    />
                  </label>
                  {criteria.length > 1 && (
                    <button
                      type="button"
                      onClick={() =>
                        setCriteria((old) =>
                          old.filter((_, position) => position !== index),
                        )
                      }
                    >
                      Remove step
                    </button>
                  )}
                </div>
              ))}
              <div className="practice-author-actions">
                <button
                  type="button"
                  disabled={criteria.length >= 10}
                  onClick={() =>
                    setCriteria((old) => [
                      ...old,
                      { concept_id: options[0].id, criterion: "" },
                    ])
                  }
                >
                  Add step
                </button>
                <button
                  className="primary"
                  disabled={
                    busy || (kind === "comparison" && criteria.length < 2)
                  }
                >
                  Save question
                </button>
              </div>
              <small>
                Each criterion must use a different course concept. Sources are
                linked automatically; they can be inspected after an answer is
                submitted.
              </small>
            </>
          )}
        </form>
      )}
    </section>
  );
}
