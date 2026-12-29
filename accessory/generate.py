"""Generate the temple support accessory v4 (clip-on, with adjustable preload).

Local coordinates (right side, wearer's right; left side is the exact X mirror):
  origin   = inner-bottom corner of the nominal temple cross-section at the
             carrier front edge (33 mm behind the hinge when fitted)
  +X       = outward, away from the head   (temple inner face at x=0)
  +Y       = along the temple, toward the ear tip
  +Z       = up                           (temple occupies z=0..temple_width)
Skin is on the -X side.

Parts per side:
  Carrier     - C-clip body with a slotted top rail, a bearing tower for the
                thumbscrew, two anti-slide ribs and inner thrust fingers.
  PadCarriage - rigid H-frame top carriage + inner backing plate + threaded
                boss + forward nose arm. Slides in X inside the carrier slot;
                carries the pad.
  SiliconePad - wedge-conformal pad bonded to the carriage plate, with four
                anti-slip ribs. Its centre sits 3.8 mm inboard of the temple
                at zero adjustment (10 deg along the temple, 2 deg in height).
  RetainingClip - C-shaped clip seated in the screw groove to capture the
                screw axially inside the bearing tower.
  ThumbScrew  - knurled knob on an M3 x 10 shank (standard hardware in the
                real build; modelled as a clearance shank for CAD), 15 mm
                ahead of the pad centre so it never enters the pad or skin.

Turning the knob advances the pad carriage by 0.5 mm per turn over a 2.5 mm
range. The screw is self-locking, so the chosen clamping force stays put.
This replaces the former "bend the temple by hand and swap pad thickness"
method with an on-device adjustment while keeping the wedge pad contact.

Usage:  .venv/bin/python accessory/generate.py
Outputs STEP+STL in accessory/out/ plus VALIDATION.json and a preview PNG.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent
ACC = Path(__file__).resolve().parent
OUT = ACC / "out"


def load_params() -> dict:
    return json.loads((ACC / "params.json").read_text(encoding="utf-8"))


def hex_to_rgb01(value: str) -> tuple[float, float, float]:
    """Convert a #rrggbb sRGB string to a 0..1 sRGB triplet."""
    text = value.strip().lstrip("#")
    if len(text) != 6:
        raise ValueError(f"invalid hex colour: {value!r}")
    return tuple(int(text[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def styling_palette(p: dict) -> dict[str, tuple[float, float, float]]:
    raw = p.get("styling", {}).get("palette_srgb", {})
    defaults = {
        "carrier": "#1c1c1e", "carriage": "#ece9e2", "pad": "#f8f5ef",
        "screw": "#222224", "clip": "#4a4a4e", "insert": "#9a9a9c",
        "band": "#3a3a3c", "temple": "#bdb9b2",
    }
    return {key: hex_to_rgb01(raw.get(key, val)) for key, val in defaults.items()}


def styling_pbr(p: dict) -> dict[str, dict[str, float]]:
    raw = p.get("styling", {}).get("material_pbr", {})
    defaults = {
        "carrier": (0.42, 0.0), "carriage": (0.38, 0.0),
        "pad": (0.92, 0.0), "screw": (0.30, 0.60), "clip": (0.38, 0.50),
        "band": (0.84, 0.0),
    }
    out = {}
    for key, (rough, metal) in defaults.items():
        item = raw.get(key, {})
        out[key] = {
            "roughness": float(item.get("roughness", rough)),
            "metallic": float(item.get("metallic", metal)),
        }
    return out


def box(x0, y0, z0, dx, dy, dz) -> cq.Shape:
    return cq.Solid.makeBox(dx, dy, dz, cq.Vector(x0, y0, z0))


def fillet_try(shape: cq.Shape, radius: float, pred) -> cq.Shape:
    edges = [e for e in shape.Edges() if pred(e.Center())]
    if not edges:
        return shape
    for r in (radius, radius * 0.6, radius * 0.35):
        try:
            return shape.fillet(r, edges)
        except Exception:
            continue
    return shape


def fillet_required(shape: cq.Shape, radius: float, edges, label: str) -> cq.Shape:
    """Apply a required rounding operation; fail loudly instead of leaving a sharp edge."""
    edge_list = list(edges)
    if radius <= 0.0:
        return shape
    if not edge_list:
        raise RuntimeError(f"{label}: no edges matched for fillet r={radius:g} mm")
    try:
        return shape.fillet(radius, edge_list)
    except Exception as exc:
        raise RuntimeError(
            f"{label}: fillet r={radius:g} mm failed ({exc})") from exc


def rounded_box(x0: float, y0: float, z0: float, dx: float, dy: float, dz: float,
                radius: float, label: str) -> cq.Shape:
    """Box with every edge/corner rounded; radius is clamped to the feasible limit."""
    shape = box(x0, y0, z0, dx, dy, dz)
    if radius <= 0.0:
        return shape
    feasible = min(radius, 0.49 * min(dx, dy, dz))
    return fillet_required(shape, feasible, shape.Edges(), label)


def profile_extrusion(profile: list[tuple[float, float]], y0: float, y1: float,
                      profile_fillets: list[tuple[float, float, float]],
                      end_ys: tuple[float, ...], end_radius: float,
                      label: str) -> cq.Shape:
    """Extrude an XZ profile along Y, round its lengthwise edges, then its end caps."""
    length = y1 - y0
    if length <= 0.0:
        raise ValueError(f"{label}: invalid Y span {y0}..{y1}")
    shape = (cq.Workplane("XZ").polyline(profile).close().extrude(length)
             .translate((0, y1, 0)).val())
    for x, z, radius in profile_fillets:
        matched = []
        for edge in shape.Edges():
            sp, ep = edge.startPoint(), edge.endPoint()
            if (abs(sp.x - x) < 1e-4 and abs(ep.x - x) < 1e-4 and
                    abs(sp.z - z) < 1e-4 and abs(ep.z - z) < 1e-4 and
                    abs(abs(sp.y - ep.y) - length) < 1e-3):
                matched.append(edge)
        if len(matched) != 1:
            raise RuntimeError(
                f"{label}: profile corner ({x:g}, {z:g}) matched {len(matched)} edges")
        shape = fillet_required(shape, radius, matched, f"{label} profile ({x:g},{z:g})")
    for target_y in end_ys:
        faces = [f for f in shape.Faces()
                 if f.geomType() == "PLANE" and abs(f.Center().y - target_y) < 0.02]
        if len(faces) != 1:
            raise RuntimeError(
                f"{label}: end face y={target_y:g} matched {len(faces)} faces")
        shape = fillet_required(shape, end_radius, faces[0].Edges(),
                                f"{label} end cap y={target_y:g}")
    return shape


def unique_edges(faces) -> list[cq.Edge]:
    return list({e.hashCode(): e for f in faces for e in f.Edges()}.values())


def build_carrier(p: dict) -> cq.Shape:
    """Self-adapting O-ring saddle carrier + raised bridge/tower for the thumbscrew.

    The saddle block sits on the temple inner face and carries two vertical
    O-ring tunnels.  Two standard O-rings wrap the temple through the tunnels,
    so the same rigid carrier fits different temple thicknesses/heights.
    A short riser and bridge between the O-ring bands carry the raised bearing
    tower; the tower bottom clears even the largest supported temple and its
    O-ring loop.  The saddle face itself reacts the pad load into the temple.
    """
    c = p["carrier"]
    s = c["saddle"]
    sx0, sx1 = [float(v) for v in s["x_mm"]]
    sy0, sy1 = [float(v) for v in s["y_mm"]]
    sz0, sz1 = [float(v) for v in s["z_mm"]]
    if not (sx1 <= 1e-9 and sx0 < sx1 and sy1 > sy0 and sz1 > sz0):
        raise ValueError("carrier saddle must sit on the inner side (x<=0)")
    body = rounded_box(
        sx0, sy0, sz0, sx1 - sx0, sy1 - sy0, sz1 - sz0,
        float(s.get("corner_radius_mm", 0.6)), "carrier saddle")

    # Vertical O-ring tunnels through the saddle block.
    bands = c["bands"]
    bx0, bx1 = [float(v) for v in bands["slot_x_mm"]]
    slot_w = float(bands["slot_width_y_mm"])
    if not (sx0 < bx0 < bx1 < sx1):
        raise ValueError("carrier O-ring tunnels must lie inside the saddle x span")
    y_lo = min(float(y) for y in bands["y_mm"]) - slot_w / 2.0
    y_hi = max(float(y) for y in bands["y_mm"]) + slot_w / 2.0
    if y_lo <= sy0 + 0.1 or y_hi >= sy1 - 0.1:
        raise ValueError("carrier O-ring tunnels must leave saddle end walls")
    tunnel_r = float(bands.get("slot_edge_radius_mm", 0.0))
    tunnel_r = min(tunnel_r, 0.45 * (bx1 - bx0), 0.45 * slot_w)
    cutter = None
    for y_mid in [float(y) for y in bands["y_mm"]]:
        # Build each tunnel as a rounded-rectangle prism (vertical corner radius
        # R0.15) and cut it directly: this is more robust than filleting the
        # corner edges of a box boolean after the fact.  Tunnel mouths stay
        # square and are deburred after printing.
        tunnel_wp = (cq.Workplane("XY")
                     .workplane(offset=sz0 - 1.0)
                     .center(0.5 * (bx0 + bx1), y_mid)
                     .rect(bx1 - bx0, slot_w)
                     .extrude((sz1 - sz0) + 2.0))
        if tunnel_r > 0.0:
            tunnel = tunnel_wp.edges("|Z").fillet(tunnel_r).val()
        else:
            tunnel = tunnel_wp.val()
        cutter = tunnel if cutter is None else cutter.fuse(tunnel).clean()
    body = body.cut(cutter).clean()

    # Riser, bridge and pedestal: rounded boxes fused on the saddle/tower.
    for key, label in (
        ("riser", "carrier saddle riser"),
        ("bridge", "carrier top bridge"),
        ("bearing_base", "carrier bearing pedestal"),
    ):
        part_cfg = c[key]
        px0, px1 = [float(v) for v in part_cfg["x_mm"]]
        py0, py1 = [float(v) for v in part_cfg["y_mm"]]
        pz0, pz1 = [float(v) for v in part_cfg["z_mm"]]
        body = body.fuse(rounded_box(
            px0, py0, pz0, px1 - px0, py1 - py0, pz1 - pz0,
            float(part_cfg.get("corner_radius_mm", 0.3)), label)).clean()

    # Raised bearing tower for the thumbscrew.
    tx0, tx1 = [float(v) for v in c["bearing_tower_x_mm"]]
    ty0, ty1 = [float(v) for v in c["bearing_tower_y_mm"]]
    tz0, tz1 = [float(v) for v in c["bearing_tower_z_mm"]]
    body = body.fuse(rounded_box(
        tx0, ty0, tz0, tx1 - tx0, ty1 - ty0, tz1 - tz0,
        float(c.get("tower_corner_radius_mm", 0.46)),
        "carrier bearing tower")).clean()

    # Bearing bore along X, with rounded entry/exit rims.
    adj = p["adjuster"]
    hole_r = float(c["bearing_hole_diameter_mm"]) / 2.0
    axis_y, axis_z = float(adj["axis_y_mm"]), float(adj["axis_z_mm"])
    body = body.cut(cq.Solid.makeCylinder(
        hole_r, tx1 - tx0 + 0.6,
        cq.Vector(tx0 - 0.3, axis_y, axis_z),
        cq.Vector(1, 0, 0))).clean()
    bore_rims = [
        e for e in body.Edges()
        if e.geomType() == "CIRCLE" and
        abs(e.Center().y - axis_y) < 0.02 and
        abs(e.Center().z - axis_z) < 0.02 and
        e.radius() < hole_r + 0.05 and
        (abs(e.Center().x - tx0) < 0.06 or abs(e.Center().x - tx1) < 0.06)
    ]
    body = fillet_required(
        body, float(c.get("bore_rim_radius_mm", 0.16)),
        bore_rims, "carrier bearing bore rims")
    return body.clean()


# ---------------------------------------------------------------------------
# Silicone O-ring path / tube geometry for the self-adapting saddle
# ---------------------------------------------------------------------------

def band_path_points(
    p: dict,
    temple_thickness_mm: float | None = None,
    temple_height_mm: float | None = None,
    arc_steps: int = 6,
    line_step_mm: float = 0.8,
) -> np.ndarray:
    """Centreline of one O-ring in local XZ around saddle + temple."""
    c = p["carrier"]
    bands = c["bands"]
    saddle = c["saddle"]
    if temple_thickness_mm is None:
        temple_thickness_mm = float(p["temple_nominal"]["thickness_x_mm"])
    if temple_height_mm is None:
        temple_height_mm = float(p["temple_nominal"]["width_z_mm"])
    xs0, xs1 = [float(v) for v in bands["slot_x_mm"]]
    r_cord = float(bands["cord_diameter_mm"]) / 2.0
    x0 = 0.5 * (xs0 + xs1)
    x1 = float(temple_thickness_mm) + r_cord
    tw = float(p["temple_nominal"]["width_z_mm"])
    zc = tw / 2.0
    block_z0, block_z1 = [float(v) for v in saddle["z_mm"]]
    temple_z0 = zc - float(temple_height_mm) / 2.0
    temple_z1 = zc + float(temple_height_mm) / 2.0
    z0 = min(block_z0, temple_z0) - r_cord
    z1 = max(block_z1, temple_z1) + r_cord
    if x1 <= x0 + 0.2 or z1 <= z0 + 0.2:
        raise ValueError("invalid O-ring loop extents")
    corner_r = float(bands.get("path_corner_radius_mm", 1.0))
    corner_r = min(corner_r, 0.45 * (x1 - x0), 0.45 * (z1 - z0))
    pts: list[tuple[float, float]] = []

    def add_line(a, b):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(math.ceil(length / line_step_mm)))
        for i in range(n):
            t = i / n
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))

    def add_arc(cx, cz, a0, a1):
        for i in range(arc_steps):
            a = a0 + (a1 - a0) * i / arc_steps
            pts.append((cx + corner_r * math.cos(a), cz + corner_r * math.sin(a)))

    add_line((x0 + corner_r, z0), (x1 - corner_r, z0))
    add_arc(x1 - corner_r, z0 + corner_r, -math.pi / 2.0, 0.0)
    add_line((x1, z0 + corner_r), (x1, z1 - corner_r))
    add_arc(x1 - corner_r, z1 - corner_r, 0.0, math.pi / 2.0)
    add_line((x1 - corner_r, z1), (x0 + corner_r, z1))
    add_arc(x0 + corner_r, z1 - corner_r, math.pi / 2.0, math.pi)
    add_line((x0, z1 - corner_r), (x0, z0 + corner_r))
    add_arc(x0 + corner_r, z0 + corner_r, math.pi, 1.5 * math.pi)
    return np.asarray(pts, float)


