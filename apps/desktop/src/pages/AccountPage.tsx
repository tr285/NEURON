import { useCallback, useEffect, useState } from "react";
import { KeyRound, LogOut, ShieldCheck, UserCheck, UserPlus } from "lucide-react";
import { getApiBase } from "@shared/runtimeConfig";

function getApiBaseUrl(): string {
  return getApiBase();
}

export interface AuthUser {
  id: string;
  email: string;
  username: string;
  role: "owner" | "admin" | "user" | string;
  status: string;
  email_verified: boolean;
  created_at: string;
  last_login_at: string | null;
}

export function AccountPage() {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("neuron_access_token"));
  const [user, setUser] = useState<AuthUser | null>(null);
  const [ownerInitialized, setOwnerInitialized] = useState<boolean>(true);
  const [mode, setMode] = useState<"login" | "register" | "reset" | "owner_claim">("login");
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [setupToken, setSetupToken] = useState("");
  const [resetToken, setResetToken] = useState("");
  const [verifyToken, setVerifyToken] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const loadSession = useCallback(async () => {
    try {
      const apiBase = getApiBaseUrl();
      const bootRes = await fetch(`${apiBase}/admin/bootstrap/status`);
      if (bootRes.ok) {
        const boot = await bootRes.json();
        setOwnerInitialized(Boolean(boot.owner_initialized));
      }
      if (!token) {
        setUser(null);
        return;
      }
      const meRes = await fetch(`${apiBase}/auth/me`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (meRes.ok) {
        const data = await meRes.json();
        setUser(data.user);
      } else {
        localStorage.removeItem("neuron_access_token");
        setToken(null);
        setUser(null);
      }
    } catch {
      // ignore offline backend during idle
    }
  }, [token]);

  useEffect(() => {
    void loadSession();
  }, [loadSession]);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const res = await fetch(`${getApiBaseUrl()}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Login failed");
      localStorage.setItem("neuron_access_token", data.access_token);
      setToken(data.access_token);
      setUser(data.user);
      setMessage(`Signed in as ${data.user.username} (${data.user.role}).`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleRegister(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const res = await fetch(`${getApiBaseUrl()}/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, username, password }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Registration failed");
      if (data.verification_token_preview) {
        setVerifyToken(data.verification_token_preview);
      }
      setMessage("Account created. Verify your email token below, then sign in.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleVerifyEmail() {
    if (!verifyToken) return;
    setBusy(true);
    setError(null);
    try {
      const res = await fetch(`${getApiBaseUrl()}/auth/verify-email`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: verifyToken }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Verification failed");
      setMessage("Email verified. You can now sign in.");
      setVerifyToken("");
      setMode("login");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleOwnerClaim(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const res = await fetch(`${getApiBaseUrl()}/admin/bootstrap/owner`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ setup_token: setupToken, email, username, password }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Owner bootstrap failed");
      setOwnerInitialized(true);
      // Automatically sign in as the newly claimed Owner account
      const loginRes = await fetch(`${getApiBaseUrl()}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      if (loginRes.ok) {
        const loginData = await loginRes.json();
        localStorage.setItem("neuron_access_token", loginData.access_token);
        setToken(loginData.access_token);
        setUser(loginData.user);
        setMode("login");
        setMessage("Permanent Super Admin (owner) account claimed and signed in! You can now open Super Admin.");
      } else {
        setUser(null);
        setMessage("Permanent Super Admin (owner) account claimed. Sign in with your new credentials.");
        setMode("login");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Owner bootstrap failed");
    } finally {
      setBusy(false);
    }
  }

  async function handlePasswordResetRequest(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = await fetch(`${getApiBaseUrl()}/auth/password-reset/request`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email }),
      });
      const data = await res.json();
      if (data.reset_token_preview) setResetToken(data.reset_token_preview);
      setMessage("If the account exists, a reset token has been issued.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reset request failed");
    } finally {
      setBusy(false);
    }
  }

  async function handlePasswordResetConfirm(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = await fetch(`${getApiBaseUrl()}/auth/password-reset/confirm`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: resetToken, new_password: password }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Reset confirmation failed");
      setMessage("Password updated. Sign in with your new password.");
      setMode("login");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reset confirmation failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleLogout() {
    if (token) {
      await fetch(`${getApiBaseUrl()}/auth/logout`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      }).catch(() => undefined);
    }
    localStorage.removeItem("neuron_access_token");
    setToken(null);
    setUser(null);
    setMessage("Signed out.");
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6 p-6 text-zinc-100">
      <div className="flex items-center justify-between border-b border-zinc-800 pb-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">NEURON Account &amp; Profile</h1>
          <p className="text-xs text-zinc-400">
            Public registration, per-user isolated workspace, and Super Admin authentication
          </p>
        </div>
        {!ownerInitialized && (
          <button
            onClick={() => setMode("owner_claim")}
            className="flex items-center gap-1.5 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-xs font-medium text-amber-300 hover:bg-amber-500/20"
          >
            <ShieldCheck className="h-3.5 w-3.5" />
            Claim Super Admin
          </button>
        )}
      </div>

      {message && (
        <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-300">
          {message}
        </div>
      )}
      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-300">
          {error}
        </div>
      )}

      {user && mode !== "owner_claim" ? (
        <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-cyan-500/15 text-cyan-400">
                <UserCheck className="h-5 w-5" />
              </div>
              <div>
                <div className="text-sm font-semibold">{user.username}</div>
                <div className="text-xs text-zinc-400">{user.email}</div>
              </div>
            </div>
            <span className="rounded-full border border-cyan-500/30 bg-cyan-500/10 px-3 py-1 text-xs font-medium uppercase text-cyan-300">
              {user.role}
            </span>
          </div>
          <div className="grid grid-cols-2 gap-3 text-xs text-zinc-400">
            <div>Status: <span className="text-zinc-200">{user.status}</span></div>
            <div>Email Verified: <span className="text-zinc-200">{user.email_verified ? "Yes" : "No"}</span></div>
            <div>User ID: <span className="font-mono text-zinc-300">{user.id}</span></div>
            <div>Last Login: <span className="text-zinc-200">{user.last_login_at || "Just now"}</span></div>
          </div>
          <button
            onClick={() => void handleLogout()}
            className="flex items-center gap-2 rounded-lg border border-zinc-700 bg-zinc-800/80 px-4 py-2 text-xs font-medium text-zinc-200 hover:bg-zinc-700"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        </div>
      ) : (
        <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-6 space-y-5">
          <div className="flex gap-2 border-b border-zinc-800 pb-3 text-xs">
            <button
              onClick={() => setMode("login")}
              className={`rounded-md px-3 py-1.5 font-medium ${mode === "login" ? "bg-cyan-500/20 text-cyan-300" : "text-zinc-400 hover:text-zinc-200"}`}
            >
              Sign In
            </button>
            <button
              onClick={() => setMode("register")}
              className={`rounded-md px-3 py-1.5 font-medium ${mode === "register" ? "bg-cyan-500/20 text-cyan-300" : "text-zinc-400 hover:text-zinc-200"}`}
            >
              Create Account
            </button>
            <button
              onClick={() => setMode("reset")}
              className={`rounded-md px-3 py-1.5 font-medium ${mode === "reset" ? "bg-cyan-500/20 text-cyan-300" : "text-zinc-400 hover:text-zinc-200"}`}
            >
              Forgot Password
            </button>
          </div>

          {mode === "login" && (
            <form onSubmit={(e) => void handleLogin(e)} className="space-y-3">
              <input
                type="email"
                required
                placeholder="Email address"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 text-xs text-zinc-100"
              />
              <input
                type="password"
                required
                placeholder="Password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 text-xs text-zinc-100"
              />
              <button
                disabled={busy}
                type="submit"
                className="flex items-center gap-2 rounded-lg bg-cyan-600 px-4 py-2 text-xs font-medium text-white hover:bg-cyan-500 disabled:opacity-50"
              >
                <KeyRound className="h-3.5 w-3.5" />
                Sign In
              </button>
            </form>
          )}

          {mode === "register" && (
            <div className="space-y-4">
              <form onSubmit={(e) => void handleRegister(e)} className="space-y-3">
                <input
                  type="email"
                  required
                  placeholder="Email address"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 text-xs text-zinc-100"
                />
                <input
                  type="text"
                  required
                  placeholder="Username (3-32 chars)"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 text-xs text-zinc-100"
                />
                <input
                  type="password"
                  required
                  minLength={10}
                  placeholder="Password (min 10 chars)"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 text-xs text-zinc-100"
                />
                <button
                  disabled={busy}
                  type="submit"
                  className="flex items-center gap-2 rounded-lg bg-cyan-600 px-4 py-2 text-xs font-medium text-white hover:bg-cyan-500 disabled:opacity-50"
                >
                  <UserPlus className="h-3.5 w-3.5" />
                  Create Public Account
                </button>
              </form>

              {verifyToken && (
                <div className="rounded-lg border border-zinc-700 bg-zinc-900/80 p-3 space-y-2">
                  <div className="text-[11px] text-zinc-400">Verification Token:</div>
                  <input
                    type="text"
                    value={verifyToken}
                    onChange={(e) => setVerifyToken(e.target.value)}
                    className="w-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1 font-mono text-[11px]"
                  />
                  <button
                    onClick={() => void handleVerifyEmail()}
                    className="rounded bg-emerald-600 px-3 py-1 text-xs font-medium text-white hover:bg-emerald-500"
                  >
                    Verify Email Now
                  </button>
                </div>
              )}
            </div>
          )}

          {mode === "reset" && (
            <div className="space-y-4">
              <form onSubmit={(e) => void handlePasswordResetRequest(e)} className="space-y-3">
                <input
                  type="email"
                  required
                  placeholder="Account email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 text-xs text-zinc-100"
                />
                <button
                  disabled={busy}
                  type="submit"
                  className="rounded-lg bg-zinc-700 px-4 py-2 text-xs font-medium text-white hover:bg-zinc-600"
                >
                  Request Reset Token
                </button>
              </form>
              {resetToken && (
                <form onSubmit={(e) => void handlePasswordResetConfirm(e)} className="space-y-3 border-t border-zinc-800 pt-3">
                  <input
                    type="text"
                    required
                    placeholder="Reset token"
                    value={resetToken}
                    onChange={(e) => setResetToken(e.target.value)}
                    className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 font-mono text-xs text-zinc-100"
                  />
                  <input
                    type="password"
                    required
                    minLength={10}
                    placeholder="New password (min 10 chars)"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 text-xs text-zinc-100"
                  />
                  <button
                    disabled={busy}
                    type="submit"
                    className="rounded-lg bg-cyan-600 px-4 py-2 text-xs font-medium text-white hover:bg-cyan-500"
                  >
                    Confirm Password Reset
                  </button>
                </form>
              )}
            </div>
          )}

          {mode === "owner_claim" && (
            <form onSubmit={(e) => void handleOwnerClaim(e)} className="space-y-3">
              <p className="text-xs text-amber-300">
                Enter the one-time setup token from <code>data/owner_setup_token.txt</code> to claim the permanent Super Admin account.
              </p>
              <input
                type="text"
                required
                placeholder="One-time setup token"
                value={setupToken}
                onChange={(e) => setSetupToken(e.target.value)}
                className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 font-mono text-xs text-zinc-100"
              />
              <input
                type="email"
                required
                placeholder="Owner email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 text-xs text-zinc-100"
              />
              <input
                type="text"
                required
                placeholder="Owner username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 text-xs text-zinc-100"
              />
              <input
                type="password"
                required
                minLength={10}
                placeholder="Owner password (min 10 chars)"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 text-xs text-zinc-100"
              />
              <button
                disabled={busy}
                type="submit"
                className="rounded-lg bg-amber-600 px-4 py-2 text-xs font-medium text-white hover:bg-amber-500"
              >
                Claim Permanent Owner Account
              </button>
            </form>
          )}
        </div>
      )}
    </div>
  );
}
