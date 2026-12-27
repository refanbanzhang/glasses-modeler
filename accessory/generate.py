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

ROOT = Path(__file__).resolve().parent.parent
ACC = Path(__file__).resolve().parent
OUT = ACC / "out"


def load_params() -> dict:
    return json.loads((ACC / "params.json").read_text(encoding="utf-8"))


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
    tw = float(p["temple_nominal"]["width_z_mm"])
    tt = float(p["temple_nominal"]["thickness_x_mm"])
    L = float(p["carrier"]["length_y_mm"])
    flange = float(p["carrier"].get("flange_mm", 0.8))
    clr_o = float(p["carrier"]["outer_plate_inner_clearance_mm"])
    clr_h = float(p["carrier"]["window_height_clearance_mm"])
    tip_x = float(p["carrier"]["arm_tip_x_mm"])

    plate_in = tt + clr_o
    plate_out = tt + float(p["carrier"].get("outer_proud_mm", 1.0))
    z_lo = -clr_h / 2 - flange
    z_hi = tw + clr_h / 2 + flange
    win_lo = -clr_h / 2
    win_hi = tw + clr_h / 2
    round_cfg = p["carrier"]["profile_rounding_mm"]
    r_tip = float(round_cfg["arm_tip"])
    r_root = float(round_cfg["clamp_root"])
    r_back = float(round_cfg["outer_back"])
    r_rear_top = float(round_cfg["rear_top_outer"])
    r_slot_root = float(round_cfg["slot_root"])
    r_end = float(round_cfg["end_cap"])

    # The open top rail starts at top_slot_y_mm[0].  Build the front C-clamp
    # and the rear L-guide as separate rounded extrusions, with a short
    # buried overlap, instead of cutting a sharp-edged slot into a finished
    # body.  The exposed end of the upper arm is rounded by the front cap.
    slot_y0 = float(p["carrier"]["top_slot_y_mm"][0])
    overlap = float(p["carrier"].get("slot_overlap_mm", 0.8))
    front_profile = [
        (tip_x, win_hi), (plate_in, win_hi), (plate_in, win_lo), (tip_x, win_lo),
        (tip_x, z_lo), (plate_out, z_lo), (plate_out, z_hi), (tip_x, z_hi),
    ]
    front = profile_extrusion(
        front_profile, 0.0, slot_y0,
        [
            (tip_x, win_hi, r_tip), (plate_in, win_hi, r_root),
            (plate_in, win_lo, r_root), (tip_x, win_lo, r_tip),
            (tip_x, z_lo, r_tip), (plate_out, z_lo, r_back),
            (plate_out, z_hi, r_back), (tip_x, z_hi, r_tip),
        ],
        (0.0, slot_y0), r_end, "carrier front C-clamp")

    # Adjacent top-wall fillets at the rear guide must not overlap through
    # the 0.75 mm back wall.
    if r_slot_root + r_rear_top >= (plate_out - plate_in) - 0.01:
        raise ValueError("carrier rear top fillets overlap the back-plate wall")
    rear_profile = [
        (plate_in, z_hi), (plate_in, win_lo), (tip_x, win_lo),
        (tip_x, z_lo), (plate_out, z_lo), (plate_out, z_hi),
    ]
    rear = profile_extrusion(
        rear_profile, slot_y0 - overlap, L,
        [
            (plate_in, z_hi, r_slot_root), (plate_in, win_lo, r_root),
            (tip_x, win_lo, r_tip), (tip_x, z_lo, r_tip),
            (plate_out, z_lo, r_back), (plate_out, z_hi, r_rear_top),
        ],
        (L,), r_end, "carrier rear guide")
    body = front.fuse(rear).clean()

    # anti-slide ribs just outside the temple outer face
    rib_x0 = tt + 0.05
    rib_r = float(p["carrier"].get("anti_slide_rib_corner_radius_mm", 0.06))
    for y0 in (1.2, L - 2.0):
        body = body.fuse(rounded_box(
            rib_x0, y0, 0.0, plate_in - rib_x0, 0.8, tw, rib_r,
            "carrier anti-slide rib"))

    # fixed inner thrust lugs ahead of the pad: positive load path from the
    # carrier into the temple inner face when skin reaction pushes outward
    lugs = p["carrier"]["inner_thrust_lugs"]
    lx0, lx1 = [float(v) for v in lugs["x_mm"]]
    lz0, lz1 = [float(v) for v in lugs["z_mm"]]
    lgap0, lgap1 = [float(v) for v in lugs["split_z_gap_mm"]]
    lug_r = float(p["carrier"].get("thrust_lug_corner_radius_mm", 0.235))
    for ly0, ly1 in lugs["y_ranges_mm"]:
        # separate upper and lower fingers: the 0.4 mm gap keeps the C arms
        # flexible enough to spread over the temple during installation
        body = body.fuse(rounded_box(
            lx0, float(ly0), lz0, lx1 - lx0, float(ly1) - float(ly0),
            lgap0 - lz0, lug_r, "carrier lower thrust finger"))
        body = body.fuse(rounded_box(
            lx0, float(ly0), lgap1, lx1 - lx0, float(ly1) - float(ly0),
            lz1 - lgap1, lug_r, "carrier upper thrust finger"))

    # top bearing tower for the thumbscrew (anchor base + outboard upright)
    bx0, bx1 = [float(v) for v in p["carrier"]["bearing_base_x_mm"]]
    by0, by1 = [float(v) for v in p["carrier"]["bearing_base_y_mm"]]
    bz0, bz1 = [float(v) for v in p["carrier"]["bearing_base_z_mm"]]
    body = body.fuse(rounded_box(
        bx0, by0, bz0, bx1 - bx0, by1 - by0, bz1 - bz0,
        float(p["carrier"].get("base_corner_radius_mm", 0.35)),
        "carrier bearing base"))
    tx0, tx1 = [float(v) for v in p["carrier"]["bearing_tower_x_mm"]]
    ty0, ty1 = [float(v) for v in p["carrier"]["bearing_tower_y_mm"]]
    tz0, tz1 = [float(v) for v in p["carrier"]["bearing_tower_z_mm"]]
    body = body.fuse(rounded_box(
        tx0, ty0, tz0, tx1 - tx0, ty1 - ty0, tz1 - tz0,
        float(p["carrier"].get("tower_corner_radius_mm", 0.46)),
        "carrier bearing tower"))
    body = body.clean()

    # bearing bore along X, with rounded entry/exit rims
    adj = p["adjuster"]
    hole_r = float(p["carrier"]["bearing_hole_diameter_mm"]) / 2.0
    body = body.cut(cq.Solid.makeCylinder(
        hole_r, tx1 - tx0 + 0.6,
        cq.Vector(tx0 - 0.3, float(adj["axis_y_mm"]), float(adj["axis_z_mm"])),
        cq.Vector(1, 0, 0))).clean()
    bore_rims = [
        e for e in body.Edges()
        if e.geomType() == "CIRCLE" and
        abs(e.Center().y - float(adj["axis_y_mm"])) < 0.02 and
        abs(e.Center().z - float(adj["axis_z_mm"])) < 0.02 and
        e.radius() < hole_r + 0.05 and
        (abs(e.Center().x - tx0) < 0.06 or abs(e.Center().x - tx1) < 0.06)
    ]
    body = fillet_required(
        body, float(p["carrier"].get("bore_rim_radius_mm", 0.16)),
        bore_rims, "carrier bearing bore rims")
    return body.clean()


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
    return body.clean()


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
    cols = {
        "carrier": cq.Color(0.23, 0.27, 0.34),
        "carriage": cq.Color(0.50, 0.59, 0.69),
        "pad": cq.Color(0.91, 0.76, 0.60),
        "screw": cq.Color(0.85, 0.42, 0.16),
        "clip": cq.Color(0.36, 0.40, 0.44),
        "dummy": cq.Color(0.13, 0.16, 0.19),
    }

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
                        name=f"DummyTemple_{side}", color=cols["dummy"])
        return asm

    add_pair(False).save(str(OUT / "Assembly_Pair.step"))
    add_pair(True).save(str(OUT / "Assembly_OnTempleSegment.step"))


