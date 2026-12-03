import { useEffect, useRef } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import * as THREE from "three";

export interface WorldPerfSnapshot {
  fps: number;
  frameMsAvg: number;
  frameMsP95: number;
  drawCalls: number;
  triangles: number;
  geometries: number;
  textures: number;
  programs: number;
  sceneObjects: number;
  skinnedMeshes: number;
  lights: number;
  shadowCastingLights: number;
  jsHeapMB: number | null;
  jsHeapLimitMB: number | null;
  dpr: number;
  sampledAt: string;
  windowFrames: number;
}

declare global {
  interface Window {
    __NEURON_WORLD_STATS__?: WorldPerfSnapshot;
    __NEURON_WORLD_HISTORY__?: WorldPerfSnapshot[];
  }
}

interface WorldPerfProbeProps {
  /** Called roughly once per second with the latest snapshot (for an on-screen HUD). */
  onSample?: (snap: WorldPerfSnapshot) => void;
  /** Sampling window in milliseconds. */
  windowMs?: number;
}

const HISTORY_LIMIT = 600;

/**
 * Read-only render statistics probe. It never changes the scene. Values come from
 * `renderer.info` and `performance.memory` (Chromium/WebView only; null elsewhere).
 */
export function WorldPerfProbe({ onSample, windowMs = 1000 }: WorldPerfProbeProps) {
  const { gl, scene } = useThree();
  const frameTimes = useRef<number[]>([]);
  const windowStart = useRef(performance.now());
  const lastFrame = useRef(performance.now());
  const onSampleRef = useRef(onSample);
  onSampleRef.current = onSample;

  useEffect(() => {
    window.__NEURON_WORLD_HISTORY__ = [];
    return () => {
      delete window.__NEURON_WORLD_STATS__;
      delete window.__NEURON_WORLD_HISTORY__;
    };
  }, []);

  useFrame(() => {
    const now = performance.now();
    frameTimes.current.push(now - lastFrame.current);
    lastFrame.current = now;

    if (now - windowStart.current < windowMs) return;

    const times = frameTimes.current;
    const total = times.reduce((a, b) => a + b, 0);
    const avg = total / Math.max(1, times.length);
    const sorted = [...times].sort((a, b) => a - b);
    const p95 = sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.95))] ?? 0;

    let objects = 0;
    let skinned = 0;
    let lights = 0;
    let shadowLights = 0;
    scene.traverse((o) => {
      objects += 1;
      if ((o as THREE.SkinnedMesh).isSkinnedMesh) skinned += 1;
      if ((o as THREE.Light).isLight) {
        lights += 1;
        if ((o as THREE.Light).castShadow) shadowLights += 1;
      }
    });

    const mem = (performance as unknown as { memory?: { usedJSHeapSize: number; jsHeapSizeLimit: number } }).memory;
    const info = gl.info;

    const snap: WorldPerfSnapshot = {
      fps: Math.round((times.length / (total / 1000)) * 10) / 10,
      frameMsAvg: Math.round(avg * 100) / 100,
      frameMsP95: Math.round(p95 * 100) / 100,
      drawCalls: info.render.calls,
      triangles: info.render.triangles,
      geometries: info.memory.geometries,
      textures: info.memory.textures,
      programs: info.programs?.length ?? 0,
      sceneObjects: objects,
      skinnedMeshes: skinned,
      lights,
      shadowCastingLights: shadowLights,
      jsHeapMB: mem ? Math.round((mem.usedJSHeapSize / 1048576) * 10) / 10 : null,
      jsHeapLimitMB: mem ? Math.round((mem.jsHeapSizeLimit / 1048576) * 10) / 10 : null,
      dpr: gl.getPixelRatio(),
      sampledAt: new Date().toISOString(),
      windowFrames: times.length,
    };

    window.__NEURON_WORLD_STATS__ = snap;
    const hist = window.__NEURON_WORLD_HISTORY__ ?? (window.__NEURON_WORLD_HISTORY__ = []);
    hist.push(snap);
    if (hist.length > HISTORY_LIMIT) hist.shift();
    onSampleRef.current?.(snap);

    frameTimes.current = [];
    windowStart.current = now;
  });

  return null;
}
