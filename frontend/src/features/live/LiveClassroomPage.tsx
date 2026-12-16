import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link } from "react-router";
import {
  api,
  type AudioEvent,
  type Course,
  type DiscussionQuestion,
  type Graph,
  type InferenceStatus,
  type Lecture,
  type ProfessorSignal,
  type TranscriptSegment,
} from "../../shared/api";
import "./live-classroom.css";

type Capture = {
  stream: MediaStream;
  context: AudioContext;
  source: MediaStreamAudioSourceNode;
  node: AudioWorkletNode;
  socket: WebSocket;
};
const clock = (ms: number) => new Date(ms).toISOString().slice(11, 19);

async function requestMicrophone(): Promise<MediaStream> {
  if (!navigator.mediaDevices?.getUserMedia)
    throw new Error("This browser does not expose microphone capture.");
  const request = navigator.mediaDevices.getUserMedia({
    audio: { echoCancellation: true, noiseSuppression: true },
  });
  let timer: number | undefined;
  try {
    return await Promise.race([
      request,
      new Promise<never>((_, reject) => {
        timer = window.setTimeout(
          () =>
            reject(
              new Error(
                "Microphone permission did not resolve. Check browser access and try again.",
              ),
            ),
          10_000,
        );
      }),
    ]);
  } catch (issue) {
    void request.then(
      (stream) => stream.getTracks().forEach((track) => track.stop()),
      () => undefined,
    );
    throw issue;
  } finally {
    window.clearTimeout(timer);
  }
}

const showFixtures = import.meta.env.VITE_SHOW_FIXTURES === "true";