def band_path_length(
    p: dict,
    temple_thickness_mm: float | None = None,
    temple_height_mm: float | None = None,
) -> float:
    pts = band_path_points(p, temple_thickness_mm, temple_height_mm)
    nxt = np.roll(pts, -1, axis=0)
    return float(np.linalg.norm(nxt - pts, axis=1).sum())


def band_natural_centerline_length(p: dict, o_ring_id_mm: float | None = None,
                                   cord_mm: float | None = None) -> float:
    bands = p["carrier"]["bands"]
    oid = float(bands["recommended_id_mm"] if o_ring_id_mm is None else o_ring_id_mm)
    cs = float(bands["cord_diameter_mm"] if cord_mm is None else cord_mm)
    return math.pi * (oid + cs)


def band_tube_mesh(
    p: dict,
    y_center: float,
    temple_thickness_mm: float | None = None,
    temple_height_mm: float | None = None,
    sides: int = 10,
) -> trimesh.Trimesh:
    """Local-space mesh of one O-ring (circular section swept around path)."""
    bands = p["carrier"]["bands"]
    r = float(bands["cord_diameter_mm"]) / 2.0
    path2 = band_path_points(p, temple_thickness_mm, temple_height_mm)
    pts = np.column_stack([
        path2[:, 0], np.full(len(path2), float(y_center)), path2[:, 1]
    ])
    n = len(pts)
    tangents = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)
    tangents /= np.maximum(np.linalg.norm(tangents, axis=1, keepdims=True), 1e-12)
    y_axis = np.tile(np.array([0.0, 1.0, 0.0]), (n, 1))
    n1 = np.cross(tangents, y_axis)
    n1 /= np.maximum(np.linalg.norm(n1, axis=1, keepdims=True), 1e-12)
    n2 = np.cross(tangents, n1)
    n2 /= np.maximum(np.linalg.norm(n2, axis=1, keepdims=True), 1e-12)
    verts = []
    for i in range(n):
        for j in range(sides):
            a = 2.0 * math.pi * j / sides
            verts.append(pts[i] + r * (math.cos(a) * n1[i] + math.sin(a) * n2[i]))
    verts = np.asarray(verts, float)
    faces = []
    for i in range(n):
        i2 = (i + 1) % n
        for j in range(sides):
            j2 = (j + 1) % sides
            a = i * sides + j
            b = i2 * sides + j
            c = i2 * sides + j2
            d = i * sides + j2
            faces.append((a, b, c))
            faces.append((a, c, d))
    mesh = trimesh.Trimesh(vertices=verts, faces=np.asarray(faces), process=True)
    mesh.fix_normals()
    return mesh

