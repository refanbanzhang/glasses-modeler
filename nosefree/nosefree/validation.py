"""Geometric, clearance, symmetry, connectivity and parametric validation."""
from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np
import trimesh

from .frame import frame_layout
from .head_ref import head_mesh, nose_clearance_envelope
from .params import SCHEMES, default_params, load_params
from .schemes import BUILDERS


def to_mesh(solid, tol: float = 0.15, ang: float = 0.22) -> trimesh.Trimesh:
    verts, tris = solid.tessellate(tol, ang)
    v = np.array([[p.x, p.y, p.z] for p in verts], dtype=float)
    return trimesh.Trimesh(vertices=v, faces=np.array(tris, dtype=np.int64), process=False)


def _bbox_gap(a, b) -> float:
    return max(
        a.xmin - b.xmax, b.xmin - a.xmax,
        a.ymin - b.ymax, b.ymin - a.ymax,
        a.zmin - b.zmax, b.zmin - a.zmax,
        0.0,
    )


def _ray_front_y(head: trimesh.Trimesh, x: float, z: float) -> float:
    orig = np.array([[x, -100.0, z]])
    direction = np.array([[0.0, 1.0, 0.0]])
    loc, idx, _ = head.ray.intersects_location(orig, direction, multiple_hits=False)
    if not len(idx):
        return float("nan")
    return float(loc[0, 1])


def _connectivity(build) -> dict[str, Any]:
    parts = build.glasses_parts()
    parent = {p.id: p.id for p in parts}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    edges = []
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            a, b = parts[i], parts[j]
            if _bbox_gap(a.solid.BoundingBox(), b.solid.BoundingBox()) > 1.2:
                continue
            d = float(a.solid.distance(b.solid))
            if d <= 0.65:
                edges.append({"a": a.id, "b": b.id, "gap_mm": round(d, 3)})
                ra, rb = find(a.id), find(b.id)
                if ra != rb:
                    parent[ra] = rb
    comps: dict[str, list[str]] = {}
    for p in parts:
        comps.setdefault(find(p.id), []).append(p.id)
    floating: list[str] = []
    for comp in comps.values():
        if "FRONT_FRAME" not in comp:
            floating.extend(comp)
    return {
        "components": len(comps),
        "floating_parts": floating,
        "edge_count": len(edges),
        "edges": edges,
    }


def _symmetry(build) -> dict[str, Any]:
    parts = {p.id: p for p in build.parts}
    pairs = []
    for pid, p in parts.items():
        if pid.endswith("_L"):
            rid = pid[:-2] + "_R"
            if rid not in parts:
                continue
            q = parts[rid]
            ba, bb = p.solid.BoundingBox(), q.solid.BoundingBox()
            bbox_err = max(
                abs(ba.xmin + bb.xmax), abs(ba.xmax + bb.xmin),
                abs(ba.ymin - bb.ymin), abs(ba.ymax - bb.ymax),
                abs(ba.zmin - bb.zmin), abs(ba.zmax - bb.zmax),
            )
            va, vb = p.solid.Volume(), q.solid.Volume()
            vol_err = abs(va - vb) / max(1.0, (va + vb) / 2.0) * 100.0
            pairs.append({
                "left": pid, "right": rid,
                "bbox_mirror_error_mm": round(float(bbox_err), 3),
                "volume_diff_pct": round(float(vol_err), 3),
                "ok": bool(bbox_err <= 0.25 and vol_err <= 1.0),
            })
    # frame & lens symmetry about X=0
    frame = parts["FRONT_FRAME"].solid.BoundingBox()
    frame_sym = abs(frame.xmin + frame.xmax) <= 0.2
    return {
        "pairs": pairs,
        "all_pairs_ok": all(p["ok"] for p in pairs) and frame_sym,
        "frame_x_symmetric": bool(frame_sym),
    }


