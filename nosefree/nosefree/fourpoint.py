"""Scheme E: four-point support, nose-pad-free frame (NEOJIN-style).

The frame is stabilised at four silicone contact points instead of a
traditional nose-pad bridge:

* 2 x temple-root contact pads on the inner face of the temples, seated
  against the temporal region of the head (left / right upper points);
* 2 x oval cheekbone pads on each side of the nose, seated on the upper
  cheekbone ridge, held by slender elastic wire arms that spring from the
  back of the inner-lower rim.

The nose bridge, alae and tip stay completely untouched (zero interference
with the NO_CONTACT nose envelope).  All four pads are separate, replaceable
silicone parts; their skin-side faces are lofted directly from the measured
temporal / cheekbone surface of the reference head, and the temple carries a
conformal moulded seat boss for its pad.
"""
from __future__ import annotations

import math
from typing import Any

import cadquery as cq
import numpy as np
from scipy.interpolate import splprep, splev

from .frame import add_frame_parts, build_front_frame
from .geometry import (
    cyl, fuse, mirror_x, rbox, rot_x_about, rot_x_point,
    safe_fillet, screw_x, translate,
)
from .head_ref import (
    sample_head_front_y, sample_head_front_y_grid, sample_head_side_x_grid,
)
from .model import Part, SchemeBuild
from .params import MODEL_NAMES, SCHEME_TITLES


# ---------------------------------------------------------------------------
# frame helpers derived from the reference head
# ---------------------------------------------------------------------------
def _temple_pad_frame(p: dict[str, Any], s: int) -> dict[str, Any]:
    """Plane of the temple contact pad, just outside the temporal skin surface.

    The temporal surface is slightly wider near the lower edge of the pad, so
    for every station along the temple the widest skin across the pad height
    is used as the chord.  The pad plane is then offset outward so its minimum
    normal gap equals ``temple_pad_gap``.
    """
    yc = float(p["temple_pad_center_y"])
    zc = float(p["temple_pad_center_z"])
    L = float(p["temple_pad_length"])
    H = float(p["temple_pad_height"])
    gap = float(p["temple_pad_gap"])
    ys = np.linspace(yc - L / 2.0, yc + L / 2.0, 13)
    zs = np.linspace(zc - H / 2.0, zc + H / 2.0, 7)
    yy, zz = np.meshgrid(ys, zs, indexing="ij")
    sk = sample_head_side_x_grid(p, yy.ravel(), zz.ravel()).reshape(yy.shape).max(axis=1)
    sk = sk.copy()
    sk[1:-1] = 0.25 * sk[:-2] + 0.5 * sk[1:-1] + 0.25 * sk[2:]
    k = float((sk[-1] - sk[0]) / (ys[-1] - ys[0]))       # dx/dy of the chord
    nrm = math.hypot(1.0, k)
    u = np.array([k, 1.0, 0.0]) / nrm                    # along the temple (+Y)
    n_out = np.array([1.0, -k, 0.0]) / nrm               # from head -> temple
    chord = sk[0] + k * (ys - ys[0])
    bulge = float(max(0.0, np.max(sk - chord)))
    c = gap / n_out[0] + bulge
    xc = float(sk[0] + k * (yc - ys[0]) + c)
    contact = np.array([s * xc, yc, zc])
    u3 = np.array([s * u[0], u[1], 0.0])
    n3 = np.array([s * n_out[0], n_out[1], 0.0])
    return {"contact": contact, "u": u3, "n_out": n3, "k": k}


