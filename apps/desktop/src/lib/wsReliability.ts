/**
 * ReliableWebSocket — hardened WebSocket client for NEURON TITAN X.
 *
 * Provides automatic reconnection with exponential backoff + jitter, heartbeat
 * health checks, event deduplication via sequence numbers, stale-connection
 * detection, and snapshot reconciliation after reconnection.
 *
 * A WebSocket event is never treated as proof of current application state.
 * After reconnection, the consumer must reconcile with authoritative backend
 * snapshots via the provided onReconcile callback.
 */
export type WsMessageHandler = (event: { event_type?: string; [key: string]: unknown }) => void;
export type WsStateChangeHandler = (state: "connected" | "reconnecting" | "disconnected") => void;

interface WsReliabilityOptions {
  url: string;
  onMessage: WsMessageHandler;
  onStateChange?: WsStateChangeHandler;
  onReconcile?: () => void | Promise<void>;
  initialLastSeq?: number;
  heartbeatIntervalMs?: number;
  reconnectBaseDelayMs?: number;
  reconnectMaxDelayMs?: number;
}

const DEFAULT_HEARTBEAT_MS = 30_000;
const DEFAULT_RECONNECT_BASE_MS = 1_000;
const DEFAULT_RECONNECT_MAX_MS = 30_000;

export class ReliableWebSocket {
  private ws: WebSocket | null = null;
  private readonly options: Required<
    Omit<WsReliabilityOptions, "initialLastSeq" | "onReconcile">
  > & {
    initialLastSeq: number;
    onReconcile?: () => void | Promise<void>;
  };
  private state: "connected" | "reconnecting" | "disconnected" = "disconnected";
  private reconnectAttempts = 0;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private heartbeatTimer: ReturnType<typeof setTimeout> | null = null;
  private heartbeatPongTimeout: ReturnType<typeof setTimeout> | null = null;
  private readonly processedSeqs: Set<number> = new Set();
  private lastSeq: number;
  private closedByUser = false;
  private readonly stateChangeCallbacks: Set<WsStateChangeHandler> = new Set();

  constructor(options: WsReliabilityOptions) {
    this.options = {
      url: options.url,
      onMessage: options.onMessage,
      onStateChange: options.onStateChange ?? (() => {}),
      onReconcile: options.onReconcile,
      initialLastSeq: options.initialLastSeq ?? 0,
      heartbeatIntervalMs: options.heartbeatIntervalMs ?? DEFAULT_HEARTBEAT_MS,
      reconnectBaseDelayMs: options.reconnectBaseDelayMs ?? DEFAULT_RECONNECT_BASE_MS,
      reconnectMaxDelayMs: options.reconnectMaxDelayMs ?? DEFAULT_RECONNECT_MAX_MS,
    };
    this.lastSeq = this.options.initialLastSeq;
  }

  // ------------------------------------------------------------------ lifecycle
  connect(): void {
    if (this.ws?.readyState === WebSocket.OPEN) return;
    this.closedByUser = false;
    this.state = "reconnecting";
    this.options.onStateChange("reconnecting");
    this.openSocket();
  }

  disconnect(): void {
    this.closedByUser = true;
    this.stopReconnectTimer();
    this.stopHeartbeat();
    this.closeSocket();
    this.state = "disconnected";
    this.options.onStateChange("disconnected");
  }

  private openSocket(): void {
    const ws = new WebSocket(this.options.url);
    this.ws = ws;

    ws.onopen = () => {
      this.reconnectAttempts = 0;
      this.state = "connected";
      this.options.onStateChange("connected");
      this.startHeartbeat();
      // Trigger snapshot reconciliation after reconnect.
      void this.options.onReconcile?.();
    };

    ws.onmessage = (event: MessageEvent) => {
      try {
        const parsed = JSON.parse(event.data) as {
          seq?: number;
          event_type?: string;
          [key: string]: unknown;
        };
        this.handleMessage(parsed);
      } catch {
        // Ignore malformed payloads — never let a bad event break the connection.
      }
    };

    ws.onclose = () => {
      this.stopHeartbeat();
      this.ws = null;
      if (this.closedByUser) {
        this.state = "disconnected";
        this.options.onStateChange("disconnected");
        return;
      }
      this.scheduleReconnect();
    };

    ws.onerror = () => {
      ws.close();
    };
  }

