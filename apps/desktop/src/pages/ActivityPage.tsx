import { useEffect, useRef, useState } from "react";
import { Bell, Check, Clock, Radio, RefreshCw, X } from "lucide-react";
import {
  createEventsWebSocket,
  fetchNotifications,
  fetchRecentLiveEvents,
  updateNotificationStatus,
} from "../lib/api";
import type { LiveEvent, NotificationRecord } from "../lib/types";
import { recordDiagnostic } from "../lib/runtime/diagnostics";

export function ActivityPage() {
  const [events, setEvents] = useState<LiveEvent[]>([]);
  const [notifications, setNotifications] = useState<NotificationRecord[]>([]);
  const [filterType, setFilterType] = useState("");
  const [wsConnected, setWsConnected] = useState(false);
  const lastSeqRef = useRef(0);

  const loadSnapshot = async () => {
    const [list, notifs] = await Promise.all([
      fetchRecentLiveEvents(0),
      fetchNotifications(),
    ]);
    setEvents(list.slice().reverse());
    setNotifications(notifs);
    if (list.length > 0) {
      lastSeqRef.current = list[list.length - 1].seq;
    }
  };

  const handleNotif = async (id: string, status: "read" | "dismissed" | "snoozed") => {
    await updateNotificationStatus(id, status);
    setNotifications(await fetchNotifications());
  };

  useEffect(() => {
    void loadSnapshot().catch((err) => {
      recordDiagnostic("warn", `Activity snapshot failed: ${err instanceof Error ? err.message : "Unknown"}`);
    });
  }, []);

  useEffect(() => {
    let ws: WebSocket | null = null;
    let timer: number | null = null;
    let closed = false;

    const connect = () => {
      if (closed) return;
      ws = createEventsWebSocket(lastSeqRef.current);
      ws.onopen = () => setWsConnected(true);
      ws.onclose = () => {
        setWsConnected(false);
        if (!closed) {
          timer = window.setTimeout(connect, 3000);
        }
      };
      ws.onmessage = (msg) => {
        try {
          const ev = JSON.parse(msg.data) as LiveEvent;
          lastSeqRef.current = Math.max(lastSeqRef.current, ev.seq);
          setEvents((prev) => {
            if (prev.some((p) => p.event_id === ev.event_id)) return prev;
            return [ev, ...prev].slice(0, 200);
          });
        } catch {
          // ignore
        }
      };
    };

    connect();
    return () => {
      closed = true;
      if (timer) window.clearTimeout(timer);
      ws?.close();
    };
  }, []);

  const filtered = filterType
    ? events.filter((e) => e.event_type === filterType)
    : events;

  const eventTypes = Array.from(new Set(events.map((e) => e.event_type)));

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-lg font-semibold tracking-tight text-zinc-100">
            <Radio className={`h-4 w-4 ${wsConnected ? "text-emerald-400" : "text-zinc-500"}`} />
            Live Activity Engine
          </h1>
          <p className="text-xs text-zinc-400">
            Real-time WebSocket event stream ({wsConnected ? "Connected" : "Reconnecting..."})
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            value={filterType}
            onChange={(e) => setFilterType(e.target.value)}
            className="rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-1.5 text-xs text-zinc-200"
          >
            <option value="">All Event Types</option>
            {eventTypes.map((t) => (
              <option key={t} value={t}>{t}</option>
            ))}
          </select>
          <button
            type="button"
            onClick={() => void loadSnapshot()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-1.5 text-xs text-zinc-200"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Sync
          </button>
        </div>
      </div>

      <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4 space-y-2">
        <h2 className="flex items-center gap-2 text-xs font-semibold text-zinc-200">
          <Bell className="h-3.5 w-3.5 text-cyan-400" />
          Proactive Notification Center ({notifications.length})
        </h2>
        {notifications.length === 0 ? (
          <div className="text-xs text-zinc-500">No active notifications.</div>
        ) : (
          <div className="space-y-1.5">
            {notifications.map((n) => (
              <div key={n.id} className="flex items-start justify-between gap-3 rounded-lg border border-zinc-800 bg-obsidian-950 p-2.5 text-xs">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-zinc-100">{n.title}</span>
                    <span className="rounded bg-zinc-800 px-1.5 py-0.5 font-mono text-[10px] text-amber-300">{n.severity}</span>
                    <span className="font-mono text-[10px] text-zinc-500">{n.status}</span>
                  </div>
                  <p className="mt-0.5 text-[11px] text-zinc-400">{n.message}</p>
                </div>
                <div className="flex shrink-0 items-center gap-1">
                  <button type="button" onClick={() => void handleNotif(n.id, "read")} title="Mark read" className="rounded p-1 text-zinc-400 hover:bg-zinc-800"><Check className="h-3.5 w-3.5" /></button>
                  <button type="button" onClick={() => void handleNotif(n.id, "snoozed")} title="Snooze" className="rounded p-1 text-zinc-400 hover:bg-zinc-800"><Clock className="h-3.5 w-3.5" /></button>
                  <button type="button" onClick={() => void handleNotif(n.id, "dismissed")} title="Dismiss" className="rounded p-1 text-rose-400 hover:bg-zinc-800"><X className="h-3.5 w-3.5" /></button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="divide-y divide-zinc-800/70 rounded-xl border border-zinc-800/80 bg-obsidian-900/70">
        {filtered.length === 0 ? (
          <div className="p-8 text-center text-xs text-zinc-500">
            No live events emitted yet. Trigger an index, context preparation, or MCP test.
          </div>
        ) : (
          filtered.map((ev) => (
            <div key={ev.event_id} className="flex items-start justify-between gap-4 px-4 py-3 text-xs">
              <div className="space-y-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span className="rounded bg-zinc-800 px-1.5 py-0.5 font-mono text-[10px] text-cyan-300">
                    #{ev.seq} {ev.event_type}
                  </span>
                  <span className="font-mono text-[10px] text-zinc-400">{ev.operation_status}</span>
                  {ev.duration_ms !== null && (
                    <span className="font-mono text-[10px] text-zinc-500">{ev.duration_ms} ms</span>
                  )}
                </div>
                <div className="truncate font-mono text-[11px] text-zinc-400">
                  {JSON.stringify(ev.metadata)}
                </div>
              </div>
              <span className="shrink-0 font-mono text-[10px] text-zinc-500">
                {new Date(ev.timestamp).toLocaleTimeString()}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
