import * as THREE from "three";

export interface ArchitecturalTextures {
  stoneMap: THREE.CanvasTexture;
  stoneNormalMap: THREE.CanvasTexture;
  stoneAOMap: THREE.CanvasTexture;
  woodMap: THREE.CanvasTexture;
  woodNormalMap: THREE.CanvasTexture;
  concreteMap: THREE.CanvasTexture;
  concreteNormalMap: THREE.CanvasTexture;
  grassMap: THREE.CanvasTexture;
  grassNormalMap: THREE.CanvasTexture;
  leafNormalMap: THREE.CanvasTexture;
  dispose: () => void;
}

export interface PBRMaterials {
  concrete: THREE.MeshStandardMaterial;
  stone: THREE.MeshStandardMaterial;
  wood: THREE.MeshStandardMaterial;
  glass: THREE.MeshPhysicalMaterial;
  metalGold: THREE.MeshStandardMaterial;
  metalBronze: THREE.MeshStandardMaterial;
  grass: THREE.MeshStandardMaterial;
  water: THREE.MeshPhysicalMaterial;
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

function makeNormalMap(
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
 * Generates premium procedural PBR architectural surface textures with normal maps,
 * ambient occlusion maps, and specialized maps for grass, leaves, etc.
 * Zero external asset weight — all generated on GPU via CanvasTexture.
 */
export function createArchitecturalTextures(): ArchitecturalTextures {
  const stoneMap = makeCanvasTexture(
    512,
    512,
    (ctx, w, h) => {
      ctx.fillStyle = "#ebe6dd";
      ctx.fillRect(0, 0, w, h);
      // Travertine tonal veining - larger scale
      for (let i = 0; i < 120; i++) {
        ctx.fillStyle = i % 2 === 0 ? "rgba(170,160,145,0.14)" : "rgba(255,252,246,0.18)";
        const y = (i * 23) % h;
        ctx.fillRect(0, y, w, 3 + (i % 5));
      }
      // Crisp stone tile seams
      ctx.strokeStyle = "rgba(130,122,110,0.25)";
      ctx.lineWidth = 1.5;
      for (let x = 0; x <= w; x += 128) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, h);
        ctx.stroke();
      }
      for (let y = 0; y <= h; y += 128) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
        ctx.stroke();
      }
    },
    8,
    8
  );

  const stoneNormalMap = makeNormalMap(
    512,
    512,
    (ctx, w, h) => {
      ctx.fillStyle = "#8080ff";
      ctx.fillRect(0, 0, w, h);
      // Normal map for stone tile edges
      ctx.strokeStyle = "rgba(128,128,255,0.5)";
      ctx.lineWidth = 2;
      for (let x = 0; x <= w; x += 128) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, h);
        ctx.stroke();
      }
      for (let y = 0; y <= h; y += 128) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
        ctx.stroke();
      }
      // Subtle surface variation
      for (let i = 0; i < 200; i++) {
        const x = (i * 137) % w;
        const y = (i * 239) % h;
        const r = 2 + (i % 4);
        const intensity = 0.02 + (i % 3) * 0.01;
        const grad = ctx.createRadialGradient(x, y, 0, x, y, r);
        grad.addColorStop(0, `rgba(128,128,255,${intensity})`);
        grad.addColorStop(1, "rgba(128,128,255,0)");
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.fill();
      }
    },
    8,
    8
  );

  const stoneAOMap = makeCanvasTexture(
    512,
    512,
    (ctx, w, h) => {
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, w, h);
      // AO at tile edges
      ctx.fillStyle = "rgba(0,0,0,0.15)";
      for (let x = 0; x <= w; x += 128) {
        ctx.fillRect(Math.max(0, x - 2), 0, 4, h);
      }
      for (let y = 0; y <= h; y += 128) {
        ctx.fillRect(0, Math.max(0, y - 2), w, 4);
      }
    },
    8,
    8
  );

  const woodMap = makeCanvasTexture(
    512,
    512,
    (ctx, w, h) => {
      ctx.fillStyle = "#8a5c3a";
      ctx.fillRect(0, 0, w, h);
      // Premium walnut grain - directional
      for (let y = 0; y < h; y += 1) {
        const baseShade = Math.sin(y * 0.14) * 14 + Math.cos(y * 0.07) * 9;
        const grain = Math.sin(y * 0.8 + Math.sin(y * 0.1) * 3) * 4;
        const shade = baseShade + grain;
        ctx.fillStyle = `rgb(${138 + shade}, ${92 + shade * 0.72}, ${58 + shade * 0.5})`;
        ctx.fillRect(0, y, w, 1);
      }
      // Plank seams
      ctx.strokeStyle = "rgba(48,26,12,0.3)";
      ctx.lineWidth = 1;
      for (let y = 0; y <= h; y += 64) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
        ctx.stroke();
      }
      // Subtle knots
      for (let i = 0; i < 30; i++) {
        const x = (i * 173) % w;
        const y = (i * 211) % h;
        const r = 3 + (i % 3);
        const grad = ctx.createRadialGradient(x, y, 0, x, y, r);
        grad.addColorStop(0, "rgba(40,20,8,0.25)");
        grad.addColorStop(0.5, "rgba(60,35,15,0.15)");
        grad.addColorStop(1, "rgba(80,50,20,0)");
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.fill();
      }
    },
    4,
    4
  );

  const woodNormalMap = makeNormalMap(
    512,
    512,
    (ctx, w, h) => {
      ctx.fillStyle = "#8080ff";
      ctx.fillRect(0, 0, w, h);
      // Wood grain normal variation
      for (let y = 0; y < h; y += 2) {
        const variation = Math.sin(y * 0.2) * 0.02;
        ctx.strokeStyle = `rgba(${128 + variation * 1000}, ${128 - variation * 1000}, 255, 0.3)`;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
        ctx.stroke();
      }
      // Plank seam normals
      ctx.strokeStyle = "rgba(128,128,255,0.4)";
      ctx.lineWidth = 2;
      for (let y = 0; y <= h; y += 64) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
        ctx.stroke();
      }
    },
    4,
    4
  );

  const concreteMap = makeCanvasTexture(
    512,
    512,
    (ctx, w, h) => {
      ctx.fillStyle = "#f4f6f9";
      ctx.fillRect(0, 0, w, h);
      // Fine aggregate texture
      for (let i = 0; i < 800; i++) {
        const x = (i * 271) % w;
        const y = (i * 359) % h;
        ctx.fillStyle = i % 2 === 0 ? "rgba(150,164,182,0.09)" : "rgba(255,255,255,0.2)";
        ctx.fillRect(x, y, 4, 2);
      }
      // Architectural panel joints
      ctx.strokeStyle = "rgba(138,153,174,0.18)";
      ctx.lineWidth = 1.5;
      ctx.strokeRect(0.5, 0.5, w - 1, h - 1);
      ctx.beginPath();
      ctx.moveTo(w / 2, 0);
      ctx.lineTo(w / 2, h);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(0, h / 2);
      ctx.lineTo(w, h / 2);
      ctx.stroke();
    },
    4,
    4
  );

  const concreteNormalMap = makeNormalMap(
    512,
    512,
    (ctx, w, h) => {
      ctx.fillStyle = "#8080ff";
      ctx.fillRect(0, 0, w, h);
      // Panel joint normals
      ctx.strokeStyle = "rgba(128,128,255,0.35)";
      ctx.lineWidth = 2;
      ctx.strokeRect(0.5, 0.5, w - 1, h - 1);
      ctx.beginPath();
      ctx.moveTo(w / 2, 0);
      ctx.lineTo(w / 2, h);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(0, h / 2);
      ctx.lineTo(w, h / 2);
      ctx.stroke();
      // Aggregate bumps
      for (let i = 0; i < 400; i++) {
        const x = (i * 271) % w;
        const y = (i * 359) % h;
        const r = 1 + (i % 2);
        const intensity = 0.015 + (i % 2) * 0.01;
        const grad = ctx.createRadialGradient(x, y, 0, x, y, r);
        grad.addColorStop(0, `rgba(128,128,255,${intensity})`);
        grad.addColorStop(1, "rgba(128,128,255,0)");
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.fill();
      }
    },
    4,
    4
  );

  const grassMap = makeCanvasTexture(
    512,
    512,
    (ctx, w, h) => {
      ctx.fillStyle = "#5a8a50";
      ctx.fillRect(0, 0, w, h);
      // Grass blade clusters
      for (let i = 0; i < 1200; i++) {
        const x = (i * 311) % w;
        const y = (i * 421) % h;
        const h2 = 2 + (i % 4);
        const w2 = 1 + (i % 2);
        const shade = 20 + (i % 30);
        ctx.fillStyle = `rgb(${40 + shade}, ${138 + shade * 0.8}, ${80 + shade * 0.5})`;
        ctx.fillRect(x, y, w2, h2);
      }
      // Sparse darker patches
      for (let i = 0; i < 200; i++) {
        const x = (i * 499) % w;
        const y = (i * 617) % h;
        const r = 8 + (i % 12);
        const grad = ctx.createRadialGradient(x, y, 0, x, y, r);
        grad.addColorStop(0, "rgba(30,80,35,0.25)");
        grad.addColorStop(1, "rgba(30,80,35,0)");
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.fill();
      }
    },
    12,
    12
  );

  const grassNormalMap = makeNormalMap(
    512,
    512,
    (ctx, w, h) => {
      ctx.fillStyle = "#8080ff";
      ctx.fillRect(0, 0, w, h);
      // Grass blade normals - slight upward variation
      for (let i = 0; i < 600; i++) {
        const x = (i * 311) % w;
        const y = (i * 421) % h;
        const r = 2 + (i % 3);
        const grad = ctx.createRadialGradient(x, y, 0, x, y, r);
        grad.addColorStop(0, "rgba(128,140,255,0.25)");
        grad.addColorStop(1, "rgba(128,128,255,0)");
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.fill();
      }
    },
    12,
    12
  );

  const leafNormalMap = makeNormalMap(
    256,
    256,
    (ctx, w, h) => {
      ctx.fillStyle = "#8080ff";
      ctx.fillRect(0, 0, w, h);
      // Leaf vein normals
      ctx.strokeStyle = "rgba(128,128,255,0.3)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(w / 2, h);
      ctx.lineTo(w / 2, 0);
      ctx.stroke();
      for (let i = 0; i < 8; i++) {
        const y = (i / 8) * h * 0.8 + h * 0.1;
        const angle = (i % 2 === 0 ? 0.4 : -0.4);
        const x2 = w / 2 + Math.sin(angle) * (w * 0.35);
        const y2 = y - Math.cos(angle) * (h * 0.35);
        ctx.beginPath();
        ctx.moveTo(w / 2, y);
        ctx.lineTo(x2, y2);
        ctx.stroke();
      }
    },
    6,
    6
  );

  return {
    stoneMap,
    stoneNormalMap,
    stoneAOMap,
    woodMap,
    woodNormalMap,
    concreteMap,
    concreteNormalMap,
    grassMap,
    grassNormalMap,
    leafNormalMap,
    dispose: () => {
      stoneMap.dispose();
      stoneNormalMap.dispose();
      stoneAOMap.dispose();
      woodMap.dispose();
      woodNormalMap.dispose();
      concreteMap.dispose();
      concreteNormalMap.dispose();
      grassMap.dispose();
      grassNormalMap.dispose();
      leafNormalMap.dispose();
    },
  };
}