def render_preview() -> None:
    """Assembled and exploded previews from the exported STLs."""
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
    rgb = {
        "Carrier_R": (0.23, 0.27, 0.34),
        "PadCarriage_R": (0.50, 0.59, 0.69),
        "SiliconePad_R": (0.91, 0.76, 0.60),
        "ThumbScrew_R": (0.85, 0.42, 0.16),
        "RetainingClip_R": (0.36, 0.40, 0.44),
        "DummyTemple_R": (0.36, 0.40, 0.44),
    }

    def render_panel(ax, offsets, elev, azim, title, travel):
        all_v = []
        for stem, dx in offsets.items():
            if stem == "DummyTemple_R":
                m = trimesh.creation.box(extents=[3.0, 21.5, 5.0])
                v = np.asarray(m.vertices, float) + np.array([1.5, 10.75, 2.5])
                f = np.asarray(m.faces)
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
    fig.suptitle("Temple support accessory v5 (compact, skin-soft rounded) — smooth thumbwheel, 0–2.5 mm preload", fontsize=13)
    ax1 = fig.add_subplot(1, 3, 1, projection="3d")
    render_panel(
        ax1,
        {"DummyTemple_R": 0.0, "Carrier_R": 0.0, "PadCarriage_R": 0.0,
         "SiliconePad_R": 0.0, "ThumbScrew_R": 0.0, "RetainingClip_R": 0.0},
        22, 135,
        f"skin side, assembled at {display_travel:g} mm preload", display_travel)
    ax2 = fig.add_subplot(1, 3, 2, projection="3d")
    render_panel(
        ax2,
        {"Carrier_R": 0.0, "PadCarriage_R": 0.0, "SiliconePad_R": 0.0,
         "ThumbScrew_R": 0.0, "RetainingClip_R": 0.0},
        20, -42,
        "outer side, assembled", display_travel)
    ax3 = fig.add_subplot(1, 3, 3, projection="3d")
    render_panel(
        ax3,
        {"DummyTemple_R": 0.0, "Carrier_R": 4.5, "PadCarriage_R": 0.0,
         "SiliconePad_R": -7.0, "ThumbScrew_R": 11.0, "RetainingClip_R": 11.0},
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

    # --- validation against a nominal dummy temple segment ---
    dummy = box(0.0, -30.0, 0.0, tt, 100.0, tw)
    xf = lambda s, t: located(s, -t)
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
    tower_x0, tower_x1 = [float(v) for v in p["carrier"]["bearing_tower_x_mm"]]
    boss_x0, boss_x1 = [float(v) for v in p["pad_carriage"]["nut_boss_x_mm"]]
    clip_x0, clip_x1 = [float(v) for v in adj["retaining_clip_x_mm"]]
    knob_x0 = float(adj["knob_x_mm"][0])
    pad_yc = float(p["fitting_position"]["pad_centre_local_y_mm"])
    axis_y = float(adj["axis_y_mm"])
    shaft_tip_x = knob_x0 - float(adj["screw_underhead_length_mm"])
    engage_zero = min(boss_x1, knob_x0) - max(boss_x0, shaft_tip_x)
    engage_max = min(boss_x1 - travel, knob_x0) - max(boss_x0 - travel, shaft_tip_x)
    carrier_top_z = tw + float(p["carrier"]["window_height_clearance_mm"]) / 2.0 + float(
        p["carrier"].get("flange_mm", 0.8))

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
        "carrier_length_mm": round(float(p["carrier"]["length_y_mm"]), 3),
        "pad_centre_from_hinge_mm": float(p["fitting_position"]["pad_centre_from_hinge_mm"]),
        "carrier_body_proud_of_temple_mm": round(float(p["carrier"]["outer_proud_mm"]), 3),
        "bearing_tower_proud_of_temple_mm": round(tower_x1 - tt, 3),
        "overall_proud_of_temple_mm": round(assembly_xmax - tt, 3),
        "overall_height_above_carrier_top_mm": round(assembly_zmax - carrier_top_z, 3),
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
        "thrust_lug_to_temple_clearance_mm": round(
            -float(p["carrier"]["inner_thrust_lugs"]["x_mm"][1]), 3),
        "rounding": {
            "carrier_profile": {
                "arm_tip_mm": float(p["carrier"]["profile_rounding_mm"]["arm_tip"]),
                "clamp_root_mm": float(p["carrier"]["profile_rounding_mm"]["clamp_root"]),
                "outer_back_mm": float(p["carrier"]["profile_rounding_mm"]["outer_back"]),
                "rear_top_outer_mm": float(p["carrier"]["profile_rounding_mm"]["rear_top_outer"]),
                "slot_root_mm": float(p["carrier"]["profile_rounding_mm"]["slot_root"]),
                "end_cap_mm": float(p["carrier"]["profile_rounding_mm"]["end_cap"]),
            },
            "carrier_bearing_tower_mm": float(p["carrier"]["tower_corner_radius_mm"]),
            "carrier_bearing_bore_rim_mm": float(p["carrier"]["bore_rim_radius_mm"]),
            "carrier_thrust_fingers_mm": float(p["carrier"]["thrust_lug_corner_radius_mm"]),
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
    assert 0.0 < checks["thrust_lug_to_temple_clearance_mm"] < 0.05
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
