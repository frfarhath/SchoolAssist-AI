export type RAGCitation = { chunk_id: string; document_id: string; page_number: number | null; title: string | null; source_file: string | null };
export type RAGResponse = {
  answer: string; citations: RAGCitation[]; insufficient_evidence: boolean; escalation_required: boolean;
  escalation_reason: string | null; retrieved_count: number; model: string; intent?: string;
  search_query?: string; retrieval_attempts?: number; evidence_confidence?: number; workflow_steps?: string[];
};
export type DocumentRecord = {
  id: string; filename: string; file_format: string; content_hash: string; file_size_bytes: number;
  title: string | null; author: string | null; subject: string | null; page_count: number | null;
  document_version: string | null; status: string; error_message: string | null; created_at: string; updated_at: string;
};
export type IngestionJob = { id: string; document_id: string; status: string; chunks_indexed: number; errors: unknown[]; warnings: unknown[]; created_at: string };
export type HistoryRecord = { id: string; question: string; answer: Record<string, unknown>; mode: "rag" | "agentic"; created_at: string };
export type HumanRun = {
  run_id: string; status: "running" | "pending_clarification" | "pending_admin_review" | "completed";
  question: string; pending_action: Record<string, unknown> | null; response: Record<string, unknown> | null; review_decision: Record<string, unknown> | null;
};
export type HealthResponse = { status: string; application: string; environment: string };
