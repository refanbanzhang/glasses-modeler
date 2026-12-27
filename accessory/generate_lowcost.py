"""Generate the minimum-cost fixed-preload temple support accessory.

The low-cost variant replaces the five printed parts plus screw, heat-set
insert and retaining clip of v5 with:

  * LowCostClip - one snap-on C-clip per side.  Its inner rail bears on the
    temple inner face; a locally thickened backing block carries an integrated
    pad seat tilted 10 deg along the temple and 2 deg across its height.
  * LowCostPad  - one flat, die-cut 10 x 6 x 3 mm adhesive silicone sheet per
    side.  Bonding the front 7.5 mm to the tilted seat gives the same wedge
    contact face as v5 at its 1.0 mm display preload, while the rear 2.5 mm
    remains a free flexible tail.

No screw, nut, carriage, rail slot, bearing tower or retaining clip remains.
The clip snaps onto an approximately 5.0 x 3.0 mm flat temple from outside.

Outputs (accessory/out_lowcost/):
  LowCostClip_L/R.step/.stl
  LowCostPad_L/R.step/.stl
  LowCostAssembly_Pair.step
  LowCostAssembly_OnTempleSegment.step
  VALIDATION.json
plus renders/accessory_lowcost_preview.png.

Run:  .venv/bin/python accessory/generate_lowcost.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import cadquery as cq
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from accessory.generate import (
    ACC,
    box,
    fillet_required,
    fillet_try,
    inter_volume,
    load_params,
    located,
    mirror_x,
    profile_extrusion,
)

OUT = ACC / "out_lowcost"
PETG_DENSITY_G_CM3 = 1.27
SILICONE_DENSITY_G_CM3 = 1.15
PETG_MODULUS_MPA = 2000.0


def seat_frame(p: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Pad-plane centre, in-plane unit axes e_s/e_t and outward normal."""
    lc = p["lowcost"]
    sp = p["silicone_pad"]
    tw = float(p["temple_nominal"]["width_z_mm"])
    yc = float(p["fitting_position"]["pad_centre_local_y_mm"])
    zc = tw / 2.0
    wedge = math.radians(float(sp["wedge_deg"]))
    htilt = math.radians(float(sp["height_tilt_deg"]))

    # Tangent directions of the plane x - (y-yc)tan(w) + (z-zc)tan(h) = const.
    e_s = np.array([math.tan(wedge), 1.0, 0.0])
    e_s /= np.linalg.norm(e_s)
    e_t = np.array([-math.tan(htilt), 0.0, 1.0])
    e_t -= e_s * float(e_s @ e_t)
    e_t /= np.linalg.norm(e_t)
    normal = np.cross(e_s, e_t)
    normal /= np.linalg.norm(normal)
    if normal[0] < 0.0:
        raise RuntimeError("lowcost pad normal unexpectedly points inboard")

    sheet_th = float(lc["pad_sheet_thickness_mm"])
    reach = float(sp["nominal_centre_reach_from_temple_face_mm"])
    preload = float(lc["fixed_preload_mm"])
    seat_x_center = sheet_th - (reach + preload)
    centre = np.array([seat_x_center, yc, zc])
    return centre, e_s, e_t, normal


def rounded_tilted_plate(
    origin: np.ndarray,
    e_s: np.ndarray,
    e_t: np.ndarray,
    normal: np.ndarray,
    s_center: float,
    t_center: float,
    s_len: float,
    t_len: float,
    thickness: float,
    corner_radius: float,
    label: str,
) -> cq.Shape:
    """A rounded rectangle in the seat plane, extruded a signed distance along normal."""
    plane = cq.Plane(
        origin=cq.Vector(*map(float, origin)),
        xDir=cq.Vector(*map(float, e_s)),
        normal=cq.Vector(*map(float, normal)),
    )
    shape = (
        cq.Workplane(plane)
        .center(s_center, t_center)
        .rect(s_len, t_len)
        .extrude(thickness)
        .val()
    )
    thickness_edges = [
        e for e in shape.Edges() if abs(e.Length() - abs(thickness)) < 1e-4
    ]
    if len(thickness_edges) != 4:
        raise RuntimeError(f"{label}: expected 4 thickness edges, got {len(thickness_edges)}")
    return fillet_required(shape, corner_radius, thickness_edges, label).clean()


