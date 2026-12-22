"""Build the self-contained interactive viewer ``nosefree/viewer.html``.

Pipeline:
  1. rebuild scheme E with CadQuery and tessellate every part at preview quality
  2. pack all meshes (quantised uint16 positions + uint16/32 indices) into one gzip blob
  3. bundle viewer_src/main.js (three.js + OrbitControls) with rolldown
  4. inline bundle + data into viewer_src/template.html -> viewer.html (single file, opens via file://)

Usage:
    python3 -m nosefree.build_viewer
"""
from __future__ import annotations

import base64
import gzip
import json
import os
import struct
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

import numpy as np
import trimesh

from .head_ref import nose_clearance_envelope
from .params import (
    COMMON_DEFAULTS, MODEL_NAMES, PARAM_META, ROOT, SCHEMES, SCHEME_TITLES,
    load_params, scheme_param_rows,
)
from .report import TYPE_CN
from .schemes import BUILDERS

SRC = ROOT / "viewer_src"
OUT = ROOT / "viewer.html"
REPO = ROOT.parent

CHECK_LABELS = {
    "all_parts_valid_single_solid": "全部零件为有效单一实体",
    "no_nose_envelope_intersection": "鼻部禁入包络零干涉",
    "actual_nose_clearance_ok": "鼻区实际最小间隙 ≥ NOSE_CLEARANCE",
    "no_floating_parts": "无悬空零件（整体连通）",
    "left_right_symmetric": "左右镜像对称",
    "frame_core_width_142": "镜框核心总宽 142 mm",
    "lens_opening_52x40": "镜片开口 52×40 mm",
    "rim_gap_16": "中梁净距 16 mm",
    "hinge_upper_third": "高位铰链位于镜圈上部 1/3",
}
TOL = 0.30
ANG = 0.40


def _hex_rgb(h: str) -> list[float]:
    h = h.lstrip("#")
    return [round(int(h[i:i + 2], 16) / 255.0, 4) for i in (0, 2, 4)]


def _mesh_from_solid(solid) -> tuple[np.ndarray, np.ndarray]:
    with tempfile.NamedTemporaryFile(suffix=".stl", delete=False) as f:
        tmp = f.name
    try:
        import cadquery as cq
        cq.exporters.export(solid, tmp, tolerance=TOL, angularTolerance=ANG)
        m = trimesh.load(tmp, force="mesh", process=True)
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass
    v = np.asarray(m.vertices, dtype=np.float64)
    f = np.asarray(m.faces, dtype=np.int64)
    return v, f


def _mesh_from_stl(path: Path) -> tuple[np.ndarray, np.ndarray]:
    m = trimesh.load(str(path), force="mesh", process=True)
    return np.asarray(m.vertices, dtype=np.float64), np.asarray(m.faces, dtype=np.int64)


class Blob:
    def __init__(self) -> None:
        self.buf = bytearray()
        self.meshes: list[dict[str, Any]] = []

    def _align(self, n: int) -> None:
        while len(self.buf) % n:
            self.buf.append(0)

    def add(self, verts: np.ndarray, faces: np.ndarray) -> int:
        v = np.asarray(verts, dtype=np.float64)
        bmin = v.min(axis=0)
        span = np.maximum(v.max(axis=0) - bmin, 1e-9)
        q = np.clip(np.round((v - bmin) / span * 65535.0), 0, 65535).astype("<u2")
        self._align(2)
        v_off = len(self.buf)
        self.buf += q.tobytes()
        self._align(4)
        i_off = len(self.buf)
        use32 = len(v) > 65535
        idx = np.asarray(faces, dtype="<u4" if use32 else "<u2")
        self.buf += idx.tobytes()
        self.meshes.append({
            "vOffset": v_off, "vCount": int(len(v)),
            "iOffset": i_off, "iCount": int(idx.size),
            "iType": "u32" if use32 else "u16",
            "bmin": [float(x) for x in bmin],
            "span": [float(x) for x in span],
        })
        return len(self.meshes) - 1