def _nose_actual(parts_mesh: dict[str, trimesh.Trimesh], head: trimesh.Trimesh,
                 nose_clearance: float, skip=None) -> dict[str, Any]:
    """Closest mesh distance to the head inside the nose bounding box.

    ``skip`` may exclude parts that are *designed* to rest on the face outside
    the nose clearance envelope (scheme E cheekbone pads and their elastic
    arms); those are covered by the envelope-intersection and pad-contact
    checks instead.
    """
    pts, owner, excluded = [], [], []
    for pid, m in parts_mesh.items():
        v = m.vertices
        sel = (np.abs(v[:, 0]) < 28.0) & (v[:, 2] > -52.0) & (v[:, 2] < 30.0) & (v[:, 1] < 32.0)
        if not sel.any():
            continue
        if skip is not None and skip(pid):
            excluded.append(pid)
            continue
        pts.append(v[sel])
        owner.extend([pid] * int(sel.sum()))
    if not pts:
        return {"min_mm": None, "part": None, "ok": False, "excluded_parts": sorted(excluded)}
    pts = np.vstack(pts)
    _closest, dist, _tri = trimesh.proximity.closest_point(head, pts)
    i = int(np.argmin(dist))
    return {
        "min_mm": round(float(dist[i]), 3),
        "part": owner[i],
        "point": [round(float(x), 2) for x in pts[i]],
        "required_mm": nose_clearance,
        "ok": bool(dist[i] >= nose_clearance - 0.15),
        "excluded_parts": sorted(excluded),
    }


def _pad_contacts(parts_mesh: dict[str, trimesh.Trimesh], head: trimesh.Trimesh) -> list[dict[str, Any]]:
    out = []
    for pid, m in parts_mesh.items():
        if ("CheekPad" in pid) or ("TemplePad" in pid):
            _c, d, _t = trimesh.proximity.closest_point(head, m.vertices)
            out.append({"part": pid, "min_head_distance_mm": round(float(d.min()), 3),
                        "p05_head_distance_mm": round(float(np.percentile(d, 5)), 3)})
    return out


def _eye_distance(build, p: dict[str, Any], head: trimesh.Trimesh,
                  parts_mesh: dict[str, trimesh.Trimesh]) -> dict[str, Any]:
    eye_y = _ray_front_y(head, 37.0, 0.0)
    lens = parts_mesh["LENS_L"]
    # cast from behind (+Y) toward the face to hit the lens back surface at the pupil centre
    loc, idx, _tri = lens.ray.intersects_location(
        np.array([[37.0, 100.0, 0.0]]), np.array([[0.0, -1.0, 0.0]]), multiple_hits=False
    )
    back_y = float(loc[0, 1]) if len(idx) else float("nan")
    return {
        "eye_surface_y_mm": round(eye_y, 2),
        "lens_back_y_mm": round(back_y, 2),
        "vertex_distance_mm": round(eye_y - back_y, 2),
        "note": "瞳孔中心 (X=37, Z=0) 处角膜表面至镜片后表面的 Y 向距离",
    }


