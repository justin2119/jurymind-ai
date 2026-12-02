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

export type WsEventType =
  | "SESSION_STATE_CHANGED"
  | "CANDIDATE_ACTIVE"
  | "TIMER_TICK"
  | "TRANSCRIPTION_CHUNK"
  | "AI_INSIGHT"
  | "EVALUATION_SUBMITTED";

export interface WsMessage {
  type: WsEventType;
  session_id: number;
  payload: Record<string, unknown>;
  sent_at: string;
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
