// frontend/src/services/api.ts
import type { DocumentRecord, HealthResponse, HistoryRecord, HumanRun, IngestionJob, RAGResponse, ConversationDetail, ConversationSummary, AssistanceDetail, AssistanceSummary } from "../types/api";

const API_PREFIX = "/api/v1";
export type SessionUser = { id: string; email: string; full_name: string; role: "administrator" | "teacher" | "staff" };
export type ManagedUser = SessionUser & { is_active: boolean; invitation_status: string; created_at: string };

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData) && options.body !== undefined) headers.set("Content-Type", "application/json");
  let response: Response;
  try {
    response = await fetch(API_PREFIX + path, { ...options, headers, credentials: "include" });
  } catch {
    throw new Error("Unable to connect to SchoolAssist. Check that the server is running and try again.");
  }
  if (!response.ok) {
    let message = "Request could not be completed (HTTP " + response.status + ").";
    try {
      const body: unknown = await response.json();
      if (body && typeof body === "object" && "detail" in body && typeof body.detail === "string") message = body.detail;
    } catch { /* Keep the safe HTTP status message. */ }
    throw new Error(message);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export const api = {
  bootstrapStatus: (): Promise<{ administrator_exists: boolean }> => request("/auth/bootstrap-status"),
  me: (): Promise<SessionUser> => request("/auth/me"),
  login: (email: string, password: string): Promise<SessionUser> => request("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  logout: (): Promise<void> => request("/auth/logout", { method: "POST" }),
  setupPassword: (token: string, password: string): Promise<SessionUser> => request("/auth/setup-password", { method: "POST", body: JSON.stringify({ token, password }) }),
  users: (): Promise<ManagedUser[]> => request("/auth/users"),
  createUser: (payload: { email: string; full_name: string; role: "teacher" | "staff" }): Promise<ManagedUser> => request("/auth/users", { method: "POST", body: JSON.stringify(payload) }),
  updateUser: (id: string, payload: { role?: "administrator" | "teacher" | "staff"; is_active?: boolean }): Promise<ManagedUser> => request("/auth/users/" + encodeURIComponent(id), { method: "PATCH", body: JSON.stringify(payload) }),
  resendInvitation: (id: string): Promise<ManagedUser> => request("/auth/users/" + encodeURIComponent(id) + "/resend-invitation", { method: "POST" }),
  health: async (): Promise<HealthResponse> => {
    let response: Response;
    try { response = await fetch("/health"); } catch { throw new Error("Unable to connect to the SchoolAssist service."); }
    if (!response.ok) throw new Error("Health check failed (HTTP " + response.status + ").");
    return response.json() as Promise<HealthResponse>;
  },
  ask: (question: string, mode: "rag" | "agentic"): Promise<RAGResponse> => request(mode === "rag" ? "/ask" : "/agentic/ask", { method: "POST", body: JSON.stringify({ question }) }),
  documents: (limit = 100, offset = 0): Promise<DocumentRecord[]> => request("/documents?limit=" + limit + "&offset=" + offset),
  uploadDocument: (file: File): Promise<DocumentRecord> => { const body = new FormData(); body.append("file", file); return request("/documents", { method: "POST", body }); },
  deleteDocument: (id: string): Promise<void> => request("/documents/" + encodeURIComponent(id), { method: "DELETE" }),
  documentJobs: (id: string): Promise<IngestionJob[]> => request("/documents/" + encodeURIComponent(id) + "/jobs"),
  history: (limit = 100, offset = 0): Promise<HistoryRecord[]> => request("/history?limit=" + limit + "&offset=" + offset),
  humanRuns: (): Promise<HumanRun[]> => request("/agentic/runs"),
  startHumanRun: (question: string): Promise<HumanRun> => request("/agentic/runs", { method: "POST", body: JSON.stringify({ question }) }),
  getHumanRun: (id: string): Promise<HumanRun> => request("/agentic/runs/" + encodeURIComponent(id)),
  clarifyHumanRun: (id: string, clarification: string): Promise<HumanRun> => request("/agentic/runs/" + encodeURIComponent(id) + "/clarification", { method: "POST", body: JSON.stringify({ clarification }) }),
  reviewHumanRun: (id: string, decision: "acknowledge" | "reject" | "escalate", notes: string): Promise<HumanRun> => request("/agentic/runs/" + encodeURIComponent(id) + "/review", { method: "POST", body: JSON.stringify({ decision, notes: notes.trim() || null }) }),
  conversations: (): Promise<ConversationSummary[]> => request("/conversations"),
  createConversation: (title?: string): Promise<ConversationSummary> => request("/conversations", { method: "POST", body: JSON.stringify({ title }) }),
  conversation: (id: string): Promise<ConversationDetail> => request("/conversations/" + encodeURIComponent(id)),
  sendConversationMessage: (id: string, content: string): Promise<ConversationDetail> => request("/conversations/" + encodeURIComponent(id) + "/messages", { method: "POST", body: JSON.stringify({ content }) }),
  assistanceRequests: (): Promise<AssistanceSummary[]> => request("/assistance"),
  assistanceRequest: (id: string): Promise<AssistanceDetail> => request("/assistance/" + encodeURIComponent(id)),
  assignAssistance: (id: string, assigned_to_id: string): Promise<AssistanceSummary> => request("/assistance/" + encodeURIComponent(id) + "/assign", { method: "POST", body: JSON.stringify({ assigned_to_id }) }),
  replyAssistance: (id: string, content: string): Promise<AssistanceDetail> => request("/assistance/" + encodeURIComponent(id) + "/reply", { method: "POST", body: JSON.stringify({ content }) }),
};