def validate_scheme(scheme: str, p: dict[str, Any] | None = None, head: trimesh.Trimesh | None = None,
                    with_connectivity: bool = True) -> tuple[dict[str, Any], Any, dict[str, trimesh.Trimesh]]:
    p = p or load_params(scheme)
    build = BUILDERS[scheme](p)
    head = head or head_mesh(p)
    env = nose_clearance_envelope(p)
    env_bb = env.BoundingBox()

    parts_mesh = {pt.id: to_mesh(pt.solid) for pt in build.glasses_parts()}
    part_rows = []
    all_valid = True
    all_single = True
    for pt in build.glasses_parts():
        ok = bool(pt.solid.isValid())
        ns = len(pt.solid.Solids())
        all_valid &= ok
        all_single &= ns == 1
        bb = pt.solid.BoundingBox()
        part_rows.append({
            "id": pt.id, "name_cn": pt.name_cn, "name_en": pt.name_en, "group": pt.group,
            "material": pt.material, "role": pt.role, "note": pt.note,
            "valid": ok, "solids": ns, "volume_mm3": round(float(pt.solid.Volume()), 1),
            "bbox": {"x": [round(bb.xmin, 2), round(bb.xmax, 2)],
                     "y": [round(bb.ymin, 2), round(bb.ymax, 2)],
                     "z": [round(bb.zmin, 2), round(bb.zmax, 2)]},
        })

    # envelope clearance
    env_hits = []
    env_min = float("inf")
    env_min_part = None
    for pt in build.glasses_parts():
        bb = pt.solid.BoundingBox()
        if _bbox_gap(bb, env_bb) > 6.0:
            continue
        inter = pt.solid.intersect(env)
        vol = float(inter.Volume()) if inter is not None else 0.0
        if vol > 0.01:
            env_hits.append({"part": pt.id, "intersection_mm3": round(vol, 3)})
        d = float(pt.solid.distance(env))
        if d < env_min:
            env_min, env_min_part = d, pt.id

    # frame dimensions
    fmesh = parts_mesh["FRONT_FRAME"]
    lower = fmesh.vertices[fmesh.vertices[:, 2] < 0.0]
    core_width = float(lower[:, 0].max() - lower[:, 0].min()) if len(lower) else float("nan")
    fbb = build.get("FRONT_FRAME").solid.BoundingBox()
    lay = frame_layout(p)

    nose_actual = _nose_actual(
        parts_mesh, head, p["nose_clearance"],
        skip=lambda pid: ("CheekPad" in pid) or ("PadArm" in pid),
    )
    eye = _eye_distance(build, p, head, parts_mesh)
    pads = _pad_contacts(parts_mesh, head)
    conn = _connectivity(build) if with_connectivity else {"components": None, "floating_parts": [], "edges": [], "edge_count": 0}
    sym = _symmetry(build)

    checks = {
        "all_parts_valid_single_solid": bool(all_valid and all_single),
        "no_nose_envelope_intersection": len(env_hits) == 0,
        "actual_nose_clearance_ok": bool(nose_actual["ok"]),
        "no_floating_parts": (len(conn["floating_parts"]) == 0) if with_connectivity else True,
        "left_right_symmetric": bool(sym["all_pairs_ok"]),
        "frame_core_width_142": bool(abs(core_width - p["front_total_width"]) <= 0.2),
        "lens_opening_52x40": bool(abs(lay["aperture_outer_x"] - lay["aperture_inner_x"] - p["lens_width"]) < 1e-6 and abs(p["lens_width"] - 52) < 1e-6 and abs(p["lens_height"] - 40) < 1e-6),
        "rim_gap_16": bool(abs(p["rim_gap"] - 16) < 1e-6),
        "hinge_upper_third": bool(p["hinge_z"] >= p["lens_height"] / 6.0),
    }
    report = {
        "scheme": scheme,
        "model_name": build.model_name,
        "title_cn": build.title_cn,
        "part_count": len(part_rows),
        "parts": part_rows,
        "frame": {
            "core_width_mm": round(core_width, 3),
            "bbox": {"x": [round(fbb.xmin, 2), round(fbb.xmax, 2)], "y": [round(fbb.ymin, 2), round(fbb.ymax, 2)], "z": [round(fbb.zmin, 2), round(fbb.zmax, 2)]},
            "lens_opening_mm": [p["lens_width"], p["lens_height"]],
            "rim_gap_mm": p["rim_gap"],
            "rim_wall_mm": p["rim_wall"],
            "frame_thickness_mm": p["frame_thickness"],
            "hinge_z_mm": p["hinge_z"],
            "front_y_mm": p["front_y"],
            "frame_tilt_deg": p["frame_tilt_deg"],
            "pantoscopic_tilt_ok": bool(-2.0 <= p["frame_tilt_deg"] <= 8.0),
        },
        "nose": {
            "nose_clearance_required_mm": p["nose_clearance"],
            "actual_min_distance_mm": nose_actual["min_mm"],
            "actual_min_part": nose_actual["part"],
            "actual_point": nose_actual.get("point"),
            "excluded_parts": nose_actual.get("excluded_parts", []),
            "envelope_intersections": env_hits,
            "envelope_min_distance_mm": None if env_min == float("inf") else round(env_min, 3),
            "envelope_min_part": env_min_part,
        },
        "eye": eye,
        "pad_contacts": pads,
        "symmetry": sym,
        "connectivity": {k: conn[k] for k in ("components", "floating_parts", "edge_count")},
        "checks": checks,
        "all_checks_ok": bool(all(checks.values())),
        "features": build.features,
        "relations": build.relations,
        "warnings": build.warnings,
    }
    return report, build, parts_mesh


