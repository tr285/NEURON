import * as THREE from "three";

export interface ArchitecturalTextures {
  stoneMap: THREE.CanvasTexture;
  woodMap: THREE.CanvasTexture;
  concreteMap: THREE.CanvasTexture;
  dispose: () => void;
}

function makeCanvasTexture(
  width: number,
  height: number,
  draw: (ctx: CanvasRenderingContext2D, w: number, h: number) => void,
  repeatX = 4,
  repeatY = 4
): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  if (ctx) draw(ctx, width, height);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.anisotropy = 4;
  return tex;
}

/**
 * Generates lightweight procedural PBR architectural surface textures (stone tile,
 * warm oak wood grain, and soft white architectural concrete) with zero external asset weight.
 */
export function createArchitecturalTextures(): ArchitecturalTextures {
  const stoneMap = makeCanvasTexture(
    256,
    256,
    (ctx, w, h) => {
      ctx.fillStyle = "#ebe6dd";
      ctx.fillRect(0, 0, w, h);
      // Subtle travertine tonal veining
      for (let i = 0; i < 65; i++) {
        ctx.fillStyle = i % 2 === 0 ? "rgba(180,170,155,0.12)" : "rgba(255,252,246,0.16)";
        const y = (i * 19) % h;
        ctx.fillRect(0, y, w, 2 + (i % 4));
      }
      // Crisp stone tile seams
      ctx.strokeStyle = "rgba(140,132,120,0.22)";
      ctx.lineWidth = 1;
      for (let x = 0; x <= w; x += 64) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, h);
        ctx.stroke();
      }
      for (let y = 0; y <= h; y += 64) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
        ctx.stroke();
      }
    },
    10,
    10
  );

  const woodMap = makeCanvasTexture(
    256,
    256,
    (ctx, w, h) => {
      ctx.fillStyle = "#8a5c3a";
      ctx.fillRect(0, 0, w, h);
      // Warm natural walnut grain planks
      for (let y = 0; y < h; y += 2) {
        const shade = Math.sin(y * 0.28) * 11 + Math.cos(y * 0.11) * 7;
        ctx.fillStyle = `rgb(${138 + shade}, ${92 + shade * 0.72}, ${58 + shade * 0.5})`;
        ctx.fillRect(0, y, w, 2);
      }
      ctx.strokeStyle = "rgba(54,30,14,0.28)";
      ctx.lineWidth = 1;
      for (let y = 0; y <= h; y += 32) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
        ctx.stroke();
      }
    },
    6,
    6
  );

  const concreteMap = makeCanvasTexture(
    256,
    256,
    (ctx, w, h) => {
      ctx.fillStyle = "#f4f6f9";
      ctx.fillRect(0, 0, w, h);
      for (let i = 0; i < 420; i++) {
        const x = (i * 53) % w;
        const y = (i * 97) % h;
        ctx.fillStyle = i % 2 === 0 ? "rgba(160,174,192,0.08)" : "rgba(255,255,255,0.18)";
        ctx.fillRect(x, y, 6, 3);
      }
      // Subtle architectural panel joints
      ctx.strokeStyle = "rgba(148,163,184,0.16)";
      ctx.lineWidth = 1;
      ctx.strokeRect(0.5, 0.5, w - 1, h - 1);
      ctx.beginPath();
      ctx.moveTo(w / 2, 0);
      ctx.lineTo(w / 2, h);
      ctx.stroke();
    },
    5,
    5
  );

  return {
    stoneMap,
    woodMap,
    concreteMap,
    dispose: () => {
      stoneMap.dispose();
      woodMap.dispose();
      concreteMap.dispose();
    },
  };
}
