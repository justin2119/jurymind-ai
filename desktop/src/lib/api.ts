import type {
  Candidate,
  CandidateStatus,
  Criteria,
  EvaluationCreate,
  EvaluationResponse,
  Session,
  SessionResults,
  Transcription,
} from "./types";

const BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export function wsUrlForSession(sessionId: number): string {
  const url = new URL(BASE_URL);
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  url.pathname = `/ws/session/${sessionId}`;
  url.search = "";
  return url.toString();
}

/** Direct link to the session results export (CSV or JSON). */
export function exportUrl(sessionId: number, format: "csv" | "json"): string {
  return `${BASE_URL}/api/sessions/${sessionId}/export/${format}`;
}

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/** Builds an ApiError from a failed response, using the backend `detail` field when present. */
async function toApiError(response: Response): Promise<ApiError> {
  let detail = response.statusText;
  try {
    const body = (await response.json()) as { detail?: unknown };
    if (typeof body.detail === "string") detail = body.detail;
  } catch {
    // keep statusText
  }
  return new ApiError(response.status, detail);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });
  if (!response.ok) throw await toApiError(response);
  return (await response.json()) as T;
}

const json = (body: unknown): RequestInit => ({ method: "POST", body: JSON.stringify(body) });

export const api = {
  listSessions: () => request<Session[]>("/api/sessions"),
  createSession: (title: string) => request<Session>("/api/sessions", json({ title })),
  /** Deletes a session and all its data. The backend answers 204 with no body. */
  deleteSession: async (id: number): Promise<void> => {
    const response = await fetch(`${BASE_URL}/api/sessions/${id}`, { method: "DELETE" });
    if (!response.ok) throw await toApiError(response);
  },
  activateSession: (id: number) => request<Session>(`/api/sessions/${id}/activate`, { method: "POST" }),
  listCriteria: (sessionId: number) => request<Criteria[]>(`/api/sessions/${sessionId}/criteria`),
  addCriteria: (
    sessionId: number,
    body: { name: string; description: string | null; max_points: number; weight: number },
  ) => request<Criteria>(`/api/sessions/${sessionId}/criteria`, json(body)),
  listCandidates: (sessionId: number) =>
    request<Candidate[]>(`/api/candidates?session_id=${sessionId}`),
  createCandidate: (body: { session_id: number; name: string; project_name: string }) =>
    request<Candidate>("/api/candidates", json(body)),
  updateCandidateStatus: (id: number, status: CandidateStatus) =>
    request<Candidate>(`/api/candidates/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),
  /** Submits or replaces one jury member's scores and feedback for a candidate (POST /api/evaluations). */
  submitEvaluation: (data: EvaluationCreate) =>
    request<EvaluationResponse>("/api/evaluations", json(data)),
  getResults: (sessionId: number) => request<SessionResults>(`/api/evaluations/results/${sessionId}`),
  getTranscription: (candidateId: number) =>
    request<Transcription>(`/api/transcriptions/${candidateId}`),
  analyzeCandidate: (candidateId: number) =>
    request<Transcription>(`/api/transcriptions/${candidateId}/analyze`, { method: "POST" }),
  /**
   * Uploads one recorded audio segment as multipart/form-data for live transcription.
   * No Content-Type is set: the browser adds the multipart boundary itself.
   */
  uploadAudioSegment: async (candidateId: number, blob: Blob, filename: string): Promise<Transcription> => {
    const form = new FormData();
    form.append("candidate_id", String(candidateId));
    form.append("file", blob, filename);
    const response = await fetch(`${BASE_URL}/api/transcriptions/audio`, { method: "POST", body: form });
    if (!response.ok) throw await toApiError(response);
    return (await response.json()) as Transcription;
  },
};