def build_carriage(p: dict) -> cq.Shape:
    tw = float(p["temple_nominal"]["width_z_mm"])
    pc = p["pad_carriage"]
    adj = p["adjuster"]
    px0, px1 = [float(v) for v in pc["plate_x_mm"]]
    L = float(pc["length_y_mm"])
    H = float(pc["height_z_mm"])
    yc = float(pc["centre_y_mm"])
    y0, y1 = yc - L / 2.0, yc + L / 2.0
    z0, z1 = tw / 2.0 - H / 2.0, tw / 2.0 + H / 2.0  # -0.25, 5.25

    # Backing plate: large rounded YZ corners first, then a soft perimeter
    # roll on both broad faces.
    plate = box(px0, y0, z0, px1 - px0, L, H)
    corner_r = float(pc.get("corner_radius_mm", 1.2))
    lengthwise = [
        e for e in plate.Edges()
        if abs(e.BoundingBox().xlen - (px1 - px0)) < 0.01 and
        e.BoundingBox().ylen < 0.01 and e.BoundingBox().zlen < 0.01
    ]
    plate = fillet_required(plate, corner_r, lengthwise, "carriage plate corners")
    plate_perimeter = unique_edges(
        [f for f in plate.Faces() if f.geomType() == "PLANE"])
    plate = fillet_required(
        plate, float(pc.get("plate_edge_radius_mm", 0.3)),
        plate_perimeter, "carriage plate face edges")
    body = plate.clean()

    # bonding ribs on the pad face (embed in matching pad grooves)
    rib_w = float(pc.get("bond_rib_width_mm", 0.7))
    for zr in pc.get("bond_rib_z_mm", [1.2, 3.1]):
        zr = float(zr)
        body = body.fuse(rounded_box(
            px0 - 0.25, yc - (L - 4.0) / 2, zr - rib_w / 2,
            0.25, L - 4.0, rib_w, 0.09, "carriage bonding rib"))

    # two full-length top rails (stiff H-frame) and central web below the screw
    rx0, rx1 = [float(v) for v in pc["rail_x_mm"]]
    rz0, rz1 = [float(v) for v in pc["rail_z_mm"]]
    for ry0, ry1 in pc["rail_y_ranges_mm"]:
        body = body.fuse(rounded_box(
            rx0, float(ry0), rz0 - 0.05, rx1 - rx0,
            float(ry1) - float(ry0), rz1 - rz0 + 0.05,
            float(pc.get("rail_corner_radius_mm", 0.38)),
            "carriage top rail"))
    wy0, wy1 = [float(v) for v in pc["web_y_range_mm"]]
    wz0, wz1 = [float(v) for v in pc["web_z_mm"]]
    body = body.fuse(rounded_box(
        rx0, wy0, wz0 - 0.05, rx1 - rx0, wy1 - wy0, wz1 - wz0 + 0.05,
        float(pc.get("web_corner_radius_mm", 0.28)), "carriage web"))

    # nose arm from the front of the plate/rails to the outboard nut boss
    ax0, ax1 = [float(v) for v in pc["nose_arm_x_mm"]]
    ay0, ay1 = [float(v) for v in pc["nose_arm_y_mm"]]
    az0, az1 = [float(v) for v in pc["nose_arm_z_mm"]]
    body = body.fuse(rounded_box(
        ax0, ay0, az0, ax1 - ax0, ay1 - ay0, az1 - az0,
        float(pc.get("nose_corner_radius_mm", 0.55)), "carriage nose arm"))

    # threaded boss around the heat-set insert, clear of the temple top
    nx0, nx1 = [float(v) for v in pc["nut_boss_x_mm"]]
    boss_r = float(pc["nut_boss_radius_mm"])
    axis_y, axis_z = float(adj["axis_y_mm"]), float(adj["axis_z_mm"])
    boss = cq.Solid.makeCylinder(
        boss_r, nx1 - nx0, cq.Vector(nx0, axis_y, axis_z), cq.Vector(1, 0, 0))
    boss = fillet_required(
        boss, float(pc.get("boss_rim_radius_mm", 0.16)),
        [e for e in boss.Edges() if e.geomType() == "CIRCLE"],
        "carriage boss outer rims")
    body = body.fuse(boss)
    body = body.clean()

    # Insert bore along X (through bore; the heat-set insert is installed later).
    # Round only its two rims so the 0.45 mm boss wall keeps a clear flat land.
    bore_r = float(pc["insert_bore_diameter_mm"]) / 2.0
    body = body.cut(cq.Solid.makeCylinder(
        bore_r, nx1 - nx0 + 0.8,
        cq.Vector(nx0 - 0.4, axis_y, axis_z), cq.Vector(1, 0, 0))).clean()
    bore_rims = [
        e for e in body.Edges()
        if e.geomType() == "CIRCLE" and
        abs(e.Center().y - axis_y) < 0.02 and abs(e.Center().z - axis_z) < 0.02 and
        abs(e.radius() - bore_r) < 0.04 and
        (abs(e.Center().x - nx0) < 0.05 or abs(e.Center().x - nx1) < 0.05)
    ]
    body = fillet_required(
        body, float(pc.get("bore_rim_radius_mm", 0.14)),
        bore_rims, "carriage insert bore rims")
    return body.clean()


def pad_face_x(p: dict, travel: float, y: float, z: float) -> float:
    """Skin-face X of the wedge pad at local (y, z), for a given inward travel."""
    sp = p["silicone_pad"]
    tw = float(p["temple_nominal"]["width_z_mm"])
    yc = float(p["fitting_position"]["pad_centre_local_y_mm"])
    zc = tw / 2.0
    reach = float(sp["nominal_centre_reach_from_temple_face_mm"])
    wedge = math.tan(math.radians(float(sp["wedge_deg"])))
    htilt = math.tan(math.radians(float(sp["height_tilt_deg"])))
    return -travel - reach - (yc - y) * wedge - (z - zc) * htilt


def build_pad(p: dict) -> cq.Shape:
    sp = p["silicone_pad"]
    tw = float(p["temple_nominal"]["width_z_mm"])
    L = float(sp["length_y_mm"])
    H = float(sp["height_z_mm"])
    yc = float(p["fitting_position"]["pad_centre_local_y_mm"])
    zc = tw / 2.0
    x_back = float(p["pad_carriage"]["plate_x_mm"][0])

    def rect_wire(x_of_yz):
        pts = []
        for yy, zz in ((yc - L / 2, zc - H / 2), (yc + L / 2, zc - H / 2),
                       (yc + L / 2, zc + H / 2), (yc - L / 2, zc + H / 2)):
            pts.append(cq.Vector(x_of_yz(yy, zz), yy, zz))
        return cq.Wire.makePolygon(pts, close=True)

    back = rect_wire(lambda yy, zz: x_back)
    front = rect_wire(lambda yy, zz: pad_face_x(p, 0.0, yy, zz))
    body = cq.Solid.makeLoft([back, front], ruled=True)
    if body.Volume() < 0:
        body = body.fix()

    # Pillow outline: large corner radii first, then a broad tangent roll on
    # the skin face and a smaller roll on the bonded rear face.
    corner_r = float(sp.get("corner_radius_mm", 2.6))
    corner_edges = [
        e for e in body.Edges()
        if abs(abs(e.Center().y - yc) - L / 2) < 0.6 and
        abs(abs(e.Center().z - zc) - H / 2) < 0.6
    ]
    body = fillet_required(body, corner_r, corner_edges, "silicone pad corners")
    planar = [f for f in body.Faces() if f.geomType() == "PLANE"]
    if len(planar) != 2:
        raise RuntimeError(f"silicone pad: expected 2 planar faces, got {len(planar)}")
    front_face = max(planar, key=lambda f: f.Center().x)
    body = fillet_required(
        body, float(sp.get("front_edge_radius_mm", 1.05)),
        front_face.Edges(), "silicone pad skin-face roll")
    back_face = min(
        [f for f in body.Faces() if f.geomType() == "PLANE"],
        key=lambda f: f.Center().x)
    body = fillet_required(
        body, float(sp.get("back_edge_radius_mm", 0.4)),
        back_face.Edges(), "silicone pad rear-face roll")

    # longitudinal anti-slip ribs tilted with the wedge face
    n_rib = int(sp["rib_count"])
    rib_proud = float(sp["rib_proud_mm"])
    rib_w = float(sp["rib_width_mm"])
    rib_margin = float(sp.get("rib_end_margin_mm", 2.5))
    rib_len = L - 2.0 * rib_margin
    rib_embed = float(sp.get("rib_embed_mm", 0.45))
    rib_r = float(sp.get("rib_corner_radius_mm", 0.31))
    xc = pad_face_x(p, 0.0, yc, zc)
    wedge_deg = float(sp["wedge_deg"])
    htilt_deg = float(sp["height_tilt_deg"])
    for i in range(n_rib):
        zg = zc + (i - (n_rib - 1) / 2.0) * (H - 2.6) / max(n_rib - 1, 1)
        rib = rounded_box(
            xc - rib_proud, yc - rib_len / 2, zg - rib_w / 2,
            rib_proud + rib_embed, rib_len, rib_w, rib_r,
            f"silicone pad grip rib {i + 1}")
        rib = rib.rotate((xc, yc, zc), (xc, yc, zc + 1), -wedge_deg)
        rib = rib.rotate((xc, yc, zc), (xc, yc + 1, zc), -htilt_deg)
        body = body.fuse(rib)

    # matching grooves on the back for the carriage bonding ribs
    pc = p["pad_carriage"]
    rib_w_g = float(pc.get("bond_rib_width_mm", 0.7)) + 0.1
    groove_d = float(sp.get("groove_depth_mm", 0.35))
    groove_len = L - 3.8
    for zr in pc.get("bond_rib_z_mm", [1.15, 3.05]):
        zr = float(zr)
        body = body.cut(box(x_back - groove_d, yc - groove_len / 2,
                            zr - rib_w_g / 2, groove_d + 0.05,
                            groove_len, rib_w_g))
    return body.clean()