export function LiveClassroomPage({ course }: { course: Course | null }) {
  const [session, setSession] = useState<Lecture | null>(null);
  const [history, setHistory] = useState<Lecture[]>([]);
  const [segments, setSegments] = useState<TranscriptSegment[]>([]);
  const [questions, setQuestions] = useState<DiscussionQuestion[]>([]);
  const [graph, setGraph] = useState<Graph | null>(null);
  const [reviewSegment, setReviewSegment] = useState("");
  const [reviewConcept, setReviewConcept] = useState("");
  const [reviewType, setReviewType] =
    useState<ProfessorSignal["signal_type"]>("lecture_emphasis");
  const [reviewTitle, setReviewTitle] = useState("");
  const [reviewRationale, setReviewRationale] = useState("");
  const [mode, setMode] = useState<Lecture["mode"]>("captions_only");
  const [provider, setProvider] = useState<"codex_cli" | "claude_cli">(
    "codex_cli",
  );
  const [origin, setOrigin] = useState<Lecture["origin"]>("microphone");
  const [permission, setPermission] = useState(false);
  const [inference, setInference] = useState<InferenceStatus | null>(null);
  const [partial, setPartial] = useState("");
  const [fixtureText, setFixtureText] = useState("");
  const [fixtureSeconds, setFixtureSeconds] = useState(3);
  const [focusMode, setFocusMode] = useState(false);
  const [showReasoning, setShowReasoning] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [now, setNow] = useState(Date.now());
  const capture = useRef<Capture | null>(null);

  useEffect(() => {
    document.body.classList.toggle("live-focus", focusMode);
    return () => document.body.classList.remove("live-focus");
  }, [focusMode]);
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);
  useEffect(() => {
    if (!course) {
      setSession(null);
      setHistory([]);
      return;
    }
    let live = true;
    setError("");
    Promise.all([
      api.lectures(course.id),
      api.inferenceStatus(),
      api.graph(course.id),
    ])
      .then(([page, status, model]) => {
        if (!live) return;
        const visible = showFixtures
          ? page.items
          : page.items.filter((item) => item.origin !== "fixture");
        setHistory(visible);
        setSession(visible[0] ?? null);
        setInference(status);
        setGraph(model);
        setReviewConcept(String(model.nodes[0]?.id ?? ""));
      })
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [course?.id]);
  useEffect(() => {
    if (!session) {
      setSegments([]);
      setQuestions([]);
      return;
    }
    setMode(session.mode);
    setOrigin(session.origin);
    if (session.provider) setProvider(session.provider);
    let live = true;
    Promise.all([api.transcript(session.id), api.lectureQuestions(session.id)])
      .then(([transcript, found]) => {
        if (live) {
          setSegments(transcript.items);
          setQuestions(found.items);
        }
      })
      .catch((issue) => live && setError((issue as Error).message));
    return () => {
      live = false;
    };
  }, [session?.id]);
  useEffect(
    () => () => {
      const current = capture.current;
      if (current) {
        current.node.port.onmessage = null;
        current.stream.getTracks().forEach((track) => track.stop());
        current.socket.close();
        void current.context.close();
        capture.current = null;
      }
    },
    [],
  );

  function onAudioEvent(event: AudioEvent) {
    if (event.type === "partial") setPartial(event.text);
    if (event.type === "final") {
      setPartial("");
      setSegments((current) =>
        current.some((item) => item.id === event.segment.id)
          ? current
          : [...current, event.segment],
      );
      if (event.question)
        setQuestions((current) =>
          current.some((item) => item.id === event.question!.id)
            ? current
            : [...current, event.question!],
        );
    }
    if (
      event.type === "asr_error" ||
      event.type === "audio_error" ||
      event.type === "session_error" ||
      event.type === "speaker_error"
    )
      setError(event.message);
  }

  async function connectMicrophone(lectureId: number, stream: MediaStream) {
    const socket = new WebSocket(
      `${location.protocol === "https:" ? "wss:" : "ws:"}//${location.host}/ws/lectures/${lectureId}`,
    );
    try {
      await new Promise<void>((resolve, reject) => {
        socket.onopen = () => resolve();
        socket.onerror = () =>
          reject(new Error("Local audio connection failed"));
      });
      socket.onmessage = (message) => {
        try {
          onAudioEvent(JSON.parse(message.data as string) as AudioEvent);
        } catch {
          setError("Invalid local audio event");
        }
      };
      socket.onclose = () => {
        setPartial("");
        if (capture.current?.socket === socket) {
          capture.current.stream.getTracks().forEach((track) => track.stop());
          void capture.current.context.close();
          capture.current = null;
          setError(
            "Local audio connection closed. Pause and resume to reconnect before continuing.",
          );
        }
      };
      const context = new AudioContext();
      await context.audioWorklet.addModule("/pcm-worklet.js");
      const source = context.createMediaStreamSource(stream);
      const node = new AudioWorkletNode(context, "cyp-pcm-capture");
      node.port.onmessage = (event) => {
        if (socket.readyState !== WebSocket.OPEN) return;
        if (socket.bufferedAmount > 1_000_000) {
          setError(
            "Audio connection fell behind; pause and resume to avoid losing speech.",
          );
          return;
        }
        socket.send(event.data as ArrayBuffer);
      };
      source.connect(node);
      node.connect(context.destination);
      capture.current = { stream, context, source, node, socket };
    } catch (issue) {
      stream.getTracks().forEach((track) => track.stop());
      socket.close();
      throw issue;
    }
  }

  async function stopCapture() {
    const current = capture.current;
    if (!current) return;
    capture.current = null;
    await new Promise<void>((resolve) => {
      const previous = current.node.port.onmessage;
      const timer = window.setTimeout(resolve, 1000);
      current.node.port.onmessage = (event) => {
        if (event.data === "flushed") {
          window.clearTimeout(timer);
          resolve();
          return;
        }
        previous?.call(current.node.port, event);
      };
      current.node.port.postMessage("flush");
    });
    current.node.port.onmessage = null;
    current.node.disconnect();
    current.source.disconnect();
    current.stream.getTracks().forEach((track) => track.stop());
    await current.context.close();
    if (current.socket.readyState === WebSocket.OPEN) {
      await new Promise<void>((resolve, reject) => {
        const timer = window.setTimeout(() => {
          current.socket.removeEventListener("message", finished);
          reject(new Error("Final transcript confirmation timed out"));
        }, 10_000);
        const finished = (message: MessageEvent) => {
          const event = JSON.parse(message.data as string) as AudioEvent;
          if (event.type === "flushed") {
            window.clearTimeout(timer);
            current.socket.removeEventListener("message", finished);
            resolve();
          }
        };
        current.socket.addEventListener("message", finished);
        current.socket.send("flush");
      }).finally(() => current.socket.close());
    }
  }

  async function start() {
    if (!course || !permission) {
      setError("Confirm that capturing this audio or transcript is permitted.");
      return;
    }
    setBusy(true);
    setError("");
    setNotice("");
    let stream: MediaStream | null = null;
    try {
      if (origin === "microphone") stream = await requestMicrophone();
      const created = await api.startLecture(course.id, {
        mode,
        origin,
        provider: mode === "discussion_support" ? provider : null,
        permission_confirmed: true,
      });
      setSession(created);
      setHistory((current) => [created, ...current]);
      setSegments([]);
      setQuestions([]);
      if (stream) {
        try {
          await connectMicrophone(created.id, stream);
        } catch (issue) {
          setSession(await api.endLecture(created.id));
          throw issue;
        }
      }
      setNotice(
        origin === "fixture"
          ? "Fixture session started. Typed utterances will be labeled as fixture text."
          : "Microphone is capturing locally; raw audio is not saved.",
      );
    } catch (issue) {
      stream?.getTracks().forEach((track) => track.stop());
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function pause() {
    if (!session) return;
    setBusy(true);
    setError("");
    try {
      await stopCapture();
      setSession(await api.pauseLecture(session.id));
      setNotice("Captions paused. Finalized segments remain saved.");
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function resume() {
    if (!session) return;
    setBusy(true);
    setError("");
    let stream: MediaStream | null = null;
    try {
      if (session.origin === "microphone") stream = await requestMicrophone();
      const resumed = await api.resumeLecture(session.id);
      setSession(resumed);
      if (stream) {
        try {
          await connectMicrophone(resumed.id, stream);
        } catch (issue) {
          setSession(await api.pauseLecture(resumed.id));
          throw issue;
        }
      }
    } catch (issue) {
      stream?.getTracks().forEach((track) => track.stop());
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function end() {
    if (!session) return;
    setBusy(true);
    setError("");
    try {
      await stopCapture();
      setSession(await api.endLecture(session.id));
      setNotice(
        "Session ended. Review each finalized transcript segment before using it as course evidence.",
      );
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function addFixture(event: FormEvent) {
    event.preventDefault();
    if (!session || !fixtureText.trim()) return;
    setBusy(true);
    setError("");
    try {
      const previous = segments.at(-1);
      const start_ms = previous?.end_ms ?? 0;
      const saved = await api.addFixtureSegment(session.id, {
        sequence: (previous?.sequence ?? 0) + 1,
        start_ms,
        end_ms: start_ms + fixtureSeconds * 1000,
        text: fixtureText.trim(),
      });
      setSegments((current) => [...current, saved.segment]);
      if (saved.question)
        setQuestions((current) => [...current, saved.question!]);
      setFixtureText("");
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function togglePin(question: DiscussionQuestion) {
    if (!session) return;
    try {
      const saved = await api.pinQuestion(
        session.id,
        question.id,
        !question.pinned,
      );
      setQuestions((current) =>
        current.map((item) => (item.id === saved.id ? saved : item)),
      );
    } catch (issue) {
      setError((issue as Error).message);
    }
  }
  async function getAnswer(question: DiscussionQuestion) {
    if (!session || !inference?.cloud_llm_enabled) return;
    if (
      !window.confirm(
        "Send this finalized question and selected course context to the official CLI provider? It may use your cloud account quota.",
      )
    )
      return;
    setBusy(true);
    setError("");
    try {
      const saved = await api.answerQuestion(session.id, question.id);
      setQuestions((current) =>
        current.map((item) => (item.id === saved.id ? saved : item)),
      );
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function queueReview(event: FormEvent) {
    event.preventDefault();
    if (!session || !reviewSegment || !reviewConcept) return;
    setBusy(true);
    setError("");
    try {
      await api.reviewTranscriptSegment(session.id, Number(reviewSegment), {
        concept_id: Number(reviewConcept),
        signal_type: reviewType,
        title: reviewTitle.trim(),
        rationale: reviewRationale.trim(),
      });
      setReviewSegment("");
      setReviewTitle("");
      setReviewRationale("");
      setNotice(
        "Transcript excerpt queued as an unverified E0 candidate. Review it in Professor Lens before accepting.",
      );
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const selectedQuestion = questions.at(-1) ?? null;
  const elapsed = session
    ? (session.duration_ms ??
      Math.max(
        0,
        now -
          Date.parse(session.started_at) -
          session.paused_total_ms -
          (session.paused_at ? now - Date.parse(session.paused_at) : 0),
      ))
    : 0;
  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow" title={course?.name}>
            {course?.code || course?.name}
          </div>
          <h1>Live Classroom</h1>
        </div>
        <div className="live-heading-actions">
          <button onClick={() => setFocusMode((value) => !value)}>
            {focusMode ? "Exit focus mode" : "Focus mode"}
          </button>
          {course && (!session || session.status === "ended") && (
            <button
              className="primary"
              disabled={busy || !permission}
              onClick={() => void start()}
            >
              Start session
            </button>
          )}
          {session?.status === "running" && (
            <>
              <button disabled={busy} onClick={() => void pause()}>
                Pause
              </button>
              <button disabled={busy} onClick={() => void end()}>
                End class
              </button>
            </>
          )}
          {session?.status === "paused" && (
            <>
              <button
                className="primary"
                disabled={busy}
                onClick={() => void resume()}
              >
                Resume
              </button>
              <button disabled={busy} onClick={() => void end()}>
                End class
              </button>
            </>
          )}
        </div>
      </div>
      {!course ? (
        <section className="panel learning-empty">
          <h2>Choose a course first</h2>
          <p>A classroom session belongs to a course.</p>
          <Link to="/courses">Open Courses</Link>
        </section>
      ) : (
        <>
          <div className="learning-notice">
            Audio stays on this device and isn't retained. Speaker labels are
            estimates.
            {mode === "discussion_support" &&
              " Requesting an answer sends text to your chosen provider."}
          </div>
          {error && (
            <div className="error-banner" role="alert">
              {error}
            </div>
          )}
          {notice && (
            <div className="notice" role="status">
              {notice}
            </div>
          )}
          <div className="live-controls panel">
            <strong>{session?.status.toUpperCase() || "READY"}</strong>
            <span>{clock(elapsed)}</span>
            <label>
              Mode
              <select
                disabled={!!session && session.status !== "ended"}
                value={mode}
                onChange={(event) =>
                  setMode(event.target.value as Lecture["mode"])
                }
              >
                <option value="captions_only">Captions only</option>
                <option value="discussion_support">Discussion support</option>
              </select>
            </label>
            {mode === "discussion_support" && (
              <label>
                Text provider
                <select
                  disabled={!!session && session.status !== "ended"}
                  value={provider}
                  onChange={(event) =>
                    setProvider(event.target.value as typeof provider)
                  }
                >
                  <option value="codex_cli">Codex CLI</option>
                  <option value="claude_cli">Claude CLI</option>
                </select>
              </label>
            )}
            {showFixtures && (
              <label>
                Input
                <select
                  disabled={!!session && session.status !== "ended"}
                  value={origin}
                  onChange={(event) =>
                    setOrigin(event.target.value as Lecture["origin"])
                  }
                >
                  <option value="microphone">Local microphone</option>
                  <option value="fixture">Labeled fixture text</option>
                </select>
              </label>
            )}
          </div>
          {(!session || session.status === "ended") && (
            <label className="live-permission">
              <input
                type="checkbox"
                checked={permission}
                onChange={(event) => setPermission(event.target.checked)}
              />
              {origin === "fixture"
                ? "I have permission to use this test transcript."
                : "I have permission to transcribe this session."}
            </label>
          )}
          {history.length > 1 && (
            <label className="live-history">
              Saved sessions
              <select
                value={session?.id ?? ""}
                onChange={(event) => {
                  const next = history.find(
                    (item) => item.id === Number(event.target.value),
                  );
                  if (next) setSession(next);
                }}
              >
                {history.map((item) => (
                  <option key={item.id} value={item.id}>
                    {new Date(item.started_at).toLocaleString()} · {item.status}{" "}
                    · {item.origin}
                  </option>
                ))}
              </select>
            </label>
          )}
          <div className="live-grid">
            <div className="live-column">
              <section className="panel live-transcript">
                <header>
                  <h2>Live transcript</h2>
                  <span>
                    {session?.origin === "fixture"
                      ? "Fixture text · not ASR"
                      : "Local ASR · original speech"}
                  </span>
                </header>
                <div className="live-transcript-body">
                  {segments.length ? (
                    segments.map((item) => (
                      <div key={item.id} className="live-segment">
                        <small>
                          {clock(item.start_ms)} ·{" "}
                          {item.speaker
                            ? `${item.speaker} (automatic)`
                            : item.source_kind === "local_asr"
                              ? "Speaker uncertain"
                              : "Fixture speaker unspecified"}{" "}
                          ·{" "}
                          {item.source_kind === "fixture"
                            ? "fixture"
                            : "local ASR"}
                        </small>
                        <p>{item.text}</p>
                      </div>
                    ))
                  ) : (
                    <div className="live-empty">
                      {session?.status === "running"
                        ? "Listening for finalized speech…"
                        : session?.status === "ended"
                          ? "No transcript was finalized in this session."
                          : "Start an authorized local session."}
                    </div>
                  )}
                  {partial && (
                    <div className="live-partial">
                      <small>Partial · may change</small>
                      <p>{partial}</p>
                    </div>
                  )}
                </div>
                <footer>
                  {segments.length} finalized segment
                  {segments.length === 1 ? "" : "s"}
                  {session?.status === "running" &&
                    session.origin === "fixture" && (
                      <form onSubmit={(event) => void addFixture(event)}>
                        <label>
                          Fixture utterance
                          <textarea
                            required
                            rows={2}
                            value={fixtureText}
                            onChange={(event) =>
                              setFixtureText(event.target.value)
                            }
                            placeholder="Typed test text, clearly labeled as fixture"
                          />
                        </label>
                        <label>
                          Seconds
                          <input
                            type="number"
                            min={1}
                            max={60}
                            value={fixtureSeconds}
                            onChange={(event) =>
                              setFixtureSeconds(Number(event.target.value))
                            }
                          />
                        </label>
                        <button
                          className="primary"
                          disabled={busy || !fixtureText.trim()}
                        >
                          Save finalized fixture text
                        </button>
                      </form>
                    )}
                </footer>
              </section>
              {questions.length > 0 && (
                <section className="panel live-candidates">
                  <header>
                    <h2>Capture candidates</h2>
                  </header>
                  <div>
                    <span>Discussion questions</span>
                    <strong>{questions.length}</strong>
                  </div>
                  <div>
                    <span>Pinned for review</span>
                    <strong>
                      {questions.filter((item) => item.pinned).length}
                    </strong>
                  </div>
                  <p>
                    Only finalized transcript is saved. Suggestions require
                    individual source review after class.
                  </p>
                </section>
              )}
            </div>
            {session &&
              (session.mode === "discussion_support" ||
                session.status === "ended") && (
                <div className="live-column">
                  {session.mode === "discussion_support" && (
                    <section className="panel live-assistant">
                      <header>
                        <h2>Discussion assistant</h2>
                        <span>{session.provider}</span>
                      </header>
                      {selectedQuestion ? (
                        <div className="live-answer">
                          <div className="eyebrow">WHAT IS BEING ASKED?</div>
                          <div className="live-question">
                            {selectedQuestion.question_text}
                          </div>
                          <div className="eyebrow">
                            SUGGESTED ENGLISH RESPONSE
                          </div>
                          {selectedQuestion.answer_en ? (
                            <div className="live-answer-text">
                              {selectedQuestion.answer_en}
                            </div>
                          ) : (
                            <div className="live-answer-wait">
                              {selectedQuestion.status === "failed"
                                ? selectedQuestion.error
                                : "A finalized question was detected. No model answer has been requested."}
                            </div>
                          )}
                          <div className="live-actions">
                            <button
                              onClick={() =>
                                setShowReasoning((value) => !value)
                              }
                              disabled={!selectedQuestion.explanation_zh}
                            >
                              {showReasoning
                                ? "Hide reasoning"
                                : "Why this answer?"}
                            </button>
                            <button
                              onClick={() => void togglePin(selectedQuestion)}
                            >
                              {selectedQuestion.pinned
                                ? "Pinned to notes"
                                : "Pin question"}
                            </button>
                            {selectedQuestion.status !== "answered" && (
                              <button
                                disabled={busy || !inference?.cloud_llm_enabled}
                                onClick={() => void getAnswer(selectedQuestion)}
                              >
                                Request answer
                              </button>
                            )}
                          </div>
                          {showReasoning && selectedQuestion.explanation_zh && (
                            <p>{selectedQuestion.explanation_zh}</p>
                          )}
                          <small>
                            {selectedQuestion.evidence_status ||
                              "No evidence grade or professor quotation inferred."}
                          </small>
                        </div>
                      ) : (
                        <div className="live-empty">
                          {session.status === "running"
                            ? "Listening for a complete discussion question…"
                            : "No discussion question selected."}
                        </div>
                      )}
                    </section>
                  )}
                  {session.status === "ended" && (
                    <section className="panel live-after">
                      <header>
                        <h2>After class</h2>
                      </header>
                      <p>
                        Review the transcript against the lecture before using
                        it as evidence.
                      </p>
                      {segments.length > 0 && (
                        <form
                          className="live-review"
                          onSubmit={(event) => void queueReview(event)}
                        >
                          <h3>Queue a transcript excerpt for review</h3>
                          <label>
                            Finalized excerpt
                            <select
                              required
                              value={reviewSegment}
                              onChange={(event) =>
                                setReviewSegment(event.target.value)
                              }
                            >
                              <option value="">Choose an excerpt</option>
                              {segments.map((item) => (
                                <option key={item.id} value={item.id}>
                                  {clock(item.start_ms)} ·{" "}
                                  {item.text.slice(0, 90)}
                                </option>
                              ))}
                            </select>
                          </label>
                          <label>
                            Related concept
                            <select
                              required
                              value={reviewConcept}
                              onChange={(event) =>
                                setReviewConcept(event.target.value)
                              }
                            >
                              <option value="">Choose a concept</option>
                              {graph?.nodes.map((node) => (
                                <option key={node.id} value={node.id}>
                                  {node.title}
                                </option>
                              ))}
                            </select>
                          </label>
                          <label>
                            Interpretation type
                            <select
                              value={reviewType}
                              onChange={(event) =>
                                setReviewType(
                                  event.target
                                    .value as ProfessorSignal["signal_type"],
                                )
                              }
                            >
                              <option value="lecture_emphasis">
                                Lecture emphasis
                              </option>
                              <option value="reasoning_pattern">
                                Reasoning pattern
                              </option>
                              <option value="answer_expectation">
                                Answer expectation
                              </option>
                              <option value="exam_related">Exam related</option>
                              <option value="reading_based">
                                Reading based
                              </option>
                            </select>
                          </label>
                          <label>
                            Short title
                            <input
                              required
                              maxLength={240}
                              value={reviewTitle}
                              onChange={(event) =>
                                setReviewTitle(event.target.value)
                              }
                            />
                          </label>
                          <label>
                            Why this excerpt matters
                            <textarea
                              required
                              maxLength={5000}
                              rows={3}
                              value={reviewRationale}
                              onChange={(event) =>
                                setReviewRationale(event.target.value)
                              }
                            />
                          </label>
                          <button
                            disabled={busy || !reviewSegment || !reviewConcept}
                          >
                            Queue E0 candidate
                          </button>
                        </form>
                      )}
                      <Link to="/lens">Open Professor Lens</Link>
                    </section>
                  )}
                </div>
              )}
          </div>
        </>
      )}
    </>
  );
}
