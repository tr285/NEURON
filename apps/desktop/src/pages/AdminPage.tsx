import { useCallback, useEffect, useState } from "react";
import { RefreshCw, ShieldAlert, ShieldCheck, Trash2, UserCheck, UserX } from "lucide-react";
import { getApiBase } from "@shared/runtimeConfig";

function getApiBaseUrl(): string {
  return getApiBase();
}

interface AdminUserRow {
  id: string;
  email: string;
  username: string;
  role: string;
  status: string;
  email_verified: boolean;
  created_at: string;
  last_login_at: string | null;
}

interface AdminStats {
  total_users: number;
  active_users: number;
  suspended_users: number;
  active_sessions: number;
  app_version?: string;
}

interface AuditLogRow {
  id: string;
  actor_user_id: string;
  action: string;
  target_user_id: string | null;
  details_json: string;
  created_at: string;
}

export function AdminPage() {
  const token = localStorage.getItem("neuron_access_token");
  const [authorized, setAuthorized] = useState<boolean | null>(null);
  const [role, setRole] = useState<string | null>(null);
  const [users, setUsers] = useState<AdminUserRow[]>([]);
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [logs, setLogs] = useState<AuditLogRow[]>([]);
  const [search, setSearch] = useState("");
  const [error, setError] = useState<string | null>(null);

  const loadAdminData = useCallback(async () => {
    if (!token) {
      setAuthorized(false);
      return;
    }
    try {
      const apiBase = getApiBaseUrl();
      const meRes = await fetch(`${apiBase}/auth/me`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!meRes.ok) {
        setAuthorized(false);
        return;
      }
      const me = await meRes.json();
      const userRole = me.user?.role;
      setRole(userRole);
      if (userRole !== "owner" && userRole !== "admin") {
        setAuthorized(false);
        return;
      }
      setAuthorized(true);
      const headers = { Authorization: `Bearer ${token}` };
      const [uRes, sRes, lRes] = await Promise.all([
        fetch(`${apiBase}/admin/users${search ? `?q=${encodeURIComponent(search)}` : ""}`, { headers }),
        fetch(`${apiBase}/admin/stats`, { headers }),
        fetch(`${apiBase}/admin/audit-logs?limit=50`, { headers }),
      ]);
      if (uRes.ok) setUsers(await uRes.json());
      if (sRes.ok) setStats(await sRes.json());
      if (lRes.ok) setLogs(await lRes.json());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load admin console");
    }
  }, [search, token]);

  useEffect(() => {
    void loadAdminData();
  }, [loadAdminData]);

  async function mutateUser(path: string, method: "POST" | "PUT" | "DELETE", body?: object) {
    if (!token) return;
    setError(null);
    const apiBase = getApiBaseUrl();
    const res = await fetch(`${apiBase}${path}`, {
      method,
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      setError(data.detail || `Action failed (${res.status})`);
      return;
    }
    await loadAdminData();
  }

  if (authorized === null) {
    return <div className="p-6 text-xs text-zinc-400">Verifying administrator privileges...</div>;
  }

  if (!authorized) {
    return (
      <div className="mx-auto max-w-xl p-6">
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-6 text-rose-200 space-y-2">
          <div className="flex items-center gap-2 text-sm font-semibold">
            <ShieldAlert className="h-4 w-4 text-rose-400" />
            Super Admin Access Required
          </div>
          <p className="text-xs text-rose-200/80">
            Sign in with an <code>owner</code> or <code>admin</code> account in the Account section to access governance controls.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 p-6 text-zinc-100">
      <div className="flex items-center justify-between border-b border-zinc-800 pb-4">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-semibold">
            <ShieldCheck className="h-5 w-5 text-amber-400" />
            NEURON Super Admin Console
          </h1>
          <p className="text-xs text-zinc-400">
            Signed in as <span className="font-semibold uppercase text-amber-300">{role}</span> — Owner privileges are permanently protected
          </p>
        </div>
        <button
          onClick={() => void loadAdminData()}
          className="flex items-center gap-1.5 rounded-lg border border-zinc-700 bg-zinc-800 px-3 py-1.5 text-xs hover:bg-zinc-700"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2 text-xs text-rose-300">
          {error}
        </div>
      )}

      {stats && (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4">
            <div className="text-[11px] text-zinc-400">Total Users</div>
            <div className="mt-1 text-2xl font-semibold">{stats.total_users}</div>
          </div>
          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4">
            <div className="text-[11px] text-zinc-400">Active Users</div>
            <div className="mt-1 text-2xl font-semibold text-emerald-400">{stats.active_users}</div>
          </div>
          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4">
            <div className="text-[11px] text-zinc-400">Suspended</div>
            <div className="mt-1 text-2xl font-semibold text-amber-400">{stats.suspended_users}</div>
          </div>
          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4">
            <div className="text-[11px] text-zinc-400">Active Sessions</div>
            <div className="mt-1 text-2xl font-semibold text-cyan-400">{stats.active_sessions}</div>
          </div>
        </div>
      )}

      <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-3">
        <div className="flex items-center justify-between gap-4">
          <h2 className="text-sm font-semibold">Registered Users</h2>
          <input
            type="text"
            placeholder="Search email or username..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-64 rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-1.5 text-xs text-zinc-100"
          />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-zinc-800 text-zinc-400">
              <tr>
                <th className="py-2">User</th>
                <th className="py-2">Role</th>
                <th className="py-2">Status</th>
                <th className="py-2 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-800/70">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-2.5">
                    <div className="font-medium text-zinc-100">{u.username}</div>
                    <div className="text-[11px] text-zinc-400">{u.email}</div>
                  </td>
                  <td className="py-2.5 uppercase font-mono text-[11px]">{u.role}</td>
                  <td className="py-2.5">
                    <span className={u.status === "active" ? "text-emerald-400" : "text-amber-400"}>
                      {u.status}
                    </span>
                  </td>
                  <td className="py-2.5 text-right space-x-2">
                    {u.role !== "owner" && (
                      <>
                        {u.status === "active" ? (
                          <button
                            onClick={() => void mutateUser(`/admin/users/${u.id}/suspend`, "POST")}
                            className="inline-flex items-center gap-1 rounded border border-amber-500/40 px-2 py-1 text-[11px] text-amber-300 hover:bg-amber-500/10"
                          >
                            <UserX className="h-3 w-3" /> Suspend
                          </button>
                        ) : (
                          <button
                            onClick={() => void mutateUser(`/admin/users/${u.id}/restore`, "POST")}
                            className="inline-flex items-center gap-1 rounded border border-emerald-500/40 px-2 py-1 text-[11px] text-emerald-300 hover:bg-emerald-500/10"
                          >
                            <UserCheck className="h-3 w-3" /> Restore
                          </button>
                        )}
                        {role === "owner" && (
                          <button
                            onClick={() =>
                              void mutateUser(`/admin/users/${u.id}/role`, "PUT", {
                                role: u.role === "admin" ? "user" : "admin",
                              })
                            }
                            className="inline-flex items-center gap-1 rounded border border-cyan-500/40 px-2 py-1 text-[11px] text-cyan-300 hover:bg-cyan-500/10"
                          >
                            {u.role === "admin" ? "Demote" : "Make Admin"}
                          </button>
                        )}
                        <button
                          onClick={() => void mutateUser(`/admin/users/${u.id}?confirm=true`, "DELETE")}
                          className="inline-flex items-center gap-1 rounded border border-rose-500/40 px-2 py-1 text-[11px] text-rose-300 hover:bg-rose-500/10"
                        >
                          <Trash2 className="h-3 w-3" /> Delete
                        </button>
                      </>
                    )}
                    {u.role === "owner" && (
                      <span className="text-[11px] text-amber-400">Protected Owner</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-3">
        <h2 className="text-sm font-semibold">Recent Admin Audit Logs</h2>
        <div className="max-h-56 overflow-y-auto space-y-1.5 text-[11px] font-mono text-zinc-300">
          {logs.map((l) => (
            <div key={l.id} className="rounded bg-zinc-900/80 px-3 py-1.5">
              [{l.created_at}] {l.action} actor={l.actor_user_id.slice(0, 8)} target={(l.target_user_id || "-").slice(0, 8)}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
