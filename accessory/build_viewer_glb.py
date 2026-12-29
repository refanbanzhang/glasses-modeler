"""Build per-glasses v4 accessory GLBs, fit the glasses on the head, and
verify that the support pads actually carry the frame.

For each glasses model in ``nosefree.build_viewer.GLASSES``:
  1. place the raw model exactly like ``placeGlasses`` in the viewer
     (uniform scale to 90 % head width * width, X centred, bbox centre at
     pupil height + dy, frame front at the face front + dz);
  2. detect the geometric temple hinge from the temple mesh, then fit the
     temples so their plan view stays straight while the ear-hook section
     bends downward behind the ear.  The fitted temple stays at least
     ~1 mm outside the head surface; the correction starts only behind the
     carrier's rear edge, so the pad zone stays flat;
  3. place the v4 adjustable accessory (Carrier + PadCarriage + SiliconePad
     + RetainingClip + ThumbScrew from accessory/out/*.stl) on the fitted
     temple, using the same station detection as before;
  4. cast rays from outside the head through the pad footprint grid and
     report compression at zero travel, displayed travel and full travel.
     The build fails if either side is not in full contact at the displayed
     preload, if the pad is over-compressed, or if any non-pad part of the
     glasses comes closer than the safety clearance to the head.  This
     makes the support accessory the verified load path instead of a
     decorative part that floats beside the head.

Outputs:
  accessory/out/accessory_per_glasses/<slug>.glb
  accessory/out_lowcost/accessory_per_glasses/<slug>.glb
  accessory/out/accessory_placement_report.json
  accessory/out_lowcost/accessory_placement_report.json
  accessory/out/glasses_fit.json   (temple fit + both accessory rigs embedded in viewer)

Run with the project venv (needs trimesh + scipy):
  .venv/bin/python accessory/build_viewer_glb.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from trimesh.visual.material import PBRMaterial

ROOT = Path(__file__).resolve().parent.parent
ACC = Path(__file__).resolve().parent
OUT = ACC / "out"
PER = OUT / "accessory_per_glasses"
LOWCOST_OUT = ACC / "out_lowcost"
LOWCOST_PER = LOWCOST_OUT / "accessory_per_glasses"
FIT_JSON = OUT / "glasses_fit.json"
sys.path.insert(0, str(ROOT))
from nosefree.build_viewer import GLASSES  # noqa: E402

HEAD_GLB = ROOT / "assets" / "male-head-base-mesh.glb"

PARAMS = json.loads((ACC / "params.json").read_text(encoding="utf-8"))


def _srgb_to_linear(channel: float) -> float:
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def _hex_srgb(value: str) -> tuple[float, float, float]:
    text = value.strip().lstrip("#")
    return tuple(int(text[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _viewer_colors(p: dict) -> dict[str, tuple[list[float], float, float]]:
    """Linear PBR factors matching the sRGB palette used by previews/drawings."""
    style = p.get("styling", {})
    palette = style.get("palette_srgb", {})
    defaults = {
        "carrier": "#1c1c1e", "carriage": "#ece9e2", "pad": "#f8f5ef",
        "screw": "#222224", "clip": "#4a4a4e", "band": "#3a3a3c",
    }
    pbr = style.get("material_pbr", {})
    pbr_defaults = {
        "carrier": (0.42, 0.0), "carriage": (0.38, 0.0), "pad": (0.92, 0.0),
        "screw": (0.30, 0.60), "clip": (0.38, 0.50), "band": (0.84, 0.0),
    }
    kind_map = {
        "carrier": "carrier", "carriage": "carriage", "pad": "pad",
        "clip": "clip", "adjuster": "screw", "band": "band",
    }
    out = {}
    for kind, key in kind_map.items():
        linear = [_srgb_to_linear(c) for c in _hex_srgb(palette.get(key, defaults[key]))]
        rough_d, metal_d = pbr_defaults[key]
        entry = pbr.get(key, {})
        rough = float(entry.get("roughness", rough_d))
        metal = float(entry.get("metallic", metal_d))
        out[kind] = (linear + [1.0], rough, metal)
    return out


FIT_JSON = OUT / "glasses_fit.json"
sys.path.insert(0, str(ROOT))
from nosefree.build_viewer import GLASSES  # noqa: E402

COLORS = _viewer_colors(PARAMS)
NEAR_OFFSET_MM = 54.0
FAR_OFFSET_MM = 72.0
GRID_NY, GRID_NZ = 15, 9
X_SHIFT_RAMP_MM = 22.0      # long, smooth plan-view offset behind the carrier

# Temple ear-rest fit (distances in mm behind the front frame).
# The raw temple has a long downward tail that reaches far behind the ear.
# The fit keeps the arm straight in plan view (minimal flare to clear the head
# at the ear), tilts the straight span uniformly downward (pure linear pitch,
# zero S-step kink) so the underside rests on the top of the ear, and brings
# the downward hook in behind the ear so the tip ends just behind the ear
# instead of dangling far down the neck.
HOOK_DELAY_MM = 8.0           # moves the raw bend back to the rear edge of the ear top
HOOK_COMPRESS_FROM_MM = 114.0  # depth where the over-long hook starts being shortened
HOOK_DEPTH_SCALE = 0.45       # depth compression of the hook (0.45 => 55% shorter span)
EAR_REST_GAP_MM = 0.03        # target gap between temple underside and ear top
EAR_REST_LINEAR = True        # pure straight downward pitch from hinge to ear top
EAR_REST_RAMP_MM = 6.0        # fallback ramp width when EAR_REST_LINEAR is False
EAR_REST_SCAN_RANGE_MM = (100.0, 114.0)


def pad_face_x_local(y: float, z: float, travel: float = 0.0,
                     height_tilt_deg: float | None = None,
                     pad_centre_y_mm: float | None = None) -> float:
    """Pad skin-face X in accessory local coords at an inward travel."""
    sp = PARAMS["silicone_pad"]
    yc = (float(PARAMS["fitting_position"]["pad_centre_local_y_mm"])
          if pad_centre_y_mm is None else float(pad_centre_y_mm))
    zc = float(PARAMS["temple_nominal"]["width_z_mm"]) / 2.0
    reach = float(sp["nominal_centre_reach_from_temple_face_mm"])
    wedge = math.tan(math.radians(float(sp["wedge_deg"])))
    htilt_deg = (float(sp["height_tilt_deg"])
                 if height_tilt_deg is None else float(height_tilt_deg))
    htilt = math.tan(math.radians(htilt_deg))
    return -travel - reach - (yc - y) * wedge - (z - zc) * htilt


def support_check(head_mesh, R, p0, sx, sz, sgn, S, travel: float = 0.0,
                  height_tilt_deg: float | None = None,
                  pad_centre_y_mm: float | None = None,
                  pad_length_y_mm: float | None = None,
                  pad_height_z_mm: float | None = None):
    """Pad-face compression against the centred head over the pad footprint."""
    sp = PARAMS["silicone_pad"]
    yc = (float(PARAMS["fitting_position"]["pad_centre_local_y_mm"])
          if pad_centre_y_mm is None else float(pad_centre_y_mm))
    zc = float(PARAMS["temple_nominal"]["width_z_mm"]) / 2.0
    L = (float(sp["length_y_mm"])
         if pad_length_y_mm is None else float(pad_length_y_mm))
    H = (float(sp["height_z_mm"])
         if pad_height_z_mm is None else float(pad_height_z_mm))
    grid = []
    for y in np.linspace(yc - L / 2 + 1.2, yc + L / 2 - 1.2, GRID_NY):
        for z in np.linspace(zc - H / 2 + 1.2, zc + H / 2 - 1.2, GRID_NZ):
            local = np.array([
                sgn * pad_face_x_local(
                    y, z, travel, height_tilt_deg, pad_centre_y_mm) * sx,
                y, z * sz,
            ])
            grid.append(local @ R.T / S + p0)
    grid = np.asarray(grid)
    orig = np.column_stack([np.full(len(grid), sgn * 200.0), grid[:, 1], grid[:, 2]])
    dirs = np.tile(np.array([-float(sgn), 0.0, 0.0]), (len(grid), 1))
    loc, idx, _tri = head_mesh.ray.intersects_location(orig, dirs, multiple_hits=True)
    head_x = np.full(len(grid), np.nan)
    if len(idx):
        signed = sgn * loc[:, 0]
        best = {}
        for hit_i, row in enumerate(idx):
            if row not in best or signed[hit_i] > signed[best[row]]:
                best[row] = hit_i
        for row, hit_i in best.items():
            head_x[row] = loc[hit_i, 0]
    comp = (sgn * head_x - sgn * grid[:, 0]) * S
    comp = comp[np.isfinite(comp)]
    if not len(comp):
        return {"contact": False, "preload_ok": False, "note": "no head hits"}
    contact_frac = float((comp > 0.3).mean())
    over_frac = float((comp > 2.5).mean())
    med = float(np.median(comp))
    return {
        "compression_mm_min": round(float(comp.min()), 2),
        "compression_mm_median": round(med, 2),
        "compression_mm_max": round(float(comp.max()), 2),
        "contact_fraction_gt_0.3mm": round(contact_frac, 2),
        "overcompressed_fraction_gt_2.5mm": round(over_frac, 2),
        "contact": bool(contact_frac >= 0.9),
        "preload_ok": bool(contact_frac >= 0.9 and 0.35 <= med <= 2.2 and over_frac <= 0.25),
        "projected_contact_area_mm2": round(contact_frac * L * H, 1),
    }


def backing_limit_check(head_mesh, R, p0, sx, sz, sgn, S):
    """Max inward travel before the rigid backing plate reaches the head.

    Only the plate-backed front part of the pad is considered. The rear part
    of the silicone is a free flexible tail and is intentionally not backed
    by rigid plate.
    """
    sp = PARAMS["silicone_pad"]
    pc = PARAMS["pad_carriage"]
    yc = float(PARAMS["fitting_position"]["pad_centre_local_y_mm"])
    zc = float(PARAMS["temple_nominal"]["width_z_mm"]) / 2.0
    H = float(sp["height_z_mm"])
    backed_y0 = yc - float(sp["length_y_mm"]) / 2.0
    backed_y1 = float(pc["centre_y_mm"]) + float(pc["length_y_mm"]) / 2.0
    x_back = float(pc["plate_x_mm"][0])
    safe = []
    for y in np.linspace(backed_y0 + 0.5, backed_y1 - 0.5, 11):
        for z in np.linspace(zc - H / 2 + 1.5, zc + H / 2 - 1.5, 7):
            lx = sgn * pad_face_x_local(y, z, 0.0) * sx
            gpt = np.array([lx, y, z * sz]) @ R.T / S + p0
            orig = np.array([[sgn * 200.0, gpt[1], gpt[2]]])
            direction = np.array([[-float(sgn), 0.0, 0.0]])
            loc, idx, _tri = head_mesh.ray.intersects_location(
                orig, direction, multiple_hits=True)
            if not len(idx):
                continue
            hx = loc[np.argmax(sgn * loc[:, 0])][0]
            comp0 = (sgn * hx - sgn * gpt[0]) * S
            thick_world = (x_back - pad_face_x_local(y, z, 0.0)) * sx
            safe.append((thick_world - comp0) / sx)
    if not safe:
        return {"backing_safe_travel_mm": None,
                "backed_y_range_mm": [backed_y0, backed_y1]}
    return {
        "backing_safe_travel_mm": round(float(min(safe)), 2),
        "backed_y_range_mm": [round(backed_y0, 2), round(backed_y1, 2)],
        "free_silicone_tail_y_range_mm": [
            round(backed_y1, 2),
            round(yc + float(sp["length_y_mm"]) / 2.0, 2),
        ],
    }


def head_stats():
    scene = trimesh.load(str(HEAD_GLB), force="scene")
    mesh = scene.to_geometry()
    v = np.asarray(mesh.vertices, float)
    lo, hi = v.min(0), v.max(0)
    size = hi - lo
    return size, (hi + lo) / 2.0, 152.0 / size[0]  # size(u), centre, mm per unit


def centered_head(hcenter: np.ndarray) -> trimesh.Trimesh:
    """Head mesh in the viewer's centred coordinates (bbox centre at origin)."""
    scene = trimesh.load(str(HEAD_GLB), force="scene")
    mesh = scene.to_geometry()
    mesh = mesh.copy()
    mesh.vertices = np.asarray(mesh.vertices, float) - hcenter
    return mesh