def _range_text(r: dict[str, Any]) -> str:
    axis = ""
    if r.get("axis"):
        axis = f"绕 {r['axis']} 轴" if "range_deg" in r else f"沿 {r['axis']}"
    rng = ""
    if "range_mm" in r:
        rng = f"{r['range_mm']} mm"
    elif "range_deg" in r:
        lo, hi = r["range_deg"]
        rng = f"±{hi}°" if lo == -hi else f"{lo}° ~ {hi}°"
    return " · ".join(x for x in (axis, rng) if x)


def collect() -> tuple[dict[str, Any], Blob]:
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    vpath = ROOT / "reports" / "validation.json"
    validation = json.loads(vpath.read_text(encoding="utf-8")) if vpath.exists() else {"schemes": {}}
    epath = ROOT / "reports" / "exports_check.json"
    exports = json.loads(epath.read_text(encoding="utf-8")) if epath.exists() else {"schemes": {}}
    ref = manifest["reference"]

    blob = Blob()
    head_idx = blob.add(*_mesh_from_stl(Path(ref["head_stl"])))
    env_solid = nose_clearance_envelope(load_params("E"))
    env_idx = blob.add(*_mesh_from_solid(env_solid))

    out: dict[str, Any] = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "head_mesh": head_idx,
        "envelope_mesh": env_idx,
        "schemes": {},
    }
    common_rows = []
    for k, val in COMMON_DEFAULTS.items():
        mn, mx, step, unit, group, label = PARAM_META[k]
        common_rows.append({"key": k, "label": label, "value": val, "min": mn, "max": mx,
                            "step": step, "unit": unit, "group": "统一基准"})

    for s in SCHEMES:
        info = manifest["schemes"][s]
        p = load_params(s)
        build = BUILDERS[s](p)
        solids = {part.id: part.solid for part in build.glasses_parts()}
        parts = []
        for mp in info["parts"]:
            v, f = _mesh_from_solid(solids[mp["id"]])
            mi = blob.add(v, f)
            parts.append({
                "id": mp["id"], "name_cn": mp["name_cn"], "name_en": mp["name_en"],
                "group": mp["group"], "material_label": mp["material_label"],
                "color": _hex_rgb(mp["color"]), "alpha": mp.get("alpha", 1.0),
                "role": mp["role"], "note": mp["note"],
                "volume_mm3": mp["volume_mm3"], "bbox": mp["bbox"], "mesh": mi,
                "tris": int(len(f)),
            })
        relations = []
        for r in info["relations"]:
            relations.append({
                "a": r["a"], "b": r["b"], "type": r["type"], "type_cn": TYPE_CN.get(r["type"], r["type"]),
                "range": _range_text(r), "note": r.get("note", ""),
            })
        v = validation.get("schemes", {}).get(s, {})
        ex = exports.get("schemes", {}).get(s, {})
        vsum: dict[str, Any] = {}
        if v:
            nose = v["nose"]
            eye = v["eye"]
            var = v.get("variants", {}).get("variants", {})
            vsum = {
                "parts": v["part_count"],
                "nose_required_mm": nose["nose_clearance_required_mm"],
                "nose_actual_mm": nose["actual_min_distance_mm"],
                "nose_actual_part": nose["actual_min_part"],
                "nose_excluded_parts": nose.get("excluded_parts", []),
                "envelope_min_mm": nose["envelope_min_distance_mm"],
                "envelope_min_part": nose["envelope_min_part"],
                "envelope_intersections": len(nose["envelope_intersections"]),
                "vertex_distance_mm": eye["vertex_distance_mm"],
                "eye_surface_y_mm": eye["eye_surface_y_mm"],
                "lens_back_y_mm": eye["lens_back_y_mm"],
                "tilt_deg": v["frame"]["frame_tilt_deg"],
                "frame_core_width_mm": v["frame"]["core_width_mm"],
                "lens_opening_mm": v["frame"]["lens_opening_mm"],
                "rim_gap_mm": v["frame"]["rim_gap_mm"],
                "pad_contacts": v.get("pad_contacts", []),
                "components": v["connectivity"]["components"],
                "edges": v["connectivity"]["edge_count"],
                "symmetric": v["symmetry"]["all_pairs_ok"],
                "checks": [{"key": k, "label": CHECK_LABELS.get(k, k), "ok": bool(val)} for k, val in v["checks"].items()],
                "all_ok": bool(v.get("all_checks_ok")),
                "variants": [
                    {"name": "调整范围变体" if k == "adjustment_range" else "基准尺寸变体",
                     "ok": bool(vv.get("ok")), "nose_mm": vv.get("actual_nose_clearance_mm"),
                     "overrides": vv.get("overrides", {})}
                    for k, vv in var.items()
                ],
            }
        if ex:
            vsum["export"] = {
                "solids": ex["assembly_step"]["solids_imported"],
                "expected": ex["parts_expected"],
                "names_ok": ex["assembly_step"]["all_parts_named"],
                "stl_tris": ex["assembly_stl"]["triangles"],
                "head_excluded": ex["assembly_stl"]["no_head_included"],
                "ok": ex.get("ok", False),
            }
        out["schemes"][s] = {
            "scheme": s, "title_cn": info["title_cn"], "model_name": info["model_name"],
            "features": info["features"],
            "params": scheme_param_rows(s, p),
            "common_params": common_rows,
            "parts": parts, "relations": relations, "validation": vsum,
            "files": {
                "assembly_step": info["assembly_step"], "assembly_stl": info["assembly_stl"],
                "bom_csv": info["bom_csv"], "params_json": f"params/{s}.json",
                "params_csv": f"reports/parameters_{s}.csv",
                "preview_png": f"renders/{s}_{info['model_name']}_preview.png",
                "parts_dir": f"cad/parts/{s}/", "print_dir": f"cad/print/{s}/",
            },
        }
        print(f"[{s}] viewer meshes: {sum(x['tris'] for x in parts)} tris in {len(parts)} parts")
    out["meshes"] = blob.meshes
    return out, blob


