"""Shared front-frame geometry used by all four NOSEFREE schemes."""
from __future__ import annotations

from typing import Any

import cadquery as cq

from .geometry import cut, cyl_x, extrude_xy, fuse, rbox, safe_fillet, translate


def frame_layout(p: dict[str, Any]) -> dict[str, float]:
    gap = p["rim_gap"]
    wall = p["rim_wall"]
    lw, lh = p["lens_width"], p["lens_height"]
    rim_inner_x = gap / 2.0
    aperture_inner_x = rim_inner_x + wall
    aperture_outer_x = aperture_inner_x + lw
    rim_outer_x = aperture_outer_x + wall
    lens_cx = (aperture_inner_x + aperture_outer_x) / 2.0
    outer_half = p["front_total_width"] / 2.0
    end_w = outer_half - rim_outer_x
    end_cx = (rim_outer_x + outer_half) / 2.0
    outer_h = lh + 2 * wall
    return {
        "rim_inner_x": rim_inner_x,
        "aperture_inner_x": aperture_inner_x,
        "aperture_outer_x": aperture_outer_x,
        "rim_outer_x": rim_outer_x,
        "lens_cx": lens_cx,
        "end_w": end_w,
        "end_cx": end_cx,
        "outer_h": outer_h,
        "outer_half": outer_half,
    }


def _rounded_rect_prism_y(w: float, h: float, r: float, y_center: float,
                          thickness: float) -> cq.Shape:
    sk = cq.Sketch().rect(w, h).vertices().fillet(r)
    wp = cq.Workplane("XZ").placeSketch(sk).extrude(thickness, both=True)
    return translate(wp.val(), (0, y_center, 0))


def build_front_frame(p: dict[str, Any], with_rail: bool = False,
                      rail_z_span: tuple[float, float] | None = None) -> dict[str, Any]:
    """Return front frame solid, lenses and derived layout.

    The frame is built at Y = ``front_y`` and Z = 0.  Overall width is exactly
    ``front_total_width``; rim openings are ``lens_width`` x ``lens_height``;
    the clear gap between the two rims is ``rim_gap``.
    """
    L = frame_layout(p)
    y0 = p["front_y"]
    ft = p["frame_thickness"]
    wall = p["rim_wall"]
    lw, lh = p["lens_width"], p["lens_height"]
    r_in = p["rim_corner_radius"]
    r_out = r_in + wall
    fil = p["frame_fillet"]
    outer_w = lw + 2 * wall
    outer_h = lh + 2 * wall
    lens_cx = L["lens_cx"]

    rings = []
    lenses = {}
    for side, key in ((1, "L"), (-1, "R")):
        cx = side * lens_cx
        outer = _rounded_rect_prism_y(outer_w, outer_h, r_out, y0, ft)
        inner = _rounded_rect_prism_y(lw, lh, r_in, y0, ft + 4.0)
        ring = cut(translate(outer, (cx, 0, 0)), translate(inner, (cx, 0, 0)))
        if fil > 0:
            ring = safe_fillet(ring, fil, ring.Edges())
        rings.append(ring)
        # lens: 0.15 mm radial assembly clearance inside the opening
        lens = _rounded_rect_prism_y(lw - 0.3, lh - 0.3, max(1.0, r_in - 0.15), y0, p["lens_thickness"])
        lens = safe_fillet(lens, 0.3, lens.Edges())
        lenses[key] = translate(lens, (cx, 0, 0))

    # Arched floating upper bridge: only connects the two rims, nothing below.
    bh = L["rim_inner_x"] + wall * 0.8
    z_end = lh / 2.0 - 4.5
    rise = 4.6
    n = 9
    lower = []
    for i in range(n + 1):
        x = -bh + 2 * bh * i / n
        lower.append((x, z_end + rise * (1 - (x / bh) ** 2)))
    upper = [(x, z + 4.4) for x, z in reversed(lower)]
    bwp = cq.Workplane("XZ").polyline(lower + upper).close().extrude(ft, both=True)
    bridge = translate(bwp.val(), (0, y0, 0))
    bridge = safe_fillet(bridge, 0.8, bridge.Edges())

    pillars = []
    for side in (1, -1):
        # 5 mm wide hinge end-piece (overlap 0.5 mm into the rim for a clean union)
        px = side * (L["rim_outer_x"] - 0.5 + (L["end_w"] + 0.5) / 2.0)
        pw = L["end_w"] + 0.5
        pillar = rbox(pw, ft + 4.0, 24.0, (px, y0, p["hinge_z"]), fillet=1.4)
        pillars.append(pillar)
        if with_rail:
            rail_x = side * (L["outer_half"] + 1.3)
            rail = rbox(2.6, 4.4, 14.0, (rail_x, y0, p["hinge_z"]), fillet=0.8)
            pillars.append(rail)

    frame = fuse(*rings, bridge, *pillars)
    return {"frame": frame, "lenses": lenses, "layout": L}


def tilt_solids(solids: list[cq.Shape], angle_deg: float,
                pivot_y: float, pivot_z: float) -> list[cq.Shape]:
    if abs(angle_deg) < 1e-9:
        return solids
    from .geometry import rot_x_about
    return [rot_x_about(s, angle_deg, pivot_y, pivot_z) for s in solids]


def add_frame_parts(build, p: dict[str, Any], frame: cq.Shape,
                    lenses: dict[str, cq.Shape], tilt_deg: float,
                    pivot_y: float, pivot_z: float, shift_y: float = 0.0,
                    shift_z: float = 0.0) -> tuple[cq.Shape, dict[str, cq.Shape]]:
    """Apply tilt + translation and register frame + lens parts."""
    from .geometry import rot_x_about
    from .model import Part

    def xf(s: cq.Shape) -> cq.Shape:
        return translate(rot_x_about(s, tilt_deg, pivot_y, pivot_z), (0, shift_y, shift_z))

    frame_t = xf(frame)
    build.add(Part(
        id="FRONT_FRAME", name_cn="无鼻托前框", name_en="Front frame (rims + floating upper bridge + hinge pillars)",
        group="前框", solid=frame_t, material="frame",
        note="整体 142 mm；左右开口 52×40；两镜圈内缘间距 16；中梁仅上拱连接，不下延；含左右高位铰链侧柱。",
    ))
    lens_t = {k: xf(s) for k, s in lenses.items()}
    for key, cn in (("L", "左"), ("R", "右")):
        build.add(Part(
            id=f"LENS_{key}", name_cn=f"{cn}镜片", name_en=f"{key} lens (52x40 nominal aperture)",
            group="镜片", solid=lens_t[key], material="lens", role="lens",
            note="等厚概念镜片，与镜圈留 0.15 mm 装配间隙；可独立更换。",
        ))
    return frame_t, lens_t
