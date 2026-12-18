export type Lecture = {
  id: number;
  course_id: number;
  status: "running" | "paused" | "ended";
  mode: "captions_only" | "discussion_support";
  origin: "microphone" | "fixture" | "manual";
  provider: "codex_cli" | "claude_cli" | null;
  permission_confirmed: boolean;
  started_at: string;
  paused_at: string | null;
  paused_total_ms: number;
  ended_at: string | null;
  duration_ms: number | null;
};

export type TranscriptSegment = {
  id: number;
  lecture_id: number;
  sequence: number;
  start_ms: number;
  end_ms: number;
  text: string;
  speaker: string | null;
  source_kind: "fixture" | "local_asr";
  created_at: string;
};

export type DiscussionQuestion = {
  id: number;
  lecture_id: number;
  segment_id: number | null;
  question_text: string;
  status: "needs_answer" | "answering" | "answered" | "failed";
  answer_zh: string | null;
  explanation_en: string | null;
  answer_en: string | null;
  explanation_zh: string | null;
  evidence_status: string | null;
  error: string | null;
  pinned: boolean;
  created_at: string;
};

export type AudioEvent =
  | {
      type: "ready";
      sample_rate: number;
      asr_model: string;
      raw_audio_saved: boolean;
    }
  | { type: "partial"; text: string; start_ms: number; end_ms: number }
  | {
      type: "final";
      segment: TranscriptSegment;
      question: DiscussionQuestion | null;
    }
  | { type: "flushed" }
  | { type: "silence"; end_ms: number }
  | {
      type: "asr_error" | "session_error" | "audio_error" | "speaker_error";
      message: string;
    };
