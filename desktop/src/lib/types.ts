export type SessionStatus = "draft" | "active" | "completed";
export type CandidateStatus = "pending" | "pitching" | "evaluated";

export interface Session {
  id: number;
  title: string;
  access_code: string;
  status: SessionStatus;
  created_at: string;
  updated_at: string;
}

export interface Criteria {
  id: number;
  session_id: number;
  name: string;
  description: string | null;
  max_points: number;
  weight: number;
}

export interface Candidate {
  id: number;
  session_id: number;
  name: string;
  project_name: string;
  pitch_order: number;
  status: CandidateStatus;
}

export interface CandidateResult {
  candidate_id: number;
  candidate_name: string;
  project_name: string;
  weighted_score: number;
  jury_count: number;
  feedback: string[];
}

export interface SessionResults {
  session_id: number;
  results: CandidateResult[];
}

/** Payload sent by a jury member or the president to score one candidate. Scores map criteria id to awarded points. */
export interface EvaluationCreate {
  candidate_id: number;
  jury_name: string;
  scores: Record<number, number>;
  feedback: string | null;
}

/** Evaluation as returned by the backend after submission. */
export interface EvaluationResponse {
  id: number;
  candidate_id: number;
  jury_name: string;
  scores: Record<number, number>;
  total_score: number;
  feedback: string | null;
  submitted_at: string;
}

export interface Transcription {
  id: number;
  candidate_id: number;
  raw_transcript: string;
  ai_summary: string | null;
  key_strengths: string[];
  key_weaknesses: string[];
  suggested_questions: string[];
  created_at: string;
}

export type TimerEventType = "TIMER_START" | "TIMER_PAUSE" | "TIMER_RESET" | "TIMER_TICK";

export type WsEventType =
  | "SESSION_STATE_CHANGED"
  | "CANDIDATE_ACTIVE"
  | TimerEventType
  | "TRANSCRIPTION_CHUNK"
  | "AI_INSIGHT"
  | "EVALUATION_SUBMITTED";

export interface WsMessage {
  type: WsEventType;
  session_id: number;
  payload: Record<string, unknown>;
  sent_at: string;
}

/** Server-authoritative pitch timer snapshot, broadcast on every timer event. */
export interface TimerSnapshot {
  candidate_id: number | null;
  duration_seconds: number;
  elapsed_seconds: number;
  remaining_seconds: number;
  is_running: boolean;
  started_at: string | null;
  expired: boolean;
}

export interface TranscriptionChunkPayload {
  candidate_id: number;
  text: string;
  is_final: boolean;
}

export interface AiInsightPayload {
  candidate_id: number;
  executive_summary: string;
  key_strengths: string[];
  key_weaknesses: string[];
  suggested_questions: string[];
}

export interface CandidateActivePayload {
  candidate_id: number;
  name: string;
  project_name: string;
  pitch_order: number;
}