/**
 * Creates premium PBR materials for architectural rendering.
 * Uses the generated textures with proper roughness/metalness/clearcoat values.
 */
export function createPBRMaterials(textures: ArchitecturalTextures): PBRMaterials {
  const concrete = new THREE.MeshStandardMaterial({
    map: textures.concreteMap,
    normalMap: textures.concreteNormalMap,
    roughness: 0.34,
    metalness: 0.03,
    envMapIntensity: 0.5,
  });

  const stone = new THREE.MeshStandardMaterial({
    map: textures.stoneMap,
    normalMap: textures.stoneNormalMap,
    aoMap: textures.stoneAOMap,
    aoMapIntensity: 0.6,
    roughness: 0.42,
    metalness: 0.02,
    envMapIntensity: 0.3,
  });

  const wood = new THREE.MeshStandardMaterial({
    map: textures.woodMap,
    normalMap: textures.woodNormalMap,
    roughness: 0.48,
    metalness: 0.02,
    envMapIntensity: 0.4,
  });

  const glass = new THREE.MeshPhysicalMaterial({
    color: "#f0f7ff",
    transparent: true,
    opacity: 0.12,
    roughness: 0.02,
    metalness: 0.08,
    clearcoat: 1.0,
    clearcoatRoughness: 0.01,
    ior: 1.52,
    transmission: 0.9,
    thickness: 0.024,
    attenuationColor: "#c8e4ff",
    attenuationDistance: 8,
    side: THREE.DoubleSide,
    depthWrite: false,
  });

  const metalGold = new THREE.MeshStandardMaterial({
    color: "#d8b87a",
    roughness: 0.18,
    metalness: 0.9,
    emissive: "#d8b87a",
    emissiveIntensity: 0.22,
    envMapIntensity: 0.8,
  });

  const metalBronze = new THREE.MeshStandardMaterial({
    color: "#886844",
    roughness: 0.28,
    metalness: 0.82,
    envMapIntensity: 0.6,
  });

  const grass = new THREE.MeshStandardMaterial({
    map: textures.grassMap,
    normalMap: textures.grassNormalMap,
    color: "#5a8a50",
    roughness: 0.92,
    metalness: 0.0,
  });

  const water = new THREE.MeshPhysicalMaterial({
    color: "#72c0e0",
    roughness: 0.04,
    metalness: 0.2,
    clearcoat: 1.0,
    clearcoatRoughness: 0.01,
    ior: 1.33,
    transmission: 0.25,
    thickness: 0.8,
    attenuationColor: "#58b8e0",
    attenuationDistance: 3.0,
  });

  return {
    concrete,
    stone,
    wood,
    glass,
    metalGold,
    metalBronze,
    grass,
    water,
    dispose: () => {
      concrete.dispose();
      stone.dispose();
      wood.dispose();
      glass.dispose();
      metalGold.dispose();
      metalBronze.dispose();
      grass.dispose();
      water.dispose();
    },
  };
}