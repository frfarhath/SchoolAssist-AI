// frontend/src/App.tsx
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { AlertCircle, BookOpen, CheckCircle2, FileText, Inbox, LogOut, Menu, MessageCircle, Paperclip, Plus, RefreshCw, Send, ShieldCheck, Users, X } from "lucide-react";
import { api, type SessionUser } from "./services/api";
import { AuthPage, UserManagement } from "./AuthPage";
import type { AssistanceDetail, AssistanceSummary, ConversationDetail, ConversationSummary, DocumentRecord, HealthResponse } from "./types/api";

type Page = "chat" | "assistance" | "documents" | "users";
const timeLabel = (value: string) => {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "" : date.toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
};

function Workspace({ user, onLogout }: { user: SessionUser; onLogout: () => void }) {
  const [page, setPage] = useState<Page>("chat");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [chats, setChats] = useState<ConversationSummary[]>([]);
  const [chat, setChat] = useState<ConversationDetail | null>(null);
  const [requests, setRequests] = useState<AssistanceSummary[]>([]);
  const [request, setRequest] = useState<AssistanceDetail | null>(null);
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [people, setPeople] = useState<Awaited<ReturnType<typeof api.users>>>([]);
  const [draft, setDraft] = useState("");
  const [reply, setReply] = useState("");
  const [assignee, setAssignee] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadNotice, setUploadNotice] = useState("");
  const endRef = useRef<HTMLDivElement | null>(null);

  const refreshChats = useCallback(async () => {
    const rows = await api.conversations();
    setChats(rows);
    return rows;
  }, []);
  const refreshRequests = useCallback(async () => {
    setRequests(await api.assistanceRequests());
  }, []);
  const refreshDocuments = useCallback(async () => {
    if (user.role === "administrator") setDocuments(await api.documents());
  }, [user.role]);

  useEffect(() => {
    void Promise.all([refreshChats(), refreshRequests(), api.health().then(setHealth).catch(() => setHealth(null))])
      .catch((e: unknown) => setError(e instanceof Error ? e.message : "Unable to load workspace."));
  }, [refreshChats, refreshRequests]);
  useEffect(() => {
    if (page === "documents") void refreshDocuments().catch((e: unknown) => setError(e instanceof Error ? e.message : "Unable to load documents."));
    if (page === "assistance" && user.role === "administrator") void api.users().then(setPeople).catch((e: unknown) => setError(e instanceof Error ? e.message : "Unable to load accounts."));
  }, [page, refreshDocuments, user.role]);
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [chat?.messages.length, request?.conversation.messages.length]);

  const openChat = async (id: string) => {
    setBusy(true); setError(""); setNotice("");
    try { setChat(await api.conversation(id)); setPage("chat"); setMobileOpen(false); }
    catch (e) { setError(e instanceof Error ? e.message : "Unable to open conversation."); }
    finally { setBusy(false); }
  };
  const newChat = async () => {
    setBusy(true); setError(""); setNotice("");
    try {
      const created = await api.createConversation();
      setChat(await api.conversation(created.id));
      setPage("chat"); setMobileOpen(false); await refreshChats();
    } catch (e) { setError(e instanceof Error ? e.message : "Unable to start a conversation."); }
    finally { setBusy(false); }
  };
  const sendMessage = async (event: FormEvent) => {
    event.preventDefault();
    const content = draft.trim();
    if (content.length < 3 || busy) return;

    setBusy(true);
    setError("");
    setNotice("");

    let conversationId = chat?.conversation.id;
    const pendingId = "pending-" + Date.now();

    try {
      let base = chat;

      if (!base) {
        const created = await api.createConversation();
        conversationId = created.id;
        base = { conversation: created, messages: [], assistance: null };
      }

      conversationId = base.conversation.id;

      const optimisticMessage = {
        id: pendingId,
        conversation_id: conversationId,
        sender_user_id: user.id,
        role: "user",
        content,
        message_type: "text",
        metadata_json: {},
        created_at: new Date().toISOString(),
      };

      // Display the question immediately, before waiting for AI generation.
      setChat({
        ...base,
        messages: [...base.messages, optimisticMessage],
      });
      setDraft("");

      const updated = await api.sendConversationMessage(conversationId, content);
      setChat(updated);

      // Refresh sidebar and assistance data without delaying the displayed answer.
      void refreshChats().catch(() => {});
      void refreshRequests().catch(() => {});

      if (
        updated.assistance &&
        (updated.assistance.status === "pending" ||
          updated.assistance.status === "assigned")
      ) {
        setNotice(
          "SchoolAssist could not verify an answer. Your conversation has been sent to the administrator."
        );
      }
    } catch (e) {
      // Remove the temporary message and restore the question if sending failed.
      if (conversationId) {
        setChat((current) => {
          if (!current || current.conversation.id !== conversationId) {
            return current;
          }

          return {
            ...current,
            messages: current.messages.filter(
              (message) => message.id !== pendingId
            ),
          };
        });
      }
      setDraft(content);
      setError(e instanceof Error ? e.message : "Unable to send message.");
    } finally {
      setBusy(false);
    }
  };

  const openRequest = async (id: string) => {
    setBusy(true); setError(""); setNotice("");
    try { setRequest(await api.assistanceRequest(id)); setPage("assistance"); setMobileOpen(false); }
    catch (e) { setError(e instanceof Error ? e.message : "Unable to open request."); }
    finally { setBusy(false); }
  };
  const assignRequest = async () => {
    if (!request || !assignee) return;
    setBusy(true); setError("");
    try {
      await api.assignAssistance(request.request.id, assignee);
      setRequest(await api.assistanceRequest(request.request.id));
      await refreshRequests(); setNotice("Request assigned successfully.");
    } catch (e) { setError(e instanceof Error ? e.message : "Unable to assign request."); }
    finally { setBusy(false); }
  };
  const sendReply = async (event: FormEvent) => {
    event.preventDefault();
    if (!request || reply.trim().length < 3 || busy) return;
    setBusy(true); setError("");
    try {
      const updated = await api.replyAssistance(request.request.id, reply.trim());
      setRequest(updated); setReply(""); await refreshRequests();
      if (chat?.conversation.id === updated.conversation.conversation.id) setChat(updated.conversation);
      setNotice("Reply added to the original conversation.");
    } catch (e) { setError(e instanceof Error ? e.message : "Unable to send reply."); }
    finally { setBusy(false); }
  };
  const uploadDocument = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const input = form.elements.namedItem("school-document");
    const file = input instanceof HTMLInputElement ? input.files?.[0] : undefined;
    if (!file) return;
    setUploading(true); setUploadNotice(""); setError("");
    try {
      const result = await api.uploadDocument(file);
      setUploadNotice(result.filename + " uploaded. Status: " + result.status + ".");
      form.reset(); await refreshDocuments();
    } catch (e) { setError(e instanceof Error ? e.message : "Unable to upload document."); }
    finally { setUploading(false); }
  };
  const removeDocument = async (item: DocumentRecord) => {
    if (!window.confirm("Remove " + item.filename + " from the school knowledge base?")) return;
    try { await api.deleteDocument(item.id); await refreshDocuments(); }
    catch (e) { setError(e instanceof Error ? e.message : "Unable to remove document."); }
  };
  const go = (next: Page) => { setPage(next); setMobileOpen(false); setError(""); setNotice(""); };
  const title = page === "chat" ? "Ask SchoolAssist" : page === "assistance" ? "Human Assistance" : page === "documents" ? "School Documents" : "Staff Accounts";

  return <div className="sp-shell">
    {mobileOpen && <button className="sp-backdrop" aria-label="Close navigation" onClick={() => setMobileOpen(false)} />}
    <aside className={"sp-sidebar" + (mobileOpen ? " is-open" : "")}>
      <div className="sp-brand"><span className="sp-brand-mark"><BookOpen size={22} /></span><span><strong>SchoolAssist <em>AI</em></strong><small>School knowledge, made clearer</small></span><button className="sp-mobile-close" aria-label="Close menu" onClick={() => setMobileOpen(false)}><X size={18} /></button></div>
      <button className="sp-new-chat" onClick={() => void newChat()} disabled={busy}><Plus size={18} /> New chat</button>
      <div className="sp-side-label">YOUR CHATS</div>
      <div className="sp-chat-history">{chats.length === 0 ? <p className="sp-side-empty">Your conversations will appear here.</p> : chats.map((item) => <button key={item.id} className={"sp-history-item" + (chat?.conversation.id === item.id && page === "chat" ? " active" : "")} onClick={() => void openChat(item.id)}><MessageCircle size={15} /><span>{item.title}</span></button>)}</div>
      <div className="sp-sidebar-bottom">
        <button className={"sp-nav-item" + (page === "assistance" ? " active" : "")} onClick={() => go("assistance")}><Inbox size={17} /><span>Human Assistance</span>{requests.filter((item) => item.status === "pending" || item.status === "assigned").length > 0 && <b>{requests.filter((item) => item.status === "pending" || item.status === "assigned").length}</b>}</button>
        {user.role === "administrator" && <><button className={"sp-nav-item" + (page === "documents" ? " active" : "")} onClick={() => go("documents")}><FileText size={17} /><span>School Documents</span></button><button className={"sp-nav-item" + (page === "users" ? " active" : "")} onClick={() => go("users")}><Users size={17} /><span>Staff Accounts</span></button></>}
        <div className="sp-profile"><span className="sp-avatar">{user.full_name.trim().charAt(0).toUpperCase()}</span><span className="sp-profile-copy"><strong>{user.full_name}</strong><small>{user.role}</small></span><button aria-label="Sign out" onClick={onLogout}><LogOut size={17} /></button></div>
      </div>
    </aside>
    <main className="sp-main">
      <header className="sp-topbar"><button className="sp-menu-button" aria-label="Open navigation" onClick={() => setMobileOpen(true)}><Menu size={20} /></button><div><div className="sp-breadcrumb">SchoolAssist AI <span>/</span> {title}</div><h1>{title}</h1></div><div className="sp-top-status"><i className={health ? "online" : ""} />{health ? "Service available" : "Service unavailable"}</div></header>
      {error && <div className="sp-alert error"><AlertCircle size={17} />{error}<button onClick={() => setError("")}>Dismiss</button></div>}
      {notice && <div className="sp-alert success"><CheckCircle2 size={17} />{notice}<button onClick={() => setNotice("")}>Dismiss</button></div>}
      {page === "chat" && <section className="sp-chat-layout">
        <div className="sp-chat-heading"><div><span className="sp-eyebrow">SCHOOL KNOWLEDGE ASSISTANT</span><h2>{chat?.conversation.title || "What would you like to know?"}</h2><p>Ask about school policies, procedures and guidance. Answers are grounded in available school documents.</p></div><span className="sp-evidence-label"><ShieldCheck size={15} /> Evidence-led answers</span></div>
        <div className="sp-messages">
          {!chat || chat.messages.length === 0 ? <div className="sp-empty-chat"><span><MessageCircle size={30} /></span><h3>Start a conversation</h3><p>Ask a school-related question. SchoolAssist will plan retrieval, evaluate evidence and explain when it cannot verify an answer.</p></div> : chat.messages.map((item) => <article className={"sp-message " + (item.role === "user" ? "from-user" : item.role === "human" ? "from-human" : "from-ai")} key={item.id}>
            <div className="sp-message-label">{item.role === "user" ? "You" : item.role === "human" ? "School team" : "SchoolAssist AI"}<time>{timeLabel(item.created_at)}</time></div><div className="sp-message-body">{item.content}</div>
            {item.role === "assistant" && Array.isArray(item.metadata_json.citations) && item.metadata_json.citations.length > 0 && <details className="sp-citations"><summary>View sources</summary><ul>{(item.metadata_json.citations as Array<{title?: string | null; source_file?: string | null; page_number?: number | null}>).map((citation, index) => <li key={index}>{citation.title || citation.source_file || "School document"}{citation.page_number ? " · page " + citation.page_number : ""}</li>)}</ul></details>}
          </article>)}
          {busy && page === "chat" && <div className="sp-thinking"><span className="sp-dot" /><span className="sp-dot" /><span className="sp-dot" /> SchoolAssist is working through the school documents…</div>}<div ref={endRef} />
        </div>
        {chat?.assistance && <div className="sp-escalation-note"><Inbox size={18} /><div><strong>Human assistance {chat.assistance.status}</strong><p>Your conversation has been sent to the school administrator. A human response will appear here.</p></div><button onClick={() => void openRequest(chat.assistance!.id)}>View request</button></div>}
        <form className="sp-composer" onSubmit={(event) => { void sendMessage(event); }}><textarea value={draft} onChange={(event) => setDraft(event.target.value)} placeholder="Message SchoolAssist…" rows={2} maxLength={4000} disabled={busy} onKeyDown={(event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); event.currentTarget.form?.requestSubmit(); } }} /><div className="sp-composer-foot"><span>SchoolAssist will tell you when available documents do not provide enough evidence.</span><button type="submit" disabled={busy || draft.trim().length < 3}><Send size={17} /> Send</button></div></form>
      </section>}
      {page === "assistance" && <section className="sp-assistance-layout">
        <div className="sp-assistance-list"><div className="sp-section-title"><div><h2>{user.role === "administrator" ? "Requests needing attention" : "Your assistance requests"}</h2><p>{user.role === "administrator" ? "Reply directly or assign a request to the right person." : "Requests you submitted or that have been assigned to you."}</p></div><button aria-label="Refresh requests" onClick={() => void refreshRequests()}><RefreshCw size={16} /></button></div>
          {requests.length === 0 ? <div className="sp-list-empty">No human-assistance requests yet.</div> : requests.map((item) => <button className={"sp-assistance-item" + (request?.request.id === item.id ? " active" : "")} key={item.id} onClick={() => void openRequest(item.id)}><span className="sp-assistance-item-top"><strong>{item.conversation_title}</strong><small className={"sp-request-status " + item.status}>{item.status}</small></span><span>{item.requester_name} · {item.requester_role}</span><small>{item.reason}</small></button>)}
        </div>
        <div className="sp-assistance-detail">{!request ? <div className="sp-detail-placeholder"><Inbox size={34} /><h3>Select a request</h3><p>Open a request to read the original conversation and respond.</p></div> : <>
          <div className="sp-detail-head"><div><span className="sp-eyebrow">HUMAN ASSISTANCE</span><h2>{request.request.conversation_title}</h2><p>From {request.request.requester_name} · {request.request.requester_role}</p></div><span className={"sp-request-status " + request.request.status}>{request.request.status}</span></div>
          <div className="sp-request-reason"><strong>Why it was sent</strong><p>{request.request.reason}</p></div>
          <div className="sp-assistance-messages">{request.conversation.messages.map((item) => <article className={"sp-message " + (item.role === "user" ? "from-user" : item.role === "human" ? "from-human" : "from-ai")} key={item.id}><div className="sp-message-label">{item.role === "user" ? "Requester" : item.role === "human" ? "School team" : "SchoolAssist AI"}<time>{timeLabel(item.created_at)}</time></div><div className="sp-message-body">{item.content}</div></article>)}<div ref={endRef} /></div>
          {user.role === "administrator" && request.request.status !== "answered" && <div className="sp-assign-row"><label htmlFor="assignee">Assign to a staff member or teacher</label><div><select id="assignee" value={assignee} onChange={(event) => setAssignee(event.target.value)}><option value="">Choose a person…</option>{people.filter((person) => person.is_active && (person.role === "staff" || person.role === "teacher")).map((person) => <option value={person.id} key={person.id}>{person.full_name} · {person.role}</option>)}</select><button onClick={() => void assignRequest()} disabled={!assignee || busy}>Assign</button></div></div>}
          {(user.role === "administrator" || request.request.assigned_to_id === user.id) && request.request.status !== "closed" && <form className="sp-human-reply" onSubmit={(event) => { void sendReply(event); }}><textarea value={reply} onChange={(event) => setReply(event.target.value)} placeholder="Write a response to the requester…" rows={2} maxLength={4000} /><button type="submit" disabled={busy || reply.trim().length < 3}><Send size={16} /> Reply in conversation</button></form>}
        </>}</div>
      </section>}
      {page === "documents" && user.role === "administrator" && <section className="sp-admin-page"><div className="sp-section-title"><div><h2>School knowledge base</h2><p>Manage the official documents used by Agentic RAG.</p></div><span className="sp-evidence-label"><ShieldCheck size={15} /> Administrator only</span></div>
        <form className="sp-upload" onSubmit={(event) => { void uploadDocument(event); }}><div><strong>Add a school document</strong><small>PDF and DOCX files are supported.</small></div><input name="school-document" type="file" accept=".pdf,.docx" required /><button type="submit" disabled={uploading}>{uploading ? "Uploading…" : <><Paperclip size={16} /> Upload document</>}</button></form>
        {uploadNotice && <div className="sp-alert success">{uploadNotice}</div>}<div className="sp-doc-list">{documents.map((item) => <div className="sp-doc-row" key={item.id}><FileText size={19} /><div><strong>{item.title || item.filename}</strong><small>{item.filename} · {item.status}</small></div><button onClick={() => void removeDocument(item)}>Remove</button></div>)}{documents.length === 0 && <div className="sp-list-empty">No school documents found.</div>}</div>
      </section>}
      {page === "users" && user.role === "administrator" && <div className="sp-admin-page"><UserManagement /></div>}
      <footer className="sp-footer">SchoolAssist AI · School knowledge support · Verify important decisions with authorised school staff.</footer>
    </main>
  </div>;
}

function App() {
  const [user, setUser] = useState<SessionUser | null>(null);
  const [checking, setChecking] = useState(true);
  useEffect(() => { void api.me().then(setUser).catch(() => setUser(null)).finally(() => setChecking(false)); }, []);
  const logout = async () => { try { await api.logout(); } finally { setUser(null); } };
  if (checking) return <div className="sa-auth-screen"><div className="sa-auth-card">Checking your secure session…</div></div>;
  if (!user) return <AuthPage onAuthenticated={setUser} />;
  return <Workspace user={user} onLogout={() => { void logout(); }} />;
}
export default App;
