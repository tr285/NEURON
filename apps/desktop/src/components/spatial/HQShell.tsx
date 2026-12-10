import { useEffect, useState, useCallback } from "react";
import { Canvas } from "@react-three/fiber";
import { Stars } from "@react-three/drei";
import { applyNeuronTheme, NEURON_COLORS, NEURON_LAYOUT, neuronGlassStyle } from "../../lib/neuronTheme";
import { motion, AnimatePresence } from "framer-motion";

export type RenderQuality = "high" | "balanced" | "performance" | "2d";

const QUALITY_PRESETS: Record<RenderQuality, { stars: number; torusRings: number; animationSpeed: number }> = {
  high: { stars: 2000, torusRings: 3, animationSpeed: 1.0 },
  balanced: { stars: 1000, torusRings: 2, animationSpeed: 0.6 },
  performance: { stars: 400, torusRings: 1, animationSpeed: 0.3 },
  "2d": { stars: 0, torusRings: 0, animationSpeed: 0.0 },
};

export interface HQShellProps {
  children: React.ReactNode;
  headerLeft?: React.ReactNode;
  headerRight?: React.ReactNode;
  quality?: RenderQuality;
  onQualityChange?: (q: RenderQuality) => void;
}

export function HQShell({ children, headerLeft, headerRight, quality = "high", onQualityChange }: HQShellProps) {
  applyNeuronTheme();
  const [worldReady, setWorldReady] = useState(false);
  const preset = QUALITY_PRESETS[quality];
  const is2d = quality === "2d";

  useEffect(() => {
    const t = setTimeout(() => setWorldReady(true), 400);
    return () => clearTimeout(t);
  }, []);

  const handleQualityChange = useCallback((q: RenderQuality) => {
    onQualityChange?.(q);
  }, [onQualityChange]);

  return (
    <div style={{ ...neuronGlassStyle({ background: NEURON_COLORS.obsidian }), width: "100vw", height: "100vh", position: "fixed", left: 0, top: 0, zIndex: 0, pointerEvents: is2d ? "none" : "auto" }}>
      {!is2d && worldReady && (
        <div style={{ position: "absolute", inset: 0, zIndex: 0, opacity: 1, transition: "opacity 0.6s ease" }}>
          <Canvas camera={{ position: [0, 0, 34], fov: 45 }} shadows>
            <ambientLight intensity={0.35} color="#ffffff" />
            <pointLight position={[0, 20, 10]} intensity={1.2} color="#38bdf8" />
            <pointLight position={[0, -10, 10]} intensity={0.6} color="#a78bfa" />
            <Stars radius={100} depth={50} count={preset.stars} factor={4} saturation={0} fade speed={preset.animationSpeed} />
            <fog attach="fog" args={[30, 60, 0x07090f]} />
            <mesh rotation={[-Math.PI / 2, 0, 0]}>
              <planeGeometry args={[200, 200]} />
              <meshStandardMaterial color="#0c101b" roughness={0.35} metalness={0.55} />
            </mesh>
            {[1, 2, 3].slice(0, preset.torusRings).map((i) => (
              <mesh key={i} position={[0, 4 + i * 2, 0]} rotation={[Math.PI / 2, 0, 0]}>
                <torusGeometry args={[14 + i * 2, 0.06, 16, 100]} />
                <meshStandardMaterial color="#38bdf8" emissive="#38bdf8" emissiveIntensity={0.25} transparent opacity={0.35} />
              </mesh>
            ))}
          </Canvas>
        </div>
      )}
      {/* Top command header */}
      <div style={{ position: "fixed", left: NEURON_LAYOUT.shellWidth, top: 0, right: 0, height: NEURON_LAYOUT.headerHeight, zIndex: 35, display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 24px", ...neuronGlassStyle({ pointerEvents: "auto", background: `rgba(7, 9, 15, 0.72)` }) }}>
        <div style={{ display: "flex", alignItems: "center", gap: 14, flex: 1 }}>
          {headerLeft}
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 11, color: NEURON_COLORS.textSecondary }}>
            <span style={{ fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.08 }}>Quality</span>
            <select
              value={quality}
              onChange={(e) => handleQualityChange(e.target.value as RenderQuality)}
              style={{
                fontSize: 10,
                padding: "2px 6px",
                borderRadius: 4,
                border: `1px solid ${NEURON_COLORS.borderGlass}`,
                background: NEURON_COLORS.obsidianCard,
                color: NEURON_COLORS.textPrimary,
                cursor: "pointer",
              }}
            >
              {["high", "balanced", "performance", "2d"].map((q) => (
                <option key={q} value={q}>
                  {q.charAt(0).toUpperCase() + q.slice(1)}
                </option>
              ))}
            </select>
          </div>
          {headerRight}
        </div>
      </div>
      {/* Main content area - inset for shell + header */}
      <main style={{ marginLeft: NEURON_LAYOUT.shellWidth, marginTop: NEURON_LAYOUT.headerHeight, height: `calc(100vh - ${NEURON_LAYOUT.headerHeight}px)`, overflow: "hidden", position: "relative", zIndex: 10 }}>
        <AnimatePresence>
          {worldReady || is2d ? (
            <motion.div key="content" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }} style={{ height: "100%", width: "100%" }}>
              {children}
            </motion.div>
          ) : null}
        </AnimatePresence>
      </main>
    </div>
  );
}
