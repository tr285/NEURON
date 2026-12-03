import * as THREE from "three";

export interface PbrTextureSet {
  map?: THREE.CanvasTexture;
  bumpMap: THREE.CanvasTexture;
  roughnessMap: THREE.CanvasTexture;
}

const textureSetCache = new Map<string, PbrTextureSet>();

function makeCanvas(size = 512): [HTMLCanvasElement, CanvasRenderingContext2D | null] {
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  return [canvas, canvas.getContext("2d")];
}

function finalizeTex(
  canvas: HTMLCanvasElement,
  repeatX: number,
  repeatY: number,
  isColor: boolean
): THREE.CanvasTexture {
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.anisotropy = 4;
  tex.colorSpace = isColor ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  tex.needsUpdate = true;
  return tex;
}

/** Deterministic pseudo-noise so textures look crisp without random flicker across reloads. */
function hash2(x: number, y: number): number {
  const n = Math.sin(x * 127.1 + y * 311.7) * 43758.5453;
  return n - Math.floor(n);
}

/**
 * Honed dark architectural basalt / slate laboratory floor tiles (albedo, bump, roughness).
 */
export function getFloorPbrTextures(): PbrTextureSet {
  const existing = textureSetCache.get("floor");
  if (existing) return existing;

  const size = 512;
  const [albedoC, aCtx] = makeCanvas(size);
  const [bumpC, bCtx] = makeCanvas(size);
  const [roughC, rCtx] = makeCanvas(size);

  if (aCtx && bCtx && rCtx) {
    aCtx.fillStyle = "#161d29";
    aCtx.fillRect(0, 0, size, size);
    bCtx.fillStyle = "#888888";
    bCtx.fillRect(0, 0, size, size);
    rCtx.fillStyle = "#767676";
    rCtx.fillRect(0, 0, size, size);

    const tiles = 4;
    const tile = size / tiles;
    for (let ty = 0; ty < tiles; ty++) {
      for (let tx = 0; tx < tiles; tx++) {
        const shade = (hash2(tx, ty) - 0.5) * 10;
        const base = Math.round(24 + shade);
        aCtx.fillStyle = `rgb(${base}, ${base + 7}, ${base + 16})`;
        aCtx.fillRect(tx * tile + 3, ty * tile + 3, tile - 6, tile - 6);

        const rVal = Math.round(115 + (hash2(tx + 9, ty + 3) - 0.5) * 28);
        rCtx.fillStyle = `rgb(${rVal}, ${rVal}, ${rVal})`;
        rCtx.fillRect(tx * tile + 3, ty * tile + 3, tile - 6, tile - 6);

        // Micro mineral grain per tile
        for (let i = 0; i < 450; i++) {
          const px = tx * tile + 4 + Math.floor(hash2(i, tx * 17 + ty) * (tile - 8));
          const py = ty * tile + 4 + Math.floor(hash2(ty * 31 + i, tx) * (tile - 8));
          const v = hash2(px, py) > 0.5 ? 255 : 0;
          aCtx.fillStyle = `rgba(${v},${v},${v},0.025)`;
          aCtx.fillRect(px, py, 2, 2);
          bCtx.fillStyle = `rgba(${v},${v},${v},0.06)`;
          bCtx.fillRect(px, py, 2, 2);
        }
      }
    }

    // Recessed matte tile grout lines
    aCtx.strokeStyle = "#0b0f17";
    aCtx.lineWidth = 4;
    bCtx.strokeStyle = "#2b2b2b";
    bCtx.lineWidth = 5;
    rCtx.strokeStyle = "#dcdcdc";
    rCtx.lineWidth = 4;
    for (let i = 0; i <= tiles; i++) {
      const p = i * tile;
      for (const c of [aCtx, bCtx, rCtx]) {
        c.beginPath();
        c.moveTo(p, 0);
        c.lineTo(p, size);
        c.moveTo(0, p);
        c.lineTo(size, p);
        c.stroke();
      }
    }
  }

  const set: PbrTextureSet = {
    map: finalizeTex(albedoC, 12, 12, true),
    bumpMap: finalizeTex(bumpC, 12, 12, false),
    roughnessMap: finalizeTex(roughC, 12, 12, false),
  };
  textureSetCache.set("floor", set);
  return set;
}

/**
 * Rich architectural smoked walnut wood grain for executive & conference tables.
 */
export function getWoodPbrTextures(): PbrTextureSet {
  const existing = textureSetCache.get("wood");
  if (existing) return existing;

  const size = 512;
  const [albedoC, aCtx] = makeCanvas(size);
  const [bumpC, bCtx] = makeCanvas(size);
  const [roughC, rCtx] = makeCanvas(size);

  if (aCtx && bCtx && rCtx) {
    aCtx.fillStyle = "#3f2b1f";
    aCtx.fillRect(0, 0, size, size);
    bCtx.fillStyle = "#808080";
    bCtx.fillRect(0, 0, size, size);
    rCtx.fillStyle = "#6c6c6c";
    rCtx.fillRect(0, 0, size, size);

    for (let y = 0; y < size; y += 2) {
      const wave = Math.sin(y * 0.085) * 0.5 + 0.5;
      const n = hash2(y, 13);
      const r = Math.round(52 + wave * 24 + n * 10);
      const g = Math.round(34 + wave * 16 + n * 6);
      const b = Math.round(24 + wave * 11 + n * 4);
      aCtx.fillStyle = `rgb(${r},${g},${b})`;
      aCtx.fillRect(0, y, size, 2);

      const bv = Math.round(112 + wave * 28 + n * 14);
      bCtx.fillStyle = `rgb(${bv},${bv},${bv})`;
      bCtx.fillRect(0, y, size, 2);

      const rv = Math.round(92 + (1 - wave) * 38);
      rCtx.fillStyle = `rgb(${rv},${rv},${rv})`;
      rCtx.fillRect(0, y, size, 2);
    }
  }

  const set: PbrTextureSet = {
    map: finalizeTex(albedoC, 2, 2, true),
    bumpMap: finalizeTex(bumpC, 2, 2, false),
    roughnessMap: finalizeTex(roughC, 2, 2, false),
  };
  textureSetCache.set("wood", set);
  return set;
}

