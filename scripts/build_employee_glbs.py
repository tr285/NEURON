"""Build reference-grounded 3D employee GLB assets for Phase 9.7.

Uses licensed local base rigs (readyplayer.me.glb) and embeds:
- Reference-photograph-aligned UV face textures (color-matched & feathered)
- Reference-matched PBR clothing textures (plaid, striped knit, blazer, cardigan, denim)
- Proper neutral baseColorFactor so textures render at true reference colors
- Clean GLB binary chunk packing
"""

from __future__ import annotations

import io
import json
import struct
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
REF_DIR = ROOT / "assets" / "character-references"
AGENTS_DIR = ROOT / "apps" / "desktop" / "public" / "models" / "agents"
OUT_DIR = ROOT / "apps" / "desktop" / "public" / "models" / "employees"

# RPM Wolf3D_Skin 1024x1024 UV landmarks: left eye, right eye, mouth center
RPM_FACE_DST = np.float32([[406, 308], [606, 308], [506, 495]])


def _read_glb(path: Path) -> tuple[dict[str, Any], bytes]:
    raw = path.read_bytes()
    magic, version, _length = struct.unpack("<III", raw[:12])
    if magic != 0x46546C67 or version != 2:
        raise ValueError(f"Invalid GLB header in {path}")
    json_len, json_type = struct.unpack("<II", raw[12:20])
    if json_type != 0x4E4F534A:
        raise ValueError(f"Missing JSON chunk in {path}")
    gltf = json.loads(raw[20 : 20 + json_len].decode("utf-8"))
    bin_offset = 20 + json_len
    bin_chunk = b""
    if bin_offset + 8 <= len(raw):
        bin_len, bin_type = struct.unpack("<II", raw[bin_offset : bin_offset + 8])
        if bin_type == 0x004E4942:
            bin_chunk = raw[bin_offset + 8 : bin_offset + 8 + bin_len]
    return gltf, bin_chunk


def _write_glb(path: Path, gltf: dict[str, Any], bin_chunk: bytes) -> None:
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "
    while len(bin_chunk) % 4 != 0:
        bin_chunk += b"\x00"
    total_len = 12 + 8 + len(json_bytes) + (8 + len(bin_chunk) if bin_chunk else 0)
    header = struct.pack("<III", 0x46546C67, 2, total_len)
    json_hdr = struct.pack("<II", len(json_bytes), 0x4E4F534A)
    bin_hdr = struct.pack("<II", len(bin_chunk), 0x004E4942) if bin_chunk else b""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(header + json_hdr + json_bytes + bin_hdr + (bin_chunk if bin_chunk else b""))


def _encode_png(bgr: np.ndarray) -> bytes:
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    buf = io.BytesIO()
    Image.fromarray(rgb).save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _encode_jpeg(bgr: np.ndarray, quality: int = 90) -> bytes:
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    buf = io.BytesIO()
    Image.fromarray(rgb).save(buf, format="JPEG", quality=quality)
    return buf.getvalue()


