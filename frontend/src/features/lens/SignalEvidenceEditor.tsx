import { useEffect, useState, type FormEvent } from "react";
import {
  api,
  type Course,
  type EvidenceRecord,
  type ProfessorSignal,
} from "../../shared/api";

export function SignalEvidenceEditor({
  course,
  signal,
  onSaved,
}: {
  course: Course;
  signal: ProfessorSignal;
  onSaved: () => void;
}) {
  const [claim, setClaim] = useState(signal.evidence.claim_text);
  const [claimKind, setClaimKind] = useState<EvidenceRecord["claim_kind"]>(
    signal.evidence.claim_kind,
  );
  const [speaker, setSpeaker] = useState(signal.evidence.speaker ?? "");
  const [note, setNote] = useState(signal.evidence.source_note ?? "");
  const [verification, setVerification] = useState<
    EvidenceRecord["verification"]
  >(signal.evidence.verification);
  const [checked, setChecked] = useState(false);
  const [title, setTitle] = useState(signal.title);
  const [rationale, setRationale] = useState(signal.rationale);
  const [signalType, setSignalType] = useState<ProfessorSignal["signal_type"]>(
    signal.signal_type,
  );
  const [level, setLevel] = useState<ProfessorSignal["evidence_level"]>(
    signal.evidence_level,
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const fixture =
    signal.evidence.material_title.startsWith("REFERENCE FIXTURE");
  useEffect(() => {
    setClaim(signal.evidence.claim_text);
    setClaimKind(signal.evidence.claim_kind);
    setSpeaker(signal.evidence.speaker ?? "");
    setNote(signal.evidence.source_note ?? "");
    setVerification(signal.evidence.verification);
    setChecked(false);
    setTitle(signal.title);
    setRationale(signal.rationale);
    setSignalType(signal.signal_type);
    setLevel(signal.evidence_level);
    setError("");
    setNotice("");
  }, [signal.id, signal.evidence.claim_text, signal.rationale]);
  async function saveEvidence(event: FormEvent) {
    event.preventDefault();
    if (verification === "verified" && !checked) {
      setError(
        "Open and check the original source before marking evidence verified.",
      );
      return;
    }
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await api.updateEvidence(course.id, signal.evidence_id, {
        claim_text: claim.trim(),
        claim_kind: claimKind,
        speaker: speaker.trim() || null,
        source_note: note.trim() || null,
        verification,
      });
      setNotice("Evidence saved with its source link.");
      onSaved();
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function saveSignal(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await api.updateSignal(course.id, signal.id, {
        title: title.trim(),
        rationale: rationale.trim(),
        signal_type: signalType,
        evidence_level: level,
      });
      setNotice("Signal interpretation saved.");
      onSaved();
    } catch (issue) {
      setError((issue as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <details className="lens-signal-editor">
      <summary>Edit evidence and interpretation</summary>
      <form onSubmit={(event) => void saveEvidence(event)}>
        <h3>Evidence record</h3>
        <label>
          Claim type
          <select
            value={claimKind}
            onChange={(event) =>
              setClaimKind(event.target.value as EvidenceRecord["claim_kind"])
            }
          >
            <option value="rubric">Rubric</option>
            <option value="instructor_statement">Instructor statement</option>
            <option value="source_excerpt">Source excerpt</option>
            <option value="reference_analysis">Reference analysis</option>
            <option value="student_note">Student note</option>
          </select>
        </label>
        <label>
          Claim or excerpt
          <textarea
            required
            rows={4}
            maxLength={5000}
            value={claim}
            onChange={(event) => setClaim(event.target.value)}
          />
        </label>
        <label>
          Speaker, if identified
          <input
            maxLength={160}
            value={speaker}
            onChange={(event) => setSpeaker(event.target.value)}
          />
        </label>
        <label>
          Source note
          <input
            maxLength={400}
            value={note}
            onChange={(event) => setNote(event.target.value)}
          />
        </label>
        <label>
          Verification
          <select
            value={verification}
            onChange={(event) =>
              setVerification(
                event.target.value as EvidenceRecord["verification"],
              )
            }
          >
            <option value="unverified">Unverified</option>
            <option value="conflicted">Conflicted</option>
            <option value="verified" disabled={fixture}>
              Verified against original
            </option>
          </select>
        </label>
        {verification === "verified" && (
          <label className="lens-check">
            <input
              type="checkbox"
              checked={checked}
              onChange={(event) => setChecked(event.target.checked)}
            />{" "}
            I checked the original source and attribution.
          </label>
        )}
        {fixture && (
          <p>
            Reference fixture claims cannot be marked verified from the imported
            map alone.
          </p>
        )}
        <button className="primary" disabled={busy}>
          Save evidence
        </button>
      </form>
      <form onSubmit={(event) => void saveSignal(event)}>
        <h3>Interpretation</h3>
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
          Rationale
          <textarea
            required
            rows={4}
            maxLength={5000}
            value={rationale}
            onChange={(event) => setRationale(event.target.value)}
          />
        </label>
        <label>
          Signal type
          <select
            value={signalType}
            onChange={(event) =>
              setSignalType(
                event.target.value as ProfessorSignal["signal_type"],
              )
            }
          >
            <option value="exam_related">Exam related</option>
            <option value="lecture_emphasis">Lecture emphasis</option>
            <option value="reading_based">Reading based</option>
            <option value="reasoning_pattern">Reasoning pattern</option>
            <option value="answer_expectation">Answer expectation</option>
          </select>
        </label>
        <label>
          Evidence level
          <select
            value={level}
            onChange={(event) =>
              setLevel(event.target.value as ProfessorSignal["evidence_level"])
            }
          >
            <option value="E0">E0</option>
            <option value="E1">E1</option>
            <option value="E2">E2</option>
            <option value="E3">E3</option>
          </select>
        </label>
        <button className="primary" disabled={busy}>
          Save interpretation
        </button>
      </form>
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
    </details>
  );
}