def build_pad(p: dict) -> cq.Shape:
    """Flat die-cut silicone sheet whose bonded face lies on the seat plane."""
    lc = p["lowcost"]
    sp = p["silicone_pad"]
    centre, e_s, e_t, normal = seat_frame(p)
    length = float(sp["length_y_mm"])
    height = float(sp["height_z_mm"])
    thickness = float(lc["pad_sheet_thickness_mm"])
    corner_r = float(sp["corner_radius_mm"])
    return rounded_tilted_plate(
        centre, e_s, e_t, normal,
        s_center=0.0, t_center=0.0,
        s_len=length, t_len=height,
        thickness=-thickness,
        corner_radius=corner_r,
        label="lowcost die-cut pad",
    )


def build_clip(p: dict) -> cq.Shape:
    """One-piece snap C-clip with an integrated tilted silicone-pad seat."""
    lc = p["lowcost"]
    sp = p["silicone_pad"]
    tw = float(p["temple_nominal"]["width_z_mm"])
    tt = float(p["temple_nominal"]["thickness_x_mm"])

    rail_x0, rail_x1 = [float(v) for v in lc["inner_rail_x_mm"]]
    arm_clr = float(lc["arm_clearance_z_mm"])
    arm_t = float(lc["arm_thickness_z_mm"])
    tip_x = tt + float(lc["outer_proud_x_mm"])
    length = float(lc["clip_length_y_mm"])
    z_bot_out = -arm_clr - arm_t
    z_bot_in = -arm_clr
    z_top_in = tw + arm_clr
    z_top_out = z_top_in + arm_t
    if abs(rail_x1) > 1e-9:
        raise ValueError("lowcost inner_rail_x_mm[1] must be 0 (temple inner face datum)")

    # Base C-section, open toward +X so it snaps over the temple from outside.
    base_profile = [
        (rail_x0, z_bot_out),
        (tip_x, z_bot_out),
        (tip_x, z_bot_in),
        (rail_x1, z_bot_in),
        (rail_x1, z_top_in),
        (tip_x, z_top_in),
        (tip_x, z_top_out),
        (rail_x0, z_top_out),
    ]
    base_fillets = [
        (rail_x0, z_bot_out, float(lc["arm_outer_corner_radius_mm"])),
        (tip_x, z_bot_out, float(lc["arm_tip_radius_mm"])),
        (tip_x, z_bot_in, float(lc["arm_inner_radius_mm"])),
        (rail_x1, z_bot_in, float(lc["arm_inner_radius_mm"])),
        (rail_x1, z_top_in, float(lc["arm_inner_radius_mm"])),
        (tip_x, z_top_in, float(lc["arm_inner_radius_mm"])),
        (tip_x, z_top_out, float(lc["arm_tip_radius_mm"])),
        (rail_x0, z_top_out, float(lc["arm_outer_corner_radius_mm"])),
    ]
    body = profile_extrusion(
        base_profile, 0.0, length, base_fillets,
        (0.0, length), float(lc["end_radius_mm"]),
        "lowcost C-clip",
    )

    # Integrated backing block: seat plane on its inboard side, fused into the
    # rail and arm roots at x=0.  The rounded plan margin also registers the pad.
    centre, e_s, e_t, normal = seat_frame(p)
    pad_len = float(sp["length_y_mm"])
    pad_h = float(sp["height_z_mm"])
    bond_len = float(p["pad_carriage"]["length_y_mm"])
    margin_y = float(lc["backing_margin_y_mm"])
    margin_z = float(lc["backing_margin_z_mm"])
    # Margin on the front and sides only: the rear edge must coincide with the
    # bond boundary so the full 2.5 mm tail is genuinely unsupported.
    s_start = -pad_len / 2.0 - margin_y
    s_len = bond_len + margin_y
    s_center = s_start + s_len / 2.0
    t_len = pad_h + 2.0 * margin_z
    extrude = float(lc["backing_extrude_mm"])
    backing = rounded_tilted_plate(
        centre, e_s, e_t, normal,
        s_center=s_center, t_center=0.0,
        s_len=s_len, t_len=t_len,
        thickness=extrude,
        corner_radius=float(lc["backing_corner_radius_mm"]),
        label="lowcost backing block",
    )
    # Keep only material between the tilted seat and the temple inner face x=0.
    backing = backing.intersect(box(-30.0, -30.0, -30.0, 30.0, 120.0, 120.0)).clean()
    if backing.Volume() <= 0.0 or backing.BoundingBox().xmax > 1e-3:
        raise RuntimeError("lowcost backing block was not cleanly trimmed at x=0")
    body = body.fuse(backing).clean()

    # Short top/bottom snap-lip bands.  Their lead-in ramp lets the clip be
    # pressed over the temple from outside; only these small bands deflect.
    tip_pad = tw - float(lc["lip_grip_z_mm"])
    lead_x = float(lc["lip_lead_x_mm"])
    flat_x = float(lc["lip_flat_x_mm"])
    overlap = float(lc["lip_overlap_into_arm_mm"])
    edge_r = float(lc["lip_edge_radius_mm"])
    if not (rail_x1 < lead_x < flat_x < tt < tip_x):
        raise ValueError("lowcost lip X stations must satisfy 0 < lead < flat < temple < tip")
    bands = [(float(a), float(b)) for a, b in lc["lip_bands_y_mm"]]
    for y0, y1 in bands:
        if y0 <= 0.5 or y1 >= length - 0.5 or y1 <= y0:
            raise ValueError(f"lowcost lip band {y0}..{y1} must sit inside the clip ends")

    top_xz = [
        (lead_x, z_top_in),
        (flat_x, tip_pad),
        (tip_x, tip_pad),
        (tip_x, z_top_in + overlap),
        (lead_x, z_top_in + overlap),
    ]
    bottom_xz = list(reversed([
        (x, tw - z) for x, z in top_xz
    ]))
    for y0, y1 in bands:
        for profile, label in ((top_xz, "top lip"), (bottom_xz, "bottom lip")):
            lip = profile_extrusion(profile, y0, y1, [], (), 0.0, f"lowcost {label}")
            lip = fillet_try(lip, edge_r, lambda _c: True)
            body = body.fuse(lip).clean()

    return body.clean()