def _cheek_frame(p: dict[str, Any], s: int) -> dict[str, Any]:
    """Local frame of the cheekbone pad (origin = pad centre)."""
    xc = float(p["cheek_pad_center_x"])
    zc = float(p["cheek_pad_center_z"])
    gap = float(p["cheek_pad_gap"])
    th = float(p["cheek_pad_thickness"])
    fy0 = sample_head_front_y(p, xc, zc)
    d = 0.8
    fx = (sample_head_front_y(p, xc + d, zc) - sample_head_front_y(p, xc - d, zc)) / (2.0 * d)
    nrm = math.hypot(fx, 1.0)
    # inward normal (into the head, ~ +Y); local +Z points to the skin side
    nx_l, ny_l = -fx / nrm, 1.0 / nrm
    n_in = np.array([s * nx_l, ny_l, 0.0])
    u = np.array([-n_in[1], n_in[0], 0.0])               # u x Z = n_in
    S = np.array([s * xc, fy0, zc])
    origin = S - (gap + th / 2.0) * n_in
    return {"S": S, "n_in": n_in, "u": u, "origin": origin, "fx": fx, "x": xc, "z": zc}


# ---------------------------------------------------------------------------
# lofted temple (rounded-rectangle section swept along the fitted centreline)
# ---------------------------------------------------------------------------
def _smooth_spline(ctrl: np.ndarray, n: int = 96) -> np.ndarray:
    tck, _ = splprep([ctrl[:, 0], ctrl[:, 1], ctrl[:, 2]], s=0.0, k=3)
    u = np.linspace(0.0, 1.0, n)
    x, y, z = splev(u, tck)
    return np.column_stack([x, y, z])


def _loft_section(pts: np.ndarray, half_thick: float, half_width: float,
                  corner: float, taper: float, taper_min: float) -> cq.Shape:
    """Loft an 8-sided rounded rectangle along ``pts`` (thickness along X)."""
    n = len(pts)
    tang = np.gradient(pts, axis=0)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-12)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    arc = np.concatenate([[0.0], np.cumsum(seg)])
    total = arc[-1]
    a, b, c = half_thick, half_width, corner
    prof = [
        (a, -(b - c)), (a, b - c), (a - c, b), (-(a - c), b),
        (-a, b - c), (-a, -(b - c)), (-(a - c), -b), (a - c, -b),
    ]
    ex = np.array([1.0, 0.0, 0.0])
    wires = []
    for i in range(n):
        t = tang[i]
        o = ex - t * float(np.dot(ex, t))
        on = np.linalg.norm(o)
        if on < 1e-6:
            o = np.array([0.0, 1.0, 0.0]) - t * t[1]
            on = np.linalg.norm(o)
        o /= on
        w = np.cross(t, o)
        r = (arc[i] - (total - taper)) / taper if taper > 0 else 0.0
        scale = 1.0
        if r > 0.0:
            r = min(1.0, r)
            scale = 1.0 - (1.0 - taper_min) * (1.0 - math.sqrt(max(0.0, 1.0 - r * r)))
        cen = pts[i]
        ring = []
        for px, py in prof:
            q = cen + (o * px + w * py) * scale
            ring.append(cq.Vector(float(q[0]), float(q[1]), float(q[2])))
        wires.append(cq.Wire.makePolygon(ring, close=True))
    solid = cq.Solid.makeLoft(wires, ruled=False)
    if solid.Volume() < 0:
        solid = solid.fix()
    return solid


