import type {
  DocumentRecord,
  HealthResponse,
  HistoryRecord,
  HumanRun,
  IngestionJob,
  RAGResponse,
} from "../types/api";

const API_PREFIX = "/api/v1";

export type SessionUser = {
  id: string;
  email: string;
  full_name: string;
  role: "administrator" | "teacher" | "staff";
};

export type ManagedUser = SessionUser & {
  is_active: boolean;
  invitation_status: string;
  created_at: string;
};

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData) && options.body !== undefined) {
    headers.set("Content-Type", "application/json");
  }
  let response: Response;
  try {
    response = await fetch(API_PREFIX + path, {
      ...options,
      headers,
      credentials: "include",
    });
  } catch {
    throw new Error("Unable to connect to SchoolAssist. Check that the service is running and try again.");
  }
  if (!response.ok) {
    let message = "Request could not be completed (HTTP " + response.status + ").";
    try {
      const body: unknown = await response.json();
      if (body && typeof body === "object" && "detail" in body) {
        const detail = body.detail;
        if (typeof detail === "string") message = detail;
      }
    } catch {
      // Keep the safe HTTP status message.
    }
    throw new Error(message);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export const api = {
  bootstrapStatus: (): Promise<{ administrator_exists: boolean }> =>
    request<{ administrator_exists: boolean }>("/auth/bootstrap-status"),
  me: (): Promise<SessionUser> => request<SessionUser>("/auth/me"),
  login: (email: string, password: string): Promise<SessionUser> =>
    request<SessionUser>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  logout: (): Promise<void> => request<void>("/auth/logout", { method: "POST" }),
  setupPassword: (token: string, password: string): Promise<SessionUser> =>
    request<SessionUser>("/auth/setup-password", {
      method: "POST",
      body: JSON.stringify({ token, password }),
    }),
  users: (): Promise<ManagedUser[]> => request<ManagedUser[]>("/auth/users"),
  createUser: (payload: { email: string; full_name: string; role: "teacher" | "staff" }): Promise<ManagedUser> =>
    request<ManagedUser>("/auth/users", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateUser: (
    id: string,
    payload: { role?: "administrator" | "teacher" | "staff"; is_active?: boolean },
  ): Promise<ManagedUser> =>
    request<ManagedUser>("/auth/users/" + encodeURIComponent(id), {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  resendInvitation: (id: string): Promise<ManagedUser> =>
    request<ManagedUser>("/auth/users/" + encodeURIComponent(id) + "/resend-invitation", {
      method: "POST",
    }),
  health: async (): Promise<HealthResponse> => {
    let response: Response;
    try {
      response = await fetch("/health");
    } catch {
      throw new Error("Unable to connect to the SchoolAssist service.");
    }
    if (!response.ok) throw new Error("Health check failed (HTTP " + response.status + ").");
    return response.json() as Promise<HealthResponse>;
  },
  ask: (question: string, mode: "rag" | "agentic"): Promise<RAGResponse> =>
    request<RAGResponse>(mode === "rag" ? "/ask" : "/agentic/ask", {
      method: "POST",
      body: JSON.stringify({ question }),
    }),
  documents: (limit = 100, offset = 0): Promise<DocumentRecord[]> =>
    request<DocumentRecord[]>("/documents?limit=" + limit + "&offset=" + offset),
  uploadDocument: (file: File): Promise<DocumentRecord> => {
    const body = new FormData();
    body.append("file", file);
    return request<DocumentRecord>("/documents", { method: "POST", body });
  },
  deleteDocument: (id: string): Promise<void> =>
    request<void>("/documents/" + encodeURIComponent(id), { method: "DELETE" }),
  documentJobs: (id: string): Promise<IngestionJob[]> =>
    request<IngestionJob[]>("/documents/" + encodeURIComponent(id) + "/jobs"),
  history: (limit = 100, offset = 0): Promise<HistoryRecord[]> =>
    request<HistoryRecord[]>("/history?limit=" + limit + "&offset=" + offset),
  humanRuns: (): Promise<HumanRun[]> => request<HumanRun[]>("/agentic/runs"),
  startHumanRun: (question: string): Promise<HumanRun> =>
    request<HumanRun>("/agentic/runs", {
      method: "POST",
      body: JSON.stringify({ question }),
    }),
  getHumanRun: (id: string): Promise<HumanRun> =>
    request<HumanRun>("/agentic/runs/" + encodeURIComponent(id)),
  clarifyHumanRun: (id: string, clarification: string): Promise<HumanRun> =>
    request<HumanRun>("/agentic/runs/" + encodeURIComponent(id) + "/clarification", {
      method: "POST",
      body: JSON.stringify({ clarification }),
    }),
  reviewHumanRun: (
    id: string,
    decision: "acknowledge" | "reject" | "escalate",
    notes: string,
  ): Promise<HumanRun> =>
    request<HumanRun>("/agentic/runs/" + encodeURIComponent(id) + "/review", {
      method: "POST",
      body: JSON.stringify({ decision, notes: notes.trim() || null }),
    }),
};