def export_part(shape: cq.Shape, stem: str) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    for ext, etype in (("step", cq.exporters.ExportTypes.STEP),
                       ("stl", cq.exporters.ExportTypes.STL)):
        path = OUT / f"{stem}.{ext}"
        if ext == "stl":
            cq.exporters.export(
                shape, str(path), etype, tolerance=0.035, angularTolerance=0.12
            )
            # OCC occasionally emits zero-area triangles where a tiny fillet
            # meets a planar face; slicers ignore them, but removing them here
            # keeps the delivered STL strictly watertight for every consumer.
            import trimesh
            mesh = trimesh.load(str(path), force="mesh", process=True)
            mesh.update_faces(mesh.area_faces > 1e-10)
            mesh.remove_unreferenced_vertices()
            mesh.merge_vertices(digits_vertex=6)
            if not mesh.is_watertight or not mesh.is_winding_consistent:
                raise RuntimeError(f"{stem}.stl is not a closed printable mesh")
            mesh.export(str(path))
        else:
            cq.exporters.export(shape, str(path), etype)
    bb = shape.BoundingBox()
    out = {
        "file_stem": stem,
        "size_mm": [round(bb.xlen, 3), round(bb.ylen, 3), round(bb.zlen, 3)],
        "bbox_min_mm": [round(bb.xmin, 3), round(bb.ymin, 3), round(bb.zmin, 3)],
        "bbox_max_mm": [round(bb.xmax, 3), round(bb.ymax, 3), round(bb.zmax, 3)],
        "volume_mm3": round(shape.Volume(), 2),
        "is_valid": bool(shape.isValid()),
        "is_single_solid": len(shape.Solids()) == 1,
    }
    if (OUT / f"{stem}.stl").exists():
        import trimesh
        mesh = trimesh.load(str(OUT / f"{stem}.stl"), force="mesh", process=True)
        out["stl_watertight"] = bool(mesh.is_watertight)
        out["stl_winding_consistent"] = bool(mesh.is_winding_consistent)
        out["stl_volume_mm3"] = round(float(mesh.volume), 2)
    return out