def _cheek_pad_solid(p: dict[str, Any], s: int) -> cq.Shape:
    """Oval cheekbone pad whose skin-side face follows the measured cheek.

    Horizontal slices are lofted along Z.  Each slice samples the cheek
    profile across the pad width, shifts it outward by ``cheek_pad_gap`` and
    extrudes an elliptical thickness profile, so the pillow is thick in the
    middle and softly tapered to the oval rim.  Cheek surface curvature in
    both directions is honoured (the lower part of the pad is much steeper
    towards the nose).
    """
    xc = float(p["cheek_pad_center_x"])
    zc = float(p["cheek_pad_center_z"])
    w, h = float(p["cheek_pad_width"]), float(p["cheek_pad_height"])
    th = float(p["cheek_pad_thickness"])
    gap = float(p["cheek_pad_gap"])
    half_h = h / 2.0
    n_slices, n_pts = 21, 11
    t = np.linspace(-1.0, 1.0, n_slices)
    vs = half_h * np.sin(0.5 * math.pi * t)
    wires = []
    for v in vs:
        fv = math.sqrt(max(0.0, 1.0 - (v / half_h) ** 2))
        wv = max(0.25, (w / 2.0) * fv)
        tv = th * (0.34 + 0.66 * fv)
        xs = np.linspace(xc - wv, xc + wv, n_pts + 1)
        z = zc + float(v)
        fy = sample_head_front_y_grid(p, xs, np.full(xs.shape, z))
        fs = fy.copy()
        fs[1:-1] = 0.25 * fy[:-2] + 0.5 * fy[1:-1] + 0.25 * fy[2:]
        y_in = fs - gap
        uu = (xs - xc) / wv
        teff = tv * np.sqrt(np.clip(1.0 - (0.985 * uu) ** 2, 0.0, 1.0))
        y_out = y_in - teff
        ring = [(float(x), float(y), z) for x, y in zip(xs, y_in)]
        ring += [(float(x), float(y), z) for x, y in zip(xs[::-1], y_out[::-1])]
        wires.append(cq.Wire.makePolygon([cq.Vector(*q) for q in ring], close=True))
    pad = cq.Solid.makeLoft(wires, ruled=False)
    if pad.Volume() < 0:
        pad = pad.fix()
    if s < 0:
        pad = mirror_x(pad)
    return pad


def _loft_xy_rings(rings: list[list[tuple[float, float, float]]]) -> cq.Shape:
    wires = [cq.Wire.makePolygon([cq.Vector(*q) for q in ring], close=True) for ring in rings]
    solid = cq.Solid.makeLoft(wires, ruled=False)
    if solid.Volume() < 0:
        solid = solid.fix()
    return solid


def _temple_pad_profile(p: dict[str, Any]) -> list[tuple[np.ndarray, np.ndarray, np.ndarray, float]]:
    """X-Y slices of the conformal temple pad sampled on the reference head.

    Slices are stacked along Z.  Each slice follows the measured temporal
    skin: ``x_in`` is the skin-side face offset outward by ``temple_pad_gap``
    and ``x_out`` the pillow back, tapered towards the rim.  The plan outline
    is a rounded rectangle (corner radius ``rc``) so the bar has soft ends.
    """
    yc, zc = float(p["temple_pad_center_y"]), float(p["temple_pad_center_z"])
    L, H = float(p["temple_pad_length"]), float(p["temple_pad_height"])
    th, gap = float(p["temple_pad_thickness"]), float(p["temple_pad_gap"])
    half_h = H / 2.0
    rc = min(2.2, 0.9 * th)
    n_slices, n_pts = 23, 13
    t = np.linspace(-1.0, 1.0, n_slices)
    vs = half_h * np.sin(0.5 * math.pi * t)
    xs_rows, zs_rows, meta = [], [], []
    for v in vs:
        av = abs(float(v))
        if av <= half_h - rc:
            hl = L / 2.0
        else:
            d = av - (half_h - rc)
            hl = (L / 2.0 - rc) + math.sqrt(max(0.0, rc * rc - d * d))
        fv = math.sqrt(max(0.0, 1.0 - (v / half_h) ** 2))
        tv = th * (0.34 + 0.66 * fv)
        xs = np.linspace(yc - hl, yc + hl, n_pts)
        z = zc + float(v)
        xs_rows.append(xs)
        zs_rows.append(np.full(n_pts, z))
        meta.append((xs, hl, tv, z))
    sk = sample_head_side_x_grid(
        p, np.concatenate(xs_rows), np.concatenate(zs_rows)
    ).reshape(n_slices, n_pts)
    rows = []
    for i, (xs, hl, tv, z) in enumerate(meta):
        fs = sk[i].copy()
        fs[1:-1] = 0.25 * fs[:-2] + 0.5 * fs[1:-1] + 0.25 * fs[2:]
        u = (xs - yc) / max(hl, 1e-6)
        ft = 0.20 + 0.80 * np.sqrt(np.clip(1.0 - (0.985 * u) ** 2, 0.0, 1.0))
        x_in = fs + gap
        x_out = x_in + tv * ft
        rows.append((xs, x_in, x_out, z))
    return rows