def _build_reference_face_skin_uv(
    ref_path: Path,
    src_pts: list[list[float]],
    skin_sample_box: tuple[int, int, int, int],
    *,
    ellipse_axes: tuple[int, int] = (205, 245),
    flip_horizontal: bool = False,
) -> bytes:
    """Warp the subject's real face from their reference photo into RPM Wolf3D_Skin 1024x1024 UV."""
    ref = cv2.imread(str(ref_path))
    if ref is None:
        raise FileNotFoundError(f"Could not open reference image: {ref_path}")

    y1, y2, x1, x2 = skin_sample_box
    patch = ref[y1:y2, x1:x2]
    skin_bgr = np.median(patch.reshape(-1, 3), axis=0).astype(np.float32)

    rng = np.random.default_rng(42)
    noise = rng.normal(0, 2.0, (1024, 1024, 3))
    canvas = np.clip(skin_bgr[None, None, :] + noise, 0, 255).astype(np.float32)

    pts = np.float32(src_pts)
    if flip_horizontal:
        w = ref.shape[1]
        ref = cv2.flip(ref, 1)
        pts[:, 0] = w - pts[:, 0]

    M = cv2.getAffineTransform(pts, RPM_FACE_DST)
    warped = cv2.warpAffine(ref, M, (1024, 1024), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).astype(np.float32)

    # Mildly equalize lighting across the face (compress forehead highlight, preserve natural skin)
    lab = cv2.cvtColor(warped.astype(np.uint8), cv2.COLOR_BGR2LAB)
    l_ch, a_ch, b_ch = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=1.3, tileGridSize=(4, 4))
    l_eq = clahe.apply(l_ch)
    warped = cv2.cvtColor(cv2.merge([cv2.addWeighted(l_ch, 0.55, l_eq, 0.45, 0), a_ch, b_ch]), cv2.COLOR_LAB2BGR).astype(np.float32)

    # Match warped face midtone brightness to sampled skin tone so there is no halo
    face_ring = warped[240:280, 440:570]
    ring_med = np.median(face_ring.reshape(-1, 3), axis=0)
    scale = np.clip(skin_bgr / np.maximum(ring_med, 1.0), 0.72, 1.12)
    warped = np.clip(warped * scale[None, None, :], 0, 255)

    # Slightly deepen overall skin luminance for ACESFilmic lighting fidelity
    warped = np.clip(warped * 0.84, 0, 255)
    canvas = np.clip(canvas * 0.84, 0, 255)

    mask = np.zeros((1024, 1024), dtype=np.float32)
    cv2.ellipse(mask, (506, 415), ellipse_axes, 0, 0, 360, 1.0, -1)
    mask = cv2.GaussianBlur(mask, (111, 111), 38)
    mask_3 = mask[:, :, None]

    blended = np.clip(warped * mask_3 + canvas * (1.0 - mask_3), 0, 255).astype(np.uint8)

    # Soft ear shading at RPM ear UV coordinates
    ear_overlay = blended.copy()
    for ex in (210, 795):
        cv2.ellipse(
            ear_overlay,
            (ex, 385),
            (30, 50),
            0,
            0,
            360,
            (int(skin_bgr[0] * 0.72), int(skin_bgr[1] * 0.72), int(skin_bgr[2] * 0.76)),
            -1,
        )
    ear_overlay = cv2.GaussianBlur(ear_overlay, (35, 35), 12)
    blended = cv2.addWeighted(blended, 0.55, ear_overlay, 0.45, 0)

    return _encode_jpeg(blended, quality=92)


def _build_plaid_shirt_uv() -> bytes:
    """Generate 1024x1024 white-and-teal/blue plaid shirt texture matching harshal_reference.png."""
    img = np.full((1024, 1024, 3), (242, 244, 240), dtype=np.float32)  # BGR off-white
    # Vertical & horizontal teal/navy plaid stripes
    for x in range(0, 1024, 48):
        img[:, x : x + 14] = img[:, x : x + 14] * 0.45 + np.array([135, 115, 42]) * 0.55
        img[:, x + 22 : x + 26] = img[:, x + 22 : x + 26] * 0.6 + np.array([90, 65, 25]) * 0.4
    for y in range(0, 1024, 48):
        img[y : y + 14, :] = img[y : y + 14, :] * 0.50 + np.array([135, 115, 42]) * 0.50
        img[y + 22 : y + 26, :] = img[y + 22 : y + 26, :] * 0.65 + np.array([90, 65, 25]) * 0.35
    # Subtle woven cotton grain
    rng = np.random.default_rng(7)
    weave = rng.normal(0, 4.5, (1024, 1024, 3))
    img = np.clip(img + weave, 0, 255).astype(np.uint8)
    return _encode_jpeg(img, quality=90)


def _build_denim_uv(bgr_base: tuple[int, int, int] = (132, 74, 28)) -> bytes:
    """Generate 1024x1024 denim twill texture."""
    img = np.full((1024, 1024, 3), bgr_base, dtype=np.float32)
    rng = np.random.default_rng(11)
    # Diagonal twill lines
    yy, xx = np.mgrid[0:1024, 0:1024]
    twill = ((xx + yy) % 6 < 2).astype(np.float32) * 10.0 - 5.0
    noise = rng.normal(0, 4.0, (1024, 1024, 3))
    img = np.clip(img + twill[:, :, None] + noise, 0, 255).astype(np.uint8)
    return _encode_jpeg(img, quality=88)


def _build_sneaker_uv() -> bytes:
    """Generate 1024x1024 dark-grey and white athletic sneaker texture."""
    img = np.full((1024, 1024, 3), (78, 72, 68), dtype=np.float32)
    # White sole band along bottom of UV
    img[740:1024, :] = (232, 234, 236)
    rng = np.random.default_rng(19)
    img = np.clip(img + rng.normal(0, 3.0, (1024, 1024, 3)), 0, 255).astype(np.uint8)
    return _encode_jpeg(img, quality=88)


def _build_solid_skin_uv(bgr: tuple[int, int, int]) -> bytes:
    img = np.full((64, 64, 3), bgr, dtype=np.uint8)
    return _encode_jpeg(img, quality=90)


