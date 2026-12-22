import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { AlertCircle, ArrowRight, BookOpen, CheckCircle2, ChevronRight, CircleHelp, FileText, FolderOpen, History, Home, LockKeyhole, Menu, MessageCircle, Plus, RefreshCw, Search, Send, Settings, ShieldCheck, Sparkles, Trash2, UploadCloud, X } from "lucide-react";
import { api, type SessionUser } from "./services/api";
import { AuthPage, UserManagement } from "./AuthPage";
import type { DocumentRecord, HealthResponse, HistoryRecord, HumanRun, IngestionJob, RAGResponse } from "./types/api";

type Page = "home" | "ask" | "documents" | "reviews" | "history" | "admin" | "users";
const nav: { id: Page; label: string; icon: typeof Home }[] = [
  { id: "home", label: "Home", icon: Home }, { id: "ask", label: "Ask SchoolAssist", icon: MessageCircle },
  { id: "documents", label: "School documents", icon: FolderOpen }, { id: "reviews", label: "Reviews", icon: ShieldCheck },
  { id: "history", label: "Previous questions", icon: History }, { id: "users", label: "Staff accounts", icon: ShieldCheck }, { id: "admin", label: "Administration", icon: Settings }
];
function friendlyError(error: unknown): string {
  if (!(error instanceof Error)) return "Something went wrong. Please try again.";
  if (/failed to fetch|networkerror/i.test(error.message)) return "We could not reach SchoolAssist. Check that the service is running and try again.";
  if (/403|authorization|forbidden/i.test(error.message)) return "Access was not accepted. Ask your school administrator to check the access details.";
  if (/404|not found/i.test(error.message)) return "We could not find that item. Check the reference and try again.";
  if (/503|not configured/i.test(error.message)) return "This service is not ready yet. Please contact your school administrator.";
  return error.message;
}
function dateLabel(value: string) { const d = new Date(value); return Number.isNaN(d.getTime()) ? value : d.toLocaleString([], { dateStyle: "medium", timeStyle: "short" }); }
function bytesLabel(value: number) { return value < 1024 ? value + " bytes" : value < 1048576 ? (value / 1024).toFixed(1) + " KB" : (value / 1048576).toFixed(1) + " MB"; }
function statusLabel(value: string) { return value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase()); }
function answerText(value: Record<string, unknown> | null) {
  if (!value) return "";
  if (typeof value.answer === "string") return value.answer;
  if (typeof value.response === "object" && value.response && "answer" in value.response) {
    const nested = value.response as Record<string, unknown>;
    return typeof nested.answer === "string" ? nested.answer : "";
  }
  return "";
}