def _temple_pad_solid(p: dict[str, Any], s: int) -> cq.Shape:
    """Conformal silicone temple pad (skin-side face follows the temple skin)."""
    rings = []
    for xs, x_in, x_out, z in _temple_pad_profile(p):
        ring = [(float(xi), float(y), z) for y, xi in zip(xs, x_in)]
        ring += [(float(xo), float(y), z) for y, xo in zip(xs[::-1], x_out[::-1])]
        rings.append(ring)
    pad = _loft_xy_rings(rings)
    if s < 0:
        pad = mirror_x(pad)
    return pad


def _temple_pad_seat(p: dict[str, Any], s: int) -> cq.Shape:
    """Conformal seat boss moulded onto the temple inner face for the pad.

    Its inner face matches the pad back (with a small embedding) and its outer
    face sinks 1.3 mm into the temple arm so it fuses into one body.
    """
    pf = _temple_pad_frame(p, 1)
    cx, cy = float(pf["contact"][0]), float(pf["contact"][1])
    nx, ny = float(pf["n_out"][0]), float(pf["n_out"][1])
    k = -ny / nx
    th = float(p["temple_pad_thickness"])
    embed, sink = 0.10, 1.3
    rings = []
    for xs, _x_in, x_out, z in _temple_pad_profile(p):
        x_seat_in = x_out - embed
        x_seat_out = cx + th / nx + k * (xs - cy) + sink
        ring = [(float(xi), float(y), z) for y, xi in zip(xs, x_seat_in)]
        ring += [(float(xo), float(y), z) for y, xo in zip(xs[::-1], x_seat_out[::-1])]
        rings.append(ring)
    seat = _loft_xy_rings(rings)
    if s < 0:
        seat = mirror_x(seat)
    return seat


# ---------------------------------------------------------------------------
# per-side builders
# ---------------------------------------------------------------------------
def _temple_side(p: dict[str, Any], s: int, tilt: float, z_shift: float) -> dict[str, cq.Shape]:
    y0, hz = float(p["front_y"]), float(p["hinge_z"])
    thk, wid = float(p["temple_thickness"]), float(p["temple_width"])
    pad_th = float(p["temple_pad_thickness"])
    pad_len = float(p["temple_pad_length"])
    pf = _temple_pad_frame(p, s)
    u, n_out, contact = pf["u"], pf["n_out"], pf["contact"]
    zc = float(p["temple_pad_center_z"])
    ear_drop = float(p["temple_ear_drop"])
    YB = y0 + float(p["temple_length"])

    # centreline station at the pad (temple inner face parallel to pad plane)
    pad_temple = contact + (pad_th + thk / 2.0) * n_out
    A3 = pad_temple - (pad_len / 2.0 + 1.0) * u
    A5 = pad_temple + (pad_len / 2.0 + 1.0) * u
    ctrl = np.array([
        (s * 72.4, y0 + 1.6, hz),
        (s * 70.5, 4.0, hz + 0.6),
        (s * 66.3, 21.0, hz + 1.5),
        tuple(A3), tuple(pad_temple), tuple(A5),
        (s * 64.7, 66.0, zc + 0.9),
        (s * 65.7, 80.0, zc + 3.0),
        (s * 66.5, 90.0, zc + 6.7),
        (s * 66.7, 100.0, zc + 8.4),
        (s * 66.5, YB - 11.5, zc + 8.2),
        (s * 65.9, YB - 5.7, zc + 3.0),
        (s * 65.3, YB - 3.9, zc - 5.0),
        (s * 64.6, YB - 3.5, zc - 14.0),
        (s * 63.9, YB - 4.3, zc - 19.0),
        (s * 63.2, YB - 6.4, zc - ear_drop - 2.2),
    ], dtype=float)
    pts = _smooth_spline(ctrl, 104)
    half_th, half_w = thk / 2.0, wid / 2.0
    corner = min(0.34 * min(half_th, half_w), 0.75)
    arm = _loft_section(pts, half_th, half_w, corner, taper=4.0, taper_min=0.32)

    # root plate on the outside of the hinge pillar + hinge screw
    root = rbox(3.4, 11.0, 15.0, (s * 72.4, y0 + 1.5, hz), fillet=1.3)
    root = rot_x_about(root, tilt, y0, hz)
    root = translate(root, (0.0, 0.0, z_shift))
    temple = fuse(root, arm)

    screw = screw_x(y0 + 1.5, hz, s * (p["front_total_width"] / 2.0 - 0.5), s * (72.4 + 1.75),
                    shaft_r=1.7, head_r=3.0, head_len=2.4)
    screw = translate(rot_x_about(screw, tilt, y0, hz), (0.0, 0.0, z_shift))

    # conformal silicone temple contact pad + matching seat on the inner face
    pad = _temple_pad_solid(p, s)
    seat = _temple_pad_seat(p, s)
    temple = fuse(temple, seat)

    return {"temple": temple, "temple_pad": pad, "hinge_screw": screw}


