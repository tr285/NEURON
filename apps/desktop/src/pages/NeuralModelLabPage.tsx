import { useEffect, useState } from "react";
import { Layers, Upload } from "lucide-react";
import { inspectCnnPipeline } from "../lib/api";
import type { CNNInspectResult } from "../lib/types";

function MatrixHeatmap({ grid, title }: { grid: number[][]; title: string }) {
  const flat = grid.flat();
  const maxVal = Math.max(0.0001, ...flat.map((v) => Math.abs(v)));
  return (
    <div className="rounded-lg border border-zinc-800 bg-obsidian-950 p-3">
      <div className="mb-2 font-mono text-[11px] text-zinc-300">
        {title} ({grid.length}×{grid[0]?.length ?? 0})
      </div>
      <div
        className="grid gap-[1px]"
        style={{ gridTemplateColumns: `repeat(${grid[0]?.length ?? 1}, minmax(0, 1fr))` }}
      >
        {flat.map((val, idx) => {
          const intensity = Math.min(1, Math.abs(val) / maxVal);
          return (
            <div
              key={idx}
              className="aspect-square rounded-[1px]"
              style={{ backgroundColor: `rgba(34, 211, 238, ${0.08 + intensity * 0.92})` }}
              title={val.toFixed(3)}
            />
          );
        })}
      </div>
    </div>
  );
}

export function NeuralModelLabPage() {
  const [data, setData] = useState<CNNInspectResult | null>(null);
  const [selectedLayer, setSelectedLayer] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void inspectCnnPipeline()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load CNN Lab"));
  }, []);

  const handleImageUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const img = new Image();
    img.onload = () => {
      const canvas = document.createElement("canvas");
      canvas.width = 16;
      canvas.height = 16;
      const ctx = canvas.getContext("2d");
      if (!ctx) return;
      ctx.drawImage(img, 0, 0, 16, 16);
      const px = ctx.getImageData(0, 0, 16, 16).data;
      const matrix: number[][] = [];
      for (let r = 0; r < 16; r++) {
        const row: number[] = [];
        for (let c = 0; c < 16; c++) {
          const i = (r * 16 + c) * 4;
          const lum = (0.299 * px[i] + 0.587 * px[i + 1] + 0.114 * px[i + 2]) / 255;
          row.push(Number(lum.toFixed(3)));
        }
        matrix.push(row);
      }
      void inspectCnnPipeline(matrix, file.name).then(setData);
    };
    img.src = URL.createObjectURL(file);
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-lg font-semibold tracking-tight text-zinc-100">
            <Layers className="h-5 w-5 text-cyan-400" />
            Neural Model Lab (2D CNN Pipeline)
          </h1>
          <p className="text-xs text-zinc-400">
            Inspect Input → Conv2D + ReLU → MaxPool2D → Flatten → Dense + Softmax
          </p>
        </div>

        <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-cyan-600 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-cyan-500">
          <Upload className="h-3.5 w-3.5" />
          Load Image (16×16)
          <input type="file" accept="image/*" onChange={handleImageUpload} className="hidden" />
        </label>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2 text-xs text-rose-200">
          {error}
        </div>
      )}

      {data && (
        <>
          <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-2 text-xs text-amber-200">
            <strong>{data.mode === "demonstration" ? "Demonstration Mode" : `Image Input (${data.input_label})`}:</strong>{" "}
            {data.disclaimer}
          </div>

          {/* Layer Progression */}
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
            {data.layers.map((layer, idx) => (
              <button
                key={layer.name}
                type="button"
                onClick={() => setSelectedLayer(idx)}
                className={`rounded-xl border p-3 text-left transition-colors ${
                  selectedLayer === idx
                    ? "border-cyan-500/60 bg-obsidian-900"
                    : "border-zinc-800/80 bg-obsidian-900/50 hover:border-zinc-700"
                }`}
              >
                <div className="text-xs font-semibold text-zinc-100">{layer.name}</div>
                <div className="mt-1 font-mono text-[10px] text-cyan-300">
                  [{layer.shape.join(" × ")}]
                </div>
              </button>
            ))}
          </div>

          {/* Feature Maps */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <MatrixHeatmap grid={data.input_grid} title="Input Grid" />
            {Object.entries(data.feature_maps).map(([name, fmap]) => (
              <MatrixHeatmap key={name} grid={fmap} title={`Conv2D+ReLU: ${name}`} />
            ))}
          </div>

          {/* Output Probabilities */}
          <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4 space-y-2">
            <h2 className="text-xs font-semibold text-zinc-200">
              Output Probabilities (Softmax)
            </h2>
            <div className="space-y-2">
              {data.predictions.map((p) => (
                <div key={p.label} className="space-y-1">
                  <div className="flex justify-between font-mono text-[11px] text-zinc-300">
                    <span>{p.label}</span>
                    <span>{(p.probability * 100).toFixed(1)}%</span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-zinc-800">
                    <div
                      className="h-full bg-cyan-500"
                      style={{ width: `${Math.round(p.probability * 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
