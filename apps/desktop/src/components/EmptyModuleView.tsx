import type { LucideIcon } from "lucide-react";

interface EmptyModuleViewProps {
  title: string;
  subtitle: string;
  description: string;
  icon: LucideIcon;
  tableLabel?: string;
  rowCount?: number;
}

export function EmptyModuleView({
  title,
  subtitle,
  description,
  icon: Icon,
  tableLabel,
  rowCount,
}: EmptyModuleViewProps) {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-zinc-100">{title}</h1>
        <p className="mt-0.5 text-xs text-zinc-400">{subtitle}</p>
      </div>

      <div className="flex flex-col items-start justify-center rounded-xl border border-dashed border-zinc-800 bg-zinc-900/30 p-8">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg border border-zinc-800 bg-zinc-900 text-zinc-400">
          <Icon className="h-5 w-5" aria-hidden="true" />
        </div>
        <h2 className="mt-4 text-sm font-medium text-zinc-200">
          Phase 1 Foundation Ready — No Active Data Yet
        </h2>
        <p className="mt-1.5 max-w-xl text-xs leading-relaxed text-zinc-400">{description}</p>
        {tableLabel !== undefined && rowCount !== undefined && (
          <div className="mt-4 rounded-md border border-zinc-800 bg-zinc-950/70 px-3 py-1.5 font-mono-code text-[11px] text-zinc-400">
            SQLite <span className="text-zinc-200">{tableLabel}</span>: {rowCount} records
          </div>
        )}
      </div>
    </div>
  );
}