def build_assemblies(p: dict, clip_r: cq.Shape, pad_r: cq.Shape,
                     clip_l: cq.Shape, pad_l: cq.Shape) -> None:
    tt = float(p["temple_nominal"]["thickness_x_mm"])
    tw = float(p["temple_nominal"]["width_z_mm"])
    dy = float(p["fitting_position"]["carrier_front_from_hinge_mm"])
    half_head = 76.0
    colors = {
        "clip": cq.Color(0.24, 0.30, 0.37),
        "pad": cq.Color(0.88, 0.72, 0.55),
        "temple": cq.Color(0.47, 0.51, 0.55),
    }

    def add_pair(with_dummy: bool) -> cq.Assembly:
        asm = cq.Assembly()
        for side, sgn, clip, pad in (
            ("R", 1, clip_r, pad_r), ("L", -1, clip_l, pad_l)
        ):
            dx = sgn * half_head
            asm.add(located(clip, dx, dy, 8.0), name=f"LowCostClip_{side}",
                    color=colors["clip"])
            asm.add(located(pad, dx, dy, 8.0), name=f"LowCostPad_{side}",
                    color=colors["pad"])
            if with_dummy:
                dummy = box(0.0, -35.0, 0.0, tt, 105.0, tw)
                if sgn < 0:
                    dummy = mirror_x(dummy)
                asm.add(located(dummy, dx, dy, 8.0), name=f"DummyTemple_{side}",
                        color=colors["temple"])
        return asm

    add_pair(False).save(str(OUT / "LowCostAssembly_Pair.step"))
    add_pair(True).save(str(OUT / "LowCostAssembly_OnTempleSegment.step"))