def load_glasses_geoms(slug_path: Path):
    scene = trimesh.load(str(slug_path), force="scene")
    geoms = []
    for node in scene.graph.nodes_geometry:
        T, gname = scene.graph[node]
        g = scene.geometry[gname]
        mat = getattr(getattr(g, "visual", None), "material", None)
        label = f"{node} {gname} {getattr(mat, 'name', '')}".lower()
        is_handle = ("handle" in label) or gname == "Object_1"
        geoms.append((T, g, is_handle, gname))
    return geoms


def raw_placement(slug_path: Path, tweaks: dict, hsize: np.ndarray):
    """Return geoms placed per placeGlasses(), plus scale / translation."""
    geoms = load_glasses_geoms(slug_path)
    raw_v = [trimesh.transform_points(np.asarray(g.vertices, float), T)
             for T, g, _, _ in geoms]
    all_v = np.vstack(raw_v)
    lo, hi = all_v.min(0), all_v.max(0)
    width = float(tweaks.get("width", 1.0))
    s = float(hsize[0] * 0.9 * width / max(hi[0] - lo[0], 1e-9))
    eye_y = float(hsize[1] * 0.118 + float(tweaks.get("dy", 0.0)))
    front_z = float(hsize[2] * 0.43 + float(tweaks.get("dz", 0.0)))
    c = (lo + hi) / 2.0 * s
    t = np.array([-c[0], eye_y - c[1], front_z - hi[2] * s], dtype=float)
    placed = []
    for (T, g, is_handle, gname), v in zip(geoms, raw_v):
        placed.append((v * s + t, is_handle, g, gname, T))
    return placed, s, t, eye_y, front_z