def variant_checks(scheme: str, base: dict[str, Any], head: trimesh.Trimesh) -> dict[str, Any]:
    """Rebuild with edited parameters and verify validity + nose clearance."""
    variants: dict[str, dict[str, Any]] = {}
    adj = {
        "E": {"nose_clearance": 5.0, "frame_tilt_deg": 2.5, "front_y": -14.5, "temple_ear_drop": 25.0,
              "temple_pad_length": 22.0, "temple_pad_thickness": 3.0, "temple_pad_gap": 0.3,
              "cheek_pad_thickness": 3.3, "cheek_pad_gap": 0.3, "pad_arm_diameter": 2.0},
    }[scheme]
    variants["adjustment_range"] = adj
    variants["baseline_edit"] = {
        "lens_width": 50.0, "lens_height": 42.0, "rim_wall": 3.2, "frame_thickness": 4.2,
        "rim_gap": 18.0, "temple_length": 138.0, "nose_clearance": 4.0, "frame_tilt_deg": 2.0,
        "front_y": base["front_y"] - 1.5,
    }
    results = {}
    for name, mod in variants.items():
        p = dict(base)
        p.update(mod)
        t0 = time.time()
        try:
            b = BUILDERS[scheme](p)
            env = nose_clearance_envelope(p)
            invalid = [pt.id for pt in b.parts if not pt.solid.isValid() or len(pt.solid.Solids()) != 1]
            env_hits = []
            for pt in b.parts:
                bb = pt.solid.BoundingBox()
                if _bbox_gap(bb, env.BoundingBox()) > 6.0:
                    continue
                inter = pt.solid.intersect(env)
                vol = float(inter.Volume()) if inter is not None else 0.0
                if vol > 0.01:
                    env_hits.append({"part": pt.id, "intersection_mm3": round(vol, 3)})
            meshes = {pt.id: to_mesh(pt.solid, 0.2, 0.25) for pt in b.glasses_parts() if pt.id in ("FRONT_FRAME", "LENS_L", "LENS_R")}
            nose = _nose_actual(meshes, head, p["nose_clearance"])
            results[name] = {
                "overrides": mod, "part_count": len(b.parts), "invalid_parts": invalid,
                "envelope_intersections": env_hits, "actual_nose_clearance_mm": nose["min_mm"],
                "nose_clearance_required_mm": p["nose_clearance"],
                "ok": bool(not invalid and not env_hits and nose["ok"]),
                "seconds": round(time.time() - t0, 1),
            }
        except Exception as exc:  # pragma: no cover
            results[name] = {"overrides": mod, "ok": False, "error": f"{type(exc).__name__}: {exc}"}
    return {"variants": results, "all_ok": all(v.get("ok") for v in results.values())}


def validate_all(write_path: Path | None = None) -> dict[str, Any]:
    head = head_mesh(default_params(SCHEMES[0]))
    out: dict[str, Any] = {"schemes": {}, "generated_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    for s in SCHEMES:
        p = load_params(s)
        report, _build, _meshes = validate_scheme(s, p, head)
        report["variants"] = variant_checks(s, p, head)
        out["schemes"][s] = report
    out["all_ok"] = all(
        r["all_checks_ok"] and r["variants"]["all_ok"] for r in out["schemes"].values()
    )
    if write_path:
        write_path.parent.mkdir(parents=True, exist_ok=True)
        write_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    res = validate_all(Path(__file__).resolve().parent.parent / "reports" / "validation.json")
    for s, r in res["schemes"].items():
        print(s, r["all_checks_ok"], r["checks"], "nose", r["nose"]["actual_min_distance_mm"], "eye", r["eye"]["vertex_distance_mm"], "variants", r["variants"]["all_ok"])
    print("ALL OK", res["all_ok"])
