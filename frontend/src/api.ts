export type Course = {
  id: number;
  code: string | null;
  name: string;
  instructor: string | null;
  term: string | null;
  created_at: string;
};

export type CoursePage = {
  items: Course[];
  total: number;
  limit: number;
  offset: number;
};
export type Preferences = {
  tutor_language: "zh" | "en";
  practice_language: "zh" | "en";
  daily_budget_minutes: number;
  classroom_mode: "off" | "captions_only";
};
export type ProviderResult = {
  provider: string;
  executable_found: boolean;
  inference_verified: boolean;
  detail: string;
};
export type Material = { id: number; course_id: number; title: string; original_name: string | null; source_kind: "manual_text" | "uploaded_text" | "pdf" | "canvas_html" | "lecture_transcript"; status: "ready" | "needs_ocr" | "failed"; is_current: boolean; byte_size: number; processing_error: string | null; origin: "manual" | "canvas"; created_at: string };
export type MaterialPage = { items: Material[]; total: number; ready: number; needs_attention: number; limit: number; offset: number };
export type Passage = { id: number; material_id: number; locator_kind: "paragraph" | "pdf_page"; locator_index: number; text: string };
export type PassagePage = { items: Passage[]; total: number; limit: number; offset: number };
export type ExplanationPart = { title: string; what: string; why: string; example: string; english: string };
export type Concept = { id: number; course_id: number; title: string; summary: string; what_text: string | null; why_text: string | null; example_text: string | null; english_text: string | null; traps_text: string | null; why_matters: string | null; explanation_parts: ExplanationPart[] | null; source_passage_id: number; source_title: string; material_id: number; group_id: number | null; map_order: number | null; locator_kind: string; locator_index: number; source_text: string | null; created_at: string };
export type ConceptPage = { items: Concept[]; total: number; limit: number; offset: number };
export type ConceptGroup = {id: number; position: number; title: string; subtitle: string | null};
export type GraphNode = {id: number; group_id: number | null; map_order: number | null; title: string; summary: string; source_passage_id: number; evidence_level: "E0" | "E1" | "E2" | "E3"; assessment_scope: "unknown" | "in" | "out"; provenance: "student" | "reference_fixture" | "accepted_candidate"};
export type GraphRelation = {id: number; source_id: number; target_id: number; relation_type: string; label: string; provenance: string};
export type GraphRoute = {id: number; position: number; title: string; question: string | null; provenance: string; steps: {id: number; concept_id: number; position: number; guidance: string}[]};
export type Graph = {groups: ConceptGroup[]; nodes: GraphNode[]; relations: GraphRelation[]; routes: GraphRoute[]; truncated: {nodes: boolean; relations: boolean; routes: boolean}};
export type EvidenceRecord = {id: number; course_id: number; passage_id: number; claim_text: string; claim_kind: "rubric" | "instructor_statement" | "source_excerpt" | "reference_analysis" | "student_note"; speaker: string | null; verification: "unverified" | "verified" | "conflicted"; source_note: string | null; material_id: number; material_title: string; locator_kind: string; locator_index: number; source_text: string; source_current: boolean};
export type ProfessorSignal = {id: number; concept_id: number; concept_title: string; evidence_id: number; signal_type: "exam_related" | "lecture_emphasis" | "reading_based" | "reasoning_pattern" | "answer_expectation"; title: string; rationale: string; evidence_level: "E0" | "E1" | "E2" | "E3"; evidence: EvidenceRecord};
export type LensPage = {items: ProfessorSignal[]; counts: Record<"E0" | "E1" | "E2" | "E3", number>; total: number; limit: number; offset: number};
export type CandidateChange = {id: number; course_id: number; passage_id: number; kind: "concept" | "relation" | "signal"; status: "pending" | "accepted" | "rejected"; proposal: Record<string, string | number | null>; accepted_id: number | null; material_id: number; material_title: string; locator_kind: string; locator_index: number; source_text: string; source_current: boolean};
export type CandidatePage = {items: CandidateChange[]; total: number; limit: number; offset: number};
export type InferenceStatus = {cloud_llm_enabled: boolean; codex_cli_found: boolean; claude_cli_found: boolean; inference_verified: boolean};
export type Lecture = {id: number; course_id: number; status: "running" | "paused" | "ended"; mode: "captions_only" | "discussion_support"; origin: "microphone" | "fixture"; provider: "codex_cli" | "claude_cli" | null; permission_confirmed: boolean; started_at: string; paused_at: string | null; paused_total_ms: number; ended_at: string | null; duration_ms: number | null};
export type TranscriptSegment = {id: number; lecture_id: number; sequence: number; start_ms: number; end_ms: number; text: string; speaker: string | null; source_kind: "fixture" | "local_asr"; created_at: string};
export type DiscussionQuestion = {id: number; lecture_id: number; segment_id: number; question_text: string; status: "needs_answer" | "answering" | "answered" | "failed"; answer_en: string | null; explanation_zh: string | null; evidence_status: string | null; error: string | null; pinned: boolean; created_at: string};
export type AudioEvent = {type: "ready"; sample_rate: number; asr_model: string; raw_audio_saved: boolean} | {type: "partial"; text: string; start_ms: number; end_ms: number} | {type: "final"; segment: TranscriptSegment; question: DiscussionQuestion | null} | {type: "flushed"} | {type: "silence"; end_ms: number} | {type: "asr_error" | "session_error" | "audio_error" | "speaker_error"; message: string};
export type EvidencePage = {items: EvidenceRecord[]; total: number; limit: number; offset: number};
export type Attempt = { id: number; course_id: number; concept_id: number; answer_text: string; self_rating: "unsure" | "partial" | "confident"; created_at: string };
export type AttemptPage = { items: Attempt[]; total: number; limit: number; offset: number };
export type StudyTask = { id: number; course_id: number; course_name: string; course_code: string | null; concept_id: number; concept_title: string; created_at: string };
export type TodayTasks = { items: StudyTask[]; completed_recently: StudyTask[]; total: number };
export type CanvasStatus = { configured: boolean; base_url: string | null; real_connection_verified: boolean };
export type CanvasCourse = { id: number; name: string; course_code: string | null };
export type CanvasPreview = { external_course_id: number; modules: { id: number; name: string; position: number; items: { id: number; title: string; type: string; html_url?: string }[] }[] };
export type CanvasSync = {run_id: number; status: string; resource_count: number; ready_count: number; attention_count: number; errors: string[]; scope: string};
export type CanvasResource = {id: number; resource_type: string; title: string; status: string; html_url: string | null; error: string | null; material_id: number | null; modules: string[]};
export type CanvasResourcePage = {items: CanvasResource[]; total: number; limit: number; offset: number};
export type CanvasSummary = {linked: boolean; external_course_id: number | null; last_sync: {status: string; created_at: string; resource_count: number; attention_count: number} | null};
export type CanvasModule = {id: number; title: string; position: number};
export type CanvasModuleItem = {id: number; title: string; item_type: string; position: number; html_url: string | null; locked: boolean; status: string; material_id: number | null};

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    ...options,
    headers: { ...(options?.body instanceof FormData ? {} : { "Content-Type": "application/json" }), ...options?.headers },
  });
  if (!response.ok) {
    const problem = (await response.json().catch(() => null)) as {
      detail?: string;
    } | null;
    throw new Error(problem?.detail || `Request failed (${response.status})`);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export const api = {
  courses: (offset = 0) =>
    request<CoursePage>(`/courses?limit=100&offset=${offset}`),
  course: (id: number) => request<Course>(`/courses/${id}`),
  createCourse: (value: Omit<Course, "id" | "created_at">) =>
    request<Course>("/courses", {
      method: "POST",
      body: JSON.stringify(value),
    }),
  settings: () => request<Preferences>("/settings"),
  saveSettings: (value: Preferences) =>
    request<Preferences>("/settings", {
      method: "PUT",
      body: JSON.stringify(value),
    }),
  checkProvider: (provider: string) =>
    request<ProviderResult>("/settings/providers/test", {
      method: "POST",
      body: JSON.stringify({ provider }),
    }),
  materials: (courseId: number, search = "", status = "", offset = 0) => request<MaterialPage>(`/courses/${courseId}/materials?limit=50&offset=${offset}&search=${encodeURIComponent(search)}${status ? `&status=${status}` : ""}`),
  material: (courseId: number, materialId: number) => request<Material & {passage_count: number}>(`/courses/${courseId}/materials/${materialId}`),
  passages: (courseId: number, materialId: number, offset = 0) => request<PassagePage>(`/courses/${courseId}/materials/${materialId}/passages?limit=20&offset=${offset}`),
  createTextMaterial: (courseId: number, title: string, text: string) => request<Material>(`/courses/${courseId}/materials/text`, {method: "POST", body: JSON.stringify({title, text})}),
  uploadMaterial: (courseId: number, file: File) => { const body = new FormData(); body.append("file", file); return request<Material>(`/courses/${courseId}/materials`, {method: "POST", body}); },
  concepts: (courseId: number, offset = 0) => request<ConceptPage>(`/courses/${courseId}/concepts?limit=50&offset=${offset}`),
  graph: (courseId: number) => request<Graph>(`/courses/${courseId}/graph`),
  lens: (courseId: number, level = "", offset = 0) => request<LensPage>(`/courses/${courseId}/lens?limit=100&offset=${offset}${level ? `&level=${level}` : ""}`),
  createEvidence: (courseId: number, value: {passage_id: number; claim_text: string; claim_kind: EvidenceRecord["claim_kind"]; speaker?: string; source_note?: string}) => request<EvidenceRecord>(`/courses/${courseId}/evidence`, {method:"POST",body:JSON.stringify(value)}),
  evidence: (courseId: number, offset = 0) => request<EvidencePage>(`/courses/${courseId}/evidence?limit=100&offset=${offset}`),
  relationEvidence: (courseId: number, relationId: number) => request<{items: EvidenceRecord[]}>(`/courses/${courseId}/relations/${relationId}/evidence`),
  linkRelationEvidence: (courseId: number, relationId: number, evidenceId: number) => request<EvidenceRecord>(`/courses/${courseId}/relations/${relationId}/evidence`, {method:"POST",body:JSON.stringify({evidence_id:evidenceId})}),
  unlinkRelationEvidence: (courseId: number, relationId: number, evidenceId: number) => request<void>(`/courses/${courseId}/relations/${relationId}/evidence/${evidenceId}`, {method:"DELETE"}),
  updateEvidence: (courseId: number, evidenceId: number, value: {claim_text?: string; claim_kind?: EvidenceRecord["claim_kind"]; speaker?: string | null; source_note?: string | null; verification?: EvidenceRecord["verification"]}) => request<EvidenceRecord>(`/courses/${courseId}/evidence/${evidenceId}`, {method:"PATCH",body:JSON.stringify(value)}),
  createSignal: (courseId: number, value: {concept_id: number; evidence_id: number; signal_type: ProfessorSignal["signal_type"]; title: string; rationale: string; evidence_level: ProfessorSignal["evidence_level"]}) => request<ProfessorSignal>(`/courses/${courseId}/signals`, {method:"POST",body:JSON.stringify(value)}),
  createSignalWithEvidence: (courseId: number, value: {concept_id: number; claim_text: string; claim_kind: EvidenceRecord["claim_kind"]; speaker?: string; source_note?: string; signal_type: ProfessorSignal["signal_type"]; title: string; rationale: string; evidence_level: ProfessorSignal["evidence_level"]}) => request<ProfessorSignal>(`/courses/${courseId}/lens/signals`, {method:"POST",body:JSON.stringify(value)}),
  updateSignal: (courseId: number, signalId: number, value: {signal_type?: ProfessorSignal["signal_type"]; title?: string; rationale?: string; evidence_level?: ProfessorSignal["evidence_level"]}) => request<ProfessorSignal>(`/courses/${courseId}/signals/${signalId}`, {method:"PATCH",body:JSON.stringify(value)}),
  candidates: (courseId: number, status = "pending", offset = 0) => request<CandidatePage>(`/courses/${courseId}/candidates?status=${status}&limit=50&offset=${offset}`),
  inferenceStatus: () => request<InferenceStatus>("/settings/inference"),
  lectures: (courseId: number) => request<{items: Lecture[]; total: number}>(`/courses/${courseId}/lectures`),
  startLecture: (courseId: number, value: {mode: Lecture["mode"]; origin: Lecture["origin"]; provider: Lecture["provider"]; permission_confirmed: boolean}) => request<Lecture>(`/courses/${courseId}/lectures`, {method:"POST",body:JSON.stringify(value)}),
  lecture: (lectureId: number) => request<Lecture>(`/lectures/${lectureId}`),
  pauseLecture: (lectureId: number) => request<Lecture>(`/lectures/${lectureId}/pause`, {method:"POST"}),
  resumeLecture: (lectureId: number) => request<Lecture>(`/lectures/${lectureId}/resume`, {method:"POST"}),
  endLecture: (lectureId: number) => request<Lecture>(`/lectures/${lectureId}/end`, {method:"POST"}),
  transcript: (lectureId: number) => request<{items: TranscriptSegment[]; total: number}>(`/lectures/${lectureId}/segments`),
  reviewTranscriptSegment: (lectureId: number, segmentId: number, value: {concept_id: number; signal_type: ProfessorSignal["signal_type"]; title: string; rationale: string}) => request<CandidateChange>(`/lectures/${lectureId}/segments/${segmentId}/candidate`, {method:"POST", body:JSON.stringify(value)}),
  lectureQuestions: (lectureId: number) => request<{items: DiscussionQuestion[]; total: number}>(`/lectures/${lectureId}/questions`),
  addFixtureSegment: (lectureId: number, value: {sequence: number; start_ms: number; end_ms: number; text: string}) => request<{segment: TranscriptSegment; question: DiscussionQuestion | null}>(`/lectures/${lectureId}/segments`, {method:"POST",body:JSON.stringify(value)}),
  pinQuestion: (lectureId: number, questionId: number, pinned: boolean) => request<DiscussionQuestion>(`/lectures/${lectureId}/questions/${questionId}`, {method:"PATCH",body:JSON.stringify({pinned})}),
  answerQuestion: (lectureId: number, questionId: number) => request<DiscussionQuestion>(`/lectures/${lectureId}/questions/${questionId}/answer`, {method:"POST"}),
  suggestConcepts: (courseId: number, materialId: number, passageId: number, provider: "codex_cli" | "claude_cli") => request<{items: CandidateChange[]; provider: string; source_passage_id: number; review_required: boolean}>(`/courses/${courseId}/materials/${materialId}/passages/${passageId}/suggest-concepts`, {method:"POST",body:JSON.stringify({provider})}),
  createCandidate: (courseId: number, value: {passage_id: number; kind: CandidateChange["kind"]; proposal: Record<string, string | number | null>}) => request<CandidateChange>(`/courses/${courseId}/candidates`, {method:"POST",body:JSON.stringify(value)}),
  updateCandidate: (courseId: number, candidateId: number, proposal: Record<string, string | number | null>) => request<CandidateChange>(`/courses/${courseId}/candidates/${candidateId}`, {method:"PATCH",body:JSON.stringify({proposal})}),
  acceptCandidate: (courseId: number, candidateId: number) => request<CandidateChange>(`/courses/${courseId}/candidates/${candidateId}/accept`, {method:"POST"}),
  rejectCandidate: (courseId: number, candidateId: number) => request<CandidateChange>(`/courses/${courseId}/candidates/${candidateId}/reject`, {method:"POST"}),
  createGroup: (courseId: number, value: {position: number; title: string; subtitle?: string}) => request<ConceptGroup>(`/courses/${courseId}/groups`, {method:"POST",body:JSON.stringify(value)}),
  updateGroup: (courseId: number, groupId: number, value: {position?: number; title?: string; subtitle?: string | null}) => request<ConceptGroup>(`/courses/${courseId}/groups/${groupId}`, {method:"PATCH",body:JSON.stringify(value)}),
  createRelation: (courseId: number, value: {source_id: number; target_id: number; relation_type: string; label: string}) => request<GraphRelation>(`/courses/${courseId}/relations`, {method:"POST",body:JSON.stringify(value)}),
  updateRelation: (courseId: number, relationId: number, value: {relation_type?: string; label?: string}) => request<GraphRelation>(`/courses/${courseId}/relations/${relationId}`, {method:"PATCH",body:JSON.stringify(value)}),
  deleteRelation: (courseId: number, relationId: number) => request<void>(`/courses/${courseId}/relations/${relationId}`, {method:"DELETE"}),
  createRoute: (courseId: number, value: {position: number; title: string; question?: string; steps: {concept_id: number; guidance: string}[]}) => request<GraphRoute>(`/courses/${courseId}/routes`, {method:"POST",body:JSON.stringify(value)}),
  updateRoute: (courseId: number, routeId: number, value: {position?: number; title?: string; question?: string | null; steps?: {concept_id: number; guidance: string}[]}) => request<GraphRoute>(`/courses/${courseId}/routes/${routeId}`, {method:"PATCH",body:JSON.stringify(value)}),
  deleteRoute: (courseId: number, routeId: number) => request<void>(`/courses/${courseId}/routes/${routeId}`, {method:"DELETE"}),
  concept: (courseId: number, conceptId: number) => request<Concept>(`/courses/${courseId}/concepts/${conceptId}`),
  createConcept: (courseId: number, value: {title: string; summary: string; source_passage_id: number}) => request<Concept>(`/courses/${courseId}/concepts`, {method: "POST", body: JSON.stringify(value)}),
  updateConcept: (courseId: number, conceptId: number, value: {title?: string; summary?: string; source_passage_id?: number; group_id?: number | null; map_order?: number | null; what_text?: string | null; why_text?: string | null; example_text?: string | null; english_text?: string | null; traps_text?: string | null; why_matters?: string | null; explanation_parts?: ExplanationPart[] | null}) => request<Concept>(`/courses/${courseId}/concepts/${conceptId}`, {method: "PATCH", body: JSON.stringify(value)}),
  attempts: (courseId: number, conceptId: number) => request<AttemptPage>(`/courses/${courseId}/attempts?concept_id=${conceptId}`),
  createAttempt: (courseId: number, value: {concept_id: number; answer_text: string; self_rating: Attempt["self_rating"]}) => request<Attempt>(`/courses/${courseId}/attempts`, {method: "POST", body: JSON.stringify(value)}),
  today: () => request<TodayTasks>("/today"),
  canvasStatus: () => request<CanvasStatus>("/canvas/status"),
  canvasTest: () => request<{connected: boolean; accessible_course_count: number; scope: string; items: CanvasCourse[]}>("/canvas/test", {method: "POST"}),
  canvasCourses: () => request<{items: CanvasCourse[]}>("/canvas/courses"),
  canvasPreview: (externalId: number) => request<CanvasPreview>(`/canvas/courses/${externalId}/preview`),
  canvasImport: (externalId: number) => request<{course_id: number; created: boolean}>(`/canvas/courses/${externalId}/import`, {method: "POST"}),
  canvasSync: (courseId: number) => request<CanvasSync>(`/canvas/courses/${courseId}/sync`, {method: "POST"}),
  canvasRetry: (courseId: number, runId: number) => request<CanvasSync>(`/canvas/courses/${courseId}/sync/${runId}/retry`, {method: "POST"}),
  canvasResources: (courseId: number, offset = 0, limit = 50) => request<CanvasResourcePage>(`/canvas/courses/${courseId}/resources?limit=${limit}&offset=${offset}`),
  canvasSummary: (courseId: number) => request<CanvasSummary>(`/canvas/courses/${courseId}/summary`),
  canvasModules: (courseId: number, offset = 0) => request<{items: CanvasModule[]; total: number}>(`/canvas/courses/${courseId}/modules?limit=50&offset=${offset}`),
  canvasModuleItems: (courseId: number, moduleId: number, offset = 0) => request<{items: CanvasModuleItem[]; total: number}>(`/canvas/courses/${courseId}/modules/${moduleId}/items?limit=100&offset=${offset}`),
};