/**
 * Architectural acoustic concrete wall paneling.
 */
export function getWallPbrTextures(): PbrTextureSet {
  const existing = textureSetCache.get("wall");
  if (existing) return existing;

  const size = 256;
  const [albedoC, aCtx] = makeCanvas(size);
  const [bumpC, bCtx] = makeCanvas(size);
  const [roughC, rCtx] = makeCanvas(size);

  if (aCtx && bCtx && rCtx) {
    aCtx.fillStyle = "#1c2432";
    aCtx.fillRect(0, 0, size, size);
    bCtx.fillStyle = "#808080";
    bCtx.fillRect(0, 0, size, size);
    rCtx.fillStyle = "#b8b8b8";
    rCtx.fillRect(0, 0, size, size);

    for (let y = 0; y < size; y += 64) {
      aCtx.strokeStyle = "#111722";
      aCtx.lineWidth = 2;
      aCtx.beginPath();
      aCtx.moveTo(0, y);
      aCtx.lineTo(size, y);
      aCtx.stroke();

      bCtx.strokeStyle = "#4a4a4a";
      bCtx.lineWidth = 2;
      bCtx.beginPath();
      bCtx.moveTo(0, y);
      bCtx.lineTo(size, y);
      bCtx.stroke();
    }

    for (let i = 0; i < 1200; i++) {
      const px = Math.floor(hash2(i, 5) * size);
      const py = Math.floor(hash2(19, i) * size);
      const v = hash2(px, py) > 0.5 ? 255 : 0;
      aCtx.fillStyle = `rgba(${v},${v},${v},0.025)`;
      aCtx.fillRect(px, py, 2, 2);
      bCtx.fillStyle = `rgba(${v},${v},${v},0.05)`;
      bCtx.fillRect(px, py, 2, 2);
    }
  }

  const set: PbrTextureSet = {
    map: finalizeTex(albedoC, 8, 2, true),
    bumpMap: finalizeTex(bumpC, 8, 2, false),
    roughnessMap: finalizeTex(roughC, 8, 2, false),
  };
  textureSetCache.set("wall", set);
  return set;
}

/**
 * Fine brushed anodized metal roughness & bump maps for structural columns & workstation frames.
 */
export function getMetalPbrTextures(): PbrTextureSet {
  const existing = textureSetCache.get("metal");
  if (existing) return existing;

  const size = 256;
  const [bumpC, bCtx] = makeCanvas(size);
  const [roughC, rCtx] = makeCanvas(size);

  if (bCtx && rCtx) {
    bCtx.fillStyle = "#808080";
    bCtx.fillRect(0, 0, size, size);
    rCtx.fillStyle = "#626262";
    rCtx.fillRect(0, 0, size, size);
    for (let x = 0; x < size; x++) {
      const v = Math.round(118 + (hash2(x, 7) - 0.5) * 26);
      bCtx.fillStyle = `rgb(${v},${v},${v})`;
      bCtx.fillRect(x, 0, 1, size);
      const rv = Math.round(80 + (hash2(x, 23) - 0.5) * 24);
      rCtx.fillStyle = `rgb(${rv},${rv},${rv})`;
      rCtx.fillRect(x, 0, 1, size);
    }
  }

  const set: PbrTextureSet = {
    bumpMap: finalizeTex(bumpC, 2, 2, false),
    roughnessMap: finalizeTex(roughC, 2, 2, false),
  };
  textureSetCache.set("metal", set);
  return set;
}

/**
 * Fine woven textile weave for suiting and ergonomic upholstery.
 */
export function getFabricPbrTextures(): PbrTextureSet {
  const existing = textureSetCache.get("fabric");
  if (existing) return existing;

  const size = 128;
  const [bumpC, bCtx] = makeCanvas(size);
  const [roughC, rCtx] = makeCanvas(size);

  if (bCtx && rCtx) {
    bCtx.fillStyle = "#808080";
    bCtx.fillRect(0, 0, size, size);
    rCtx.fillStyle = "#c8c8c8";
    rCtx.fillRect(0, 0, size, size);

    for (let y = 0; y < size; y += 4) {
      for (let x = 0; x < size; x += 4) {
        const alt = ((x + y) / 4) % 2 === 0;
        bCtx.fillStyle = alt ? "#969696" : "#6c6c6c";
        bCtx.fillRect(x, y, 3, 2);
        rCtx.fillStyle = alt ? "#c4c4c4" : "#d4d4d4";
        rCtx.fillRect(x, y, 4, 4);
      }
    }
  }

  const set: PbrTextureSet = {
    bumpMap: finalizeTex(bumpC, 6, 6, false),
    roughnessMap: finalizeTex(roughC, 6, 6, false),
  };
  textureSetCache.set("fabric", set);
  return set;
}

export function disposeAllPbrTextures(): void {
  for (const set of textureSetCache.values()) {
    set.map?.dispose();
    set.bumpMap.dispose();
    set.roughnessMap.dispose();
  }
  textureSetCache.clear();
}