def _replace_rpm_textures_and_build(
    src_glb: Path,
    dst_glb: Path,
    *,
    image_replacements: dict[int, tuple[bytes, str]],
    hide_headwear: bool = True,
    hide_beard: bool = True,
) -> None:
    """Replace embedded GLB images cleanly and repack the BIN chunk."""
    gltf, bin_chunk = _read_glb(src_glb)

    # Extract all existing bufferViews so we can rebuild a clean packed BIN chunk
    bvs = gltf.get("bufferViews", [])
    chunks: list[bytes] = []
    for bv in bvs:
        off = bv.get("byteOffset", 0)
        length = bv["byteLength"]
        chunks.append(bin_chunk[off : off + length])

    # Apply image replacements
    for img_idx, (new_bytes, mime) in image_replacements.items():
        img_obj = gltf["images"][img_idx]
        bv_idx = img_obj["bufferView"]
        chunks[bv_idx] = new_bytes
        img_obj["mimeType"] = mime

    # Repack bufferViews with 4-byte alignment
    new_bin = bytearray()
    for i, chunk in enumerate(chunks):
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        bvs[i]["byteOffset"] = len(new_bin)
        bvs[i]["byteLength"] = len(chunk)
        new_bin.extend(chunk)
    while len(new_bin) % 4 != 0:
        new_bin.append(0)

    if gltf.get("buffers"):
        gltf["buffers"][0]["byteLength"] = len(new_bin)

    # Reset baseColorFactor to neutral white so textures render at true reference colors
    for mat in gltf.get("materials", []):
        name = (mat.get("name") or "").lower()
        pbr = mat.setdefault("pbrMetallicRoughness", {})
        if any(k in name for k in ("skin", "body", "outfit_top", "outfit_bottom", "outfit_footwear")):
            pbr["baseColorFactor"] = [1.0, 1.0, 1.0, 1.0]
        if "skin" in name or "body" in name:
            pbr["roughnessFactor"] = 0.56
            pbr["metallicFactor"] = 0.0
        elif "outfit_top" in name:
            pbr["roughnessFactor"] = 0.78
            pbr["metallicFactor"] = 0.02
        elif "outfit_bottom" in name:
            pbr["roughnessFactor"] = 0.82
            pbr["metallicFactor"] = 0.01
        elif "outfit_footwear" in name:
            pbr["roughnessFactor"] = 0.52
            pbr["metallicFactor"] = 0.04
        elif "eye" in name:
            pbr["roughnessFactor"] = 0.12
            pbr["metallicFactor"] = 0.0

    # Hide cowboy hat headwear and generic RPM polygon beard if requested
    remove_mesh_names: set[str] = set()
    if hide_headwear:
        remove_mesh_names.add("Mesh")
    if hide_beard:
        remove_mesh_names.add("Wolf3D_Beard")
    if remove_mesh_names:
        meshes = gltf.get("meshes", [])
        remove_indices = {i for i, m in enumerate(meshes) if m.get("name") in remove_mesh_names}
        for node in gltf.get("nodes", []):
            if node.get("mesh") in remove_indices:
                node.pop("mesh", None)
                node.pop("skin", None)

    _write_glb(dst_glb, gltf, bytes(new_bin))


def build_harshal_prototype() -> None:
    rpm = AGENTS_DIR / "readyplayer.me.glb"
    harshal_ref = REF_DIR / "harshal_reference.png"
    face_uv = _build_reference_face_skin_uv(
        harshal_ref,
        src_pts=[[782, 558], [844, 558], [814, 624]],
        skin_sample_box=(572, 608, 745, 775),  # Midtone cheek sample
        ellipse_axes=(210, 250),
    )
    _replace_rpm_textures_and_build(
        rpm,
        OUT_DIR / "harshal.glb",
        image_replacements={
            1: (face_uv, "image/jpeg"),              # Wolf3D_Skin
            18: (_build_solid_skin_uv((92, 114, 158)), "image/jpeg"),  # Wolf3D_Body hands/neck (leave img 2 Wolf3D_Eye intact!)
            16: (_build_plaid_shirt_uv(), "image/jpeg"),               # outfit_top
            10: (_build_denim_uv((132, 74, 28)), "image/jpeg"),        # outfit_bottom
            13: (_build_sneaker_uv(), "image/jpeg"),                   # outfit_footwear
        },
        hide_headwear=True,
        hide_beard=True,
    )
    p = OUT_DIR / "harshal.glb"
    print(f"Built prototype {p.name}: {p.stat().st_size / (1024 * 1024):.2f} MB")


if __name__ == "__main__":
    build_harshal_prototype()
