import { useEffect, useState } from "react";
import {
  Brain,
  CheckCircle2,
  Cpu,
  Download,
  FileCode2,
  KeyRound,
  Lock,
  LogOut,
  ShieldCheck,
  Sparkles,
  Terminal,
  UserPlus,
} from "lucide-react";
import { getApiBase } from "../../shared/runtimeConfig";

type PageId =
  | "home"
  | "features"
  | "screenshots"
  | "download"
  | "docs"
  | "security"
  | "releases"
  | "support"
  | "register"
  | "login"
  | "forgot"
  | "account";

const API_BASE = getApiBase();

interface PublicUser {
  id: string;
  email: string;
  username: string;
  role: string;
  status: string;
  email_verified: boolean;
}

const NAV_LINKS: { id: PageId; label: string }[] = [
  { id: "home", label: "Home" },
  { id: "features", label: "Features" },
  { id: "screenshots", label: "Screenshots" },
  { id: "download", label: "Download" },
  { id: "docs", label: "Docs" },
  { id: "security", label: "Security" },
  { id: "releases", label: "Releases" },
  { id: "support", label: "Support" },
];

export default function App() {
  const [page, setPage] = useState<PageId>("home");
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("neuron_web_token"));
  const [user, setUser] = useState<PublicUser | null>(null);
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [verifyToken, setVerifyToken] = useState("");
  const [resetToken, setResetToken] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!token) {
      setUser(null);
      return;
    }
    fetch(`${API_BASE}/auth/me`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (data?.user) setUser(data.user);
      })
      .catch(() => undefined);
  }, [token]);

  async function submitRegister(e: React.FormEvent) {
    e.preventDefault();
    setErrMsg(null);
    setFeedback(null);
    const res = await fetch(`${API_BASE}/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, username, password }),
    });
    const data = await res.json();
    if (!res.ok) {
      setErrMsg(data.detail || "Registration failed");
      return;
    }
    if (data.verification_token_preview) setVerifyToken(data.verification_token_preview);
    setFeedback("Account created! Verify your email token below, then sign in.");
  }

  async function submitVerify() {
    setErrMsg(null);
    const res = await fetch(`${API_BASE}/auth/verify-email`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: verifyToken }),
    });
    const data = await res.json();
    if (!res.ok) {
      setErrMsg(data.detail || "Verification failed");
      return;
    }
    setFeedback("Email verified! You can now sign in.");
    setPage("login");
  }

  async function submitLogin(e: React.FormEvent) {
    e.preventDefault();
    setErrMsg(null);
    setFeedback(null);
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    const data = await res.json();
    if (!res.ok) {
      setErrMsg(data.detail || "Login failed");
      return;
    }
    localStorage.setItem("neuron_web_token", data.access_token);
    setToken(data.access_token);
    setUser(data.user);
    setPage("account");
  }

  async function submitResetRequest(e: React.FormEvent) {
    e.preventDefault();
    setErrMsg(null);
    const res = await fetch(`${API_BASE}/auth/password-reset/request`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email }),
    });
    const data = await res.json();
    if (data.reset_token_preview) setResetToken(data.reset_token_preview);
    setFeedback("If an account exists for that email, a reset token has been generated.");
  }

  async function submitResetConfirm(e: React.FormEvent) {
    e.preventDefault();
    setErrMsg(null);
    const res = await fetch(`${API_BASE}/auth/password-reset/confirm`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: resetToken, new_password: password }),
    });
    const data = await res.json();
    if (!res.ok) {
      setErrMsg(data.detail || "Reset failed");
      return;
    }
    setFeedback("Password reset complete. Sign in with your new password.");
    setPage("login");
  }

  async function handleLogout() {
    if (token) {
      await fetch(`${API_BASE}/auth/logout`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      }).catch(() => undefined);
    }
    localStorage.removeItem("neuron_web_token");
    setToken(null);
    setUser(null);
    setPage("home");
  }

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100 flex flex-col">
      <header className="sticky top-0 z-20 border-b border-zinc-800/80 bg-zinc-950/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <button onClick={() => setPage("home")} className="flex items-center gap-2.5 text-left">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-500/15 ring-1 ring-cyan-500/30">
              <Brain className="h-4 w-4 text-cyan-400" />
            </div>
            <span className="font-semibold tracking-wide">NEURON</span>
          </button>

          <nav className="hidden md:flex items-center gap-5 text-xs text-zinc-400">
            {NAV_LINKS.map((n) => (
              <button
                key={n.id}
                onClick={() => setPage(n.id)}
                className={`hover:text-zinc-100 ${page === n.id ? "text-cyan-400 font-medium" : ""}`}
              >
                {n.label}
              </button>
            ))}
          </nav>

          <div className="flex items-center gap-2 text-xs">
            {user ? (
              <button
                onClick={() => setPage("account")}
                className="rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-3 py-1.5 font-medium text-cyan-300"
              >
                {user.username}
              </button>
            ) : (
              <>
                <button
                  onClick={() => setPage("login")}
                  className="rounded-lg border border-zinc-700 px-3 py-1.5 text-zinc-200 hover:bg-zinc-800"
                >
                  Login
                </button>
                <button
                  onClick={() => setPage("register")}
                  className="rounded-lg bg-cyan-600 px-3 py-1.5 font-medium text-white hover:bg-cyan-500"
                >
                  Register
                </button>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-6 py-12">
        {feedback && (
          <div className="mb-6 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-xs text-emerald-300">
            {feedback}
          </div>
        )}
        {errMsg && (
          <div className="mb-6 rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-300">
            {errMsg}
          </div>
        )}

        {page === "home" && (
          <section className="space-y-12">
            <div className="max-w-3xl space-y-5">
              <div className="inline-flex items-center gap-2 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-3 py-1 text-xs text-cyan-300">
                <Sparkles className="h-3.5 w-3.5" />
                Offline-First Personal AI &amp; Second-Brain Platform
              </div>
              <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
                Your autonomous AI engineering &amp; memory workspace on Apple Silicon.
              </h1>
              <p className="text-base text-zinc-400">
                NEURON combines a local FastAPI cognitive engine, SQLite WAL memory graph, Living World 3D workforce,
                autonomous coding pipelines, and optional OpenRouter free-model inference — with strict per-user data isolation.
              </p>
              <div className="flex flex-wrap gap-3">
                <button
                  onClick={() => setPage("download")}
                  className="flex items-center gap-2 rounded-lg bg-cyan-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-cyan-500"
                >
                  <Download className="h-4 w-4" />
                  Download for macOS (Apple Silicon)
                </button>
                <button
                  onClick={() => setPage("register")}
                  className="flex items-center gap-2 rounded-lg border border-zinc-700 px-5 py-2.5 text-sm font-medium text-zinc-200 hover:bg-zinc-900"
                >
                  <UserPlus className="h-4 w-4" />
                  Create Free Account
                </button>
              </div>
            </div>

            <div className="grid gap-6 md:grid-cols-3">
              {[
                { icon: Lock, title: "Offline-First & Isolated", desc: "Every user gets an isolated SQLite profile, private file sandbox, and scoped macOS Keychain credentials." },
                { icon: Terminal, title: "Autonomous Coding", desc: "Plan, patch, verify, and run regression checks with git checkpoint safety and MCP tool integration." },
                { icon: ShieldCheck, title: "Super Admin Governance", desc: "One-time cryptographic owner bootstrap, role-based access control, and immutable audit logging." },
              ].map((item) => (
                <div key={item.title} className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-6 space-y-2">
                  <item.icon className="h-5 w-5 text-cyan-400" />
                  <h3 className="text-base font-semibold">{item.title}</h3>
                  <p className="text-xs text-zinc-400 leading-relaxed">{item.desc}</p>
                </div>
              ))}
            </div>
          </section>
        )}

        {page === "features" && (
          <section className="space-y-6">
            <h1 className="text-3xl font-bold">Platform Features</h1>
            <div className="grid gap-4 md:grid-cols-2">
              {[
                ["Neural Core & Memory", "Persistent SQLite WAL storage with semantic recall, knowledge graph relationships, and per-user profile isolation."],
                ["Autonomous Coding Engine", "Repository intelligence, patch planning, test generation, and verification pipelines."],
                ["Living World 3D Interface", "Interactive React Three Fiber virtual office with animated digital employees and Director Mode."],
                ["Optional Cloud Inference", "Opt-in OpenRouter free-model routing with macOS Keychain storage and zero mandatory paid subscriptions."],
                ["Public Multi-User Auth", "scrypt password hashing, session/refresh token rotation, CSRF protection, and account lockout."],
                ["Tauri 2 Native Desktop", "Apple Silicon native bundle with PyInstaller backend sidecar and clean process lifecycle management."],
              ].map(([title, desc]) => (
                <div key={title} className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-5 space-y-1.5">
                  <div className="flex items-center gap-2 text-sm font-semibold text-cyan-300">
                    <Cpu className="h-4 w-4" />
                    {title}
                  </div>
                  <p className="text-xs text-zinc-400">{desc}</p>
                </div>
              ))}
            </div>
          </section>
        )}

        {page === "screenshots" && (
          <section className="space-y-6">
            <h1 className="text-3xl font-bold">Interface Previews</h1>
            <p className="text-sm text-zinc-400">
              NEURON Desktop Control Center modules verified in the Apple Silicon build:
            </p>
            <div className="grid gap-4 md:grid-cols-2">
              {[
                "Overview & System Health Telemetry",
                "Autonomous Coding & Patch Verification",
                "Living World 3D Digital Workforce",
                "Super Admin Governance & Audit Console",
              ].map((cap) => (
                <div key={cap} className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-8 text-center space-y-2">
                  <FileCode2 className="mx-auto h-8 w-8 text-cyan-400" />
                  <div className="text-sm font-medium">{cap}</div>
                  <div className="text-xs text-zinc-500">18+ Control Center sections included in NEURON Desktop</div>
                </div>
              ))}
            </div>
          </section>
        )}

        {page === "download" && (
          <section className="max-w-3xl space-y-6">
            <h1 className="text-3xl font-bold">Download NEURON</h1>
            <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-6 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-lg font-semibold">macOS (Apple Silicon / ARM64)</h2>
                  <p className="text-xs text-zinc-400">macOS 13+ on M1 / M2 / M3 / M4 • DMG Installer</p>
                </div>
                <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs text-emerald-300">
                  v0.1.0 • 43 MB
                </span>
              </div>
              <div className="rounded-lg bg-zinc-950 p-3 font-mono text-[11px] text-zinc-300 space-y-1">
                <div>Artifact: NEURON_0.1.0_aarch64.dmg</div>
                <div>SHA-256: 411482824275807274cbb8e7c93b756570cfd3569e89e73f287bbe71e6b4db73</div>
                <div>Signing Status: Unsigned local/CI build (Apple Developer ID notarization pending)</div>
              </div>
              <p className="text-xs text-zinc-400">
                Only macOS Apple Silicon (aarch64) is currently built and verified. Windows and Linux installers are not yet published.
                For unsigned builds, right-click <code>NEURON.app</code> and choose <strong>Open</strong> on first launch.
              </p>
            </div>
          </section>
        )}

        {page === "docs" && (
          <section className="max-w-3xl space-y-4">
            <h1 className="text-3xl font-bold">Documentation</h1>
            <div className="space-y-3 text-xs text-zinc-300 leading-relaxed">
              <p>1. Install <code>NEURON_0.1.0_aarch64.dmg</code> into <code>/Applications</code>.</p>
              <p>2. Register a public account or claim the one-time Super Admin owner token from <code>data/owner_setup_token.txt</code>.</p>
              <p>3. Configure optional cloud providers in <strong>Neural Model Lab</strong> (stored in macOS Keychain).</p>
              <p>4. See <code>docs/INSTALL_GUIDE.md</code>, <code>docs/USER_GUIDE.md</code>, and <code>docs/ADMIN_SETUP_GUIDE.md</code> in the repository.</p>
            </div>
          </section>
        )}

        {page === "security" && (
          <section className="max-w-3xl space-y-4">
            <h1 className="text-3xl font-bold">Security &amp; Privacy</h1>
            <ul className="space-y-2 text-xs text-zinc-300">
              <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> Offline-first architecture: your data stays on your Mac by default.</li>
              <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> scrypt password hashing with per-user random salt and constant-time comparison.</li>
              <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> Strict per-user SQLite database, file sandbox, and Keychain namespace isolation.</li>
              <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> Ed25519 signature verification required before applying any auto-update package.</li>
            </ul>
          </section>
        )}

        {page === "releases" && (
          <section className="max-w-3xl space-y-4">
            <h1 className="text-3xl font-bold">Release Notes</h1>
            <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-5 space-y-2">
              <div className="text-sm font-semibold">NEURON v1.0.0 Public Launch Readiness</div>
              <p className="text-xs text-zinc-400">
                Added public user registration, email verification, password reset, Super Admin bootstrap &amp; governance,
                per-user data isolation, Ed25519 updater verification, and CI/CD release workflows.
              </p>
            </div>
          </section>
        )}

        {page === "support" && (
          <section className="max-w-3xl space-y-4">
            <h1 className="text-3xl font-bold">Support</h1>
            <p className="text-xs text-zinc-400">
              For troubleshooting backend startup, Gatekeeper permissions on unsigned macOS builds, or Super Admin recovery,
              consult <code>docs/RECOVERY_GUIDE.md</code> or open an issue on the project repository.
            </p>
          </section>
        )}

        {page === "register" && (
          <section className="mx-auto max-w-md space-y-4 rounded-xl border border-zinc-800 bg-zinc-900/60 p-6">
            <h1 className="text-xl font-semibold">Create Public Account</h1>
            <form onSubmit={(e) => void submitRegister(e)} className="space-y-3">
              <input type="email" required placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} className="w-full rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-2 text-xs" />
              <input type="text" required placeholder="Username" value={username} onChange={(e) => setUsername(e.target.value)} className="w-full rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-2 text-xs" />
              <input type="password" required minLength={10} placeholder="Password (min 10 chars)" value={password} onChange={(e) => setPassword(e.target.value)} className="w-full rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-2 text-xs" />
              <button type="submit" className="w-full rounded-lg bg-cyan-600 py-2 text-xs font-medium text-white hover:bg-cyan-500">
                Register
              </button>
            </form>
            {verifyToken && (
              <div className="space-y-2 border-t border-zinc-800 pt-3">
                <input type="text" value={verifyToken} onChange={(e) => setVerifyToken(e.target.value)} className="w-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1 font-mono text-[11px]" />
                <button onClick={() => void submitVerify()} className="w-full rounded bg-emerald-600 py-1.5 text-xs font-medium text-white">
                  Verify Email
                </button>
              </div>
            )}
          </section>
        )}

        {page === "login" && (
          <section className="mx-auto max-w-md space-y-4 rounded-xl border border-zinc-800 bg-zinc-900/60 p-6">
            <h1 className="text-xl font-semibold">Sign In</h1>
            <form onSubmit={(e) => void submitLogin(e)} className="space-y-3">
              <input type="email" required placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} className="w-full rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-2 text-xs" />
              <input type="password" required placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} className="w-full rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-2 text-xs" />
              <button type="submit" className="flex w-full items-center justify-center gap-2 rounded-lg bg-cyan-600 py-2 text-xs font-medium text-white hover:bg-cyan-500">
                <KeyRound className="h-3.5 w-3.5" /> Sign In
              </button>
            </form>
            <button onClick={() => setPage("forgot")} className="text-xs text-cyan-400 hover:underline">
              Forgot password?
            </button>
          </section>
        )}

        {page === "forgot" && (
          <section className="mx-auto max-w-md space-y-4 rounded-xl border border-zinc-800 bg-zinc-900/60 p-6">
            <h1 className="text-xl font-semibold">Reset Password</h1>
            <form onSubmit={(e) => void submitResetRequest(e)} className="space-y-3">
              <input type="email" required placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} className="w-full rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-2 text-xs" />
              <button type="submit" className="w-full rounded-lg bg-zinc-700 py-2 text-xs font-medium text-white">
                Request Reset Token
              </button>
            </form>
            {resetToken && (
              <form onSubmit={(e) => void submitResetConfirm(e)} className="space-y-3 border-t border-zinc-800 pt-3">
                <input type="text" required value={resetToken} onChange={(e) => setResetToken(e.target.value)} className="w-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1 font-mono text-[11px]" />
                <input type="password" required minLength={10} placeholder="New password" value={password} onChange={(e) => setPassword(e.target.value)} className="w-full rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-2 text-xs" />
                <button type="submit" className="w-full rounded-lg bg-cyan-600 py-2 text-xs font-medium text-white">
                  Confirm Reset
                </button>
              </form>
            )}
          </section>
        )}

        {page === "account" && (
          <section className="mx-auto max-w-lg space-y-4 rounded-xl border border-zinc-800 bg-zinc-900/60 p-6">
            <h1 className="text-xl font-semibold">Account Dashboard</h1>
            {user ? (
              <div className="space-y-3 text-xs">
                <div>Username: <strong>{user.username}</strong></div>
                <div>Email: <strong>{user.email}</strong></div>
                <div>Role: <strong className="uppercase text-cyan-300">{user.role}</strong></div>
                <div>Status: <strong>{user.status}</strong></div>
                <button onClick={() => void handleLogout()} className="flex items-center gap-2 rounded-lg border border-zinc-700 px-4 py-2 text-xs hover:bg-zinc-800">
                  <LogOut className="h-3.5 w-3.5" /> Sign Out
                </button>
              </div>
            ) : (
              <p className="text-xs text-zinc-400">Please sign in to view your account dashboard.</p>
            )}
          </section>
        )}
      </main>

      <footer className="border-t border-zinc-800/80 py-6 text-center text-xs text-zinc-500">
        NEURON Offline-First AI Platform • macOS Apple Silicon • Local-First Privacy
      </footer>
    </div>
  );
}