def _cheek_side(p: dict[str, Any], s: int, tilt: float, z_shift: float) -> dict[str, Any]:
    y0, hz = float(p["front_y"]), float(p["hinge_z"])
    ft = float(p["frame_thickness"])
    th = float(p["cheek_pad_thickness"])
    w, h = float(p["cheek_pad_width"]), float(p["cheek_pad_height"])
    gap = float(p["cheek_pad_gap"])
    cf = _cheek_frame(p, s)
    n_in, u, S, origin = cf["n_in"], cf["u"], cf["S"], cf["origin"]
    xc, zc = cf["x"], cf["z"]
    z_off = float(z_shift)

    # --- cheek pad: conformal pillow lofted from the real cheek surface ---
    pad = _cheek_pad_solid(p, s)

    # --- elastic wire arm from the back of the inner-lower rim to the pad ---
    rz = float(p["pad_arm_root_z"])
    r = float(p["pad_arm_diameter"]) / 2.0
    bx = 11.0
    back_y = y0 + ft  # rim back face (the shared frame extrudes ``ft`` to both sides)
    root = rbox(3.6, 2.6, 7.2, (s * bx, back_y + 0.9, rz), fillet=1.0)
    root = translate(rot_x_about(root, tilt, y0, hz), (0.0, 0.0, z_off))

    start = np.array(rot_x_point((s * bx, back_y + 1.2, rz), tilt, y0, hz))
    start[2] += z_off
    outer_c = origin - (th / 2.0) * n_in
    boss_c = outer_c - 0.3 * n_in
    ctrl = np.array([
        start,
        (s * 12.4, y0 + 10.5, rz - 1.2 + z_off),
        (s * 14.3, -0.5, rz - 2.2),
        (s * 15.9, 4.5, rz - 1.8),
        (s * 17.2, 9.2, rz + 0.1),
        boss_c,
    ], dtype=float)
    wpts = _smooth_spline(ctrl, 48)
    tang = np.gradient(wpts, axis=0)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-12)
    ez = np.array([0.0, 0.0, 1.0])
    wires = []
    nseg = 10
    for i in range(len(wpts)):
        t = tang[i]
        o1 = np.cross(t, ez)
        o1 /= max(np.linalg.norm(o1), 1e-9)
        o2 = np.cross(t, o1)
        ring = [cq.Vector(float(q[0]), float(q[1]), float(q[2])) for q in
                (wpts[i] + r * (math.cos(2 * math.pi * j / nseg) * o1 + math.sin(2 * math.pi * j / nseg) * o2)
                 for j in range(nseg))]
        wires.append(cq.Wire.makePolygon(ring, close=True))
    wire = cq.Solid.makeLoft(wires, ruled=True)
    if wire.Volume() < 0:
        wire = wire.fix()

    boss = cyl(tuple(boss_c - 0.8 * n_in), tuple(boss_c + 0.8 * n_in), 2.3)
    boss = safe_fillet(boss, 0.45, boss.Edges())
    arm = fuse(root, wire, boss)
    return {"arm": arm, "pad": pad, "boss_c": boss_c, "outer_c": outer_c}