def detect_station_from_temple(temple_v: np.ndarray, sgn: int, S: float):
    """Detect the straight temple station from actual temple vertices.

    Returns (P_near, P_far, thick_mm, height_mm, hinge_z_units), with
    P_near at NEAR_OFFSET_MM behind the geometric hinge (front edge of the
    temple mesh) and P_far at FAR_OFFSET_MM.  Using vertices instead of
    random surface samples makes the placement deterministic.
    """
    side = temple_v[sgn * temple_v[:, 0] > 0.2]
    if len(side) < 100:
        return None
    hz = float(side[:, 2].max())

    def slice_at(dist_mm: float):
        zc = hz - dist_mm / S
        b = side[np.abs(side[:, 2] - zc) < 1.5 / S]
        if len(b) < 10:
            b = side[np.abs(side[:, 2] - zc) < 3.5 / S]
        return b

    bins = []
    for d in np.arange(48.0, 76.0, 2.0):
        b = slice_at(float(d))
        if len(b) < 10:
            continue
        xin = b[:, 0].min() if sgn > 0 else b[:, 0].max()
        xout = b[:, 0].max() if sgn > 0 else b[:, 0].min()
        bins.append({
            "d": float(d),
            "thick": float(abs(xout - xin) * S),
            "height": float((b[:, 1].max() - b[:, 1].min()) * S),
            "x_in": float(xin),
            "y_min": float(b[:, 1].min()),
            "z": float(b[:, 2].mean()),
        })
    if len(bins) < 5:
        return None
    thick = float(np.median([b["thick"] for b in bins]))
    height = float(np.median([b["height"] for b in bins]))
    near = min(bins, key=lambda b: abs(b["d"] - NEAR_OFFSET_MM))
    far = min(bins, key=lambda b: abs(b["d"] - FAR_OFFSET_MM))
    p_near = np.array([near["x_in"], near["y_min"], near["z"]])
    p_far = np.array([far["x_in"], far["y_min"], far["z"]])
    return p_near, p_far, thick, height, hz


def fallback_station(sgn: int, eye_y: float, front_z: float):
    p_near = np.array([sgn * 0.460, eye_y + 0.072, front_z - 0.24])
    d = np.array([-sgn * 0.015, -0.02, -1.0])
    d /= np.linalg.norm(d)
    return p_near, p_near + d * 0.157, 3.0, 5.0, float(front_z - 0.04)


def basis(p_near, p_far, sgn):
    d = p_far - p_near
    d = d / max(np.linalg.norm(d), 1e-9)
    out = np.array([float(sgn), 0.0, 0.0])
    out = out - d * float(out @ d)
    out /= max(np.linalg.norm(out), 1e-9)
    x_loc = out if sgn > 0 else -out
    z_loc = np.cross(x_loc, d)
    z_loc /= max(np.linalg.norm(z_loc), 1e-9)
    x_loc = np.cross(d, z_loc)
    return np.column_stack([x_loc, d, z_loc])


def head_xmax_at(head_mesh, z_unit: float, ylo: float, yhi: float, n: int = 25):
    ys = np.linspace(ylo, yhi, n)
    orig = np.column_stack([np.full(n, 2.0), ys, np.full(n, z_unit)])
    dirs = np.tile(np.array([-1.0, 0.0, 0.0]), (n, 1))
    loc, idx, _tri = head_mesh.ray.intersects_location(orig, dirs, multiple_hits=True)
    xs = np.full(n, np.nan)
    for i in range(n):
        m = idx == i
        if m.any():
            xs[i] = loc[m, 0].max()
    return xs


def smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def temple_centerline(handle_v: np.ndarray, front_z: float, S: float):
    """Return 1 mm depth bins and the right-temple centre X (mm)."""
    side = handle_v[handle_v[:, 0] > 0]
    side_d = (front_z - side[:, 2]) * S
    max_d = int(math.ceil(float(side_d.max()))) + 2
    bins = np.arange(0.0, max_d + 1.0, 1.0)
    centers = np.full(len(bins), np.nan)
    for i, b in enumerate(bins):
        m = np.abs(side_d - b) < 0.6
        if m.sum() >= 3:
            x = side[m, 0]
            centers[i] = 0.5 * (float(x.min()) + float(x.max())) * S
    ok = np.isfinite(centers)
    if not ok.any():
        raise RuntimeError("failed to detect temple centre line")
    centers = np.interp(bins, bins[ok], centers[ok])
    centers = gaussian_filter1d(centers, sigma=1.0, mode="nearest")
    return bins, centers, side, side_d


def apply_temple_fit(pts: np.ndarray, fit: dict, front_z: float, S: float) -> np.ndarray:
    """Apply the plan-straight, ear-resting, shortened temple fit.

    World-space point mapping (depth = mm behind the front frame):
      X: plan-view straightening table (accessory zone untouched);
      Y: downward ear-rest drop after the accessory so the arm rests on the
         ear top;
      Z: raw downward hook delayed behind the ear (delay_mm) and then
         compressed in depth (hook_compress_from_mm / hook_depth_scale) so
         the tip finishes right behind the ear.
    """
    if len(pts) == 0 or not fit:
        return pts
    table = np.asarray(fit["x_shift"], float)
    out = np.asarray(pts, float).copy()
    depth = (front_z - out[:, 2]) * S
    shift_mm = np.interp(
        depth, table[:, 0], table[:, 1], left=0.0, right=float(table[-1, 1]))
    ramp = max(float(fit["ramp_mm"]), 1e-9)
    w = smoothstep((depth - float(fit["start_depth_mm"])) / ramp)
    stretched = depth + w * float(fit["delay_mm"])
    comp_from = fit.get("hook_compress_from_mm")
    if comp_from is not None:
        comp_from = float(comp_from)
        scale = float(fit.get("hook_depth_scale", 1.0))
        new_depth = np.where(
            stretched > comp_from,
            comp_from + (stretched - comp_from) * scale,
            stretched)
    else:
        new_depth = stretched
    drop = float(fit.get("ear_rest_drop_mm", 0.0))
    if drop:
        drop_start = float(fit.get("ear_rest_start_depth_mm", fit["start_depth_mm"]))
        drop_ramp = max(float(fit.get("ear_rest_ramp_mm", ramp)), 1e-9)
        u_drop = (depth - drop_start) / drop_ramp
        w_drop = np.clip(u_drop, 0.0, 1.0) if fit.get("ear_rest_linear") else smoothstep(u_drop)
        out[:, 1] -= drop * w_drop / S
    out[:, 0] += np.sign(out[:, 0]) * shift_mm / S
    out[:, 2] = front_z - new_depth / S
    return out