def build_thumb_screw(p: dict) -> cq.Shape:
    adj = p["adjuster"]
    yc, zc = float(adj["axis_y_mm"]), float(adj["axis_z_mm"])
    kx0, kx1 = [float(v) for v in adj["knob_x_mm"]]
    underhead = float(adj["screw_underhead_length_mm"])
    shaft_r = float(adj["screw_shaft_diameter_mm"]) / 2.0
    r_root = float(adj["knob_root_radius_mm"])
    r_tip = float(adj["knob_tip_radius_mm"])
    lobes = int(adj.get("knob_grip_lobes", adj.get("knob_knurl_lobes", 12)))
    samples = max(96, lobes * 12)

    # shank: extends from under the knob head inward by underhead length
    shaft_x0 = kx0 - underhead
    shaft = cq.Solid.makeCylinder(
        shaft_r, (kx0 + 0.15) - shaft_x0, cq.Vector(shaft_x0, yc, zc), cq.Vector(1, 0, 0))

    # E-clip groove: remove an outer annular band and leave the reduced core
    gx0, gx1 = [float(v) for v in adj["retaining_groove_x_mm"]]
    groove_r = float(adj["retaining_groove_radius_mm"])
    gband0, gband1 = gx0 - 0.05, gx1 + 0.05
    shaft = shaft.cut(cq.Solid.makeCylinder(
        shaft_r + 0.3, gband1 - gband0,
        cq.Vector(gband0, yc, zc), cq.Vector(1, 0, 0)))
    shaft = shaft.fuse(cq.Solid.makeCylinder(
        groove_r, gband1 - gband0,
        cq.Vector(gband0, yc, zc), cq.Vector(1, 0, 0)))

    # Round the free shank tip.  The groove is left at nominal dimensions so
    # the retaining clip keeps its designed radial clearance.
    tip_edges = [
        e for e in shaft.Edges()
        if e.geomType() == "CIRCLE" and abs(e.Center().x - shaft_x0) < 0.02 and
        abs(e.Center().y - yc) < 0.05 and abs(e.Center().z - zc) < 0.05
    ]
    shaft = fillet_required(
        shaft, float(adj.get("screw_tip_radius_mm", 0.25)),
        tip_edges, "thumbscrew shank tip")

    # Smoothly fluted wheel: shallow sinusoidal finger scallops with a lofted
    # shoulder radius at the back and a larger rolled edge on the outer face.
    # There are no star-knurl points or sharp rim corners.
    shoulder_r = float(adj.get("knob_shoulder_radius_mm", 0.24))
    face_r = float(adj.get("knob_face_radius_mm", 0.52))
    if shoulder_r + face_r >= (kx1 - kx0):
        raise ValueError("thumbscrew shoulder and face radii overlap")

    def knob_wire(x: float, inset: float) -> cq.Wire:
        pts = []
        for i in range(samples):
            ang = 2.0 * math.pi * i / samples
            r = (r_root + (r_tip - r_root) * (0.5 + 0.5 * math.cos(lobes * ang))
                 - inset)
            pts.append((yc + r * math.cos(ang), zc + r * math.sin(ang)))
        wire = (cq.Workplane("YZ")
                .spline(pts, periodic=True, makeWire=True).wire().val())
        return wire.translate(cq.Vector(x, 0, 0))

    stations: list[tuple[float, float]] = []
    steps = 8
    for j in range(steps + 1):
        phi = (math.pi / 2.0) * j / steps
        stations.append((
            kx0 + shoulder_r * (1.0 - math.cos(phi)),
            shoulder_r * (1.0 - math.sin(phi))))
    for j in range(steps, -1, -1):
        phi = (math.pi / 2.0) * j / steps
        stations.append((
            kx1 - face_r * (1.0 - math.cos(phi)),
            face_r * (1.0 - math.sin(phi))))
    knob = cq.Solid.makeLoft(
        [knob_wire(x, inset) for x, inset in stations], ruled=False)
    if not knob.isValid() or len(knob.Solids()) != 1:
        raise RuntimeError("thumbscrew knob loft did not produce one valid solid")

    body = shaft.fuse(knob)
    body = body.clean()

    # Cosmetic machined-look face detail: a shallow concentric ring groove
    # and a gentle central dish. Both cut inward from the outer face, so the
    # Ø5.2 x 1.6 mm envelope and the gripping lobes stay untouched.
    face_style = p.get("styling", {}).get("thumbscrew_face")
    if face_style:
        ring_r = float(face_style["ring_major_radius_mm"])
        tube_r = float(face_style["ring_tube_radius_mm"])
        ring_d = float(face_style["ring_depth_mm"])
        if not (0.0 < ring_d < 2.0 * tube_r):
            raise ValueError("thumbscrew face ring depth must be inside the tube")
        ring = cq.Solid.makeTorus(
            ring_r, tube_r,
            pnt=cq.Vector(kx1 + tube_r - ring_d, yc, zc), dir=(1, 0, 0))
        body = body.cut(ring)
        dish_r = float(face_style.get("dish_sphere_radius_mm", 0.0))
        dish_d = float(face_style.get("dish_depth_mm", 0.0))
        if dish_r > 0.0 and dish_d > 0.0:
            if dish_d >= dish_r:
                raise ValueError("thumbscrew face dish depth exceeds sphere radius")
            dish = cq.Solid.makeSphere(
                dish_r, pnt=cq.Vector(kx1 + dish_r - dish_d, yc, zc))
            body = body.cut(dish)
        body = body.clean()
        if not body.isValid() or len(body.Solids()) != 1:
            raise RuntimeError("thumbscrew face detail did not produce one valid solid")
    return body


def build_retaining_clip(p: dict) -> cq.Shape:
    """C-shaped shaft retaining clip seated in the screw groove."""
    adj = p["adjuster"]
    yc, zc = float(adj["axis_y_mm"]), float(adj["axis_z_mm"])
    cx0, cx1 = [float(v) for v in adj["retaining_clip_x_mm"]]
    r_out = float(adj["retaining_clip_outer_radius_mm"])
    r_in = float(adj["retaining_clip_inner_radius_mm"])
    gap = float(adj["retaining_clip_gap_mm"])
    th = cx1 - cx0
    ring = cq.Solid.makeCylinder(r_out, th, cq.Vector(cx0, yc, zc), cq.Vector(1, 0, 0))
    ring = ring.cut(cq.Solid.makeCylinder(
        r_in, th + 0.2, cq.Vector(cx0 - 0.1, yc, zc), cq.Vector(1, 0, 0)))
    # radial opening toward +Y so it can snap onto the shaft
    ring = ring.cut(box(cx0 - 0.1, yc + r_in - 0.2, zc - gap / 2,
                        th + 0.2, r_out - r_in + 0.5, gap))
    ring = fillet_required(
        ring, float(adj.get("retaining_clip_edge_radius_mm", 0.12)),
        ring.Edges(), "retaining clip edges")
    return ring.clean()


def mirror_x(shape: cq.Shape) -> cq.Shape:
    return shape.mirror("YZ")


def export_part(shape: cq.Shape, stem: str) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    # Capture the exact B-rep envelope and export a copy: STL tessellation
    # attaches a triangulation to the in-memory shape and can add a small
    # triangle-envelope margin to later bounding-box queries.
    bb = shape.BoundingBox()
    valid = bool(shape.isValid())
    single_solid = len(shape.Solids()) == 1
    volume = shape.Volume()
    export_shape = shape.copy()
    for ext, etype in (("step", cq.exporters.ExportTypes.STEP), ("stl", cq.exporters.ExportTypes.STL)):
        path = OUT / f"{stem}.{ext}"
        if ext == "stl":
            cq.exporters.export(export_shape, str(path), etype,
                                tolerance=0.05, angularTolerance=0.15)
        else:
            cq.exporters.export(export_shape, str(path), etype)
    return {
        "file_stem": stem,
        "size_mm": [round(bb.xlen, 3), round(bb.ylen, 3), round(bb.zlen, 3)],
        "bbox_min_mm": [round(bb.xmin, 3), round(bb.ymin, 3), round(bb.zmin, 3)],
        "bbox_max_mm": [round(bb.xmax, 3), round(bb.ymax, 3), round(bb.zmax, 3)],
        "volume_mm3": round(volume, 2),
        "is_valid": valid,
        "is_single_solid": single_solid,
    }


def inter_volume(a: cq.Shape, b: cq.Shape) -> float:
    return float(a.intersect(b).Volume())


def located(shape: cq.Shape, dx: float = 0.0, dy: float = 0.0, dz: float = 0.0) -> cq.Shape:
    return shape.located(cq.Location(cq.Vector(dx, dy, dz)))


def build_assemblies(p: dict, parts: dict[str, cq.Shape]) -> None:
    tw = float(p["temple_nominal"]["width_z_mm"])
    tt = float(p["temple_nominal"]["thickness_x_mm"])
    travel = float(p["adjuster"]["viewer_display_travel_mm"])
    half_head = 76.0
    pal = styling_palette(p)
    cols = {key: cq.Color(*pal[key]) for key in pal}

    def add_pair(with_dummy: bool) -> cq.Assembly:
        asm = cq.Assembly()
        dy = float(p["fitting_position"]["carrier_front_from_hinge_mm"])
        for side, sgn in (("R", 1), ("L", -1)):
            dx = sgn * half_head
            inboard = -travel * sgn
            asm.add(located(parts[f"Carrier_{side}"], dx, dy, 8.0),
                    name=f"Carrier_{side}", color=cols["carrier"])
            asm.add(located(parts[f"PadCarriage_{side}"], dx + inboard, dy, 8.0),
                    name=f"PadCarriage_{side}", color=cols["carriage"])
            asm.add(located(parts[f"SiliconePad_{side}"], dx + inboard, dy, 8.0),
                    name=f"SiliconePad_{side}", color=cols["pad"])
            asm.add(located(parts[f"ThumbScrew_{side}"], dx, dy, 8.0),
                    name=f"ThumbScrew_{side}", color=cols["screw"])
            asm.add(located(parts[f"RetainingClip_{side}"], dx, dy, 8.0),
                    name=f"RetainingClip_{side}", color=cols["clip"])
            if with_dummy:
                dummy = box(0.0, -35.0, 0.0, tt, 105.0, tw)
                if sgn < 0:
                    dummy = mirror_x(dummy)
                asm.add(located(dummy, dx, dy, 8.0),
                        name=f"DummyTemple_{side}", color=cols["temple"])
        return asm

    add_pair(False).save(str(OUT / "Assembly_Pair.step"))
    add_pair(True).save(str(OUT / "Assembly_OnTempleSegment.step"))