def render_preview(p: dict) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection
        import trimesh
    except Exception as exc:  # pragma: no cover
        print(f"preview skipped: {exc}")
        return

    lc = p["lowcost"]
    tt = float(p["temple_nominal"]["thickness_x_mm"])
    tw = float(p["temple_nominal"]["width_z_mm"])
    light = np.array([-0.35, -0.75, 0.62])
    light /= np.linalg.norm(light)
    colors = {
        "LowCostClip_R": (0.24, 0.30, 0.37),
        "LowCostPad_R": (0.88, 0.72, 0.55),
        "DummyTemple_R": (0.47, 0.51, 0.55),
    }

    def panel(ax, offsets, elev, azim, title):
        all_v = []
        for stem, offset in offsets.items():
            if stem == "DummyTemple_R":
                tm = trimesh.creation.box(extents=[tt, 27.0, tw])
                v = np.asarray(tm.vertices, float) + np.array([tt / 2.0, 7.0, tw / 2.0])
                f = np.asarray(tm.faces)
            else:
                mesh = trimesh.load(str(OUT / f"{stem}.stl"), force="mesh")
                v = np.asarray(mesh.vertices, float)
                f = np.asarray(mesh.faces)
            v = v + np.asarray(offset, float)
            faces = trimesh.Trimesh(vertices=v, faces=f, process=False)
            n = np.asarray(faces.face_normals)
            lam = 0.42 + 0.58 * np.abs(n @ light)
            col = np.empty((len(f), 4))
            col[:, :3] = np.asarray(colors[stem]) * lam[:, None]
            col[:, 3] = 1.0
            poly = Poly3DCollection(v[f], facecolors=col, edgecolors="none")
            poly.set_zsort("average")
            ax.add_collection3d(poly)
            all_v.append(v)
        all_v = np.vstack(all_v)
        lo, hi = all_v.min(0), all_v.max(0)
        pad = 0.8
        xlim, ylim, zlim = [(float(lo[i] - pad), float(hi[i] + pad)) for i in range(3)]
        ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.set_zlim(*zlim)
        ax.set_box_aspect((xlim[1] - xlim[0], ylim[1] - ylim[0], zlim[1] - zlim[0]))
        ax.set_proj_type("ortho")
        ax.view_init(elev=elev, azim=azim)
        try:
            ax.set_box_aspect(
                (xlim[1] - xlim[0], ylim[1] - ylim[0], zlim[1] - zlim[0]), zoom=1.25
            )
        except TypeError:
            pass
        ax.set_axis_off()
        ax.set_title(title, fontsize=10.5, pad=2)

    fig = plt.figure(figsize=(15, 6.4), dpi=170)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Low-cost temple support — 1 printed clip + 1 die-cut 3 mm silicone pad per side",
        fontsize=13,
    )
    ax1 = fig.add_subplot(1, 2, 1, projection="3d")
    panel(
        ax1,
        {
            "DummyTemple_R": (0.0, 0.0, 0.0),
            "LowCostClip_R": (0.0, 0.0, 0.0),
            "LowCostPad_R": (0.0, 0.0, 0.0),
        },
        22, 135, f"snap-on assembly at {float(lc['fixed_preload_mm']):g} mm fixed preload",
    )
    ax2 = fig.add_subplot(1, 2, 2, projection="3d")
    panel(
        ax2,
        {
            "DummyTemple_R": (0.0, 0.0, 0.0),
            "LowCostClip_R": (4.3, 0.0, 1.0),
            "LowCostPad_R": (-3.8, 0.0, 0.0),
        },
        22, -42, "exploded: clip | pad (no screw, nut, carriage or clip)",
    )
    fig.tight_layout()
    out = ROOT / "renders" / "accessory_lowcost_preview.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=170, facecolor="white")
    plt.close(fig)
    print(f"preview: {out.relative_to(ROOT)}")


