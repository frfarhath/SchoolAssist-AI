// frontend/src/AuthPage.tsx
import { useEffect, useState, type FormEvent } from "react";
import { api, type SessionUser } from "./services/api";
import "./auth.css";

type Props = { onAuthenticated: (user: SessionUser) => void };

export function AuthPage({ onAuthenticated }: Props) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [setupToken, setSetupToken] = useState<string | null>(null);
  const [administratorExists, setAdministratorExists] = useState<boolean | null>(null);

  useEffect(() => {
    const token = new URLSearchParams(window.location.search).get("token");
    setSetupToken(token);
    void api.bootstrapStatus().then((result) => setAdministratorExists(result.administrator_exists)).catch(() => setAdministratorExists(null));
  }, []);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true); setError("");
    try {
      const user = setupToken
        ? await api.setupPassword(setupToken, password)
        : await api.login(email.trim(), password);
      if (setupToken) window.history.replaceState({}, "", window.location.pathname);
      onAuthenticated(user);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to complete sign in.");
    } finally { setBusy(false); }
  };

  return <main className="sa-auth-screen">
    <section className="sa-auth-card">
      <div className="sa-auth-brand"><span><i className="sa-auth-book">S</i></span><div><strong>SchoolAssist <em>AI</em></strong><small>School knowledge, made clearer</small></div></div>
      <span className="sa-auth-eyebrow">{setupToken ? "ACCOUNT ACTIVATION" : "SECURE STAFF ACCESS"}</span>
      <h1>{setupToken ? "Set your password" : "Welcome back"}</h1>
      <p>{setupToken ? "Choose a strong password to activate your school account." : "Sign in with the account invitation provided by your school administrator."}</p>
      {!setupToken && administratorExists === false && <div className="sa-auth-error">No administrator account exists yet. Create the first administrator from the backend command line before signing in.</div>}
      <form onSubmit={(event) => { void submit(event); }}>
        {!setupToken && <label>Email address<input type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>}
        <label>{setupToken ? "New password" : "Password"}<input type="password" autoComplete={setupToken ? "new-password" : "current-password"} value={password} onChange={(e) => setPassword(e.target.value)} minLength={setupToken ? 12 : 1} required /></label>
        {setupToken && <label>Confirm password<input type="password" autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} minLength={12} required /></label>}
        {setupToken && password !== confirm && confirm.length > 0 && <small className="sa-auth-error">Passwords do not match.</small>}
        {error && <div className="sa-auth-error" role="alert">{error}</div>}
        <button disabled={busy || (setupToken !== null && (password.length < 12 || password !== confirm))}>{busy ? "Please waitâ€¦" : setupToken ? "Activate account" : "Sign in"}</button>
      </form>
      <div className="sa-auth-foot"><span>Protected school workspace</span><span>Contact your administrator if you need access.</span></div>
    </section>
  </main>;
}

export function UserManagement() {
  const [users, setUsers] = useState<Awaited<ReturnType<typeof api.users>>>([]);
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState<"teacher" | "staff">("teacher");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const refresh = async () => setUsers(await api.users());
  useEffect(() => { void refresh().catch((e) => setError(e instanceof Error ? e.message : "Unable to load accounts.")); }, []);
  const create = async (event: FormEvent) => {
    event.preventDefault(); setBusy(true); setError(""); setMessage("");
    try {
      const created = await api.createUser({ email: email.trim(), full_name: fullName.trim(), role });
      if (created.invitation_status === "sent") {
        setMessage("Account created. Gmail accepted the invitation for delivery.");
      } else {
        setError("Account created, but the invitation email failed. Check the backend logs and try again.");
      }
      setEmail(""); setFullName(""); await refresh();
    } catch (e) { setError(e instanceof Error ? e.message : "Unable to create account."); }
    finally { setBusy(false); }
  };
  const toggle = async (id: string, is_active: boolean) => {
    setError(""); try { await api.updateUser(id, { is_active: !is_active }); await refresh(); }
    catch (e) { setError(e instanceof Error ? e.message : "Unable to update account."); }
  };
  const resend = async (id: string) => {
    setError("");
    setMessage("");
    try {
      const resent = await api.resendInvitation(id);
      if (resent.invitation_status === "sent") {
        setMessage("Gmail accepted the invitation for delivery.");
      } else {
        setError("The invitation email failed. Check the backend logs and try again.");
      }
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to resend invitation.");
    }
  };
  return <section className="sa-page sa-users-page">
    <div className="sa-page-intro"><span className="sa-eyebrow">ACCOUNT ADMINISTRATION</span><h2>Staff accounts</h2><p>Create school staff accounts and manage access. New users receive a one-time password setup link by email.</p></div>
    <form className="sa-users-create" onSubmit={(e) => { void create(e); }}>
      <h3>Create an account</h3><div className="sa-users-fields">
        <label>Full name<input value={fullName} onChange={(e) => setFullName(e.target.value)} minLength={2} maxLength={160} required /></label>
        <label>Email address<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
        <label>Role<select value={role} onChange={(e) => setRole(e.target.value as "teacher" | "staff")}><option value="teacher">Teacher</option><option value="staff">Staff</option></select></label>
        <button className="sa-primary" disabled={busy}>{busy ? "Creatingâ€¦" : "Create account"}</button>
      </div>
      {message && <p className="sa-users-success" role="status">{message}</p>}{error && <p className="sa-users-error" role="alert">{error}</p>}
    </form>
    <div className="sa-users-table-wrap"><table><thead><tr><th>Staff member</th><th>Role</th><th>Invitation</th><th>Access</th><th>Actions</th></tr></thead><tbody>
      {users.map((u) => <tr key={u.id}><td><strong>{u.full_name}</strong><small>{u.email}</small></td><td><select aria-label={"Role for " + u.email} value={u.role} onChange={(e) => { void api.updateUser(u.id, { role: e.target.value as "administrator" | "teacher" | "staff" }).then(refresh).catch((err) => setError(err instanceof Error ? err.message : "Unable to change role.")); }}><option value="administrator">Administrator</option><option value="teacher">Teacher</option><option value="staff">Staff</option></select></td><td>{u.invitation_status.replaceAll("_", " ")}</td><td>{u.is_active ? "Active" : "Deactivated"}</td><td><div className="sa-users-actions">{u.invitation_status !== "accepted" && <button onClick={() => void resend(u.id)}>Resend invitation</button>}<button onClick={() => void toggle(u.id, u.is_active)}>{u.is_active ? "Deactivate" : "Activate"}</button></div></td></tr>)}
      {users.length === 0 && <tr><td colSpan={5}>No accounts have been created yet.</td></tr>}
    </tbody></table></div>
  </section>;
}