def render_preview() -> None:
    """Render the styled studio preview sheet (VTK + PIL, matplotlib fallback)."""
    try:
        import numpy as np
        import trimesh
        import vtk
        from PIL import Image, ImageDraw, ImageFilter, ImageFont
    except Exception as exc:  # pragma: no cover
        print(f"studio preview unavailable ({exc}); using matplotlib fallback")
        render_preview_mpl()
        return

    p = load_params()
    display_travel = float(p["adjuster"]["viewer_display_travel_mm"])
    pal = styling_palette(p)
    pbr = styling_pbr(p)

    W, H = 2400, 1120
    PAPER = (242, 242, 240)
    CARD = (250, 250, 248)
    INK = (30, 30, 32)
    MUTED = (112, 112, 114)
    ACCENT = (92, 92, 94)
    BORDER = (222, 222, 219)
    CARD_BG = tuple(v / 255.0 for v in CARD)

    font_cn = [
        ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0),
        ("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", 0),
    ]
    font_cn_b = [
        ("/System/Library/Fonts/Hiragino Sans GB.ttc", 2),
        ("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", 0),
    ]
    font_en = [
        ("/System/Library/Fonts/Avenir Next.ttc", 5),
        ("/System/Library/Fonts/HelveticaNeue.ttc", 0),
    ]
    font_en_b = [
        ("/System/Library/Fonts/Avenir Next.ttc", 2),
        ("/System/Library/Fonts/HelveticaNeue.ttc", 1),
    ]
    font_en_heavy = [
        ("/System/Library/Fonts/Avenir Next.ttc", 0),
        ("/System/Library/Fonts/HelveticaNeue.ttc", 1),
    ]

    def load_font(candidates, size):
        for path, index in candidates:
            try:
                return ImageFont.truetype(path, size=size, index=index)
            except Exception:
                continue
        return ImageFont.load_default()

    import tempfile
    import shutil
    band_tmp = Path(tempfile.mkdtemp(prefix="acc_bands_"))
    bands = p["carrier"]["bands"]
    part_kinds = {
        "Carrier_R": "carrier",
        "PadCarriage_R": "carriage",
        "SiliconePad_R": "pad",
        "ThumbScrew_R": "screw",
        "RetainingClip_R": "clip",
    }
    part_files = {stem: str(OUT / f"{stem}.stl") for stem in part_kinds}
    for bi, y_mid in enumerate(bands["y_mm"], start=1):
        stem = f"CarrierBand{bi}_R"
        kind = "band"
        part_kinds[stem] = kind
        mesh = band_tube_mesh(p, float(y_mid))
        band_path = band_tmp / f"{stem}.stl"
        mesh.export(str(band_path))
        part_files[stem] = str(band_path)
    mesh_verts: dict[str, np.ndarray] = {}
    for stem in part_kinds:
        if stem.startswith("CarrierBand"):
            mesh = trimesh.load(part_files[stem], force="mesh")
        else:
            mesh = trimesh.load(part_files[stem], force="mesh")
        mesh_verts[stem] = np.asarray(mesh.vertices, float)
    dummy_verts = np.asarray(
        trimesh.creation.box(extents=[3.0, 18.0, 5.0]).vertices, float
    ) + np.array([1.5, 9.0, 2.5])

    def render_view(items, azim, elev, width, height, tmpdir, name, margin=1.13):
        """Render one orthographic studio view to a PIL RGB image."""
        ren = vtk.vtkRenderer()
        ren.SetBackground(*CARD_BG)
        ren.AutomaticLightCreationOff()
        rw = vtk.vtkRenderWindow()
        rw.SetOffScreenRendering(1)
        rw.SetMultiSamples(8)
        rw.SetSize(width, height)
        rw.AddRenderer(ren)

        all_pts = []
        for stem, dx, inward in items:
            shift = dx - (display_travel if inward else 0.0)
            if stem == "DummyTemple_R":
                cube = vtk.vtkCubeSource()
                cube.SetXLength(3.0)
                cube.SetYLength(18.0)
                cube.SetZLength(5.0)
                cube.SetCenter(1.5 + shift, 9.0, 2.5)
                cube.Update()
                mapper = vtk.vtkPolyDataMapper()
                mapper.SetInputConnection(cube.GetOutputPort())
                actor = vtk.vtkActor()
                actor.SetMapper(mapper)
                prop = actor.GetProperty()
                rgb = pal["temple"]
                prop.SetColor(*rgb)
                prop.SetInterpolationToPhong()
                prop.SetAmbient(0.24)
                prop.SetDiffuse(0.72)
                prop.SetSpecular(0.06)
                prop.SetSpecularPower(20)
                all_pts.append(dummy_verts + np.array([shift, 0.0, 0.0]))
            else:
                kind = part_kinds[stem]
                reader = vtk.vtkSTLReader()
                reader.SetFileName(part_files[stem])
                normals = vtk.vtkPolyDataNormals()
                normals.SetInputConnection(reader.GetOutputPort())
                normals.SetFeatureAngle(32.0)
                normals.SplittingOff()
                normals.ConsistencyOn()
                mapper = vtk.vtkPolyDataMapper()
                mapper.SetInputConnection(normals.GetOutputPort())
                actor = vtk.vtkActor()
                actor.SetMapper(mapper)
                actor.SetPosition(shift, 0.0, 0.0)
                prop = actor.GetProperty()
                rgb = pal[kind]
                mat = pbr[kind]
                prop.SetColor(*rgb)
                prop.SetInterpolationToPhong()
                prop.SetAmbient(0.2)
                prop.SetDiffuse(0.86)
                prop.SetSpecular(0.12 + 0.5 * mat["metallic"])
                prop.SetSpecularPower(18.0 + 55.0 * (1.0 - mat["roughness"]))
                prop.SetSpecularColor(1.0, 0.99, 0.97)
                all_pts.append(mesh_verts[stem] + np.array([shift, 0.0, 0.0]))
            ren.AddActor(actor)

        pts = np.vstack(all_pts)
        az, el = np.radians(azim), np.radians(elev)
        dirv = np.array([
            np.cos(el) * np.cos(az),
            np.cos(el) * np.sin(az),
            np.sin(el),
        ])
        fwd = -dirv
        up_hint = np.array([0.0, 0.0, 1.0])
        right = np.cross(fwd, up_hint)
        right /= np.linalg.norm(right)
        up = np.cross(right, fwd)
        us = pts @ right
        vs = pts @ up
        u_mid, v_mid = 0.5 * (us.min() + us.max()), 0.5 * (vs.min() + vs.max())
        focal = right * u_mid + up * v_mid
        aspect = width / height
        half_h = max(0.5 * (vs.max() - vs.min()),
                     0.5 * (us.max() - us.min()) / aspect) * margin
        cam = ren.GetActiveCamera()
        cam.SetParallelProjection(1)
        cam.SetFocalPoint(*focal)
        cam.SetPosition(*(focal + dirv * 220.0))
        cam.SetViewUp(*up)
        cam.SetParallelScale(half_h)
        ren.ResetCameraClippingRange()

        def add_light(vec, color, intensity):
            vec = np.asarray(vec, float)
            vec /= np.linalg.norm(vec)
            light = vtk.vtkLight()
            light.SetLightTypeToSceneLight()
            light.SetPositional(False)
            light.SetPosition(*(focal + vec * 180.0))
            light.SetFocalPoint(*focal)
            light.SetColor(*color)
            light.SetIntensity(intensity)
            ren.AddLight(light)

        add_light(dirv * 0.70 + right * 0.58 + up * 0.62, (1.0, 0.99, 0.96), 0.92)
        add_light(dirv * 0.62 - right * 0.78 + up * 0.12, (0.88, 0.92, 1.0), 0.34)
        add_light(-dirv * 0.78 + right * 0.18 + up * 0.58, (1.0, 0.95, 0.88), 0.30)

        rw.Render()
        capture = vtk.vtkWindowToImageFilter()
        capture.SetInput(rw)
        capture.SetInputBufferTypeToRGB()
        capture.ReadFrontBufferOff()
        capture.Update()
        png_path = str(Path(tmpdir) / f"{name}.png")
        writer = vtk.vtkPNGWriter()
        writer.SetFileName(png_path)
        writer.SetInputConnection(capture.GetOutputPort())
        writer.Write()
        rw.Finalize()
        return Image.open(png_path).convert("RGB")

    part_rows = [s for s in part_kinds if s != "Carrier_R"] + ["Carrier_R"]
    band_rows = [s for s in part_kinds if s.startswith("CarrierBand")]
    dummy_row = ("DummyTemple_R", 0.0, False)
    exploded = [
        ("SiliconePad_R", -6.5, False),
        ("PadCarriage_R", -1.0, False),
    ] + [(s, 2.0, False) for s in band_rows] + [
        ("Carrier_R", 4.0, False),
        ("RetainingClip_R", 12.5, False),
        ("ThumbScrew_R", 12.5, False),
    ]
    panels = [
        ("01", "贴肤侧装配", "SKIN SIDE  ·  DUAL O-RINGS + 1.0 mm PRELOAD",
         [dummy_row] + [(s, 0.0, True) for s in part_rows], 127.0, 22.0, 1.10),
        ("02", "外侧装配", "OUTER SIDE  ·  RAISED TOWER + 1.0 mm PRELOAD",
         [(s, 0.0, True) for s in part_rows], -49.0, 20.0, 1.12),
        ("03", "拆解示意", "EXPLODED VIEW  ·  PAD | CARRIAGE | O-RINGS | CARRIER | THUMBWHEEL",
         exploded, 126.0, 22.0, 1.08),
    ]

    # --- canvas, card shadows and cards ---
    canvas = Image.new("RGBA", (W, H), PAPER + (255,))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    margin_x, gap = 76, 30
    card_w = (W - 2 * margin_x - 2 * gap) // 3
    card_top, card_h = 168, 784
    cards_x = [margin_x + i * (card_w + gap) for i in range(3)]
    for cx in cards_x:
        sdraw.rounded_rectangle((cx + 2, card_top + 12, cx + card_w - 2, card_top + card_h + 12),
                                radius=28, fill=(72, 54, 36, 46))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    canvas = Image.alpha_composite(canvas, shadow)
    draw = ImageDraw.Draw(canvas)

    # --- header ---
    draw.rounded_rectangle((74, 52, 82, 128), radius=4, fill=ACCENT + (255,))
    f_title = load_font(font_cn_b, 46)
    f_ver = load_font(font_en_heavy, 30)
    f_sub = load_font(font_cn, 21)
    draw.text((102, 42), "颞侧可调自适支撑配件", font=f_title, fill=INK)
    tbox = draw.textbbox((102, 42), "颞侧可调自适支撑配件", font=f_title)
    draw.text((tbox[2] + 16, 56), "v5s", font=f_ver, fill=ACCENT)
    draw.text((104, 106),
              "双硅胶 O 形圈自适镜腿粗细（厚 1.5–4.5 / 高 3.5–6.5 mm）· 顶部 12 瓣浅波浪手拧轮 0–2.5 mm 预紧（0.5 mm/圈）· 枕形大圆角硅胶垫",
              font=f_sub, fill=MUTED)

    f_pill = load_font(font_cn_b, 19)
    pill_text = "展示预紧  1.00 mm · 2.0 圈"
    pb = draw.textbbox((0, 0), pill_text, font=f_pill)
    pw, ph = pb[2] - pb[0], pb[3] - pb[1]
    px1 = W - 76
    px0 = px1 - pw - 48
    py0, py1 = 64, 112
    draw.rounded_rectangle((px0, py0, px1, py1), radius=24, fill=(235, 235, 232, 255),
                           outline=(214, 214, 210, 255), width=2)
    draw.text((px0 + 24, py0 + (py1 - py0 - ph) // 2 - pb[1]), pill_text,
              font=f_pill, fill=(56, 56, 58))

    # --- cards ---
    f_num = load_font(font_en_heavy, 19)
    f_card_cn = load_font(font_cn_b, 27)
    f_card_en = load_font(font_en, 12)
    with tempfile.TemporaryDirectory() as tmpdir:
        view_w, view_h = card_w - 36, 656
        for idx, (num, title_cn, title_en, items, azim, elev, margin) in enumerate(panels):
            cx = cards_x[idx]
            draw.rounded_rectangle((cx, card_top, cx + card_w, card_top + card_h),
                                   radius=28, fill=CARD + (255,),
                                   outline=BORDER + (255,), width=2)
            draw.text((cx + 30, card_top + 22), num, font=f_num, fill=ACCENT)
            draw.text((cx + 74, card_top + 17), title_cn, font=f_card_cn, fill=INK)
            draw.text((cx + 31, card_top + 61), title_en, font=f_card_en, fill=MUTED)
            view = render_view(items, azim, elev, view_w * 2, view_h * 2,
                               tmpdir, f"panel_{idx}", margin=margin)
            view = view.resize((view_w, view_h), Image.Resampling.LANCZOS)
            canvas.paste(view, (cx + 18, card_top + 90))

    # --- legend ---
    f_leg = load_font(font_cn, 19)
    legend = [
        ("carrier", "夹体 Carrier"),
        ("carriage", "滑移垫座 PadCarriage"),
        ("pad", "硅胶垫 SiliconePad"),
        ("clip", "保持夹 RetainingClip"),
        ("screw", "手拧转轮 ThumbScrew"),
        ("band", "硅胶 O 形圈"),
    ]
    lx, ly = 82, 1009
    for key, label in legend:
        rgb = tuple(int(round(v * 255)) for v in pal[key])
        draw.rounded_rectangle((lx, ly, lx + 24, ly + 24), radius=7,
                               fill=rgb + (255,), outline=(110, 110, 112, 130), width=1)
        draw.text((lx + 36, ly - 1), label, font=f_leg, fill=INK)
        lb = draw.textbbox((lx + 36, ly - 1), label, font=f_leg)
        lx = lb[2] + 36

    f_spec = load_font(font_cn, 18)
    spec = "夹体鞍座宽 7.1 mm · 硅胶垫 10×6 mm · 转轮 Φ5.2×1.6 mm · O 形圈 ID 4.0×CS 1.0 ×4"
    sb = draw.textbbox((0, 0), spec, font=f_spec)
    draw.text((W - 78 - (sb[2] - sb[0]), ly + 2), spec, font=f_spec, fill=MUTED)

    f_note = load_font(font_cn, 15)
    draw.text((82, 1056),
              "双道 O 形圈穿过鞍座竖向隧道并绕镜腿抱紧，替代固定 C 形卡口；鞍座顶面直接承受垫座反力，转轮端面环槽仅为外观细节。",
              font=f_note, fill=(132, 132, 134))

    out = ROOT / "renders" / "accessory_v5_preview.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out, optimize=True)
    shutil.rmtree(band_tmp, ignore_errors=True)
    print(f"preview: {out.relative_to(ROOT)}")


def render_preview_mpl() -> None:
    """Fallback flat-shaded preview used when VTK/PIL are unavailable."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
        import trimesh
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    except Exception as e:  # pragma: no cover
        print(f"preview skipped: {e}")
        return

    p = load_params()
    display_travel = float(p["adjuster"]["viewer_display_travel_mm"])
    light = np.array([-0.35, -0.75, 0.62])
    light /= np.linalg.norm(light)
    pal = styling_palette(p)
    bands = p["carrier"]["bands"]
    band_keys = [f"CarrierBand{i}_R" for i in range(1, len(bands["y_mm"]) + 1)]
    rgb = {
        "Carrier_R": pal["carrier"],
        "PadCarriage_R": pal["carriage"],
        "SiliconePad_R": pal["pad"],
        "ThumbScrew_R": pal["screw"],
        "RetainingClip_R": pal["clip"],
        "DummyTemple_R": pal["temple"],
    }
    for key in band_keys:
        rgb[key] = pal["band"]

    def render_panel(ax, offsets, elev, azim, title, travel):
        all_v = []
        for stem, dx in offsets.items():
            if stem == "DummyTemple_R":
                m = trimesh.creation.box(extents=[3.0, 21.5, 5.0])
                v = np.asarray(m.vertices, float) + np.array([1.5, 10.75, 2.5])
                f = np.asarray(m.faces)
            elif stem.startswith("CarrierBand"):
                bi = int(stem.replace("CarrierBand", "").split("_")[0]) - 1
                m = band_tube_mesh(p, float(bands["y_mm"][bi]))
                v = np.asarray(m.vertices, float)
                f = np.asarray(m.faces)
                v = v + np.array([dx, 0.0, 0.0])
            else:
                m = trimesh.load(str(OUT / f"{stem}.stl"), force="mesh")
                v = np.asarray(m.vertices, float)
                f = np.asarray(m.faces)
                if stem in ("PadCarriage_R", "SiliconePad_R"):
                    v = v + np.array([-travel, 0.0, 0.0])
                v = v + np.array([dx, 0.0, 0.0])
            n = trimesh.Trimesh(vertices=v, faces=f, process=False).face_normals
            lam = 0.45 + 0.55 * np.abs(np.asarray(n) @ light)
            col = np.empty((len(f), 4))
            col[:, :3] = np.asarray(rgb[stem]) * lam[:, None]
            col[:, 3] = 1.0
            poly = Poly3DCollection(v[f], facecolors=col, edgecolors="none")
            poly.set_zsort("average")
            ax.add_collection3d(poly)
            all_v.append(v)
        all_v = np.vstack(all_v)
        lo, hi = all_v.min(0), all_v.max(0)
        pad_mm = 0.8
        lims = [(float(lo[i] - pad_mm), float(hi[i] + pad_mm)) for i in range(3)]
        (x0, x1), (y0, y1), (z0, z1) = lims
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_zlim(z0, z1)
        ax.set_box_aspect((x1 - x0, y1 - y0, z1 - z0))
        ax.set_proj_type("ortho")
        ax.view_init(elev=elev, azim=azim)
        try:
            ax.set_box_aspect((x1 - x0, y1 - y0, z1 - z0), zoom=1.3)
        except TypeError:
            pass
        ax.set_axis_off()
        ax.set_title(title, fontsize=11)

    fig = plt.figure(figsize=(19, 6.8), dpi=170)
    fig.patch.set_facecolor("white")
    fig.suptitle("Temple support accessory v5s (O-ring self-adapting saddle + smooth thumbwheel, 0–2.5 mm preload)", fontsize=13)
    ax1 = fig.add_subplot(1, 3, 1, projection="3d")
    render_panel(
        ax1,
        {"DummyTemple_R": 0.0, "Carrier_R": 0.0, "PadCarriage_R": 0.0,
         "SiliconePad_R": 0.0, "ThumbScrew_R": 0.0, "RetainingClip_R": 0.0,
         **{k: 0.0 for k in band_keys}},
        22, 135,
        f"skin side, assembled at {display_travel:g} mm preload", display_travel)
    ax2 = fig.add_subplot(1, 3, 2, projection="3d")
    render_panel(
        ax2,
        {"Carrier_R": 0.0, "PadCarriage_R": 0.0, "SiliconePad_R": 0.0,
         "ThumbScrew_R": 0.0, "RetainingClip_R": 0.0,
         **{k: 0.0 for k in band_keys}},
        20, -42,
        "outer side, assembled", display_travel)
    ax3 = fig.add_subplot(1, 3, 3, projection="3d")
    render_panel(
        ax3,
        {"DummyTemple_R": 0.0, "Carrier_R": 4.5, "PadCarriage_R": 0.0,
         "SiliconePad_R": -7.0, "ThumbScrew_R": 11.0, "RetainingClip_R": 11.0,
         **{k: 2.0 for k in band_keys}},
        22, -42,
        "exploded: pad | carriage | carrier | thumbwheel", 0.0)
    fig.tight_layout()
    out = ROOT / "renders" / "accessory_v5_preview.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=170, facecolor="white")
    plt.close(fig)
    print(f"preview: {out.relative_to(ROOT)}")


def main() -> None:
    p = load_params()
    tw = float(p["temple_nominal"]["width_z_mm"])
    tt = float(p["temple_nominal"]["thickness_x_mm"])
    adj = p["adjuster"]
    sp = p["silicone_pad"]
    carrier_cfg = p["carrier"]
    bands = carrier_cfg["bands"]
    travel = float(adj["travel_mm"])
    pitch = float(adj["thread_pitch_mm"])
    reach = float(sp["nominal_centre_reach_from_temple_face_mm"])
    pad_back_x = float(p["pad_carriage"]["plate_x_mm"][0])

    carrier_r = build_carrier(p)
    carriage_r = build_carriage(p)
    pad_r = build_pad(p)
    screw_r = build_thumb_screw(p)
    clip_r = build_retaining_clip(p)

    shapes: dict[str, cq.Shape] = {
        "Carrier_R": carrier_r, "Carrier_L": mirror_x(carrier_r),
        "PadCarriage_R": carriage_r, "PadCarriage_L": mirror_x(carriage_r),
        "SiliconePad_R": pad_r, "SiliconePad_L": mirror_x(pad_r),
        "ThumbScrew_R": screw_r, "ThumbScrew_L": mirror_x(screw_r),
        "RetainingClip_R": clip_r, "RetainingClip_L": mirror_x(clip_r),
    }
    info = {name: export_part(shape, name) for name, shape in sorted(shapes.items())}

    # --- validation at nominal and extreme supported temple sizes ---
    dummy = box(0.0, -30.0, 0.0, tt, 100.0, tw)
    xf = lambda sh, t: located(sh, -t)
    sweep = [travel * i / 5.0 for i in range(6)]
    collisions: dict[str, float] = {}
    for i, t in enumerate(sweep):
        ci = xf(carriage_r, t)
        pi = xf(pad_r, t)
        collisions[f"carrier_x_carriage_at_t{i}_mm3"] = round(inter_volume(carrier_r, ci), 4)
        collisions[f"carrier_x_pad_at_t{i}_mm3"] = round(inter_volume(carrier_r, pi), 4)
        collisions[f"carriage_x_dummy_at_t{i}_mm3"] = round(inter_volume(ci, dummy), 4)
        collisions[f"carriage_x_screw_at_t{i}_mm3"] = round(inter_volume(ci, screw_r), 4)
        collisions[f"pad_x_dummy_temple_at_t{i}_mm3"] = round(inter_volume(pi, dummy), 4)
        collisions[f"screw_x_pad_at_t{i}_mm3"] = round(inter_volume(screw_r, pi), 4)
        collisions[f"clip_x_carriage_at_t{i}_mm3"] = round(inter_volume(clip_r, ci), 4)
        collisions[f"clip_x_pad_at_t{i}_mm3"] = round(inter_volume(clip_r, pi), 4)
    collisions.update({
        "carrier_x_dummy_temple_mm3": round(inter_volume(carrier_r, dummy), 4),
        "screw_x_dummy_temple_mm3": round(inter_volume(screw_r, dummy), 4),
        "carrier_x_screw_mm3": round(inter_volume(carrier_r, screw_r), 4),
        "carriage_x_pad_mm3": round(inter_volume(carriage_r, pad_r), 4),
        "carrier_x_retaining_clip_mm3": round(inter_volume(carrier_r, clip_r), 4),
        "screw_x_retaining_clip_mm3": round(inter_volume(screw_r, clip_r), 4),
        "carriage_x_retaining_clip_mm3": round(inter_volume(carriage_r, clip_r), 4),
    })
    # The rigid parts must also clear the thinnest/shortest and thickest/tallest
    # supported temples (centred at z=tw/2) through the whole stroke.
    # (height_z, thickness_x) pairs covering the supported temple range
    adapt_trials = ((3.5, 1.5), (4.0, 2.0), (4.5, 2.5), (5.0, 3.0),
                    (5.5, 3.5), (6.0, 4.0), (6.5, 4.5))
    for h_mm, t_mm in adapt_trials:
        dummy_v = box(0.0, -30.0, tw / 2.0 - h_mm / 2.0, t_mm, 100.0, h_mm)
        for t_travel, tag in ((0.0, "0"), (travel, "max")):
            ci = xf(carriage_r, t_travel)
            pi = xf(pad_r, t_travel)
            key = f"t{t_mm:g}xh{h_mm:g}_{tag}"
            collisions[f"{key}_carrier_x_temple_mm3"] = round(inter_volume(carrier_r, dummy_v), 4)
            collisions[f"{key}_carriage_x_temple_mm3"] = round(inter_volume(ci, dummy_v), 4)
            collisions[f"{key}_pad_x_temple_mm3"] = round(inter_volume(pi, dummy_v), 4)
            collisions[f"{key}_screw_x_temple_mm3"] = round(inter_volume(screw_r, dummy_v), 4)
            collisions[f"{key}_clip_x_temple_mm3"] = round(inter_volume(clip_r, dummy_v), 4)

    wedge = math.tan(math.radians(float(sp["wedge_deg"])))
    htilt = math.tan(math.radians(float(sp["height_tilt_deg"])))
    pad_L = float(sp["length_y_mm"])
    pad_H = float(sp["height_z_mm"])
    min_corner_th = ((reach + pad_back_x)
                     - (pad_L / 2.0) * wedge - (pad_H / 2.0) * htilt)
    max_pad_obj = pad_r.BoundingBox()
    max_carrier_obj = carrier_r.BoundingBox()
    max_screw_obj = screw_r.BoundingBox()
    max_carriage_obj = carriage_r.BoundingBox()
    assembly_xmin = min(max_pad_obj.xmin - travel, max_carrier_obj.xmin, max_screw_obj.xmin)
    assembly_xmax = max(max_screw_obj.xmax, max_carrier_obj.xmax)
    assembly_zmax = max(max_screw_obj.zmax, max_carrier_obj.zmax, max_carriage_obj.zmax)
    tower_x0, tower_x1 = [float(v) for v in carrier_cfg["bearing_tower_x_mm"]]
    tower_y0, tower_y1 = [float(v) for v in carrier_cfg["bearing_tower_y_mm"]]
    tower_z0, tower_z1 = [float(v) for v in carrier_cfg["bearing_tower_z_mm"]]
    boss_x0, boss_x1 = [float(v) for v in p["pad_carriage"]["nut_boss_x_mm"]]
    boss_r = float(p["pad_carriage"]["nut_boss_radius_mm"])
    clip_x0, clip_x1 = [float(v) for v in adj["retaining_clip_x_mm"]]
    knob_x0 = float(adj["knob_x_mm"][0])
    pad_yc = float(p["fitting_position"]["pad_centre_local_y_mm"])
    axis_y = float(adj["axis_y_mm"])
    axis_z = float(adj["axis_z_mm"])
    shaft_tip_x = knob_x0 - float(adj["screw_underhead_length_mm"])
    engage_zero = min(boss_x1, knob_x0) - max(boss_x0, shaft_tip_x)
    engage_max = min(boss_x1 - travel, knob_x0) - max(boss_x0 - travel, shaft_tip_x)

    # --- O-ring sizing / stretch table and geometric clearance checks ---
    saddle_cfg = carrier_cfg["saddle"]
    saddle_z0, saddle_z1 = [float(v) for v in saddle_cfg["z_mm"]]
    r_cord = float(bands["cord_diameter_mm"]) / 2.0
    natural_len = band_natural_centerline_length(p)
    nominal_path_len = band_path_length(p)
    nominal_stretch = nominal_path_len / natural_len
    band_trials: dict[str, dict] = {}
    for h_mm, t_mm in adapt_trials:
        path_len = band_path_length(p, t_mm, h_mm)
        z_top = max(saddle_z1, tw / 2.0 + h_mm / 2.0)
        band_trials[f"{t_mm:g}x{h_mm:g}mm"] = {
            "path_length_mm": round(path_len, 2),
            "stretch_ratio": round(path_len / natural_len, 3),
            "stretch_percent": round((path_len / natural_len - 1.0) * 100.0, 1),
            "loop_top_surface_z_mm": round(z_top + 2.0 * r_cord, 3),
        }
    max_height = max(float(v) for v in bands["adapt_height_range_mm"])
    max_ring_top_z = max(saddle_z1, tw / 2.0 + max_height / 2.0) + 2.0 * r_cord
    ring_tube_y_ranges = [
        [round(float(y) - r_cord, 3), round(float(y) + r_cord, 3)]
        for y in bands["y_mm"]
    ]
    bridge_y0, bridge_y1 = [float(v) for v in carrier_cfg["bridge"]["y_mm"]]
    nose_y0 = float(p["pad_carriage"]["nose_arm_y_mm"][0])
    band_clearances = {
        "ring_tube_y_ranges_mm": ring_tube_y_ranges,
        "ring_to_bridge_y_clearance_mm": [
            round(bridge_y0 - ring_tube_y_ranges[0][1], 3),
            round(ring_tube_y_ranges[1][0] - bridge_y1, 3),
        ],
        "ring_to_nose_arm_y_clearance_mm": round(nose_y0 - ring_tube_y_ranges[-1][1], 3),
        "ring_top_surface_z_at_max_height_mm": round(max_ring_top_z, 3),
        "ring_to_tower_bottom_z_clearance_mm": round(tower_z0 - max_ring_top_z, 3),
        "ring_to_boss_bottom_z_clearance_mm": round(axis_z - boss_r - max_ring_top_z, 3),
        "ring_outer_max_x_at_max_thickness_mm": round(
            float(bands["adapt_thickness_range_mm"][1]) + 2.0 * r_cord, 3),
        "boss_bottom_z_mm": round(axis_z - boss_r, 3),
        "tower_bottom_z_mm": round(tower_z0, 3),
        "clip_bottom_z_mm": round(axis_z - float(adj["retaining_clip_outer_radius_mm"]), 3),
        "ring_in_tunnel_clearance_x_mm": round(
            ((float(bands["slot_x_mm"][1]) - float(bands["slot_x_mm"][0]))
             - float(bands["cord_diameter_mm"])) / 2.0, 3),
        "ring_in_tunnel_clearance_y_mm": round(
            (float(bands["slot_width_y_mm"]) - float(bands["cord_diameter_mm"])) / 2.0, 3),
    }
    band_checks = {
        "band_count_per_side": int(bands["count"]),
        "o_ring_nominal_size": bands["o_ring_size"],
        "o_ring_id_mm": float(bands["recommended_id_mm"]),
        "o_ring_cord_mm": float(bands["cord_diameter_mm"]),
        "o_ring_natural_centerline_mm": round(natural_len, 2),
        "nominal_path_length_mm": round(nominal_path_len, 2),
        "nominal_stretch_percent": round((nominal_stretch - 1.0) * 100.0, 1),
        "adapt_thickness_range_mm": [float(v) for v in bands["adapt_thickness_range_mm"]],
        "adapt_height_range_mm": [float(v) for v in bands["adapt_height_range_mm"]],
        "temple_size_stretch_trials": band_trials,
        "o_ring_volume_mm3_each": round(
            2.0 * math.pi ** 2
            * (float(bands["recommended_id_mm"]) / 2.0 + r_cord) * r_cord ** 2, 2),
        "geometric_clearances": band_clearances,
    }

    bore_r = float(p["pad_carriage"]["insert_bore_diameter_mm"]) / 2.0
    bearing_hole_r = float(carrier_cfg["bearing_hole_diameter_mm"]) / 2.0
    bridge_cfg = carrier_cfg["bridge"]
    bridge_w = float(bridge_cfg["y_mm"][1]) - float(bridge_cfg["y_mm"][0])
    bridge_h = float(bridge_cfg["z_mm"][1]) - float(bridge_cfg["z_mm"][0])
    bridge_r = min(float(bridge_cfg.get("corner_radius_mm", 0.0)), 0.49 * min(bridge_w, bridge_h))
    bridge_area = bridge_w * bridge_h - (4.0 - math.pi) * bridge_r ** 2
    bridge_inertia_y = (bridge_w * bridge_h ** 3) / 12.0
    boss_radial_wall = boss_r - bore_r
    tower_top_wall = tower_z1 - (axis_z + bearing_hole_r)
    tower_bottom_wall = (axis_z - bearing_hole_r) - tower_z0

    checks = {
        **collisions,
        "pad_centre_reach_at_min_adjustment_mm": round(reach, 3),
        "pad_centre_reach_at_max_adjustment_mm": round(reach + travel, 3),
        "pad_max_reach_at_max_adjustment_mm": round(
            reach + travel + (pad_L / 2.0) * wedge + (pad_H / 2.0) * htilt, 3),
        "pad_min_corner_thickness_mm": round(min_corner_th, 3),
        "pad_contact_area_projected_mm2": round(pad_L * pad_H, 1),
        "adjustment_travel_mm": travel,
        "thread_pitch_mm": pitch,
        "turns_full_range": round(travel / pitch, 2),
        "turns_per_mm": round(1.0 / pitch, 2),
        "carrier_length_mm": round(max_carrier_obj.ylen, 3),
        "carrier_size_mm": [
            round(max_carrier_obj.xlen, 3), round(max_carrier_obj.ylen, 3),
            round(max_carrier_obj.zlen, 3)],
        "carrier_saddle_x_range_mm": [round(float(v), 3) for v in saddle_cfg["x_mm"]],
        "pad_centre_from_hinge_mm": float(p["fitting_position"]["pad_centre_from_hinge_mm"]),
        "bearing_tower_proud_of_temple_mm": round(tower_x1 - tt, 3),
        "carrier_max_x_proud_of_temple_mm": round(max_carrier_obj.xmax - tt, 3),
        "overall_proud_of_temple_mm": round(assembly_xmax - tt, 3),
        "overall_height_above_carrier_top_mm": round(assembly_zmax - max_carrier_obj.zmax, 3),
        "overall_height_above_temple_top_mm": round(assembly_zmax - tw, 3),
        "knob_diameter_mm": round(2.0 * float(adj["knob_tip_radius_mm"]), 3),
        "knob_grip_length_mm": round(
            float(adj["knob_x_mm"][1]) - float(adj["knob_x_mm"][0]), 3),
        "screw_engagement_at_zero_travel_mm": round(engage_zero, 3),
        "screw_engagement_at_max_travel_mm": round(engage_max, 3),
        "clip_to_boss_nominal_clearance_mm": round(clip_x0 - boss_x1, 3),
        "clip_to_tower_clearance_mm": round(tower_x0 - clip_x1, 3),
        "knob_to_tower_outer_gap_mm": round(knob_x0 - tower_x1, 3),
        "axial_play_mm": round((tower_x0 - clip_x1) + (knob_x0 - tower_x1), 3),
        "adjuster_ahead_of_pad_centre_mm": round(pad_yc - axis_y, 3),
        "screw_clears_pad_footprint_y_mm": round(
            pad_yc - pad_L / 2.0 - (axis_y + float(adj["screw_shaft_diameter_mm"]) / 2.0), 3),
        "adjuster_axis_z_mm": round(axis_z, 3),
        "saddle_thrust_face_x_mm": round(float(saddle_cfg["x_mm"][1]), 3),
        "structural_checks": {
            "bridge_width_y_mm": round(bridge_w, 3),
            "bridge_thickness_z_mm": round(bridge_h, 3),
            "bridge_section_area_mm2": round(bridge_area, 3),
            "bridge_bending_I_mm4": round(bridge_inertia_y, 4),
            "nut_boss_od_mm": round(2.0 * boss_r, 3),
            "nut_boss_radial_wall_mm": round(boss_radial_wall, 3),
            "bearing_tower_top_wall_mm": round(tower_top_wall, 3),
            "bearing_tower_bottom_wall_mm": round(tower_bottom_wall, 3),
        },
        "band_checks": band_checks,
        "adaptation_trials_mm": [
            {"thickness": t_mm, "height": h_mm, "centered": True}
            for h_mm, t_mm in adapt_trials
        ],
        "rounding": {
            "carrier_saddle_mm": float(saddle_cfg["corner_radius_mm"]),
            "carrier_riser_mm": float(carrier_cfg["riser"]["corner_radius_mm"]),
            "carrier_bridge_mm": float(carrier_cfg["bridge"]["corner_radius_mm"]),
            "carrier_bearing_base_mm": float(carrier_cfg["bearing_base"]["corner_radius_mm"]),
            "carrier_band_tunnel_corner_mm": float(bands["slot_edge_radius_mm"]),
            "carrier_bearing_tower_mm": float(carrier_cfg["tower_corner_radius_mm"]),
            "carrier_bearing_bore_rim_mm": float(carrier_cfg["bore_rim_radius_mm"]),
            "carriage_plate_corner_mm": float(p["pad_carriage"]["corner_radius_mm"]),
            "carriage_plate_edge_mm": float(p["pad_carriage"]["plate_edge_radius_mm"]),
            "carriage_rail_mm": float(p["pad_carriage"]["rail_corner_radius_mm"]),
            "carriage_nose_arm_mm": float(p["pad_carriage"]["nose_corner_radius_mm"]),
            "carriage_boss_rim_mm": float(p["pad_carriage"]["boss_rim_radius_mm"]),
            "carriage_bore_rim_mm": float(p["pad_carriage"]["bore_rim_radius_mm"]),
            "silicone_pad_corner_mm": float(sp["corner_radius_mm"]),
            "silicone_pad_skin_face_roll_mm": float(sp["front_edge_radius_mm"]),
            "silicone_pad_rear_face_roll_mm": float(sp["back_edge_radius_mm"]),
            "silicone_pad_grip_rib_mm": float(sp["rib_corner_radius_mm"]),
            "thumbscrew_grip": "smooth sinusoidal flutes, lofted shoulders, rounded outer rim",
            "thumbscrew_grip_lobes": int(adj.get("knob_grip_lobes", adj.get("knob_knurl_lobes", 12))),
            "thumbscrew_shoulder_mm": float(adj["knob_shoulder_radius_mm"]),
            "thumbscrew_face_roll_mm": float(adj["knob_face_radius_mm"]),
            "thumbscrew_shank_tip_mm": float(adj["screw_tip_radius_mm"]),
            "retaining_clip_edge_mm": float(adj["retaining_clip_edge_radius_mm"]),
        },
        "styling": {
            "palette_srgb": p.get("styling", {}).get("palette_srgb", {}),
            "thumbscrew_face": p.get("styling", {}).get("thumbscrew_face", {}),
        },
        "all_valid": all(v["is_valid"] and v["is_single_solid"] for v in info.values()),
        "travel_sweep_mm": sweep,
        "screw_nominal": adj["screw_nominal"],
        "temple_nominal_mm": {"width_z": tw, "thickness_x": tt},
        "parts": info,
    }
    for k, v in collisions.items():
        assert v < 1e-5, f"{k} = {v} mm3 (interference)"
    assert min_corner_th > 0.6, f"thinnest pad corner {min_corner_th:.2f} mm too thin"
    assert checks["all_valid"]
    assert travel > 0 and pitch > 0
    assert checks["clip_to_boss_nominal_clearance_mm"] > 0.0
    assert checks["clip_to_tower_clearance_mm"] > 0.0
    assert 0.0 < checks["axial_play_mm"] < 0.3
    assert checks["screw_clears_pad_footprint_y_mm"] > 1.0
    assert checks["screw_engagement_at_max_travel_mm"] > 3.0
    assert 0.05 <= nominal_stretch - 1.0 <= 0.55, nominal_stretch
    assert all(
        v["stretch_ratio"] - 1.0 <= 0.70
        for v in band_trials.values()), band_trials
    bc = band_checks["geometric_clearances"]
    assert min(bc["ring_to_bridge_y_clearance_mm"]) > 0.15, bc
    assert bc["ring_to_nose_arm_y_clearance_mm"] > 0.1, bc
    assert bc["ring_to_tower_bottom_z_clearance_mm"] > 0.1, bc
    assert bc["ring_to_boss_bottom_z_clearance_mm"] > 0.1, bc
    assert bc["ring_in_tunnel_clearance_x_mm"] >= 0.05, bc
    assert bc["ring_in_tunnel_clearance_y_mm"] >= 0.1, bc
    assert max(0.0, bc["clip_bottom_z_mm"] - carrier_cfg["bearing_base"]["z_mm"][1]) > 0.1, bc
    sc = checks["structural_checks"]
    assert sc["bridge_section_area_mm2"] >= 1.35, sc
    assert sc["nut_boss_radial_wall_mm"] >= 0.65, sc
    assert sc["bearing_tower_top_wall_mm"] >= 0.80, sc
    (OUT / "VALIDATION.json").write_text(
        json.dumps(checks, indent=2, ensure_ascii=False), encoding="utf-8")

    build_assemblies(p, shapes)
    render_preview()

    print("parts (R side; L is exact mirror):")
    for name, v in info.items():
        if name.endswith("_R"):
            print(f"  {name:20s} size {v['size_mm']} mm  vol {v['volume_mm3']} mm3  valid={v['is_valid']}")
    print("checks:", {k: checks[k] for k in checks if not isinstance(checks[k], (dict, list))})
    print(f"wrote {len(info)} parts (STEP+STL) to {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
