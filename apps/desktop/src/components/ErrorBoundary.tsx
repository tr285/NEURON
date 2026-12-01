import React from "react";
import { AlertTriangle, RefreshCw } from "lucide-react";
import { recordDiagnostic } from "../lib/runtime/diagnostics";

interface ErrorBoundaryProps {
  children: React.ReactNode;
  title?: string;
  onReset?: () => void;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

export class ErrorBoundary extends React.Component<
  ErrorBoundaryProps,
  ErrorBoundaryState
> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, info: React.ErrorInfo): void {
    recordDiagnostic("error", `${this.props.title ?? "ErrorBoundary"}: ${error.message}`);
    console.error("NEURON UI ErrorBoundary caught:", error, info.componentStack);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex h-full min-h-[240px] w-full items-center justify-center bg-obsidian-950 p-6 text-zinc-100">
          <div className="max-w-lg space-y-3 rounded-xl border border-rose-500/30 bg-obsidian-900 p-5">
            <div className="flex items-center gap-2 text-sm font-semibold text-rose-300">
              <AlertTriangle className="h-4 w-4 shrink-0" />
              <span>{this.props.title ?? "NEURON Interface Recovery"}</span>
            </div>
            <p className="font-mono text-xs text-zinc-300">
              {this.state.error?.message ?? "An unexpected rendering error occurred."}
            </p>
            {(window.location.hostname === "127.0.0.1" || window.location.hostname === "localhost") &&
              this.state.error?.stack && (
              <pre className="max-h-40 overflow-auto rounded bg-obsidian-950 p-2 font-mono text-[10px] text-zinc-400">
                {this.state.error.stack}
              </pre>
            )}
            <div className="flex items-center gap-2 pt-1">
              <button
                type="button"
                onClick={() => {
                  this.setState({ hasError: false, error: null });
                  this.props.onReset?.();
                }}
                className="inline-flex items-center gap-1.5 rounded-lg bg-zinc-800 px-3 py-1.5 text-xs text-zinc-100 hover:bg-zinc-700"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                Retry Component
              </button>
              <button
                type="button"
                onClick={() => window.location.reload()}
                className="rounded-lg border border-zinc-700 px-3 py-1.5 text-xs text-zinc-300 hover:bg-zinc-800"
              >
                Reload App
              </button>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
