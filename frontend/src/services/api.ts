import type { DocumentRecord, HealthResponse, HistoryRecord, HumanRun, IngestionJob, RAGResponse } from "../types/api";
const API_PREFIX = "/api/v1";
export type AuthTokens = { apiAdmin: string; hitlAccess: string; hitlAdmin: string };
export type SessionUser = { id: string; email: string; full_name: string; role: "administrator" | "teacher" | "staff" };
export type ManagedUser = SessionUser & { is_active: boolean; invitation_status: string; created_at: string };
type RequestOptions = RequestInit & { auth?: "apiAdmin" | "hitl" | "review" | "none"; tokens?: AuthTokens };
async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { auth = "none", tokens, headers: suppliedHeaders, ...init } = options;
  const headers = new Headers(suppliedHeaders);
  if (!(init.body instanceof FormData) && init.body !== undefined) headers.set("Content-Type", "application/json");
  if (auth === "apiAdmin" && tokens?.apiAdmin) headers.set("X-API-Admin-Token", tokens.apiAdmin);
  if ((auth === "hitl" || auth === "review") && tokens?.hitlAccess) headers.set("X-Access-Token", tokens.hitlAccess);
  if (auth === "review" && tokens?.hitlAdmin) headers.set("X-Admin-Token", tokens.hitlAdmin);
  let response: Response;
  try { response = await fetch(API_PREFIX + path, { ...init, headers, credentials: "include" }); }
  catch { throw new Error("Unable to connect to SchoolAssist. Check that the service is running and try again."); }
  if (!response.ok) {
    let message = "Request could not be completed (HTTP " + response.status + ").";
    try { const body: unknown = await response.json(); if (body && typeof body === "object" && "detail" in body && typeof body.detail === "string") message = body.detail; }
    catch { /* keep safe status message */ }
    throw new Error(message);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}
export const api = {
  bootstrapStatus: (): Promise<{ administrator_exists: boolean }> => request<{ administrator_exists: boolean }>("/auth/bootstrap-status"),
  me: (): Promise<SessionUser> => request<SessionUser>("/auth/me"),
  login: (email: string, password: string): Promise<SessionUser> => request<SessionUser>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  logout: (): Promise<void> => request<void>("/auth/logout", { method: "POST" }),
  setupPassword: (token: string, password: string): Promise<SessionUser> => request<SessionUser>("/auth/setup-password", { method: "POST", body: JSON.stringify({ token, password }) }),
  users: (): Promise<ManagedUser[]> => request<ManagedUser[]>("/auth/users"),
  createUser: (payload: { email: string; full_name: string; role: "teacher" | "staff" }): Promise<ManagedUser> => request<ManagedUser>("/auth/users", { method: "POST", body: JSON.stringify(payload) }),
  updateUser: (id: string, payload: { role?: "administrator" | "teacher" | "staff"; is_active?: boolean }): Promise<ManagedUser> => request<ManagedUser>("/auth/users/" + encodeURIComponent(id), { method: "PATCH", body: JSON.stringify(payload) }),
  resendInvitation: (id: string): Promise<ManagedUser> => request<ManagedUser>("/auth/users/" + encodeURIComponent(id) + "/resend-invitation", { method: "POST" }),
  health: async (): Promise<HealthResponse> => {
    let response: Response;
    try { response = await fetch("/health"); } catch { throw new Error("Unable to connect to the SchoolAssist service."); }
    if (!response.ok) throw new Error("Health check failed (HTTP " + response.status + ").");
    return response.json() as Promise<HealthResponse>;
  },
  ask: (question: string, mode: "rag" | "agentic"): Promise<RAGResponse> => request<RAGResponse>(mode === "rag" ? "/ask" : "/agentic/ask", { method: "POST", body: JSON.stringify({ question }) }),
  documents: (tokens: AuthTokens, limit = 100, offset = 0): Promise<DocumentRecord[]> => request<DocumentRecord[]>("/documents?limit=" + limit + "&offset=" + offset, { auth: "apiAdmin", tokens }),
  uploadDocument: (file: File, tokens: AuthTokens): Promise<DocumentRecord> => { const body = new FormData(); body.append("file", file); return request<DocumentRecord>("/documents", { method: "POST", body, auth: "apiAdmin", tokens }); },
  deleteDocument: (id: string, tokens: AuthTokens): Promise<void> => request<void>("/documents/" + encodeURIComponent(id), { method: "DELETE", auth: "apiAdmin", tokens }),
  documentJobs: (id: string, tokens: AuthTokens): Promise<IngestionJob[]> => request<IngestionJob[]>("/documents/" + encodeURIComponent(id) + "/jobs", { auth: "apiAdmin", tokens }),
  history: (tokens: AuthTokens, limit = 100, offset = 0): Promise<HistoryRecord[]> => request<HistoryRecord[]>("/history?limit=" + limit + "&offset=" + offset, { auth: "apiAdmin", tokens }),
  startHumanRun: (question: string, tokens: AuthTokens): Promise<HumanRun> => request<HumanRun>("/agentic/runs", { method: "POST", body: JSON.stringify({ question }), auth: "hitl", tokens }),
  getHumanRun: (id: string, tokens: AuthTokens): Promise<HumanRun> => request<HumanRun>("/agentic/runs/" + encodeURIComponent(id), { auth: "hitl", tokens }),
  clarifyHumanRun: (id: string, clarification: string, tokens: AuthTokens): Promise<HumanRun> => request<HumanRun>("/agentic/runs/" + encodeURIComponent(id) + "/clarification", { method: "POST", body: JSON.stringify({ clarification }), auth: "hitl", tokens }),
  reviewHumanRun: (id: string, decision: "acknowledge" | "reject" | "escalate", notes: string, tokens: AuthTokens): Promise<HumanRun> => request<HumanRun>("/agentic/runs/" + encodeURIComponent(id) + "/review", { method: "POST", body: JSON.stringify({ decision, notes: notes.trim() || null }), auth: "review", tokens })
};