def temple_clearance(fit, handle_v, head_mesh, front_z, S,
                     max_depth_mm: float | None = None) -> float:
    """Minimum horizontal clearance (mm) of fitted temple vertices.

    With ``max_depth_mm`` set, only the straight temple span ahead of that
    depth is tested. The hooked rear span shares its (y, z) projection with
    the protruding outer ear, so its separation is checked in 3D instead
    (``fit_hook_clearance``).
    """
    if len(handle_v) == 0:
        return float("nan")
    tv = apply_temple_fit(handle_v, fit, front_z, S)
    if max_depth_mm is not None:
        depth_mm = (front_z - tv[:, 2]) * S
        tv = tv[depth_mm <= max_depth_mm]
    clearances = []
    for sgn in (1, -1):
        side = tv[sgn * tv[:, 0] > 0.2]
        if not len(side):
            continue
        orig = np.column_stack([np.full(len(side), 2.0 * sgn), side[:, 1], side[:, 2]])
        dirs = np.tile(np.array([-float(sgn), 0.0, 0.0]), (len(side), 1))
        loc, idx, _tri = head_mesh.ray.intersects_location(orig, dirs, multiple_hits=True)
        head_x = np.full(len(side), np.nan)
        if len(idx):
            signed = sgn * loc[:, 0]
            best = {}
            for hit_i, row in enumerate(idx):
                if row not in best or signed[hit_i] > signed[best[row]]:
                    best[row] = hit_i
            for row, hit_i in best.items():
                head_x[row] = loc[hit_i, 0]
        comp = (sgn * side[:, 0] - sgn * head_x) * S
        comp = comp[np.isfinite(comp)]
        if len(comp):
            clearances.append(float(comp.min()))
    return min(clearances) if clearances else float("nan")


def handle_surface_points(placed, per_mesh: int = 60000, seed: int = 71):
    """Dense world-space samples of the temple meshes (placed coordinates)."""
    chunks = []
    for i, (v, is_handle, g, _gn, _T) in enumerate(placed):
        if not is_handle:
            continue
        mesh = trimesh.Trimesh(
            vertices=np.asarray(v, float), faces=np.asarray(g.faces), process=False)
        sampled, _ = trimesh.sample.sample_surface(mesh, per_mesh, seed=seed + i)
        chunks.append(np.asarray(sampled, float))
    if not chunks:
        return np.empty((0, 3))
    return np.vstack(chunks)


def measure_ear_rest_gap(placed, fit, head_mesh, front_z: float, S: float,
                         surface_pts=None):
    """Return (min vertical gap mm, depth mm) between temple underside and ear top.

    Scans the right temple footprint over the ear-top depth range.  For each
    display depth the lowest temple surface point is compared against the
    highest head surface directly underneath that footprint (downward ray).
    """
    if surface_pts is None:
        surface_pts = handle_surface_points(placed)
    if len(surface_pts) == 0:
        return float("nan"), float("nan")
    tv = apply_temple_fit(surface_pts, fit, front_z, S) * S
    side = tv[tv[:, 0] > 5.0]
    if len(side) < 50:
        return float("nan"), float("nan")
    depth = front_z * S - side[:, 2]
    d0, d1 = EAR_REST_SCAN_RANGE_MM
    best_gap = float("inf")
    best_depth = float("nan")
    for dd in np.arange(d0, d1 + 0.01, 0.5):
        m = np.abs(depth - dd) < 0.6
        q = side[m]
        if len(q) < 10:
            continue
        y_bottom = float(np.percentile(q[:, 1], 0.3))
        x_in = float(np.percentile(q[:, 0], 1))
        x_out = float(np.percentile(q[:, 0], 99))
        if x_out - x_in < 1.0:
            continue
        xs = np.linspace(x_in + 0.25, x_out - 0.25, 11)
        z_u = front_z - dd / S
        orig = np.column_stack([xs / S, np.full(len(xs), 0.92), np.full(len(xs), z_u)])
        dirs = np.tile(np.array([0.0, -1.0, 0.0]), (len(xs), 1))
        loc, idx, _tri = head_mesh.ray.intersects_location(orig, dirs, multiple_hits=True)
        if not len(idx):
            continue
        head_top = max(
            float(loc[idx == i, 1].max()) * S for i in range(len(xs)) if (idx == i).any())
        gap = y_bottom - head_top
        if gap < best_gap:
            best_gap = gap
            best_depth = float(dd)
    if not math.isfinite(best_gap):
        return float("nan"), float("nan")
    return best_gap, best_depth


def compute_temple_fit(placed, head_mesh, front_z: float, hinge_z_mm: float,
                       S: float, extra_out_mm: float = 1.0):
    """Fit temples straight in plan view, resting on the ear top, shortened.

    The raw model has a downward ear-hook curvature that starts beside the
    ear and a long tail that hangs far behind it.  The fit:
      * translates the temple X after the accessory zone so the centre line
        is constant (straight when viewed from above), leaving the
        pad/carrier zone untouched;
      * drops the rear span slightly (starting just behind the accessory) so
        the underside rests on the top ridge of the ear, which supports the
        frame;
      * delays the raw downward bend just enough that it starts behind the
        ear instead of cutting through the ear, and compresses the hook's
        depth span so the tip ends right behind the ear instead of dangling
        down the neck.
    """
    handle_v = np.vstack([v for v, ih, _g, _gn, _T in placed if ih])
    bins, centers, side, side_d = temple_centerline(handle_v, front_z, S)
    fp = PARAMS["fitting_position"]
    carrier_front = float(fp["carrier_front_from_hinge_mm"])
    carrier_len = float(PARAMS["carrier"]["length_y_mm"])
    pad_rear = (float(fp["pad_centre_from_hinge_mm"])
                + float(PARAMS["silicone_pad"]["length_y_mm"]) / 2.0)
    hinge_depth = front_z * S - hinge_z_mm
    # Start the rear clearance flare right behind the pad tail so it finishes
    # before the ear root (d~100) without having to overshoot extra_out_mm.
    access_rear = max(carrier_front + carrier_len, pad_rear)
    start_depth = hinge_depth + access_rear + 0.5
    # A long ramp keeps the delayed ear span and the rear X clearance shift
    # smooth in plan view instead of forming a sharp kink behind the carrier.
    ramp_mm = X_SHIFT_RAMP_MM

    # Preserve the straight temple cross-section at the start of the
    # correction; +extra_out_mm keeps its inner face clear of the head.
    near = side[np.abs(side_d - start_depth) < 1.0]
    target_center_mm = float(np.interp(start_depth, bins, centers)) + extra_out_mm

    max_depth = int(math.ceil(float(side_d.max()))) + 2
    x_depths = np.arange(0.0, max_depth + 1.0, 1.0)
    x_shift = []
    for d in x_depths:
        w = float(smoothstep((float(d) - start_depth) / ramp_mm))
        center_mm = float(np.interp(float(d), bins, centers))
        x_shift.append([float(d), round(w * (target_center_mm - center_mm), 4)])
    fit = {
        "start_depth_mm": round(float(start_depth), 2),
        "ramp_mm": ramp_mm,
        "delay_mm": HOOK_DELAY_MM,
        "hook_compress_from_mm": HOOK_COMPRESS_FROM_MM,
        "hook_depth_scale": HOOK_DEPTH_SCALE,
        "x_shift": x_shift,
    }
    # Measure the gap under the fitted (not yet dropped) temple and lower the
    # rear span with a pure straight downward pitch from hinge to ear top so
    # there is no S-step bend behind the accessory.
    surface_pts = handle_surface_points(placed)
    gap_before, gap_depth = measure_ear_rest_gap(
        placed, fit, head_mesh, front_z, S, surface_pts=surface_pts)
    drop_mm = max(0.0, gap_before - EAR_REST_GAP_MM) if math.isfinite(gap_before) else 0.0
    fit["ear_rest_drop_mm"] = round(float(drop_mm), 2)
    if EAR_REST_LINEAR:
        rest_d = float(gap_depth) if math.isfinite(gap_depth) else 105.0
        fit["ear_rest_linear"] = True
        fit["ear_rest_start_depth_mm"] = round(float(hinge_depth), 2)
        fit["ear_rest_ramp_mm"] = round(max(rest_d - float(hinge_depth), 1.0), 2)
    else:
        fit["ear_rest_linear"] = False
        fit["ear_rest_start_depth_mm"] = round(float(start_depth), 2)
        fit["ear_rest_ramp_mm"] = EAR_REST_RAMP_MM
    fit["_surface_pts"] = surface_pts  # internal cache, stripped before export
    return fit


