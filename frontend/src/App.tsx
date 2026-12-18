import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertCircle,
  ArrowUpRight,
  BookOpen,
  Bot,
  Check,
  CheckCircle2,
  ChevronRight,
  Clock3,
  FileText,
  Files,
  History,
  LayoutDashboard,
  LoaderCircle,
  LockKeyhole,
  Menu,
  MessageSquare,
  Plus,
  RefreshCw,
  Search,
  Send,
  Settings,
  ShieldCheck,
  Sparkles,
  Trash2,
  Upload,
  X
} from "lucide-react";

import { api, type AuthTokens } from "./services/api";
import type {
  DocumentRecord,
  HealthResponse,
  HistoryRecord,
  HumanRun,
  RAGResponse
} from "./types/api";

type Page =
  | "overview"
  | "assistant"
  | "documents"
  | "review"
  | "history"
  | "settings";

const EMPTY_TOKENS: AuthTokens = {
  apiAdmin: "",
  hitlAccess: "",
  hitlAdmin: ""
};

const NAVIGATION: {
  id: Page;
  label: string;
  icon: typeof LayoutDashboard;
  section: string;
}[] = [
  { id: "overview", label: "Overview", icon: LayoutDashboard, section: "Workspace" },
  { id: "assistant", label: "AI Assistant", icon: MessageSquare, section: "Workspace" },
  { id: "documents", label: "Knowledge Base", icon: Files, section: "Knowledge" },
  { id: "review", label: "Human Review", icon: ShieldCheck, section: "Knowledge" },
  { id: "history", label: "Query History", icon: History, section: "Knowledge" },
  { id: "settings", label: "Settings", icon: Settings, section: "System" }
];