def head_contact_check(
    p: dict, sheet_thicknesses: tuple[float, ...] | None = None
) -> dict[str, dict] | None:
    """Ray-cast the same clip with several flat sheet thicknesses.

    The clip seat is held at the nominal design thickness.  Keeping that
    bracket and swapping only the sheet thickness is the cheapest way to
    shift the face: thinner sheet = less preload, thicker sheet = more.
    """
    try:
        from accessory.build_viewer_glb import (
            basis,
            centered_head,
            fit_glasses,
            head_stats,
        )
        from nosefree.build_viewer import GLASSES
    except Exception as exc:  # pragma: no cover
        print(f"reference-head check skipped: {exc}")
        return None
    entry = next((g for g in GLASSES if g[0] == "atelier_panto"), None)
    if entry is None:
        return None
    _slug, _name, filename, tweaks = entry
    hsize, hcenter, S = head_stats()
    head_mesh = centered_head(hcenter)
    fit = fit_glasses(ROOT / "assets" / "glasses" / filename, tweaks,
                      hsize, hcenter, head_mesh, S)
    lc = p["lowcost"]
    tt = float(p["temple_nominal"]["thickness_x_mm"])
    tw = float(p["temple_nominal"]["width_z_mm"])
    centre, e_s, e_t, normal = seat_frame(p)
    nominal_thickness = float(lc["pad_sheet_thickness_mm"])
    trials = sheet_thicknesses or (nominal_thickness,)
    L = float(p["silicone_pad"]["length_y_mm"])
    H = float(p["silicone_pad"]["height_z_mm"])
    front_mm = float(p["fitting_position"]["carrier_front_from_hinge_mm"])
    out: dict[str, dict] = {}
    for sheet_th in trials:
        face_centre = centre - normal * float(sheet_th)
        trial_out = {}
        for side, sgn, det in (("R", 1, fit["det_r"]), ("L", -1, fit["det_l"])):
            p_near, p_far, thick_mm, height_mm, _hinge_z = det
            sx = float(np.clip(thick_mm / tt, 0.85, 1.4))
            sz = float(np.clip(height_mm / tw, 0.9, 1.5))
            R = basis(p_near, p_far, sgn)
            shift_mm = (tw * sz - height_mm) / 2.0
            p0 = (p_near + R[:, 1] * ((front_mm - 28.0) / S)
                  - R[:, 2] * (shift_mm / S))
            pts = []
            for s in np.linspace(-L / 2.0 + 0.9, L / 2.0 - 0.9, 15):
                for t in np.linspace(-H / 2.0 + 0.9, H / 2.0 - 0.9, 9):
                    local_mm = face_centre + s * e_s + t * e_t
                    local = np.array([
                        sgn * local_mm[0] * sx, local_mm[1], local_mm[2] * sz
                    ])
                    pts.append(local @ R.T / S + p0)
            pts = np.asarray(pts)
            orig = np.column_stack([
                np.full(len(pts), sgn * 200.0), pts[:, 1], pts[:, 2]
            ])
            dirs = np.tile(np.array([-float(sgn), 0.0, 0.0]), (len(pts), 1))
            loc, idx, _tri = head_mesh.ray.intersects_location(
                orig, dirs, multiple_hits=True
            )
            head_x = np.full(len(pts), np.nan)
            if len(idx):
                signed = sgn * loc[:, 0]
                best = {}
                for hit_i, row in enumerate(idx):
                    if row not in best or signed[hit_i] > signed[best[row]]:
                        best[row] = hit_i
                for row, hit_i in best.items():
                    head_x[row] = loc[hit_i, 0]
            comp = (sgn * head_x - sgn * pts[:, 0]) * S
            comp = comp[np.isfinite(comp)]
            contact = float((comp > 0.3).mean()) if len(comp) else 0.0
            over = float((comp > 2.5).mean()) if len(comp) else 1.0
            med = float(np.median(comp)) if len(comp) else float("nan")
            trial_out[side] = {
                "compression_mm_min": round(float(comp.min()), 2) if len(comp) else None,
                "compression_mm_median": round(med, 2) if len(comp) else None,
                "compression_mm_max": round(float(comp.max()), 2) if len(comp) else None,
                "contact_fraction_gt_0.3mm": round(contact, 2),
                "overcompressed_fraction_gt_2.5mm": round(over, 2),
                "contact": bool(contact >= 0.9),
                "preload_ok": bool(
                    contact >= 0.9 and 0.35 <= med <= 2.2 and over <= 0.25
                ),
            }
        out[f"{float(sheet_th):g}mm"] = trial_out
    return out