def fit_hook_clearance(fit, surface_pts, head_mesh, front_z, S) -> float:
    """Approximate minimum clearance (mm) between the rear hook and the head."""
    if len(surface_pts) == 0:
        return float("nan")
    comp_from = float(fit.get("hook_compress_from_mm", 1e9))
    tv = apply_temple_fit(surface_pts, fit, front_z, S)
    depth = (front_z - tv[:, 2]) * S
    hook = tv[(depth > comp_from - 1.0) & (tv[:, 1] > 10.0 / S)]
    if len(hook) == 0:
        return float("nan")
    hp, _ = trimesh.sample.sample_surface(head_mesh, 300000, seed=9)
    d, _idx = cKDTree(hp).query(hook)
    return float(d.min() * S)


def sample_placed_points(placed, s, t, fit, front_z, S, total=120000):
    areas = np.array([g.area for _v, _ih, g, _gn, _T in placed], dtype=float)
    chunks = []
    for i, (v, is_handle, g, _gn, T) in enumerate(placed):
        n = max(200, int(round(total * areas[i] / areas.sum())))
        sampled, _ = trimesh.sample.sample_surface(g, n, seed=42 + i)
        p = trimesh.transform_points(np.asarray(sampled, float), T) * s + t
        if is_handle:
            p = apply_temple_fit(p, fit, front_z, S)
        chunks.append(p)
    return np.vstack(chunks)


def non_pad_clearance(placed, s, t, front_z, S, head_mesh, hsize) -> float:
    """Minimum sampled distance (mm) from frame/lenses to the head surface."""
    chunks = []
    for i, (v, is_handle, g, _gn, T) in enumerate(placed):
        if is_handle:
            continue
        n = max(2000, 30000 // max(1, sum(1 for p in placed if not p[1])))
        sampled, _ = trimesh.sample.sample_surface(g, n, seed=101 + i)
        p = trimesh.transform_points(np.asarray(sampled, float), T) * s + t
        chunks.append(p)
    if not chunks:
        return float("nan")
    hp, _ = trimesh.sample.sample_surface(head_mesh, 60000, seed=2)
    d, _idx = cKDTree(hp).query(np.vstack(chunks))
    return float(d.min() * S)


def _pbr_mesh(vertices: np.ndarray, faces: np.ndarray, kind: str) -> trimesh.Trimesh:
    out = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)
    color, rough, metal = COLORS[kind]
    out.visual = trimesh.visual.TextureVisuals(
        uv=np.zeros((len(vertices), 2)),
        material=PBRMaterial(name=kind, baseColorFactor=color,
                             metallicFactor=metal, roughnessFactor=rough))
    return out


def _local_to_world(local: np.ndarray, R: np.ndarray, p0: np.ndarray,
                    sx: float, sz: float, S: float,
                    shift_x_local_mm: float = 0.0) -> np.ndarray:
    local = local * np.array([sx, 1.0, sz])
    local[:, 0] += shift_x_local_mm
    return (local @ R.T) / S + p0


def accessory_mesh(stem: str, kind: str, R: np.ndarray, p0: np.ndarray,
                   sx: float, sz: float, S: float,
                   shift_x_local_mm: float = 0.0,
                   source_dir: Path = OUT,
                   local_transform=None) -> trimesh.Trimesh:
    mesh = trimesh.load(str(source_dir / f"{stem}.stl"), force="mesh")
    local = np.asarray(mesh.vertices, float).copy()
    if local_transform is not None:
        local = local_transform(local)
    world = _local_to_world(local, R, p0, sx, sz, S, shift_x_local_mm)
    return _pbr_mesh(world, np.asarray(mesh.faces), kind)


def carrier_band_meshes_for_side(p: dict, R: np.ndarray, p0: np.ndarray,
                                 sx: float, sz: float, S: float) -> list[trimesh.Trimesh]:
    """World-space O-ring meshes for the adjustable self-adapting saddle."""
    from accessory.generate import band_tube_mesh

    out = []
    for y_mid in p["carrier"]["bands"]["y_mm"]:
        mesh = band_tube_mesh(p, float(y_mid))
        local = np.asarray(mesh.vertices, float).copy()
        world = _local_to_world(local, R, p0, sx, sz, S)
        out.append(_pbr_mesh(world, np.asarray(mesh.faces), "band"))
    return out


def band_meshes_for_side(p: dict, R: np.ndarray, p0: np.ndarray,
                         sx: float, sz: float, S: float,
                         local_transform=None) -> list[trimesh.Trimesh]:
    """World-space O-ring meshes for the low-cost variant."""
    from accessory.generate_lowcost import band_tube_mesh

    lc = p["lowcost"]
    out = []
    for y_mid in lc["band_y_mm"]:
        mesh = band_tube_mesh(p, float(y_mid))
        local = np.asarray(mesh.vertices, float).copy()
        if local_transform is not None:
            local = local_transform(local)
        world = _local_to_world(local, R, p0, sx, sz, S)
        out.append(_pbr_mesh(world, np.asarray(mesh.faces), "band"))
    return out