function formatDate(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleString([], {
        dateStyle: "medium",
        timeStyle: "short"
      });
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function getError(error: unknown): string {
  return error instanceof Error ? error.message : "An unexpected error occurred.";
}

function getNestedAnswer(value: Record<string, unknown> | null): string {
  if (!value) return "";

  if (typeof value.answer === "string") return value.answer;

  if (typeof value.response === "object" && value.response !== null) {
    const nested = value.response as Record<string, unknown>;
    if (typeof nested.answer === "string") return nested.answer;
  }

  return "";
}

function StatusPill({ status }: { status: string }) {
  const normalized = status.toLowerCase().replaceAll("_", " ");

  let kind = "neutral";
  if (["indexed", "completed", "success"].includes(status)) kind = "success";
  if (["failed", "deletion failed"].includes(normalized)) kind = "danger";
  if (
    ["processing", "running", "pending clarification", "pending admin review", "deleting"].includes(normalized)
  ) kind = "warning";

  return <span className={`status-pill ${kind}`}>{normalized}</span>;
}

function App() {
  const [page, setPage] = useState<Page>("overview");
  const [mobileNav, setMobileNav] = useState(false);
  const [tokens, setTokens] = useState<AuthTokens>(EMPTY_TOKENS);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState("");

  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [history, setHistory] = useState<HistoryRecord[]>([]);
  const [loadingDocuments, setLoadingDocuments] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [dataError, setDataError] = useState("");

  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<RAGResponse | null>(null);
  const [answerMode, setAnswerMode] = useState<"rag" | "agentic">("agentic");
  const [asking, setAsking] = useState(false);
  const [assistantError, setAssistantError] = useState("");

  const [uploading, setUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState("");
  const [documentSearch, setDocumentSearch] = useState("");

  const [humanQuestion, setHumanQuestion] = useState("");
  const [humanRunId, setHumanRunId] = useState("");
  const [humanRun, setHumanRun] = useState<HumanRun | null>(null);
  const [clarification, setClarification] = useState("");
  const [reviewNotes, setReviewNotes] = useState("");
  const [reviewDecision, setReviewDecision] = useState<
    "acknowledge" | "reject" | "escalate"
  >("acknowledge");
  const [humanLoading, setHumanLoading] = useState(false);
  const [humanError, setHumanError] = useState("");
  const [humanMessage, setHumanMessage] = useState("");

  const [historySearch, setHistorySearch] = useState("");

  const refreshHealth = useCallback(async () => {
    try {
      const result = await api.health();
      setHealth(result);
      setHealthError("");
    } catch (error) {
      setHealth(null);
      setHealthError(getError(error));
    }
  }, []);

  const refreshDocuments = useCallback(async () => {
    if (!tokens.apiAdmin) {
      setDocuments([]);
      return;
    }

    setLoadingDocuments(true);
    setDataError("");

    try {
      setDocuments(await api.documents(tokens));
    } catch (error) {
      setDataError(getError(error));
    } finally {
      setLoadingDocuments(false);
    }
  }, [tokens]);

  const refreshHistory = useCallback(async () => {
    if (!tokens.apiAdmin) {
      setHistory([]);
      return;
    }

    setLoadingHistory(true);
    setDataError("");

    try {
      setHistory(await api.history(tokens));
    } catch (error) {
      setDataError(getError(error));
    } finally {
      setLoadingHistory(false);
    }
  }, [tokens]);

  useEffect(() => {
    void refreshHealth();
  }, [refreshHealth]);

  useEffect(() => {
    if (tokens.apiAdmin) {
      void refreshDocuments();
      void refreshHistory();
    } else {
      setDocuments([]);
      setHistory([]);
    }
  }, [tokens.apiAdmin, refreshDocuments, refreshHistory]);

  const navigate = (next: Page) => {
    setPage(next);
    setMobileNav(false);
  };

  const submitQuestion = async () => {
    const trimmed = question.trim();
    if (trimmed.length < 3) return;

    setAsking(true);
    setAssistantError("");
    setAnswer(null);

    try {
      const result = await api.ask(trimmed, answerMode);
      setAnswer(result);
      if (tokens.apiAdmin) {
        void refreshHistory();
      }
    } catch (error) {
      setAssistantError(getError(error));
    } finally {
      setAsking(false);
    }
  };

  const uploadFile = async (file?: File) => {
    if (!file) return;

    if (!tokens.apiAdmin) {
      setUploadMessage("Configure the API administrator token in Settings first.");
      return;
    }

    if (!["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"].includes(file.type)) {
      setUploadMessage("Only PDF and DOCX documents are supported.");
      return;
    }

    setUploading(true);
    setUploadMessage("");

    try {
      const result = await api.uploadDocument(file, tokens);
      setUploadMessage(`${result.filename} uploaded. Status: ${result.status}.`);
      await refreshDocuments();
    } catch (error) {
      setUploadMessage(getError(error));
    } finally {
      setUploading(false);
    }
  };

  const deleteFile = async (document: DocumentRecord) => {
    if (!tokens.apiAdmin) return;

    const confirmed = window.confirm(
      `Delete "${document.filename}" from the knowledge base?`
    );

    if (!confirmed) return;

    try {
      await api.deleteDocument(document.id, tokens);
      await refreshDocuments();
    } catch (error) {
      setDataError(getError(error));
    }
  };

  const startHumanWorkflow = async () => {
    if (humanQuestion.trim().length < 3) return;

    setHumanLoading(true);
    setHumanError("");
    setHumanMessage("");

    try {
      const result = await api.startHumanRun(humanQuestion.trim(), tokens);
      setHumanRun(result);
      setHumanRunId(result.run_id);
      setHumanMessage("Human-in-the-loop workflow started.");
    } catch (error) {
      setHumanError(getError(error));
    } finally {
      setHumanLoading(false);
    }
  };

  const loadHumanWorkflow = async () => {
    if (!humanRunId.trim()) return;

    setHumanLoading(true);
    setHumanError("");
    setHumanMessage("");

    try {
      setHumanRun(await api.getHumanRun(humanRunId.trim(), tokens));
    } catch (error) {
      setHumanError(getError(error));
    } finally {
      setHumanLoading(false);
    }
  };

  const sendClarification = async () => {
    if (!humanRun || clarification.trim().length < 3) return;

    setHumanLoading(true);
    setHumanError("");

    try {
      const result = await api.clarifyHumanRun(
        humanRun.run_id,
        clarification.trim(),
        tokens
      );
      setHumanRun(result);
      setClarification("");
      setHumanMessage("Clarification submitted.");
    } catch (error) {
      setHumanError(getError(error));
    } finally {
      setHumanLoading(false);
    }
  };

  const submitReview = async () => {
    if (!humanRun) return;

    setHumanLoading(true);
    setHumanError("");

    try {
      const result = await api.reviewHumanRun(
        humanRun.run_id,
        reviewDecision,
        reviewNotes,
        tokens
      );
      setHumanRun(result);
      setHumanMessage("Administrator decision submitted.");
    } catch (error) {
      setHumanError(getError(error));
    } finally {
      setHumanLoading(false);
    }
  };

  const filteredDocuments = useMemo(() => {
    const query = documentSearch.toLowerCase();
    return documents.filter((item) =>
      [item.filename, item.title ?? "", item.status]
        .join(" ")
        .toLowerCase()
        .includes(query)
    );
  }, [documents, documentSearch]);

  const filteredHistory = useMemo(() => {
    const query = historySearch.toLowerCase();
    return history.filter((item) =>
      [item.question, item.mode]
        .join(" ")
        .toLowerCase()
        .includes(query)
    );
  }, [history, historySearch]);

  const indexedCount = documents.filter((item) => item.status === "indexed").length;
  const processingCount = documents.filter((item) =>
    ["processing", "deleting"].includes(item.status)
  ).length;

  const pageTitle = NAVIGATION.find((item) => item.id === page)?.label ?? "Overview";

  return (
    <div className="app-shell">
      {mobileNav && (
        <button
          className="mobile-backdrop"
          aria-label="Close navigation"
          onClick={() => setMobileNav(false)}
        />
      )}

      <aside className={`sidebar ${mobileNav ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark"><BookOpen size={23} /></div>
          <div>
            <div className="brand-name">SchoolAssist<span> AI</span></div>
            <div className="brand-caption">INTELLIGENT SCHOOL SUPPORT</div>
          </div>
          <button className="icon-button sidebar-close" onClick={() => setMobileNav(false)} aria-label="Close menu">
            <X size={18} />
          </button>
        </div>

        <div className="workspace-label">MAIN MENU</div>

        {["Workspace", "Knowledge", "System"].map((section) => (
          <div className="nav-section" key={section}>
            <div className="nav-section-title">{section}</div>
            {NAVIGATION.filter((item) => item.section === section).map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={item.id}
                  className={`nav-item ${page === item.id ? "active" : ""}`}
                  onClick={() => navigate(item.id)}
                >
                  <Icon size={18} strokeWidth={1.8} />
                  <span>{item.label}</span>
                  {page === item.id && <ChevronRight size={15} className="nav-chevron" />}
                </button>
              );
            })}
          </div>
        ))}

        <div className="sidebar-bottom">
          <div className="sidebar-help">
            <div className="help-icon"><Sparkles size={18} /></div>
            <div>
              <strong>Grounded AI support</strong>
              <span>Answers backed by school documents.</span>
            </div>
          </div>
          <div className="sidebar-version">SCHOOLASSIST AI · 1.0</div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button className="icon-button mobile-menu" onClick={() => setMobileNav(true)} aria-label="Open navigation">
              <Menu size={20} />
            </button>
            <div>
              <div className="breadcrumb">SchoolAssist AI <span>/</span> {pageTitle}</div>
              <h1>{pageTitle}</h1>
            </div>
          </div>
          <div className="topbar-right">
            <div className={`connection ${health ? "connected" : "disconnected"}`}>
              <span className="connection-dot" />
              {health ? "Backend connected" : "Backend unavailable"}
            </div>
            <button className="avatar" title="Settings" onClick={() => navigate("settings")}>
              <LockKeyhole size={17} />
            </button>
          </div>
        </header>

        <div className="page-content">
          {healthError && (
            <div className="alert alert-warning">
              <AlertCircle size={17} />
              <span>Backend connection issue: {healthError}. Start the FastAPI server to use the assistant.</span>
            </div>
          )}

          {dataError && (
            <div className="alert alert-danger">
              <AlertCircle size={17} />
              <span>{dataError}</span>
              <button onClick={() => setDataError("")} aria-label="Dismiss"><X size={15} /></button>
            </div>
          )}

          {page === "overview" && (
            <section className="page-stack">
              <div className="welcome-row">
                <div>
                  <div className="eyebrow">YOUR SCHOOL KNOWLEDGE WORKSPACE</div>
                  <h2>Welcome to SchoolAssist AI</h2>
                  <p>Explore school knowledge, ask grounded questions, and manage human-reviewed workflows.</p>
                </div>
                <button className="primary-button" onClick={() => navigate("assistant")}>
                  <MessageSquare size={17} /> Ask a question <ArrowUpRight size={16} />
                </button>
              </div>

              <div className="stats-grid">
                <div className="stat-card">
                  <div className="stat-top"><span>Indexed documents</span><div className="stat-icon blue"><Files size={19} /></div></div>
                  <div className="stat-number">{tokens.apiAdmin ? indexedCount : "—"}</div>
                  <div className="stat-foot">{tokens.apiAdmin ? "Available in the knowledge base" : "Admin token required"}</div>
                </div>
                <div className="stat-card">
                  <div className="stat-top"><span>Documents processing</span><div className="stat-icon amber"><Activity size={19} /></div></div>
                  <div className="stat-number">{tokens.apiAdmin ? processingCount : "—"}</div>
                  <div className="stat-foot">Current document status</div>
                </div>
                <div className="stat-card">
                  <div className="stat-top"><span>Recorded queries</span><div className="stat-icon violet"><History size={19} /></div></div>
                  <div className="stat-number">{tokens.apiAdmin ? history.length : "—"}</div>
                  <div className="stat-foot">Stored query history</div>
                </div>
                <div className="stat-card">
                  <div className="stat-top"><span>Backend status</span><div className="stat-icon green"><Activity size={19} /></div></div>
                  <div className="stat-number status-number">{health ? "Online" : "Offline"}</div>
                  <div className="stat-foot">{health?.environment ?? "Waiting for connection"}</div>
                </div>
              </div>

              {!tokens.apiAdmin && (
                <div className="setup-banner">
                  <div className="setup-icon"><LockKeyhole size={21} /></div>
                  <div className="setup-copy">
                    <strong>Connect administrator access</strong>
                    <p>Configure your API administrator token to view documents and query history.</p>
                  </div>
                  <button className="secondary-button" onClick={() => navigate("settings")}>Configure access <ChevronRight size={15} /></button>
                </div>
              )}

              <div className="section-heading">
                <div><h3>Workspace tools</h3><p>Core capabilities available in your school support system.</p></div>
              </div>

              <div className="feature-grid">
                <button className="feature-card" onClick={() => navigate("assistant")}>
                  <div className="feature-icon blue"><MessageSquare size={21} /></div>
                  <h3>AI Assistant</h3>
                  <p>Ask questions using standard RAG or the Agentic RAG workflow.</p>
                  <span>Open assistant <ArrowUpRight size={15} /></span>
                </button>
                <button className="feature-card" onClick={() => navigate("documents")}>
                  <div className="feature-icon violet"><Files size={21} /></div>
                  <h3>Knowledge Base</h3>
                  <p>Upload and manage official school PDF and DOCX documents.</p>
                  <span>Manage documents <ArrowUpRight size={15} /></span>
                </button>
                <button className="feature-card" onClick={() => navigate("review")}>
                  <div className="feature-icon amber"><ShieldCheck size={21} /></div>
                  <h3>Human Review</h3>
                  <p>Continue clarification and administrator review workflows.</p>
                  <span>Open review <ArrowUpRight size={15} /></span>
                </button>
                <button className="feature-card" onClick={() => navigate("history")}>
                  <div className="feature-icon green"><History size={21} /></div>
                  <h3>Query History</h3>
                  <p>Inspect questions and answers recorded by the backend.</p>
                  <span>View history <ArrowUpRight size={15} /></span>
                </button>
              </div>

              <div className="info-panel">
                <div className="info-panel-icon"><ShieldCheck size={20} /></div>
                <div>
                  <strong>Evidence-first assistance</strong>
                  <p>Answers can include source citations, retrieval information, and insufficient-evidence indicators. Always check cited school documents for authoritative decisions.</p>
                </div>
              </div>
            </section>
          )}

          {page === "assistant" && (
            <section className="assistant-layout">
              <div className="assistant-main">
                <div className="assistant-intro">
                  <div className="assistant-symbol"><Bot size={25} /></div>
                  <div>
                    <div className="eyebrow">SCHOOL KNOWLEDGE ASSISTANT</div>
                    <h2>How can I help you today?</h2>
                    <p>Ask about school policies, procedures, or student support information.</p>
                  </div>
                </div>

                <div className="mode-selector">
                  <button className={answerMode === "rag" ? "mode-option selected" : "mode-option"} onClick={() => setAnswerMode("rag")}>
                    <Search size={17} />
                    <span><strong>Standard RAG</strong><small>Retrieve and answer</small></span>
                    {answerMode === "rag" && <Check size={16} />}
                  </button>
                  <button className={answerMode === "agentic" ? "mode-option selected" : "mode-option"} onClick={() => setAnswerMode("agentic")}>
                    <Sparkles size={17} />
                    <span><strong>Agentic RAG</strong><small>Workflow-driven reasoning</small></span>
                    {answerMode === "agentic" && <Check size={16} />}
                  </button>
                </div>

                <div className="chat-input-card">
                  <textarea
                    value={question}
                    onChange={(event) => setQuestion(event.target.value)}
                    placeholder="Ask a question about school policies or student support..."
                    rows={4}
                    maxLength={2000}
                    onKeyDown={(event) => {
                      if (event.key === "Enter" && !event.shiftKey) {
                        event.preventDefault();
                        void submitQuestion();
                      }
                    }}
                  />
                  <div className="chat-input-footer">
                    <span>{question.length}/2000 · Enter to send, Shift + Enter for a new line</span>
                    <button className="primary-button" disabled={asking || question.trim().length < 3} onClick={() => void submitQuestion()}>
                      {asking ? <LoaderCircle className="spin" size={17} /> : <Send size={16} />}
                      {asking ? "Thinking..." : "Send question"}
                    </button>
                  </div>
                </div>

                {assistantError && <div className="alert alert-danger"><AlertCircle size={17} />{assistantError}</div>}

                {answer && (
                  <div className="answer-card">
                    <div className="answer-heading">
                      <div><div className="eyebrow">GENERATED RESPONSE</div><h3>Assistant answer</h3></div>
                      <StatusPill status={answer.insufficient_evidence ? "insufficient evidence" : "completed"} />
                    </div>

                    {answer.insufficient_evidence && (
                      <div className="alert alert-warning"><AlertCircle size={17} />The available documents did not provide sufficient evidence for a reliable answer.</div>
                    )}

                    <div className="answer-text">{answer.answer}</div>

                    {answer.escalation_required && (
                      <div className="escalation-note">
                        <ShieldCheck size={18} />
                        <div><strong>Further review recommended</strong><p>{answer.escalation_reason || "This question requires additional review."}</p></div>
                      </div>
                    )}

                    {answer.citations.length > 0 && (
                      <div className="citations-section">
                        <h4><BookOpen size={16} /> Supporting sources ({answer.citations.length})</h4>
                        <div className="citation-list">
                          {answer.citations.map((citation) => (
                            <div className="citation-item" key={citation.chunk_id}>
                              <FileText size={17} />
                              <div>
                                <strong>{citation.title || citation.source_file || "School document"}</strong>
                                <span>{citation.source_file || "Source file unavailable"}{citation.page_number !== null ? ` · Page ${citation.page_number}` : ""}</span>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {answerMode === "agentic" && (
                      <div className="workflow-details">
                        <h4><Activity size={16} /> Workflow information</h4>
                        <div className="workflow-metrics">
                          <div><span>Intent</span><strong>{answer.intent || "—"}</strong></div>
                          <div><span>Retrieval attempts</span><strong>{answer.retrieval_attempts ?? "—"}</strong></div>
                          <div><span>Evidence confidence</span><strong>{answer.evidence_confidence !== undefined ? `${(answer.evidence_confidence * 100).toFixed(1)}%` : "—"}</strong></div>
                          <div><span>Retrieved items</span><strong>{answer.retrieved_count}</strong></div>
                        </div>
                        {answer.workflow_steps && answer.workflow_steps.length > 0 && (
                          <ol className="workflow-steps">
                            {answer.workflow_steps.map((step, index) => <li key={`${index}-${step}`}>{step}</li>)}
                          </ol>
                        )}
                      </div>
                    )}

                    <div className="answer-meta">Model: {answer.model} · Retrieved items: {answer.retrieved_count}</div>
                  </div>
                )}
              </div>

              <aside className="assistant-aside">
                <div className="aside-card">
                  <div className="aside-card-heading"><Sparkles size={18} /><strong>Assistant capabilities</strong></div>
                  <ul className="capability-list">
                    <li><CheckCircle2 size={16} /> Grounded document retrieval</li>
                    <li><CheckCircle2 size={16} /> Verified source citations</li>
                    <li><CheckCircle2 size={16} /> Agentic workflow information</li>
                    <li><CheckCircle2 size={16} /> Insufficient-evidence handling</li>
                    <li><CheckCircle2 size={16} /> Escalation indicators</li>
                  </ul>
                </div>
                <div className="aside-card">
                  <div className="aside-card-heading"><ShieldCheck size={18} /><strong>Human oversight</strong></div>
                  <p>For durable workflows that may pause for clarification or administrator approval, use the Human Review workspace.</p>
                  <button className="text-button" onClick={() => navigate("review")}>Open Human Review <ArrowUpRight size={15} /></button>
                </div>
                <div className="aside-note"><LockKeyhole size={16} /><span>Do not enter passwords, personal identification numbers, or unnecessary sensitive student information.</span></div>
              </aside>
            </section>
          )}

          {page === "documents" && (
            <section className="page-stack">
              <div className="welcome-row">
                <div><div className="eyebrow">DOCUMENT MANAGEMENT</div><h2>Knowledge Base</h2><p>Manage the official documents used by the retrieval system.</p></div>
                <button className="secondary-button" onClick={() => void refreshDocuments()} disabled={loadingDocuments}>
                  <RefreshCw size={16} className={loadingDocuments ? "spin" : ""} /> Refresh
                </button>
              </div>

              {!tokens.apiAdmin && (
                <div className="empty-state">
                  <LockKeyhole size={27} />
                  <h3>Administrator access required</h3>
                  <p>Configure the API administrator token to upload, view, and delete documents.</p>
                  <button className="primary-button" onClick={() => navigate("settings")}>Configure access</button>
                </div>
              )}

              {tokens.apiAdmin && (
                <>
                  <label className="upload-zone">
                    <input
                      type="file"
                      accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                      disabled={uploading}
                      onChange={(event) => {
                        void uploadFile(event.target.files?.[0]);
                        event.currentTarget.value = "";
                      }}
                    />
                    <div className="upload-icon">{uploading ? <LoaderCircle className="spin" size={24} /> : <Upload size={24} />}</div>
                    <strong>{uploading ? "Uploading and indexing document..." : "Upload a school document"}</strong>
                    <span>Choose a PDF or DOCX file · Maximum size is determined by backend configuration.</span>
                    <span className="upload-action">{uploading ? "Please wait" : "Browse files"}</span>
                  </label>

                  {uploadMessage && <div className="alert alert-info"><Activity size={17} />{uploadMessage}</div>}

                  <div className="section-heading">
                    <div><h3>Documents</h3><p>{documents.length} records returned by the backend</p></div>
                    <div className="search-field"><Search size={16} /><input value={documentSearch} onChange={(event) => setDocumentSearch(event.target.value)} placeholder="Search documents..." /></div>
                  </div>

                  <div className="table-card">
                    {loadingDocuments ? <div className="loading-state"><LoaderCircle className="spin" /> Loading documents...</div> :
                      filteredDocuments.length === 0 ? <div className="empty-inline">No documents found. Upload a PDF or DOCX document to get started.</div> :
                      <div className="table-scroll">
                        <table>
                          <thead><tr><th>DOCUMENT</th><th>FORMAT</th><th>SIZE</th><th>STATUS</th><th>ADDED</th><th></th></tr></thead>
                          <tbody>
                            {filteredDocuments.map((document) => (
                              <tr key={document.id}>
                                <td><div className="file-cell"><div className="file-icon"><FileText size={17} /></div><div><strong>{document.filename}</strong><span>{document.title || document.id}</span></div></div></td>
                                <td>{document.file_format.toUpperCase()}</td>
                                <td>{formatBytes(document.file_size_bytes)}</td>
                                <td><StatusPill status={document.status} /></td>
                                <td>{formatDate(document.created_at)}</td>
                                <td><button className="icon-button danger-icon" title="Delete document" onClick={() => void deleteFile(document)}><Trash2 size={16} /></button></td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    }
                  </div>
                  <p className="footnote">Document deletion also removes its indexed vectors. A failed deletion may require backend reconciliation.</p>
                </>
              )}
            </section>
          )}

          {page === "review" && (
            <section className="page-stack">
              <div className="welcome-row">
                <div><div className="eyebrow">HUMAN-IN-THE-LOOP WORKFLOWS</div><h2>Human Review</h2><p>Start or continue a durable workflow requiring clarification or administrator review.</p></div>
              </div>

              <div className="review-grid">
                <div className="panel-card">
                  <div className="panel-heading"><div className="panel-icon"><Plus size={19} /></div><div><h3>Start a workflow</h3><p>Submit a question to the checkpointed Agentic RAG workflow.</p></div></div>
                  <textarea className="form-textarea" rows={4} maxLength={2000} value={humanQuestion} onChange={(event) => setHumanQuestion(event.target.value)} placeholder="Enter a question that needs a human-in-the-loop workflow..." />
                  <button className="primary-button full-button" disabled={humanLoading || humanQuestion.trim().length < 3 || !tokens.hitlAccess} onClick={() => void startHumanWorkflow()}>
                    {humanLoading ? <LoaderCircle className="spin" size={17} /> : <Sparkles size={17} />} Start workflow
                  </button>
                  {!tokens.hitlAccess && <p className="field-hint">Configure the HITL access token in Settings first.</p>}
                </div>

                <div className="panel-card">
                  <div className="panel-heading"><div className="panel-icon"><Search size={19} /></div><div><h3>Retrieve an existing run</h3><p>Load a workflow using its run ID.</p></div></div>
                  <label className="field-label">Workflow run ID</label>
                  <input className="text-input" value={humanRunId} onChange={(event) => setHumanRunId(event.target.value)} placeholder="Enter run ID..." />
                  <button className="secondary-button full-button" disabled={humanLoading || !humanRunId.trim() || !tokens.hitlAccess} onClick={() => void loadHumanWorkflow()}>
                    <Search size={16} /> Retrieve workflow
                  </button>
                </div>
              </div>

              {humanError && <div className="alert alert-danger"><AlertCircle size={17} />{humanError}</div>}
              {humanMessage && <div className="alert alert-info"><CheckCircle2 size={17} />{humanMessage}</div>}

              {humanRun && (
                <div className="panel-card run-card">
                  <div className="run-heading">
                    <div><div className="eyebrow">WORKFLOW DETAILS</div><h3>Workflow session</h3></div>
                    <StatusPill status={humanRun.status} />
                  </div>
                  <div className="run-id"><span>Run ID</span><code>{humanRun.run_id}</code><button className="text-button" onClick={() => void navigator.clipboard.writeText(humanRun.run_id)}>Copy ID</button></div>
                  <div className="run-question"><span>Original question</span><p>{humanRun.question}</p></div>

                  {humanRun.pending_action && (
                    <div className="pending-action">
                      <div className="pending-title"><Clock3 size={17} /> Pending action</div>
                      <pre>{JSON.stringify(humanRun.pending_action, null, 2)}</pre>
                    </div>
                  )}

                  {humanRun.status === "pending_clarification" && (
                    <div className="workflow-action">
                      <h4>Clarification required</h4>
                      <p>Provide the additional information requested by the workflow.</p>
                      <textarea className="form-textarea" rows={3} maxLength={2000} value={clarification} onChange={(event) => setClarification(event.target.value)} placeholder="Enter your clarification..." />
                      <button className="primary-button" disabled={humanLoading || clarification.trim().length < 3} onClick={() => void sendClarification()}>
                        <Send size={16} /> Submit clarification
                      </button>
                    </div>
                  )}

                  {humanRun.status === "pending_admin_review" && (
                    <div className="workflow-action">
                      <h4>Administrator review required</h4>
                      <p>Review the workflow and submit an administrator decision.</p>
                      <label className="field-label">Decision</label>
                      <select className="text-input" value={reviewDecision} onChange={(event) => setReviewDecision(event.target.value as "acknowledge" | "reject" | "escalate")}>
                        <option value="acknowledge">Acknowledge</option>
                        <option value="reject">Reject</option>
                        <option value="escalate">Escalate</option>
                      </select>
                      <label className="field-label">Review notes (optional)</label>
                      <textarea className="form-textarea" rows={3} maxLength={2000} value={reviewNotes} onChange={(event) => setReviewNotes(event.target.value)} placeholder="Add review notes..." />
                      <button className="primary-button" disabled={humanLoading || !tokens.hitlAdmin} onClick={() => void submitReview()}>
                        <ShieldCheck size={16} /> Submit administrator decision
                      </button>
                      {!tokens.hitlAdmin && <p className="field-hint">Configure the HITL administrator token in Settings.</p>}
                    </div>
                  )}

                  {humanRun.response && (
                    <div className="run-result">
                      <h4><CheckCircle2 size={17} /> Workflow response</h4>
                      {getNestedAnswer(humanRun.response) ? (
                        <p>{getNestedAnswer(humanRun.response)}</p>
                      ) : (
                        <pre>{JSON.stringify(humanRun.response, null, 2)}</pre>
                      )}
                    </div>
                  )}

                  {humanRun.review_decision && (
                    <div className="run-result">
                      <h4>Review decision</h4>
                      <pre>{JSON.stringify(humanRun.review_decision, null, 2)}</pre>
                    </div>
                  )}
                </div>
              )}
              <div className="info-panel">
                <ShieldCheck size={20} />
                <div><strong>Secure workflow access</strong><p>HITL access and administrator review use separate backend tokens. This interface does not provide a list endpoint for all pending runs; retrieve a run using its ID.</p></div>
              </div>
            </section>
          )}

          {page === "history" && (
            <section className="page-stack">
              <div className="welcome-row">
                <div><div className="eyebrow">RECORDED ASSISTANT ACTIVITY</div><h2>Query History</h2><p>Review questions and responses stored by the backend.</p></div>
                <button className="secondary-button" onClick={() => void refreshHistory()} disabled={loadingHistory}><RefreshCw size={16} className={loadingHistory ? "spin" : ""} /> Refresh</button>
              </div>

              {!tokens.apiAdmin ? (
                <div className="empty-state"><LockKeyhole size={27} /><h3>Administrator access required</h3><p>Configure the API administrator token to inspect query history.</p><button className="primary-button" onClick={() => navigate("settings")}>Configure access</button></div>
              ) : (
                <>
                  <div className="history-toolbar">
                    <div className="search-field"><Search size={16} /><input value={historySearch} onChange={(event) => setHistorySearch(event.target.value)} placeholder="Search recorded questions..." /></div>
                    <span>{filteredHistory.length} records</span>
                  </div>
                  <div className="history-list">
                    {loadingHistory ? <div className="loading-state"><LoaderCircle className="spin" /> Loading history...</div> :
                      filteredHistory.length === 0 ? <div className="empty-inline">No recorded queries found.</div> :
                      filteredHistory.map((record) => {
                        const responseAnswer = getNestedAnswer(record.answer);
                        return (
                          <article className="history-item" key={record.id}>
                            <div className="history-item-top"><span className="history-mode">{record.mode === "agentic" ? <Sparkles size={14} /> : <Search size={14} />}{record.mode.toUpperCase()}</span><span className="history-date"><Clock3 size={14} />{formatDate(record.created_at)}</span></div>
                            <h3>{record.question}</h3>
                            {responseAnswer ? <p>{responseAnswer}</p> : <details><summary>View stored response</summary><pre>{JSON.stringify(record.answer, null, 2)}</pre></details>}
                          </article>
                        );
                      })
                    }
                  </div>
                </>
              )}
            </section>
          )}

          {page === "settings" && (
            <section className="page-stack settings-page">
              <div><div className="eyebrow">APPLICATION CONFIGURATION</div><h2>Settings</h2><p>Configure temporary access credentials for protected backend features.</p></div>

              <div className="settings-warning"><LockKeyhole size={19} /><div><strong>Credentials are held in memory only</strong><p>These values are not saved to local storage, browser storage, or frontend environment files. They are cleared when the page is refreshed or closed. Use a trusted device.</p></div></div>

              <div className="panel-card">
                <div className="panel-heading"><div className="panel-icon"><Files size={19} /></div><div><h3>API administrator access</h3><p>Required for document management and query history.</p></div></div>
                <label className="field-label" htmlFor="api-admin-token">API administrator token</label>
                <input id="api-admin-token" className="text-input" type="password" autoComplete="off" value={tokens.apiAdmin} onChange={(event) => setTokens((current) => ({ ...current, apiAdmin: event.target.value }))} placeholder="Enter API_ADMIN_TOKEN" />
                <p className="field-hint">Sent as the X-API-Admin-Token request header.</p>
              </div>

              <div className="panel-card">
                <div className="panel-heading"><div className="panel-icon"><ShieldCheck size={19} /></div><div><h3>Human-in-the-loop access</h3><p>Required to start and continue durable workflow runs.</p></div></div>
                <label className="field-label" htmlFor="hitl-access-token">HITL access token</label>
                <input id="hitl-access-token" className="text-input" type="password" autoComplete="off" value={tokens.hitlAccess} onChange={(event) => setTokens((current) => ({ ...current, hitlAccess: event.target.value }))} placeholder="Enter HITL_ACCESS_TOKEN" />
                <p className="field-hint">Sent as the X-Access-Token request header.</p>
                <div className="field-divider" />
                <label className="field-label" htmlFor="hitl-admin-token">HITL administrator token</label>
                <input id="hitl-admin-token" className="text-input" type="password" autoComplete="off" value={tokens.hitlAdmin} onChange={(event) => setTokens((current) => ({ ...current, hitlAdmin: event.target.value }))} placeholder="Enter HITL_ADMIN_TOKEN" />
                <p className="field-hint">Sent as the X-Admin-Token header for administrator review.</p>
              </div>

              <div className="settings-actions">
                <button className="secondary-button" onClick={() => {
                  setTokens(EMPTY_TOKENS);
                  setDocuments([]);
                  setHistory([]);
                  setHumanRun(null);
                  setHumanRunId("");
                }}><X size={16} /> Clear credentials</button>
                <span>Changes take effect immediately.</span>
              </div>

              <div className="panel-card system-card">
                <div className="panel-heading"><div className="panel-icon"><Activity size={19} /></div><div><h3>Backend connection</h3><p>Live status from the FastAPI health endpoint.</p></div></div>
                <div className="system-row"><span>Application</span><strong>{health?.application ?? "Unavailable"}</strong></div>
                <div className="system-row"><span>Environment</span><strong>{health?.environment ?? "—"}</strong></div>
                <div className="system-row"><span>Health status</span><StatusPill status={health?.status ?? "unavailable"} /></div>
                <button className="text-button" onClick={() => void refreshHealth()}><RefreshCw size={15} /> Check connection</button>
              </div>
            </section>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
