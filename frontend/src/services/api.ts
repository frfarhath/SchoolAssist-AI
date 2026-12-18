import type {
  DocumentRecord,
  HealthResponse,
  HistoryRecord,
  HumanRun,
  RAGResponse
} from "../types/api";

const API_PREFIX = "/api/v1";

export type AuthTokens = {
  apiAdmin: string;
  hitlAccess: string;
  hitlAdmin: string;
};

type RequestOptions = RequestInit & {
  auth?: "apiAdmin" | "hitl" | "review" | "none";
  tokens?: AuthTokens;
};

async function request<T>(
  path: string,
  options: RequestOptions = {}
): Promise<T> {
  const { auth = "none", tokens, headers: suppliedHeaders, ...init } = options;

  const headers = new Headers(suppliedHeaders);

  if (!(init.body instanceof FormData) && init.body !== undefined) {
    headers.set("Content-Type", "application/json");
  }

  if (auth === "apiAdmin") {
    if (tokens?.apiAdmin) {
      headers.set("X-API-Admin-Token", tokens.apiAdmin);
    }
  }

  if (auth === "hitl" || auth === "review") {
    if (tokens?.hitlAccess) {
      headers.set("X-Access-Token", tokens.hitlAccess);
    }
  }

  if (auth === "review" && tokens?.hitlAdmin) {
    headers.set("X-Admin-Token", tokens.hitlAdmin);
  }

  const response = await fetch(`${API_PREFIX}${path}`, {
    ...init,
    headers
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;

    try {
      const body = await response.json();
      const detail = body.detail;

      if (typeof detail === "string") {
        message = detail;
      } else if (detail && typeof detail === "object") {
        message = JSON.stringify(detail);
      }
    } catch {
      // Preserve the HTTP status message when the response is not JSON.
    }

    throw new Error(message);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

export const api = {
  health: async (): Promise<HealthResponse> => {
    const response = await fetch("/health");

    if (!response.ok) {
      throw new Error(`Health check failed (${response.status})`);
    }

    return response.json();
  },

  ask: (
    question: string,
    mode: "rag" | "agentic"
  ): Promise<RAGResponse> =>
    request<RAGResponse>(
      mode === "rag" ? "/ask" : "/agentic/ask",
      {
        method: "POST",
        body: JSON.stringify({ question })
      }
    ),

  documents: (tokens: AuthTokens): Promise<DocumentRecord[]> =>
    request<DocumentRecord[]>("/documents?limit=100&offset=0", {
      auth: "apiAdmin",
      tokens
    }),

  uploadDocument: (
    file: File,
    tokens: AuthTokens
  ): Promise<DocumentRecord> => {
    const body = new FormData();
    body.append("file", file);

    return request<DocumentRecord>("/documents", {
      method: "POST",
      body,
      auth: "apiAdmin",
      tokens
    });
  },

  deleteDocument: (
    id: string,
    tokens: AuthTokens
  ): Promise<void> =>
    request<void>(`/documents/${encodeURIComponent(id)}`, {
      method: "DELETE",
      auth: "apiAdmin",
      tokens
    }),

  documentJobs: (
    id: string,
    tokens: AuthTokens
  ): Promise<unknown[]> =>
    request<unknown[]>(
      `/documents/${encodeURIComponent(id)}/jobs`,
      { auth: "apiAdmin", tokens }
    ),

  history: (tokens: AuthTokens): Promise<HistoryRecord[]> =>
    request<HistoryRecord[]>("/history?limit=100&offset=0", {
      auth: "apiAdmin",
      tokens
    }),

  startHumanRun: (
    question: string,
    tokens: AuthTokens
  ): Promise<HumanRun> =>
    request<HumanRun>("/agentic/runs", {
      method: "POST",
      body: JSON.stringify({ question }),
      auth: "hitl",
      tokens
    }),

  getHumanRun: (
    id: string,
    tokens: AuthTokens
  ): Promise<HumanRun> =>
    request<HumanRun>(`/agentic/runs/${encodeURIComponent(id)}`, {
      auth: "hitl",
      tokens
    }),

  clarifyHumanRun: (
    id: string,
    clarification: string,
    tokens: AuthTokens
  ): Promise<HumanRun> =>
    request<HumanRun>(
      `/agentic/runs/${encodeURIComponent(id)}/clarification`,
      {
        method: "POST",
        body: JSON.stringify({ clarification }),
        auth: "hitl",
        tokens
      }
    ),

  reviewHumanRun: (
    id: string,
    decision: "acknowledge" | "reject" | "escalate",
    notes: string,
    tokens: AuthTokens
  ): Promise<HumanRun> =>
    request<HumanRun>(
      `/agentic/runs/${encodeURIComponent(id)}/review`,
      {
        method: "POST",
        body: JSON.stringify({
          decision,
          notes: notes.trim() || null
        }),
        auth: "review",
        tokens
      }
    )
};