def lowcost_local_transform(sgn: int):
    """Left-side use of the universal low-cost part is a 180 deg flip about Y.

    The low-cost clip and pad are symmetric top-to-bottom about z=tw/2, so the
    same physical part serves the left side by flipping (x, z) -> (-x, tw-z).
    """
    if sgn > 0:
        return None
    tw = float(PARAMS["temple_nominal"]["width_z_mm"])

    def flip(verts: np.ndarray) -> np.ndarray:
        out = np.asarray(verts, float).copy()
        out[:, 0] *= -1.0
        out[:, 2] = tw - out[:, 2]
        return out

    return flip


def fit_glasses(slug_path: Path, tweaks: dict, hsize, hcenter, head_mesh, S):
    """Place, fit and check one glasses model; returns all reusable data."""
    placed, s, t, eye_y, front_z = raw_placement(slug_path, tweaks, hsize)
    temple_v = np.vstack([v for v, ih, _g, _gn, _T in placed if ih])
    det_r = detect_station_from_temple(temple_v, 1, S)
    det_l = detect_station_from_temple(temple_v, -1, S)
    if det_r is None or det_l is None:
        raise RuntimeError("failed to detect a straight temple station")
    hinge_z_mm = 0.5 * (float(det_r[4]) + float(det_l[4])) * S
    handle_v = np.vstack([v for v, ih, _g, _gn, _T in placed if ih])
    fit = None
    clr = float("nan")
    surface_pts = None
    for extra_out in (1.0, 1.25, 1.4, 1.5, 1.75, 2.0, 2.5, 3.0):
        fit = compute_temple_fit(
            placed, head_mesh, front_z, hinge_z_mm, S, extra_out_mm=extra_out)
        surface_pts = fit.pop("_surface_pts", None)
        clr = temple_clearance(
            fit, handle_v, head_mesh, front_z, S,
            max_depth_mm=EAR_REST_SCAN_RANGE_MM[0])
        if clr >= 0.9:
            break
    # Re-detect temple station after applying the linear vertical pitch so the
    # accessory stays seated flush on the straight tilted temple bar.
    fitted_handle_v = apply_temple_fit(handle_v, fit, front_z, S)
    det_r_fit = detect_station_from_temple(fitted_handle_v, 1, S)
    det_l_fit = detect_station_from_temple(fitted_handle_v, -1, S)
    if det_r_fit is not None and det_l_fit is not None:
        det_r, det_l = det_r_fit, det_l_fit
    rest_gap, rest_depth = measure_ear_rest_gap(
        placed, fit, head_mesh, front_z, S, surface_pts=surface_pts)
    hook_gap = fit_hook_clearance(fit, surface_pts, head_mesh, front_z, S)
    fitted_temple_mm = fitted_handle_v * S
    tip_depth_mm = float(front_z * S - fitted_temple_mm[:, 2].min())
    hinge_depth_mm = float(front_z * S - hinge_z_mm)
    temple_length_mm = tip_depth_mm - hinge_depth_mm
    _, fitted_centers_mm, _, _ = temple_centerline(fitted_handle_v, front_z, S)
    carrier_len_mm = float(PARAMS["carrier"]["length_y_mm"])
    carrier_front_mm = float(PARAMS["fitting_position"]["carrier_front_from_hinge_mm"])
    pad_rear_mm = (float(PARAMS["fitting_position"]["pad_centre_from_hinge_mm"])
                   + float(PARAMS["silicone_pad"]["length_y_mm"]) / 2.0)
    accessory_rear_mm = max(carrier_front_mm + carrier_len_mm, pad_rear_mm)
    nonhandle_v = np.vstack([v for v, ih, _g, _gn, _T in placed if not ih])
    frame_width_mm = float((nonhandle_v[:, 0].max() - nonhandle_v[:, 0].min()) * S)
    fit_meta = {
        "width": float(tweaks.get("width", 1.0)),
        "dy": float(tweaks.get("dy", 0.0)),
        "dz": float(tweaks.get("dz", 0.0)),
        "frame_width_mm": round(frame_width_mm, 1),
        "temple_fit": fit,
        "temple_fit_start_depth_mm": fit["start_depth_mm"],
        "temple_hook_delay_mm": fit["delay_mm"],
        "temple_hook_compress_from_mm": fit["hook_compress_from_mm"],
        "temple_hook_depth_scale": fit["hook_depth_scale"],
        "temple_x_shift_max_mm": round(float(max(o for _d, o in fit["x_shift"])), 2),
        "temple_side_clearance_mm": round(float(clr), 2),
        "temple_min_clearance_mm": round(float(clr), 2),
        "temple_ear_rest_drop_mm": round(float(fit["ear_rest_drop_mm"]), 2),
        "temple_ear_rest_gap_mm": round(float(rest_gap), 3),
        "temple_ear_rest_depth_mm": round(float(rest_depth), 1),
        "temple_hook_clearance_mm": round(float(hook_gap), 2),
        "temple_tip_depth_mm": round(tip_depth_mm, 1),
        "temple_length_from_hinge_mm": round(temple_length_mm, 1),
        "temple_slide_mount_depth_mm": round(
            hinge_depth_mm + 0.5 * (carrier_front_mm + accessory_rear_mm), 3),
        "temple_slide_center_x_mm": [
            round(float(v), 3) for v in fitted_centers_mm
        ],
        "non_pad_min_clearance_mm": round(
            non_pad_clearance(placed, s, t, front_z, S, head_mesh, hsize), 2),
    }
    pts = sample_placed_points(placed, s, t, fit, front_z, S)
    return {
        "placed": placed, "s": s, "t": t, "eye_y": eye_y, "front_z": front_z,
        "det_r": det_r, "det_l": det_l, "temple_fit": fit,
        "fit_meta": fit_meta, "pts": pts,
    }


def placed_points(slug_path: Path, tweaks: dict, hsize: np.ndarray):
    """Backward-compatible helper used by render/check scripts."""
    _hsize, hcenter, S = head_stats()
    head_mesh = centered_head(hcenter)
    placed, s, t, eye_y, front_z = raw_placement(slug_path, tweaks, hsize)
    temple_v = np.vstack([v for v, ih, _g, _gn, _T in placed if ih])
    det_r = detect_station_from_temple(temple_v, 1, S)
    hinge_z_mm = float(det_r[4]) * S if det_r is not None else float(front_z) * S - 14.0
    fit = compute_temple_fit(
        placed, head_mesh, front_z, hinge_z_mm, S, extra_out_mm=1.0)
    pts = sample_placed_points(placed, s, t, fit, front_z, S)
    return pts, eye_y, front_z