  private scheduleReconnect(): void {
    this.stopReconnectTimer();
    this.state = "reconnecting";
    this.options.onStateChange("reconnecting");

    const base = this.options.reconnectBaseDelayMs;
    const cap = this.options.reconnectMaxDelayMs;
    const backoff = Math.min(cap, base * Math.pow(2, this.reconnectAttempts));
    const jitter = Math.floor(Math.random() * backoff * 0.2);
    const delay = backoff + jitter;
    this.reconnectAttempts += 1;

    this.reconnectTimer = setTimeout(() => {
      this.openSocket();
    }, delay);
  }

  private stopReconnectTimer(): void {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
  }

  // ------------------------------------------------------------------ heartbeat
  private startHeartbeat(): void {
    this.stopHeartbeat();
    this.heartbeatTimer = setTimeout(() => this.sendPing(), this.options.heartbeatIntervalMs);
  }

  private stopHeartbeat(): void {
    if (this.heartbeatTimer) {
      clearTimeout(this.heartbeatTimer);
      this.heartbeatTimer = null;
    }
    if (this.heartbeatPongTimeout) {
      clearTimeout(this.heartbeatPongTimeout);
      this.heartbeatPongTimeout = null;
    }
  }

  private sendPing(): void {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return;
    try {
      this.ws.send(JSON.stringify({ type: "ping" }));
    } catch {
      // swallow
    }
    this.heartbeatPongTimeout = setTimeout(() => {
      this.staleConnection();
    }, this.options.heartbeatIntervalMs);
  }

  private handlePong(): void {
    if (this.heartbeatPongTimeout) {
      clearTimeout(this.heartbeatPongTimeout);
      this.heartbeatPongTimeout = null;
    }
    this.startHeartbeat();
  }

  private staleConnection(): void {
    this.stopHeartbeat();
    this.closeSocket();
    if (!this.closedByUser) {
      this.scheduleReconnect();
    }
  }

  // ------------------------------------------------------------------ message handling
  private handleMessage(parsed: { seq?: number; event_type?: string; [key: string]: unknown }): void {
    if (parsed.event_type === "pong" || parsed.type === "pong") {
      this.handlePong();
      return;
    }

    const seq = parsed.seq;
    if (typeof seq === "number") {
      if (this.processedSeqs.has(seq)) return;
      if (seq <= this.lastSeq) return;
      this.processedSeqs.add(seq);
      this.lastSeq = seq;
      if (this.processedSeqs.size > 1000) {
        const sorted = Array.from(this.processedSeqs).sort((a, b) => a - b);
        this.processedSeqs.clear();
        sorted.slice(-500).forEach((s) => this.processedSeqs.add(s));
      }
    }

    this.options.onMessage(parsed);
  }

  // ------------------------------------------------------------------ send / query
  send(payload: unknown): boolean {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return false;
    try {
      this.ws.send(JSON.stringify(payload));
      return true;
    } catch {
      return false;
    }
  }

  getState(): "connected" | "reconnecting" | "disconnected" {
    return this.state;
  }

  getLastSeq(): number {
    return this.lastSeq;
  }

  private closeSocket(): void {
    if (this.ws) {
      try {
        this.ws.close();
      } catch {
        // swallow
      }
      this.ws = null;
    }
  }

  onStateChange(handler: WsStateChangeHandler): () => void {
    this.stateChangeCallbacks.add(handler);
    return () => this.stateChangeCallbacks.delete(handler);
  }
}
