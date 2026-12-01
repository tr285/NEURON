import { Layers } from "lucide-react";

interface SectionPageProps {
  title: string;
  description: string;
  tables: string[];
  rowCount: number;
}

export function SectionPage({
  title,
  description,
  tables,
  rowCount,
}: SectionPageProps) {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-lg font-semibold tracking-tight text-zinc-100">
          {title}
        </h1>
        <p className="text-xs text-zinc-400">{description}</p>
      </div>

      <div className="rounded-xl border border-dashed border-zinc-800 bg-obsidian-900/40 p-8 text-center">
        <div className="mx-auto flex h-10 w-10 items-center justify-center rounded-xl bg-zinc-800/80 text-zinc-400">
          <Layers className="h-5 w-5" />
        </div>
        <h2 className="mt-3 text-sm font-medium text-zinc-200">
          Phase 1 Schema Provisioned — Ready for Phase 2
        </h2>
        <p className="mx-auto mt-1 max-w-md text-xs leading-relaxed text-zinc-400">
          No records indexed yet ({rowCount} rows). The SQLite tables for this
          module are initialized, migrated, and verified for Phase 2+ ingestion.
        </p>
        <div className="mt-4 flex flex-wrap justify-center gap-2">
          {tables.map((t) => (
            <span
              key={t}
              className="rounded-md border border-zinc-800 bg-obsidian-950 px-2.5 py-1 font-mono text-[11px] text-zinc-400"
            >
              {t}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