function Workspace({ user, onLogout }: { user: SessionUser; onLogout: () => void }) {
  const [page, setPage] = useState<Page>("home");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState("");
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [history, setHistory] = useState<HistoryRecord[]>([]);
  const [documentsBusy, setDocumentsBusy] = useState(false);
  const [historyBusy, setHistoryBusy] = useState(false);
  const [documentError, setDocumentError] = useState("");
  const [historyError, setHistoryError] = useState("");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<RAGResponse | null>(null);
  const [asking, setAsking] = useState(false);
  const [askError, setAskError] = useState("");
  const [uploadBusy, setUploadBusy] = useState(false);
  const [uploadMessage, setUploadMessage] = useState("");
  const [documentSearch, setDocumentSearch] = useState("");
  const [jobsFor, setJobsFor] = useState<string | null>(null);
  const [jobs, setJobs] = useState<IngestionJob[]>([]);
  const [jobsBusy, setJobsBusy] = useState(false);
  const [runQuestion, setRunQuestion] = useState("");
  const [run, setRun] = useState<HumanRun | null>(null);
  const [humanRuns, setHumanRuns] = useState<HumanRun[]>([]);
  const [runsBusy, setRunsBusy] = useState(false);
  const [clarification, setClarification] = useState("");
  const [decision, setDecision] = useState<"acknowledge" | "reject" | "escalate">("acknowledge");
  const [reviewNotes, setReviewNotes] = useState("");
  const [reviewBusy, setReviewBusy] = useState(false);
  const [reviewError, setReviewError] = useState("");
  const [reviewMessage, setReviewMessage] = useState("");
  const [historySearch, setHistorySearch] = useState("");
  const [newMessageOpen, setNewMessageOpen] = useState(false);

  const refreshHumanRuns = useCallback(async () => {
    setRunsBusy(true);
    try { setHumanRuns(await api.humanRuns()); }
    catch (error) { setReviewError(friendlyError(error)); }
    finally { setRunsBusy(false); }
  }, []);
  const refreshHealth = useCallback(async () => {
    try { setHealth(await api.health()); setHealthError(""); }
    catch (error) { setHealth(null); setHealthError(friendlyError(error)); }
  }, []);
  const refreshDocuments = useCallback(async () => {
    if (user.role !== "administrator") { setDocuments([]); return; }
    setDocumentsBusy(true); setDocumentError("");
    try { setDocuments(await api.documents()); }
    catch (error) { setDocumentError(friendlyError(error)); }
    finally { setDocumentsBusy(false); }
  }, [user.role]);
  const refreshHistory = useCallback(async () => {
    setHistoryBusy(true); setHistoryError("");
    try { setHistory(await api.history()); }
    catch (error) { setHistoryError(friendlyError(error)); }
    finally { setHistoryBusy(false); }
  }, []);
  useEffect(() => { void refreshHealth(); void refreshHumanRuns(); }, [refreshHealth, refreshHumanRuns]);
  useEffect(() => {
    if (user.role === "administrator") void refreshDocuments();
    else setDocuments([]);
    void refreshHistory();
  }, [user.role, refreshDocuments, refreshHistory]);

  const go = (next: Page) => { setPage(next); setMobileOpen(false); window.scrollTo({ top: 0, behavior: "smooth" }); };
  const submitQuestion = async (event: FormEvent) => {
    event.preventDefault();
    if (question.trim().length < 3 || asking) return;
    setAsking(true); setAskError(""); setAnswer(null);
    try { setAnswer(await api.ask(question.trim(), "agentic")); void refreshHistory(); }
    catch (error) { setAskError(friendlyError(error)); }
    finally { setAsking(false); }
  };
  const upload = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const input = form.elements.namedItem("school-file");
    const file = input instanceof HTMLInputElement ? input.files?.[0] : undefined;
    if (!file) { setUploadMessage("Choose a PDF or Word document first."); return; }
    if (user.role !== "administrator") { setUploadMessage("Administrator access is needed to add school documents."); return; }
    if (!/\.(pdf|docx)$/i.test(file.name)) { setUploadMessage("Please choose a PDF or DOCX file."); return; }
    setUploadBusy(true); setUploadMessage("");
    try {
      const result = await api.uploadDocument(file);
      setUploadMessage(result.filename + " was received. Current status: " + statusLabel(result.status) + ".");
      await refreshDocuments(); form.reset();
    } catch (error) { setUploadMessage(friendlyError(error)); }
    finally { setUploadBusy(false); }
  };
  const removeDocument = async (document: DocumentRecord) => {
    if (!window.confirm("Remove " + document.filename + " from the school knowledge base? This cannot be undone.")) return;
    try { await api.deleteDocument(document.id); await refreshDocuments(); }
    catch (error) { setDocumentError(friendlyError(error)); }
  };
  const showJobs = async (id: string) => {
    setJobsFor(id); setJobsBusy(true); setJobs([]);
    try { setJobs(await api.documentJobs(id)); }
    catch (error) { setDocumentError(friendlyError(error)); }
    finally { setJobsBusy(false); }
  };
  const startRun = async (event: FormEvent) => {
    event.preventDefault();
    if (runQuestion.trim().length < 3) return;
    setReviewBusy(true); setReviewError(""); setReviewMessage("");
    try { const result = await api.startHumanRun(runQuestion.trim()); setRun(result); setReviewMessage("Your conversation has been started."); void refreshHumanRuns(); }
    catch (error) { setReviewError(friendlyError(error)); }
    finally { setReviewBusy(false); }
  };
  const openListedRun = async (id: string) => {
 setReviewBusy(true); setReviewError(""); setReviewMessage("");
    try { setRun(await api.getHumanRun(id)); }
    catch (error) { setReviewError(friendlyError(error)); }
    finally { setReviewBusy(false); }
  };
  const sendClarification = async (event: FormEvent) => {
    event.preventDefault(); if (!run || clarification.trim().length < 3) return;
    setReviewBusy(true); setReviewError(""); setReviewMessage("");
    try { setRun(await api.clarifyHumanRun(run.run_id, clarification.trim())); setClarification(""); setReviewMessage("Your additional information has been sent."); void refreshHumanRuns(); }
    catch (error) { setReviewError(friendlyError(error)); }
    finally { setReviewBusy(false); }
  };
  const sendReview = async (event: FormEvent) => {
    event.preventDefault(); if (!run) return;
    setReviewBusy(true); setReviewError(""); setReviewMessage("");
    try { setRun(await api.reviewHumanRun(run.run_id, decision, reviewNotes)); setReviewMessage("The review decision has been recorded."); void refreshHumanRuns(); }
    catch (error) { setReviewError(friendlyError(error)); }
    finally { setReviewBusy(false); }
  };
  const filteredDocuments = useMemo(() => documents.filter((item) => [item.filename, item.title || "", item.status].join(" ").toLowerCase().includes(documentSearch.toLowerCase())), [documents, documentSearch]);
  const filteredHistory = useMemo(() => history.filter((item) => [item.question, item.mode].join(" ").toLowerCase().includes(historySearch.toLowerCase())), [history, historySearch]);
  const visibleNav = nav.filter((item) => user.role === "administrator" || !["users", "documents", "admin"].includes(item.id));
  const current = visibleNav.find((item) => item.id === page) || nav[0];

  return <div className="sa-shell">
    {mobileOpen && <button className="sa-backdrop" aria-label="Close navigation" onClick={() => setMobileOpen(false)} />}
    <aside className={"sa-sidebar " + (mobileOpen ? "is-open" : "")} aria-label="Main navigation">
      <div className="sa-brand"><span className="sa-brand-icon"><BookOpen size={23} /></span><span><strong>SchoolAssist <em>AI</em></strong><small>School knowledge, made clearer</small></span><button className="sa-icon-btn sa-mobile-close" aria-label="Close menu" onClick={() => setMobileOpen(false)}><X /></button></div>
      <div className="sa-nav-caption">YOUR WORKSPACE</div>
      <nav className="sa-nav">{visibleNav.map((item) => { const Icon = item.icon; return <button key={item.id} className={"sa-nav-link " + (page === item.id ? "active" : "")} onClick={() => go(item.id)} aria-current={page === item.id ? "page" : undefined}><Icon size={19} /><span>{item.label}</span>{page === item.id && <ChevronRight className="sa-nav-arrow" size={16} />}</button>; })}</nav>
      <div className="sa-sidebar-foot"><div className="sa-trust"><ShieldCheck size={19} /><span><strong>Evidence-led answers</strong><small>Based on available school documents.</small></span></div><small className="sa-version">SCHOOLASSIST AI</small></div>
    </aside>
    <main className="sa-main">
      <header className="sa-topbar"><div className="sa-top-left"><button className="sa-icon-btn sa-mobile-menu" aria-label="Open navigation" onClick={() => setMobileOpen(true)}><Menu /></button><div><div className="sa-crumb">SchoolAssist AI <span>/</span> {current.label}</div><h1>{current.label}</h1></div></div><div className="sa-top-actions"><span className={"sa-connection " + (health ? "online" : "offline")}><i />{health ? "Service available" : "Service unavailable"}</span><span className="sa-user-label">{user.full_name} Â· {user.role}</span><button className="sa-secondary" onClick={onLogout}>Sign out</button></div></header>
      <div className="sa-content">
        {healthError && <div className="sa-alert warning" role="status"><AlertCircle size={18} /><span>{healthError}</span><button onClick={() => void refreshHealth()} className="sa-text-btn">Try again</button></div>}
        {page === "home" && <section className="sa-page">
          <div className="sa-welcome"><div><span className="sa-eyebrow">A HELPFUL PLACE TO START</span><h2>Good day. How can we help?</h2><p>Ask about school policies, procedures or guidance. SchoolAssist looks for answers in the documents made available to it.</p></div><div className="sa-welcome-art"><BookOpen size={62} /><Sparkles size={21} /></div></div>
          <form className="sa-quick-ask" onSubmit={(event) => { void submitQuestion(event); go("ask"); }}><label htmlFor="home-question">What would you like to know?</label><div className="sa-quick-row"><input id="home-question" value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="For example: What is the school's attendance policy?" minLength={3} maxLength={4000} /><button className="sa-primary" type="submit" disabled={asking || question.trim().length < 3}><Send size={17} /> Ask a question</button></div><small>For the clearest answer, include a little context in your question.</small></form>
          <div className="sa-section-head"><div><h3>What would you like to do?</h3><p>Choose a task to get started.</p></div></div>
          <div className="sa-task-grid">
            <button className="sa-task-card" onClick={() => go("ask")}><span className="sa-task-icon blue"><MessageCircle /></span><strong>Ask a question</strong><p>Find guidance using the school's available documents.</p><span className="sa-card-link">Open assistant <ArrowRight size={15} /></span></button>
            <button className="sa-task-card" onClick={() => go("documents")}><span className="sa-task-icon purple"><FolderOpen /></span><strong>School documents</strong><p>View and organise the information used for answers.</p><span className="sa-card-link">View documents <ArrowRight size={15} /></span></button>
            <button className="sa-task-card" onClick={() => go("reviews")}><span className="sa-task-icon amber"><ShieldCheck /></span><strong>Continue a review</strong><p>Provide more information or review a request.</p><span className="sa-card-link">Open reviews <ArrowRight size={15} /></span></button>
            <button className="sa-task-card" onClick={() => go("history")}><span className="sa-task-icon green"><History /></span><strong>Previous questions</strong><p>Return to a question you asked earlier.</p><span className="sa-card-link">View questions <ArrowRight size={15} /></span></button>
          </div>
          <div className="sa-note"><CircleHelp size={19} /><p><strong>Good to know</strong> SchoolAssist can only answer from information it can find. If the documents do not provide enough evidence, it will tell you rather than guess.</p></div>
        </section>}
        {page === "ask" && <section className="sa-page sa-narrow">
          <div className="sa-page-intro"><span className="sa-eyebrow">SCHOOL KNOWLEDGE ASSISTANT</span><h2>Ask your question</h2><p>Write your question in everyday language. Answers may include references to the school documents they came from.</p></div>
          <form className="sa-question-panel" onSubmit={(event) => { void submitQuestion(event); }}><label htmlFor="ask-question">Your question</label><textarea id="ask-question" value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="Type your question hereâ€¦" rows={4} minLength={3} maxLength={4000} required /><div className="sa-form-foot"><span>{question.length}/4000 characters</span><button className="sa-primary" type="submit" disabled={asking || question.trim().length < 3}>{asking ? <><span className="sa-spinner" /> Looking for an answerâ€¦</> : <><Send size={17} /> Send question</>}</button></div></form>
          <div className="sa-privacy-hint"><ShieldCheck size={17} /><span>Your question is checked before processing. Do not include passwords or unnecessary personal information.</span></div>
          {askError && <div className="sa-alert danger" role="alert"><AlertCircle size={18} />{askError}</div>}
          {asking && <div className="sa-loading-card"><span className="sa-spinner large" /><div><strong>Looking through school information</strong><p>This may take a little while. Please keep this page open.</p></div></div>}
          {answer && <article className="sa-answer-card" aria-live="polite"><div className="sa-answer-head"><span className="sa-answer-icon"><Sparkles size={19} /></span><div><strong>SchoolAssist response</strong><small>Based on the information currently available</small></div><button className="sa-icon-btn" onClick={() => setAnswer(null)} aria-label="Dismiss answer"><X size={18} /></button></div>
            {answer.insufficient_evidence ? <div className="sa-evidence-warning"><AlertCircle size={19} /><div><strong>We couldn't find enough information</strong><p>The available school documents do not provide enough evidence for a reliable answer. Please check with the appropriate school staff member.</p></div></div> : <div className="sa-answer-text">{answer.answer}</div>}
            {answer.escalation_required && <div className="sa-evidence-warning"><ShieldCheck size={19} /><div><strong>This question may need staff attention</strong><p>{answer.escalation_reason || "Please ask an appropriate school staff member to review this question."}</p><button className="sa-secondary" onClick={() => { setRunQuestion(question); go("reviews"); }}>Start a staff review</button></div></div>}
            {answer.citations.length > 0 && <div className="sa-citations"><h3><FileText size={17} /> Supporting school documents</h3>{answer.citations.map((citation, index) => <div className="sa-citation" key={citation.chunk_id + index}><FileText size={17} /><span><strong>{citation.title || citation.source_file || "School document"}</strong><small>{citation.source_file || "Source document"}{citation.page_number ? " Â· Page " + citation.page_number : ""}</small></span></div>)}</div>}
            {!answer.insufficient_evidence && answer.citations.length === 0 && <p className="sa-muted-note">No document references were returned. Please verify important information with school staff.</p>}<div className="sa-answer-disclaimer">Please use the cited document as the source of truth for important decisions.</div>
          </article>}
          {!answer && !asking && !askError && <div className="sa-empty-hint"><BookOpen size={25} /><strong>Helpful answers start with a clear question</strong><p>Try asking about a school rule, process, date or policy.</p></div>}
        </section>}
        {page === "documents" && <section className="sa-page"><div className="sa-page-intro"><span className="sa-eyebrow">SCHOOL KNOWLEDGE</span><h2>School documents</h2><p>These documents provide the information SchoolAssist can use when answering questions.</p></div>
          {user.role !== "administrator" ? <div className="sa-access-card"><LockKeyhole size={25} /><div><h3>Administrator access required</h3><p>Document management is restricted to authorised school administrators. Ask your administrator to configure access on the Administration page.</p><button className="sa-secondary" onClick={() => go("admin")}>Open administration</button></div></div> : <>
            <form className="sa-upload-card" onSubmit={(event) => { void upload(event); }}><div className="sa-upload-icon"><UploadCloud size={25} /></div><div className="sa-upload-copy"><h3>Add a school document</h3><p>Choose a PDF or Word document (.docx). Only upload documents approved for school use.</p><input aria-label="Choose a PDF or Word document" type="file" name="school-file" accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" /></div><button className="sa-primary" type="submit" disabled={uploadBusy}>{uploadBusy ? "Uploadingâ€¦" : <><UploadCloud size={17} /> Upload document</>}</button></form>
            {uploadMessage && <div className="sa-alert info" role="status">{uploadMessage}</div>}{documentError && <div className="sa-alert danger" role="alert"><AlertCircle size={18} />{documentError}<button className="sa-text-btn" onClick={() => void refreshDocuments()}>Retry</button></div>}
            <div className="sa-list-toolbar"><div><h3>Available documents</h3><p>{documents.length} records loaded</p></div><div className="sa-toolbar-actions"><label className="sa-search"><Search size={17} /><input aria-label="Search documents" value={documentSearch} onChange={(event) => setDocumentSearch(event.target.value)} placeholder="Search documents" /></label><button className="sa-icon-btn" onClick={() => void refreshDocuments()} aria-label="Refresh documents" disabled={documentsBusy}><RefreshCw size={17} /></button></div></div>
            {documentsBusy ? <div className="sa-loading-inline">Loading documentsâ€¦</div> : filteredDocuments.length === 0 ? <div className="sa-empty-card"><FolderOpen size={28} /><strong>{documents.length ? "No matching documents" : "No school documents yet"}</strong><p>{documents.length ? "Try a different search." : "Upload an approved PDF or Word document to make it available to the assistant."}</p></div> : <div className="sa-table-wrap"><table className="sa-table"><thead><tr><th>Document</th><th>Size</th><th>Status</th><th>Added</th><th><span className="sa-sr-only">Actions</span></th></tr></thead><tbody>{filteredDocuments.map((doc) => <tr key={doc.id}><td><div className="sa-file-cell"><FileText size={19} /><span><strong>{doc.title || doc.filename}</strong><small>{doc.filename}{doc.page_count ? " Â· " + doc.page_count + " pages" : ""}</small></span></div></td><td>{bytesLabel(doc.file_size_bytes)}</td><td><span className={"sa-status " + doc.status}>{statusLabel(doc.status)}</span>{doc.error_message && <small className="sa-row-error">{doc.error_message}</small>}</td><td>{dateLabel(doc.created_at)}</td><td><div className="sa-row-actions"><button className="sa-small-btn" onClick={() => void showJobs(doc.id)}>Activity</button><button className="sa-icon-btn danger-icon" aria-label={"Remove " + doc.filename} onClick={() => void removeDocument(doc)}><Trash2 size={17} /></button></div></td></tr>)}</tbody></table></div>}
            {jobsFor && <div className="sa-jobs-panel"><div className="sa-section-head"><div><h3>Document activity</h3><p>Processing information for this document.</p></div><button className="sa-icon-btn" aria-label="Close activity" onClick={() => setJobsFor(null)}><X /></button></div>{jobsBusy ? <p>Loading activityâ€¦</p> : jobs.length === 0 ? <p>No processing activity was returned.</p> : jobs.map((job) => <div className="sa-job-row" key={job.id}><span className={"sa-status " + job.status}>{statusLabel(job.status)}</span><span>{job.chunks_indexed} sections indexed</span><span>{dateLabel(job.created_at)}</span>{job.errors.length > 0 && <span className="sa-row-error">{job.errors.length} issue(s)</span>}{job.warnings.length > 0 && <span>{job.warnings.length} note(s)</span>}</div>)}</div>}
          </>}
        </section>}
        {page === "reviews" && <section className="sa-page sa-messages-page">
          <div className="sa-page-intro">
            <span className="sa-eyebrow">SCHOOL SUPPORT</span>
            <h2>Messages</h2>
            <p>Have a question that needs help from school staff? Start a conversation and continue it here.</p>
          </div>

          <div className="sa-messenger">
            <aside className="sa-inbox">
              <div className="sa-inbox-head">
                <div><h3>Your conversations</h3><p>{humanRuns.length} conversation(s)</p></div>
                <button className="sa-primary sa-new-chat" onClick={() => { setRun(null); setNewMessageOpen(true); setRunQuestion(""); }}>
                  <Plus size={16} /> New message
                </button>
              </div>
              <button className={"sa-inbox-item " + (!run && newMessageOpen ? "selected" : "")} onClick={() => { setRun(null); setNewMessageOpen(true); }}>
                <span className="sa-chat-avatar"><Plus size={18} /></span>
                <span className="sa-inbox-copy"><strong>Start a conversation</strong><small>Send a question to school staff</small></span>
              </button>
              {runsBusy && <div className="sa-inbox-empty">Loading conversations…</div>}
              {!runsBusy && humanRuns.length === 0 && <div className="sa-inbox-empty">Your conversations will appear here.</div>}
              {humanRuns.map((item) => <button key={item.run_id} className={"sa-inbox-item " + (run?.run_id === item.run_id ? "selected" : "")} onClick={() => { setNewMessageOpen(false); void openListedRun(item.run_id); }}>
                <span className="sa-chat-avatar"><MessageCircle size={18} /></span>
                <span className="sa-inbox-copy"><strong>{item.question}</strong><small>{statusLabel(item.status)}</small></span>
                <ChevronRight size={16} />
              </button>)}
              <button className="sa-inbox-refresh" onClick={() => void refreshHumanRuns()} disabled={runsBusy}><RefreshCw size={15} /> Refresh conversations</button>
            </aside>

            <div className="sa-chat-window">
              {newMessageOpen ? <>
                <div className="sa-chat-header"><span className="sa-chat-avatar"><MessageCircle size={19} /></span><div><strong>New conversation</strong><small>School staff support</small></div></div>
                <div className="sa-chat-start">
                  <MessageCircle size={34} />
                  <h3>How can the school help?</h3>
                  <p>Describe the situation in your own words. A staff member can follow up with you here.</p>
                  <form onSubmit={(event) => { void startRun(event); }}>
                    <label htmlFor="review-question">Your message</label>
                    <textarea id="review-question" value={runQuestion} onChange={(event) => setRunQuestion(event.target.value)} rows={4} minLength={3} maxLength={2000} placeholder="Type your message…" required />
                    <button className="sa-primary" type="submit" disabled={reviewBusy || runQuestion.trim().length < 3}>
                      {reviewBusy ? "Sending…" : "Send message"} <Send size={16} />
                    </button>
                  </form>
                </div>
              </> : run ? <>
                <div className="sa-chat-header">
                  <span className="sa-chat-avatar"><MessageCircle size={19} /></span>
                  <div><strong>School staff conversation</strong><small>{statusLabel(run.status)}</small></div>
                  <span className={"sa-status " + run.status}>{statusLabel(run.status)}</span>
                </div>
                <div className="sa-chat-messages">
                  <div className="sa-chat-date">Conversation</div>
                  <div className="sa-chat-bubble outgoing"><small>You</small><p>{run.question}</p></div>
                  {run.pending_action && <div className="sa-chat-bubble incoming"><small>SchoolAssist</small><p>{typeof run.pending_action.message === "string" ? run.pending_action.message : "Your message has been received. The conversation is awaiting the next step."}</p></div>}
                  {run.response && answerText(run.response) && <div className="sa-chat-bubble incoming"><small>Latest response</small><p>{answerText(run.response)}</p></div>}
                  {run.status === "pending_clarification" && <div className="sa-chat-system">More information is needed to continue this conversation.</div>}
                  {run.status === "pending_admin_review" && <div className="sa-chat-system">This conversation is waiting for an administrator's decision.</div>}
                  {run.status === "completed" && <div className="sa-chat-system resolved"><CheckCircle2 size={16} /> This conversation has been resolved.</div>}
                </div>
                {run.status === "pending_clarification" && <form className="sa-chat-composer" onSubmit={(event) => { void sendClarification(event); }}>
                  <textarea aria-label="Your reply" value={clarification} onChange={(event) => setClarification(event.target.value)} rows={2} minLength={3} maxLength={2000} placeholder="Write your reply…" required />
                  <button className="sa-primary" disabled={reviewBusy || clarification.trim().length < 3}><Send size={17} /> Send</button>
                </form>}
                {run.status === "pending_admin_review" && user.role === "administrator" && <form className="sa-chat-admin" onSubmit={(event) => { void sendReview(event); }}>
                  <strong>Administrator response</strong>
                  <label htmlFor="review-decision">Decision</label>
                  <select id="review-decision" value={decision} onChange={(event) => setDecision(event.target.value as typeof decision)}>
                    <option value="acknowledge">Acknowledge</option><option value="reject">Reject</option><option value="escalate">Escalate</option>
                  </select>
                  <label htmlFor="review-notes">Message or notes</label>
                  <textarea id="review-notes" rows={2} maxLength={2000} value={reviewNotes} onChange={(event) => setReviewNotes(event.target.value)} placeholder="Add a response for the record…" />
                  <button className="sa-primary" disabled={reviewBusy}>Save decision</button>
                </form>}
                {run.status === "pending_admin_review" && user.role !== "administrator" && <div className="sa-chat-system">Your message is waiting for an administrator. You can return to this conversation later.</div>}
                {run.status === "running" && <div className="sa-chat-system">Your message is being processed. Refresh the conversation in a moment.</div>}
              </> : <div className="sa-chat-placeholder"><MessageCircle size={42} /><h3>Select a conversation</h3><p>Choose a conversation on the left, or start a new message to contact school staff.</p><button className="sa-primary" onClick={() => setNewMessageOpen(true)}><Plus size={16} /> New message</button></div>}
            </div>
          </div>
          {reviewError && <div className="sa-alert danger" role="alert"><AlertCircle size={18} />{reviewError}</div>}
          {reviewMessage && <div className="sa-alert success" role="status"><CheckCircle2 size={18} />{reviewMessage}</div>}
        </section>}
        {page === "history" && <section className="sa-page"><div className="sa-page-intro"><span className="sa-eyebrow">RECENT ACTIVITY</span><h2>Previous questions</h2><p>Find questions and answers recorded by SchoolAssist.</p></div>
          {!user.id ? <div className="sa-access-card"><LockKeyhole size={24} /><div><h3>Sign in required</h3><p>Sign in to view your previous questions.</p></div></div> : <>
            {historyError && <div className="sa-alert danger">{historyError}<button className="sa-text-btn" onClick={() => void refreshHistory()}>Retry</button></div>}
            <div className="sa-list-toolbar"><div><h3>Recorded questions</h3><p>{history.length} records loaded</p></div><div className="sa-toolbar-actions"><label className="sa-search"><Search size={17} /><input aria-label="Search previous questions" value={historySearch} onChange={(event) => setHistorySearch(event.target.value)} placeholder="Search questions" /></label><button className="sa-icon-btn" aria-label="Refresh history" onClick={() => void refreshHistory()} disabled={historyBusy}><RefreshCw size={17} /></button></div></div>
            {historyBusy ? <div className="sa-loading-inline">Loading previous questionsâ€¦</div> : filteredHistory.length === 0 ? <div className="sa-empty-card"><History size={28} /><strong>No previous questions found</strong><p>{history.length ? "Try another search term." : "Your recorded questions will appear here after you use SchoolAssist."}</p></div> : <div className="sa-history-list">{filteredHistory.map((item) => <article className="sa-history-item" key={item.id}><div className="sa-history-meta"><span>{dateLabel(item.created_at)}</span><span>{item.mode === "agentic" ? "Guided answer" : "Direct answer"}</span></div><h3>{item.question}</h3><p>{answerText(item.answer) || "The recorded response is not available in this format."}</p><button className="sa-small-btn" onClick={() => { setQuestion(item.question); setAnswer(item.answer as unknown as RAGResponse); go("ask"); }}>Open this question</button></article>)}</div>}
          </>}
        </section>}
        {page === "users" && user.role === "administrator" && <UserManagement />}
        {page === "admin" && <section className="sa-page sa-narrow">
          <div className="sa-page-intro"><span className="sa-eyebrow">ACCOUNT AND SECURITY</span><h2>Administration</h2><p>Signed in as {user.full_name}. SchoolAssist uses individual accounts and role-based permissions.</p></div>
          <div className="sa-panel"><h3>Signed-in account</h3><div className="sa-system-row"><span>Email</span><strong>{user.email}</strong></div><div className="sa-system-row"><span>Role</span><strong>{user.role}</strong></div><div className="sa-system-row"><span>Access</span><strong>Active session</strong></div>{user.role === "administrator" && <button className="sa-primary" onClick={() => go("users")}>Manage staff accounts</button>}</div>
          <div className="sa-panel sa-system-card"><div className="sa-section-head"><div><h3>Service status</h3><p>Connection information for this application.</p></div><button className="sa-icon-btn" aria-label="Check service status" onClick={() => void refreshHealth()}><RefreshCw size={17} /></button></div><div className="sa-system-row"><span>SchoolAssist service</span><strong className={health ? "sa-good" : "sa-bad"}>{health ? "Available" : "Unavailable"}</strong></div>{health && <><div className="sa-system-row"><span>Application</span><strong>{health.application}</strong></div><div className="sa-system-row"><span>Environment</span><strong>{health.environment}</strong></div></>}</div>
        </section>}
      </div>
      <footer className="sa-footer"><span>SchoolAssist AI</span><span>School knowledge support Â· Verify important decisions with school staff.</span></footer>
    </main>
  </div>;
}
function App() {
  const [user, setUser] = useState<SessionUser | null>(null);
  const [checking, setChecking] = useState(true);
  useEffect(() => { void api.me().then(setUser).catch(() => setUser(null)).finally(() => setChecking(false)); }, []);
  const logout = async () => { try { await api.logout(); } finally { setUser(null); } };
  if (checking) return <div className="sa-auth-screen"><div className="sa-auth-card">Checking your secure sessionâ€¦</div></div>;
  if (!user) return <AuthPage onAuthenticated={setUser} />;
  return <Workspace user={user} onLogout={() => { void logout(); }} />;
}

export default App;