def main() -> None:
    p = load_params()
    lc = p["lowcost"]
    tw = float(p["temple_nominal"]["width_z_mm"])
    tt = float(p["temple_nominal"]["thickness_x_mm"])
    sp = p["silicone_pad"]
    OUT.mkdir(parents=True, exist_ok=True)

    clip_r = build_clip(p)
    pad_r = build_pad(p)
    clip_l = mirror_x(clip_r)
    pad_l = mirror_x(pad_r)
    shapes = {
        "LowCostClip_R": clip_r,
        "LowCostClip_L": clip_l,
        "LowCostPad_R": pad_r,
        "LowCostPad_L": pad_l,
    }
    info = {name: export_part(shape, name) for name, shape in sorted(shapes.items())}

    # Intentional snap interference lives only in the overhanging lip bands.
    dummy = box(0.0, -30.0, 0.0, tt, 100.0, tw)
    grip = float(lc["lip_grip_z_mm"])
    fit_dummy = box(0.0, -30.0, grip, tt, 100.0, tw - 2.0 * grip)
    lip_overlap = inter_volume(clip_r, dummy)
    overlap_shape = clip_r.intersect(dummy)
    lip_zone = None
    for band_y0, band_y1 in lc["lip_bands_y_mm"]:
        for zone_z0, zone_z1 in ((tw - grip - 0.05, tw + 0.05),
                                 (-0.05, grip + 0.05)):
            zb = box(
                tt - 0.5, float(band_y0) - 0.05, zone_z0,
                0.52, float(band_y1) - float(band_y0) + 0.1, zone_z1 - zone_z0,
            )
            lip_zone = zb if lip_zone is None else lip_zone.fuse(zb).clean()
    overlap_outside_lip_zone = overlap_shape.cut(lip_zone).Volume()
    collisions = {
        "clip_x_fit_dummy_mm3": round(inter_volume(clip_r, fit_dummy), 5),
        "pad_x_fit_dummy_mm3": round(inter_volume(pad_r, fit_dummy), 5),
        "clip_x_pad_mm3": round(inter_volume(clip_r, pad_r), 5),
        "intentional_lip_x_nominal_temple_mm3": round(lip_overlap, 5),
        "temple_overlap_outside_lip_zone_mm3": round(
            float(overlap_outside_lip_zone), 5
        ),
    }

    centre, e_s, e_t, normal = seat_frame(p)
    thickness = float(lc["pad_sheet_thickness_mm"])
    preload = float(lc["fixed_preload_mm"])
    reach = float(sp["nominal_centre_reach_from_temple_face_mm"])
    pad_face_centre = centre - normal * thickness
    v5_face_x_at_preload = -(reach + preload)
    # For a tilted plane x = c - (yc-y)tan(w) ... the plane's X at (yc,zc)
    # is its signed distance to the YZ datum; true constant-normal thickness
    # lowers X slightly more than a constant-X shear by 1/cos(tilt).
    tilt_cos = math.sqrt(
        1.0 / (1.0 + math.tan(math.radians(float(sp["wedge_deg"]))) ** 2
               + math.tan(math.radians(float(sp["height_tilt_deg"]))) ** 2)
    )
    normal_shift_effect = thickness * (1.0 / tilt_cos - 1.0)

    clip_bb = clip_r.BoundingBox()
    pad_bb = pad_r.BoundingBox()
    # Contact bands and cantilever snap estimate (arm root at x=0).
    band_length = sum(float(b) - float(a) for a, b in lc["lip_bands_y_mm"])
    arm_t = float(lc["arm_thickness_z_mm"])
    arm_l = float(lc["lip_flat_x_mm"])
    strain = 3.0 * arm_t * grip / (2.0 * arm_l ** 2)
    arm_force = (
        PETG_MODULUS_MPA * band_length * arm_t ** 3 * grip
        / (4.0 * arm_l ** 3)
    )
    clip_volume = float(clip_r.Volume())
    pad_volume = float(pad_r.Volume())
    clip_mass = clip_volume * 1e-3 * PETG_DENSITY_G_CM3
    pad_mass = pad_volume * 1e-3 * SILICONE_DENSITY_G_CM3
    head_contacts = head_contact_check(p, (2.5, thickness, 3.5))
    nominal_contact_key = f"{thickness:g}mm"
    head_contact = head_contacts[nominal_contact_key] if head_contacts else None

    checks = {
        **collisions,
        "all_valid": all(v["is_valid"] and v["is_single_solid"] for v in info.values()),
        "all_stl_closed": all(
            v.get("stl_watertight") and v.get("stl_winding_consistent")
            for v in info.values()
        ),
        "parts_per_side": 2,
        "parts_per_pair": 4,
        "printed_parts_per_pair": 2,
        "die_cut_pads_per_pair": 2,
        "fasteners_per_pair": 0,
        "fixed_preload_mm": preload,
        "pad_sheet_thickness_mm": thickness,
        "pad_size_in_sheet_plane_mm": [sp["length_y_mm"], sp["height_z_mm"]],
        "pad_bonded_length_mm": float(p["pad_carriage"]["length_y_mm"]),
        "pad_free_tail_mm": round(
            float(sp["length_y_mm"]) - float(p["pad_carriage"]["length_y_mm"]), 3
        ),
        "pad_face_centre_x_from_temple_inner_mm": round(float(pad_face_centre[0]), 3),
        "pad_face_plane_equiv_v5_travel_mm": round(
            -float(pad_face_centre[0]) - reach, 3
        ),
        "v5_face_centre_x_at_display_preload_mm": round(v5_face_x_at_preload, 3),
        "constant_normal_vs_constant_x_thickness_mm": round(normal_shift_effect, 3),
        "pad_plane_angles_deg": [
            float(sp["wedge_deg"]), float(sp["height_tilt_deg"])
        ],
        "clip_length_mm": round(clip_bb.ylen, 3),
        "snap_lip_grip_per_side_mm": grip,
        "snap_lip_bands_total_length_per_arm_mm": round(band_length, 3),
        "estimated_snap_strain_fraction": round(strain, 4),
        "estimated_snap_force_pair_n": round(2.0 * arm_force, 2),
        "snap_fit_dummy_height_mm": round(tw - 2.0 * grip, 3),
        "outer_proud_of_temple_mm": round(clip_bb.xmax - tt, 3),
        "height_above_temple_top_mm": round(clip_bb.zmax - tw, 3),
        "clip_bbox_x_mm": [round(clip_bb.xmin, 3), round(clip_bb.xmax, 3)],
        "clip_bbox_z_mm": [round(clip_bb.zmin, 3), round(clip_bb.zmax, 3)],
        "pad_bbox_x_mm": [round(pad_bb.xmin, 3), round(pad_bb.xmax, 3)],
        "clip_volume_mm3_per_side": round(clip_volume, 2),
        "pad_volume_mm3_per_side": round(pad_volume, 2),
        "clip_volume_cm3_per_pair": round(2.0 * clip_volume * 1e-3, 4),
        "pad_volume_cm3_per_pair": round(2.0 * pad_volume * 1e-3, 4),
        "estimated_clip_mass_g_pair": round(2.0 * clip_mass, 2),
        "estimated_pad_mass_g_pair": round(2.0 * pad_mass, 2),
        "temple_nominal_mm": {"width_z": tw, "thickness_x": tt},
        "reference_head_contact": head_contact,
        "reference_head_contact_sheet_trials": head_contacts,
        "parts": info,
    }
    for key, value in collisions.items():
        if key == "intentional_lip_x_nominal_temple_mm3":
            assert 0.02 < value < 0.5, f"{key} = {value} mm3 outside expected snap preload"
        elif key == "temple_overlap_outside_lip_zone_mm3":
            assert value < 5e-3, f"{key} = {value} mm3 outside the snap-lip zones"
        else:
            assert value < 1e-4, f"{key} = {value} mm3 (unintended interference)"
    assert checks["all_valid"]
    assert checks["all_stl_closed"]
    assert strain < 0.025, f"snap-arm strain {strain:.3f} too high for PETG"
    assert abs(checks["pad_face_plane_equiv_v5_travel_mm"] - preload) < 0.12
    if head_contacts is not None:
        assert all(
            side_result["preload_ok"]
            for trial_result in head_contacts.values()
            for side_result in trial_result.values()
        ), head_contacts

    (OUT / "VALIDATION.json").write_text(
        json.dumps(checks, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    build_assemblies(p, clip_r, pad_r, clip_l, pad_l)
    render_preview(p)

    print("low-cost parts (R side; L is exact mirror):")
    for name in ("LowCostClip_R", "LowCostPad_R"):
        v = info[name]
        print(f"  {name:16s} size {v['size_mm']} mm  vol {v['volume_mm3']} mm3  "
              f"valid={v['is_valid']} single={v['is_single_solid']}")
    print(
        "checks:",
        {k: checks[k] for k in (
            "parts_per_pair", "fixed_preload_mm", "outer_proud_of_temple_mm",
            "height_above_temple_top_mm", "estimated_clip_mass_g_pair",
            "estimated_pad_mass_g_pair", "estimated_snap_force_pair_n",
            "intentional_lip_x_nominal_temple_mm3", "reference_head_contact",
        )},
    )
    print(f"wrote 4 parts (STEP+STL) to {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