def main() -> None:
    PER.mkdir(parents=True, exist_ok=True)
    LOWCOST_PER.mkdir(parents=True, exist_ok=True)
    adj = PARAMS["adjuster"]
    lc = PARAMS["lowcost"]
    lc_fixed = float(lc["fixed_preload_mm"])
    lc_htilt = float(lc.get("height_tilt_deg", 0.0))
    lc_front = float(lc["seat_front_from_hinge_mm"])
    lc_pad_yc = float(lc["pad_centre_local_y_mm"])
    lc_pad_len = float(lc["pad_length_y_mm"])
    lc_pad_h = float(lc["pad_height_z_mm"])
    display_travel = float(adj["viewer_display_travel_mm"])
    max_travel = float(adj["travel_mm"])
    hsize, hcenter, S = head_stats()
    head_mesh = centered_head(hcenter)
    report = {}
    lowcost_report = {}
    fit_map = {}
    carrier_bands = PARAMS["carrier"]["bands"]
    for slug, _name, filename, tweaks in GLASSES:
        fit = fit_glasses(
            ROOT / "assets" / "glasses" / filename, tweaks, hsize, hcenter, head_mesh, S)
        fit_meta = fit["fit_meta"]
        fit_map[slug] = fit_meta
        pts = fit["pts"]
        eye_y, front_z = fit["eye_y"], fit["front_z"]
        scene = trimesh.Scene()
        lowcost_scene = trimesh.Scene()
        rig = {
            "variant": "v5",
            "adjuster": {
                "min_travel_mm": 0.0,
                "max_travel_mm": max_travel,
                "default_travel_mm": display_travel,
                "pitch_mm": float(adj["thread_pitch_mm"]),
                "step_mm": 0.05,
            },
            "sides": {},
        }
        lowcost_rig = {
            "variant": "lowcost",
            "fixed": True,
            "adjuster": {
                "min_travel_mm": lc_fixed,
                "max_travel_mm": lc_fixed,
                "default_travel_mm": lc_fixed,
                "pitch_mm": float(adj["thread_pitch_mm"]),
                "step_mm": 0.05,
            },
            "sides": {},
        }
        lowcost_entry = {
            "fixed_preload_mm": lc_fixed,
            "pad_sheet_thickness_mm": float(lc["pad_sheet_thickness_mm"]),
            "sides": {},
        }
        entry = {"glasses_fit": {
            "width": fit_meta["width"],
            "dy": fit_meta["dy"],
            "dz": fit_meta["dz"],
            "frame_width_mm": fit_meta["frame_width_mm"],
            "temple_fit_start_depth_mm": fit_meta["temple_fit_start_depth_mm"],
            "temple_hook_delay_mm": fit_meta["temple_hook_delay_mm"],
            "temple_hook_compress_from_mm": fit_meta["temple_hook_compress_from_mm"],
            "temple_hook_depth_scale": fit_meta["temple_hook_depth_scale"],
            "temple_x_shift_max_mm": fit_meta["temple_x_shift_max_mm"],
            "temple_side_clearance_mm": fit_meta["temple_side_clearance_mm"],
            "temple_ear_rest_drop_mm": fit_meta["temple_ear_rest_drop_mm"],
            "temple_ear_rest_gap_mm": fit_meta["temple_ear_rest_gap_mm"],
            "temple_ear_rest_depth_mm": fit_meta["temple_ear_rest_depth_mm"],
            "temple_hook_clearance_mm": fit_meta["temple_hook_clearance_mm"],
            "temple_tip_depth_mm": fit_meta["temple_tip_depth_mm"],
            "temple_length_from_hinge_mm": fit_meta["temple_length_from_hinge_mm"],
            "non_pad_min_clearance_mm": fit_meta["non_pad_min_clearance_mm"],
        }}
        for side, sgn, det in (("R", 1, fit["det_r"]), ("L", -1, fit["det_l"])):
            used_fallback = det is None
            if det is None:
                det = fallback_station(sgn, eye_y, front_z)
            p_near, p_far, thick_mm, height_mm, hinge_z = det
            sx = float(np.clip(thick_mm / 3.0, 0.85, 1.4)) if not used_fallback else 1.0
            sz = float(np.clip(height_mm / 5.0, 0.9, 1.5)) if not used_fallback else 1.0
            R = basis(p_near, p_far, sgn)
            shift_mm = (5.0 * sz - height_mm) / 2.0
            front_mm = float(PARAMS["fitting_position"]["carrier_front_from_hinge_mm"])
            p0 = (p_near + R[:, 1] * ((front_mm - NEAR_OFFSET_MM) / S)
                  - R[:, 2] * (shift_mm / S))
            p0_lc = (p_near + R[:, 1] * ((lc_front - NEAR_OFFSET_MM) / S)
                     - R[:, 2] * (shift_mm / S))
            axis_origin = p0 + R @ (np.array([
                0.0, float(adj["axis_y_mm"]), float(adj["axis_z_mm"]) * sz]) / S)
            inward_per_mm = -float(sgn) * R[:, 0] * sx / S
            rig["sides"][side] = {
                "inward_per_mm": [round(float(v), 9) for v in inward_per_mm],
                "screw_axis_origin": [round(float(v), 7) for v in axis_origin],
                "screw_axis_dir": [round(float(v), 9) for v in R[:, 0]],
                "screw_turn_sign": int(sgn),
                "baked_travel_mm": display_travel,
            }
            parts = (
                ("carrier", f"Carrier_{side}"),
                ("carriage", f"PadCarriage_{side}"),
                ("pad", f"SiliconePad_{side}"),
                ("clip", f"RetainingClip_{side}"),
                ("adjuster", f"ThumbScrew_{side}"),
            )
            for kind, stem in parts:
                if not (OUT / f"{stem}.stl").exists():
                    raise FileNotFoundError(
                        f"missing accessory part {stem}.stl; run accessory/generate.py first")
                shift = (-display_travel * sx * sgn
                         if kind in ("carriage", "pad") else 0.0)
                m = accessory_mesh(stem, kind, R, p0, sx, sz, S,
                                   shift_x_local_mm=shift)
                scene.add_geometry(m, node_name=stem)
            for band_i, band_mesh in enumerate(
                carrier_band_meshes_for_side(PARAMS, R, p0, sx, sz, S),
                start=1,
            ):
                scene.add_geometry(
                    band_mesh, node_name=f"CarrierBand{band_i}_{side}")
            display = support_check(head_mesh, R, p0, sx, sz, sgn, S,
                                    travel=display_travel)
            zero = support_check(head_mesh, R, p0, sx, sz, sgn, S, travel=0.0)
            full = support_check(head_mesh, R, p0, sx, sz, sgn, S, travel=max_travel)
            backing = backing_limit_check(head_mesh, R, p0, sx, sz, sgn, S)
            display_within_backing = bool(
                backing["backing_safe_travel_mm"] is None
                or display_travel <= backing["backing_safe_travel_mm"])
            entry[side] = {
                "fallback": used_fallback,
                "hinge_z_u": round(float(hinge_z), 3),
                "origin_u": [round(float(v), 3) for v in p0],
                "temple_thick_mm": round(thick_mm, 2),
                "temple_height_mm": round(height_mm, 2),
                "scale_x": round(sx, 2), "scale_z": round(sz, 2),
                "pad_centre_behind_hinge_mm":
                    float(PARAMS["fitting_position"]["pad_centre_from_hinge_mm"]),
                "display_travel_mm": display_travel,
                "display_turns": round(display_travel / float(adj["thread_pitch_mm"]), 2),
                "max_travel_mm": max_travel,
                "turns_full_range": round(max_travel / float(adj["thread_pitch_mm"]), 2),
                "support_check": display,
                "support_check_zero_travel": zero,
                "support_check_max_travel": full,
                "backing_limit_check": backing,
                "display_within_backing_limit": display_within_backing,
                "o_ring_count": len(carrier_bands["y_mm"]),
                "o_ring_nominal": carrier_bands["o_ring_size"],
                "o_ring_y_mm": [float(y) for y in carrier_bands["y_mm"]],
            }
            if not display["preload_ok"]:
                raise RuntimeError(
                    f"{slug} {side}: support pad not in valid preload at "
                    f"display travel {display_travel} mm: {display}")
            if not display_within_backing:
                raise RuntimeError(
                    f"{slug} {side}: display travel {display_travel} mm exceeds "
                    f"rigid backing safe travel {backing['backing_safe_travel_mm']} mm")

            # Compact low-cost fixed-preload variant: one universal seat + one
            # flat pad + two standard silicone O-rings per side.  Left side is
            # the same printed/padded part flipped top-to-bottom.
            lc_transform = lowcost_local_transform(sgn)
            for kind, stem in (("carrier", "LowCostSeat"), ("pad", "LowCostPad")):
                if not (LOWCOST_OUT / f"{stem}.stl").exists():
                    raise FileNotFoundError(
                        f"missing low-cost part {stem}.stl; "
                        "run accessory/generate_lowcost.py first")
                m = accessory_mesh(
                    stem, kind, R, p0_lc, sx, sz, S,
                    source_dir=LOWCOST_OUT, local_transform=lc_transform)
                lowcost_scene.add_geometry(m, node_name=f"{stem}_{side}")
            for band_i, band_mesh in enumerate(
                band_meshes_for_side(PARAMS, R, p0_lc, sx, sz, S,
                                     local_transform=lc_transform), start=1
            ):
                lowcost_scene.add_geometry(
                    band_mesh, node_name=f"LowCostBand{band_i}_{side}")
            lc_display = support_check(
                head_mesh, R, p0_lc, sx, sz, sgn, S,
                travel=lc_fixed, height_tilt_deg=lc_htilt,
                pad_centre_y_mm=lc_pad_yc,
                pad_length_y_mm=lc_pad_len,
                pad_height_z_mm=lc_pad_h)
            lowcost_rig["sides"][side] = {
                "inward_per_mm": [round(float(v), 9) for v in inward_per_mm],
                "baked_travel_mm": lc_fixed,
                "band_count": len(lc["band_y_mm"]),
            }
            lowcost_entry["sides"][side] = {
                "fallback": used_fallback,
                "scale_x": round(sx, 2), "scale_z": round(sz, 2),
                "fixed_preload_mm": lc_fixed,
                "pad_height_tilt_deg": lc_htilt,
                "seat_front_from_hinge_mm": lc_front,
                "pad_centre_from_hinge_mm": lc_front + lc_pad_yc,
                "band_count_per_side": len(lc["band_y_mm"]),
                "support_check": lc_display,
            }
            if not lc_display["preload_ok"]:
                raise RuntimeError(
                    f"{slug} {side}: low-cost fixed pad not in valid preload at "
                    f"{lc_fixed} mm: {lc_display}")
        if fit_meta["non_pad_min_clearance_mm"] < 0.8:
            raise RuntimeError(
                f"{slug}: non-pad glasses part too close to head "
                f"({fit_meta['non_pad_min_clearance_mm']} mm)")
        if fit_meta["temple_side_clearance_mm"] < 0.8:
            raise RuntimeError(
                f"{slug}: fitted temple too close to side of head "
                f"({fit_meta['temple_side_clearance_mm']} mm)")
        rest_gap = fit_meta["temple_ear_rest_gap_mm"]
        if not (-0.05 <= rest_gap <= 0.15):
            raise RuntimeError(
                f"{slug}: temple underside does not rest on the ear top "
                f"(gap {rest_gap} mm)")
        if fit_meta["temple_hook_clearance_mm"] < 0.25:
            raise RuntimeError(
                f"{slug}: ear hook collides with the ear back "
                f"(clearance {fit_meta['temple_hook_clearance_mm']} mm)")
        if fit_meta["temple_length_from_hinge_mm"] > 120.0:
            raise RuntimeError(
                f"{slug}: temple still too long "
                f"({fit_meta['temple_length_from_hinge_mm']} mm from hinge)")
        glb = PER / f"{slug}.glb"
        scene.export(str(glb), file_type="glb")
        lowcost_glb = LOWCOST_PER / f"{slug}.glb"
        lowcost_scene.export(str(lowcost_glb), file_type="glb")
        fit_meta["rig"] = rig
        fit_meta["lowcost_rig"] = lowcost_rig
        report[slug] = entry
        lowcost_report[slug] = lowcost_entry
        print(f"{slug}: frame {entry['glasses_fit']['frame_width_mm']} mm, "
              f"temple side {entry['glasses_fit']['temple_side_clearance_mm']} mm, "
              f"ear rest gap {entry['glasses_fit']['temple_ear_rest_gap_mm']} mm "
              f"at depth {entry['glasses_fit']['temple_ear_rest_depth_mm']} mm, "
              f"hook clearance {entry['glasses_fit']['temple_hook_clearance_mm']} mm, "
              f"temple length {entry['glasses_fit']['temple_length_from_hinge_mm']} mm "
              f"(tip depth {entry['glasses_fit']['temple_tip_depth_mm']} mm), "
              f"non-pad min {entry['glasses_fit']['non_pad_min_clearance_mm']} mm")
        for side in ("R", "L"):
            e = entry[side]
            sc = e["support_check"]
            print(f"  {side}: pad compression {sc['compression_mm_min']}–"
                  f"{sc['compression_mm_max']} mm (median {sc['compression_mm_median']}), "
                  f"contact {int(round(sc['contact_fraction_gt_0.3mm'] * 100))}%, "
                  f"area {sc['projected_contact_area_mm2']} mm², "
                  f"preload_ok={sc['preload_ok']}")
    FIT_JSON.write_text(
        json.dumps(fit_map, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "accessory_placement_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    (LOWCOST_OUT / "accessory_placement_report.json").write_text(
        json.dumps(lowcost_report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {len(GLASSES)} GLB(s) to {PER.relative_to(ROOT)}/ and "
          f"{LOWCOST_PER.relative_to(ROOT)}/ + {FIT_JSON.name}")


if __name__ == "__main__":
    main()