# ---------------------------------------------------------------------------
# scheme entry
# ---------------------------------------------------------------------------
def build_e(p: dict[str, Any]) -> SchemeBuild:
    b = SchemeBuild("E", MODEL_NAMES["E"], SCHEME_TITLES["E"], dict(p))
    y0, hz = float(p["front_y"]), float(p["hinge_z"])
    tilt = float(p["frame_tilt_deg"])
    fd = build_front_frame(p, with_rail=False)
    add_frame_parts(b, p, fd["frame"], fd["lenses"], tilt, y0, hz)

    # Build the left side once and mirror it, so both sides are exact mirrors.
    tp_l = _temple_side(p, 1, tilt, 0.0)
    ck_l = _cheek_side(p, 1, tilt, 0.0)
    for s, key, cn in ((1, "L", "左"), (-1, "R", "右")):
        tp = tp_l if s > 0 else {k: mirror_x(v) for k, v in tp_l.items() if isinstance(v, cq.Shape)}
        ck = ck_l if s > 0 else {k: (mirror_x(v) if isinstance(v, cq.Shape) else v) for k, v in ck_l.items()}

        b.add(Part(
            id=f"E_HingeScrew_{key}", name_cn=f"{cn}铰链螺钉", name_en=f"{key} temple hinge screw",
            group="镜腿", solid=tp["hinge_screw"], material="lock", role="fastener",
            note="从镜腿根部外侧旋入前框高位铰链侧柱，锁紧镜腿并作为内折铰链轴。",
        ))
        b.add(Part(
            id=f"E_Temple_{key}", name_cn=f"{cn}镜腿", name_en=f"{key} temple (lofted along temporal / ear path)",
            group="镜腿", solid=tp["temple"], material="temple",
            note=("沿“颞部—耳上—耳后”空间曲线放样的圆角矩形截面镜腿，内侧模压出贴合颞部曲面的软垫定位座；"
                  "末端为圆角耳弯；根部带铰链座。"),
        ))
        b.add(Part(
            id=f"E_TemplePad_{key}", name_cn=f"{cn}镜腿接触垫", name_en=f"{key} temple-root contact pad",
            group="四点接触垫", solid=tp["temple_pad"], material="grip", role="pad",
            note=(f"第 {'1' if s > 0 else '2'} 支撑点（{'左' if s > 0 else '右'}侧）："
                  f"贴于镜腿内侧定位座，{p['temple_pad_length']:.0f}×{p['temple_pad_height']:.0f}×{p['temple_pad_thickness']:.1f} mm 硅胶长条垫，"
                  f"皮肤侧接触面按头部实测颞部曲面放样（名义间隙 {p['temple_pad_gap']:.2f} mm）；可独立拆换。"),
        ))
        b.add(Part(
            id=f"E_PadArm_{key}", name_cn=f"{cn}弹性托臂", name_en=f"{key} elastic wire arm + root plate + pad boss",
            group="颧骨支撑", solid=ck["arm"], material="temple",
            note=(f"根部座固定于镜圈内侧背面（X≈{s*11:.0f}, Z≈{p['pad_arm_root_z']:.0f}）；"
                  f"Ø{p['pad_arm_diameter']:.1f} mm 弹性丝沿鼻侧向后上方弯至颧骨上缘，末端圆台凸台与软垫背面嵌合。"),
        ))
        b.add(Part(
            id=f"E_CheekPad_{key}", name_cn=f"{cn}颧骨软垫", name_en=f"{key} cheekbone pad (oval, cheek-conforming)",
            group="四点接触垫", solid=ck["pad"], material="grip", role="pad",
            note=(f"第 {'3' if s > 0 else '4'} 支撑点（{'左' if s > 0 else '右'}侧）："
                  f"{p['cheek_pad_width']:.1f}×{p['cheek_pad_height']:.1f} mm 竖椭圆硅胶垫，最大厚度 {p['cheek_pad_thickness']:.1f} mm，"
                  f"接触面按头部实测颧骨曲面放样，置于鼻侧颧骨上缘（X≈{s*p['cheek_pad_center_x']:.1f}, Z≈{p['cheek_pad_center_z']:.1f}），"
                  f"名义间隙 {p['cheek_pad_gap']:.2f} mm；可拆换。"),
        ))

        b.relations.extend([
            {"a": f"E_Temple_{key}", "b": "FRONT_FRAME", "type": "revolute", "axis": "Z",
             "range_deg": [0, 95], "note": "镜腿根部铰链座与高位侧柱由铰链螺钉连接，可内折 0–95°（模型为展开态）"},
            {"a": f"E_TemplePad_{key}", "b": f"E_Temple_{key}", "type": "fixed",
             "note": "接触垫嵌入镜腿内侧保形定位座（背面与定位座嵌合 0.10 mm），可拆换"},
            {"a": f"E_TemplePad_{key}", "b": "REF_HEAD", "type": "contact",
             "note": f"支撑点{'①②'[0 if s > 0 else 1]}：贴合{'左' if s > 0 else '右'}侧颞部皮肤（Y≈{p['temple_pad_center_y']:.0f}, Z≈{p['temple_pad_center_z']:.0f}），承担左右限位与防侧摆"},
            {"a": f"E_PadArm_{key}", "b": "FRONT_FRAME", "type": "fixed",
             "note": "托臂根部座贴合镜圈内侧背面并嵌入定位（X≈±11, Z≈-8），不接触鼻梁"},
            {"a": f"E_CheekPad_{key}", "b": f"E_PadArm_{key}", "type": "fixed",
             "note": "软垫背面与托臂末端圆台凸台嵌合，可拆换"},
            {"a": f"E_CheekPad_{key}", "b": "REF_HEAD", "type": "contact",
             "note": f"支撑点{'③④'[0 if s > 0 else 1]}：贴合鼻侧颧骨上缘（X≈{s * p['cheek_pad_center_x']:.1f}, Z≈{p['cheek_pad_center_z']:.1f}），位于鼻部禁入包络之外，承担竖向承重"},
        ])

    b.features.extend([
        "四点支撑：左右镜腿根部接触垫（颞侧，支撑点①②）+ 左右鼻侧颧骨软垫（支撑点③④），全部位于鼻部禁入包络之外",
        "取消传统鼻托与鼻梁接触；中梁只在上部连接左右镜圈，鼻梁、鼻翼、鼻尖区域完全悬空",
        f"镜腿接触垫 {p['temple_pad_length']:.0f}×{p['temple_pad_height']:.0f}×{p['temple_pad_thickness']:.1f} mm 长条硅胶垫，枕形厚度轮廓，皮肤侧按参考头部实测颞部曲面放样，嵌于镜腿内侧保形定位座（间隙 {p['temple_pad_gap']:.2f} mm）",
        f"颧骨软垫 {p['cheek_pad_width']:.1f}×{p['cheek_pad_height']:.1f} mm 竖椭圆、最大厚 {p['cheek_pad_thickness']:.1f} mm，水平切片按参考头部实测颧骨曲面放样（间隙 {p['cheek_pad_gap']:.2f} mm）",
        f"Ø{p['pad_arm_diameter']:.1f} mm 弹性托臂自镜圈内侧背面引出，沿鼻侧向后上方弯至颧骨上缘，末端凸台与软垫嵌合（可拆换）",
        "镜腿沿“颞部—耳上—耳后”空间曲线放样（圆角矩形截面），保留常规耳弯挂耳；根部经铰链螺钉与高位侧柱连接",
        "四个支撑点均为独立硅胶软垫分件，无鼻梁夹持、无鼻托钢丝，可单独更换",
    ])
    return b