def bundle_js() -> str:
    rolldown = REPO / "node_modules" / ".bin" / "rolldown"
    entry = SRC / "main.js"
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "viewer.bundle.js"
        cmd = [str(rolldown), str(entry), "--format", "iife", "--minify", "--file", str(out)]
        r = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True)
        if r.returncode != 0 or not out.exists():
            raise RuntimeError("rolldown failed:\n" + r.stdout + "\n" + r.stderr)
        return out.read_text(encoding="utf-8")


def build() -> Path:
    t0 = time.time()
    data, blob = collect()
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    while (4 + len(raw)) % 4:  # keep binary blob 4-byte aligned after the length prefix + JSON header
        raw += b" "
    # header JSON length-prefixed, then binary blob
    payload = struct.pack("<I", len(raw)) + raw + bytes(blob.buf)
    gz = gzip.compress(payload, compresslevel=9)
    b64 = base64.b64encode(gz).decode("ascii")
    js = bundle_js().replace("</script", "<\\/script")
    tpl = (SRC / "template.html").read_text(encoding="utf-8")
    html = tpl.replace("/*__VIEWER_BUNDLE__*/", js).replace("__VIEWER_DATA__", b64)
    OUT.write_text(html, encoding="utf-8")
    print(f"viewer data: json {len(raw)/1e3:.0f} kB + bin {len(blob.buf)/1e6:.2f} MB -> gzip {len(gz)/1e6:.2f} MB, "
          f"html {OUT.stat().st_size/1e6:.2f} MB, {time.time()-t0:.1f}s")
    return OUT


if __name__ == "__main__":
    build()
