"""Generate the compact minimum-cost fixed-preload temple support accessory.

Design G2 (compact saddle + two silicone O-rings):

  * LowCostSeat - one universal printed seat/backing block per side.  Its
    inboard face is a 10 deg tilted pad seat; its outboard face bears directly
    on the temple inner face.  Two vertical tunnels through the block carry
    silicone O-rings that wrap around the temple.
  * LowCostPad  - one flat, die-cut 9 x 5 x 2 mm adhesive silicone sheet per
    side.  Bonding the front 6.5 mm to the tilted seat gives the same 10 deg
    longitudinal wedge face as v5, while the rear 2.5 mm remains a free
    flexible tail.
  * Two standard silicone O-rings per side (ID 4.0 x CS 1.0 mm nominal) pass
    through the seat tunnels and stretch around the temple.  They replace the
    old snap C-clip: the same printed seat fits different temple thicknesses
    and heights by changing the O-ring stretch, while two spaced rings resist
    rotation and sliding.  O-rings are standard purchased parts and are not
    printed here.

The seat and pad are top-to-bottom symmetric about the temple height mid-line,
so one physical part serves both sides by flipping it over.  The rigid seat is
only 6.5 mm long and 5 mm tall; the total accessory footprint including the
free pad tail is 9 mm, versus 20.5 mm for the previous C-clip.

Run:  .venv/bin/python accessory/generate_lowcost.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh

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
    yc = float(lc["pad_centre_local_y_mm"])
    zc = tw / 2.0
    wedge = math.radians(float(sp["wedge_deg"]))
    htilt = math.radians(float(lc.get("height_tilt_deg", 0.0)))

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
    centre, e_s, e_t, normal = seat_frame(p)
    length = float(lc["pad_length_y_mm"])
    height = float(lc["pad_height_z_mm"])
    thickness = float(lc["pad_sheet_thickness_mm"])
    corner_r = float(lc["pad_corner_radius_mm"])
    return rounded_tilted_plate(
        centre, e_s, e_t, normal,
        s_center=0.0, t_center=0.0,
        s_len=length, t_len=height,
        thickness=-thickness,
        corner_radius=corner_r,
        label="lowcost die-cut pad",
    )


def build_seat(p: dict) -> cq.Shape:
    """One-piece universal compact seat with two vertical band tunnels."""
    lc = p["lowcost"]
    centre, e_s, e_t, normal = seat_frame(p)
    pad_len = float(lc["pad_length_y_mm"])
    block_len = float(lc["seat_length_y_mm"])
    block_h = float(lc["seat_height_z_mm"])
    # The block starts at the pad front edge and ends at the bond boundary so
    # the rear 2.5 mm of silicone remains a genuinely unsupported tail.
    front_s = -pad_len / 2.0
    s_center = front_s + block_len / 2.0
    seat = rounded_tilted_plate(
        centre, e_s, e_t, normal,
        s_center=s_center, t_center=0.0,
        s_len=block_len, t_len=block_h,
        thickness=float(lc["seat_extrude_mm"]),
        corner_radius=float(lc["seat_corner_radius_mm"]),
        label="lowcost seat block",
    )
    # Keep only material between the tilted seat and the temple inner face x=0.
    seat = seat.intersect(box(-30.0, -30.0, -30.0, 30.0, 120.0, 120.0)).clean()
    if seat.Volume() <= 0.0 or seat.BoundingBox().xmax > 1e-3:
        raise RuntimeError("lowcost seat block was not cleanly trimmed at x=0")

    xs0, xs1 = [float(v) for v in lc["band_slot_x_mm"]]
    slot_w = float(lc["band_slot_width_y_mm"])
    y_lo = min(float(y) for y in lc["band_y_mm"]) - slot_w / 2.0
    y_hi = max(float(y) for y in lc["band_y_mm"]) + slot_w / 2.0
    if xs1 >= 0.0 or xs0 <= -3.5 or xs1 <= xs0:
        raise ValueError("invalid lowcost band slot X range")
    if y_lo <= 0.25 or y_hi >= block_len - 0.25:
        raise ValueError("lowcost band tunnels must leave at least 0.25 mm edge walls")
    cutter = None
    for y_mid in [float(y) for y in lc["band_y_mm"]]:
        slot = box(
            xs0, y_mid - slot_w / 2.0, -2.0,
            xs1 - xs0, slot_w, 12.0,
        )
        cutter = slot if cutter is None else cutter.fuse(slot).clean()
    slot_edge_r = float(lc.get("band_slot_edge_radius_mm", 0.0))
    seat = seat.cut(cutter).clean()
    if slot_edge_r > 0.0:
        # Round the slot mouth / tunnel edges so the silicone band is not cut
        # by a printed sharp corner.  Only edges near the two tunnels are picked.
        def near_slot(c) -> bool:
            if not (xs0 - 0.06 <= c.x <= xs1 + 0.06):
                return False
            return any(
                abs(c.y - float(y)) <= slot_w / 2.0 + 0.06
                for y in lc["band_y_mm"]
            )
        seat = fillet_try(seat, slot_edge_r, near_slot).clean()
    return seat


def flip_top_bottom(shape: cq.Shape, temple_width: float) -> cq.Shape:
    """Rotate 180 deg about the local Y axis at z=temple_width/2."""
    return shape.rotate(
        cq.Vector(0.0, 0.0, temple_width / 2.0),
        cq.Vector(0.0, 1.0, temple_width / 2.0),
        180.0,
    )


# ---------------------------------------------------------------------------
# Silicone O-ring path and tube geometry (shared with build_viewer_glb.py)
# ---------------------------------------------------------------------------

def band_path_points(
    p: dict,
    temple_thickness_mm: float | None = None,
    temple_height_mm: float | None = None,
    arc_steps: int = 6,
    line_step_mm: float = 0.8,
) -> np.ndarray:
    """Centreline of one O-ring in local XZ coordinates around seat + temple."""
    lc = p["lowcost"]
    if temple_thickness_mm is None:
        temple_thickness_mm = float(p["temple_nominal"]["thickness_x_mm"])
    if temple_height_mm is None:
        temple_height_mm = float(p["temple_nominal"]["width_z_mm"])
    xs0, xs1 = [float(v) for v in lc["band_slot_x_mm"]]
    r_cord = float(lc["band_cord_diameter_mm"]) / 2.0
    x0 = 0.5 * (xs0 + xs1)
    x1 = float(temple_thickness_mm) + r_cord
    block_h = float(lc["seat_height_z_mm"])
    tw = float(p["temple_nominal"]["width_z_mm"])
    zc = tw / 2.0
    block_z0 = zc - block_h / 2.0
    block_z1 = zc + block_h / 2.0
    temple_z0 = zc - float(temple_height_mm) / 2.0
    temple_z1 = zc + float(temple_height_mm) / 2.0
    z0 = min(block_z0, temple_z0) - r_cord
    z1 = max(block_z1, temple_z1) + r_cord
    if x1 <= x0 + 0.2 or z1 <= z0 + 0.2:
        raise ValueError("invalid band loop extents")
    corner_r = float(lc.get("band_path_corner_radius_mm", 1.0))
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

    # CCW closed loop: bottom edge -> BR arc -> right -> TR -> top -> TL -> left -> BL.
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
    lc = p["lowcost"]
    oid = float(lc["band_recommended_id_mm"] if o_ring_id_mm is None else o_ring_id_mm)
    cs = float(lc["band_cord_diameter_mm"] if cord_mm is None else cord_mm)
    return math.pi * (oid + cs)


def band_tube_mesh(
    p: dict,
    y_center: float,
    temple_thickness_mm: float | None = None,
    temple_height_mm: float | None = None,
    sides: int = 10,
) -> trimesh.Trimesh:
    """Local-space mesh of one O-ring (circular cross-section around path)."""
    lc = p["lowcost"]
    r = float(lc["band_cord_diameter_mm"]) / 2.0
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


def export_part(shape: cq.Shape, stem: str) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    for ext, etype in (("step", cq.exporters.ExportTypes.STEP),
                       ("stl", cq.exporters.ExportTypes.STL)):
        path = OUT / f"{stem}.{ext}"
        if ext == "stl":
            cq.exporters.export(
                shape, str(path), etype, tolerance=0.035, angularTolerance=0.12
            )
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
        mesh = trimesh.load(str(OUT / f"{stem}.stl"), force="mesh", process=True)
        out["stl_watertight"] = bool(mesh.is_watertight)
        out["stl_winding_consistent"] = bool(mesh.is_winding_consistent)
        out["stl_volume_mm3"] = round(float(mesh.volume), 2)
    return out


def build_assemblies(p: dict, seat: cq.Shape, pad_r: cq.Shape) -> None:
    tt = float(p["temple_nominal"]["thickness_x_mm"])
    tw = float(p["temple_nominal"]["width_z_mm"])
    lc = p["lowcost"]
    dy = float(lc["seat_front_from_hinge_mm"])
    half_head = 76.0
    colors = {
        "seat": cq.Color(0.11, 0.11, 0.12),
        "pad": cq.Color(0.97, 0.96, 0.94),
        "temple": cq.Color(0.74, 0.73, 0.70),
    }
    seat_l = flip_top_bottom(seat, tw)
    pad_l = flip_top_bottom(pad_r, tw)

    def add_pair(with_dummy: bool) -> cq.Assembly:
        asm = cq.Assembly()
        for side, sgn, side_seat, side_pad in (
            ("R", 1, seat, pad_r), ("L", -1, seat_l, pad_l)
        ):
            dx = sgn * half_head
            asm.add(located(side_seat, dx, dy, 8.0), name=f"LowCostSeat_{side}",
                    color=colors["seat"])
            asm.add(located(side_pad, dx, dy, 8.0), name=f"LowCostPad_{side}",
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
    """Render the compact low-cost preview sheet (VTK studio style, mpl fallback)."""
    try:
        import shutil
        import tempfile
        import vtk
        from PIL import Image, ImageDraw, ImageFilter, ImageFont
    except Exception as exc:  # pragma: no cover
        print(f"studio preview unavailable ({exc}); using matplotlib fallback")
        render_preview_mpl(p)
        return

    from accessory.generate import styling_palette, styling_pbr

    lc = p["lowcost"]
    tt = float(p["temple_nominal"]["thickness_x_mm"])
    tw = float(p["temple_nominal"]["width_z_mm"])
    preload = float(lc["fixed_preload_mm"])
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

    band_tmp = Path(tempfile.mkdtemp(prefix="lc_bands_"))
    part_kinds = {"LowCostSeat": "carrier", "LowCostPad": "pad"}
    part_files = {stem: str(OUT / f"{stem}.stl") for stem in part_kinds}
    band_rows = []
    for bi, y_mid in enumerate(lc["band_y_mm"], start=1):
        stem = f"LowCostBand{bi}"
        part_kinds[stem] = "band"
        band_rows.append(stem)
        mesh = band_tube_mesh(p, float(y_mid))
        band_path = band_tmp / f"{stem}.stl"
        mesh.export(str(band_path))
        part_files[stem] = str(band_path)
    mesh_verts = {
        stem: np.asarray(trimesh.load(part_files[stem], force="mesh").vertices, float)
        for stem in part_kinds
    }
    dummy_verts = np.asarray(
        trimesh.creation.box(extents=[tt, 18.0, tw]).vertices, float
    ) + np.array([tt / 2.0, 3.25, tw / 2.0])

    def render_view(items, azim, elev, width, height, tmpdir, name, margin=1.16):
        ren = vtk.vtkRenderer()
        ren.SetBackground(*CARD_BG)
        ren.AutomaticLightCreationOff()
        rw = vtk.vtkRenderWindow()
        rw.SetOffScreenRendering(1)
        rw.SetMultiSamples(4)
        rw.SetSize(width, height)
        rw.AddRenderer(ren)

        all_pts = []
        for stem, shift in items:
            sx, sy, sz = shift
            if stem == "DummyTemple_R":
                cube = vtk.vtkCubeSource()
                cube.SetXLength(tt)
                cube.SetYLength(18.0)
                cube.SetZLength(tw)
                cube.SetCenter(tt / 2.0 + sx, 3.25 + sy, tw / 2.0 + sz)
                cube.Update()
                mapper = vtk.vtkPolyDataMapper()
                mapper.SetInputConnection(cube.GetOutputPort())
                actor = vtk.vtkActor()
                actor.SetMapper(mapper)
                prop = actor.GetProperty()
                prop.SetColor(*pal["temple"])
                prop.SetInterpolationToPhong()
                prop.SetAmbient(0.24)
                prop.SetDiffuse(0.72)
                prop.SetSpecular(0.06)
                prop.SetSpecularPower(20)
                all_pts.append(dummy_verts + np.array(shift, float))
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
                actor.SetPosition(sx, sy, sz)
                prop = actor.GetProperty()
                mat = pbr[kind]
                prop.SetColor(*pal[kind])
                prop.SetInterpolationToPhong()
                prop.SetAmbient(0.2)
                prop.SetDiffuse(0.86)
                prop.SetSpecular(0.12 + 0.5 * mat["metallic"])
                prop.SetSpecularPower(18.0 + 55.0 * (1.0 - mat["roughness"]))
                prop.SetSpecularColor(1.0, 0.99, 0.97)
                all_pts.append(mesh_verts[stem] + np.array(shift, float))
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

    assembled = (
        [("DummyTemple_R", (0.0, 0.0, 0.0)),
         ("LowCostSeat", (0.0, 0.0, 0.0)),
         ("LowCostPad", (0.0, 0.0, 0.0))]
        + [(s, (0.0, 0.0, 0.0)) for s in band_rows]
    )
    outer_only = (
        [("LowCostSeat", (0.0, 0.0, 0.0)),
         ("LowCostPad", (0.0, 0.0, 0.0))]
        + [(s, (0.0, 0.0, 0.0)) for s in band_rows]
    )
    exploded = (
        [("LowCostPad", (-4.2, 0.0, 0.0)),
         ("LowCostSeat", (0.0, 0.0, 0.0))]
        + [(s, (2.2, 0.0, 0.0)) for s in band_rows]
    )
    panels = [
        ("01", "贴肤侧装配", f"SKIN SIDE  ·  DUAL O-RINGS + {preload:g} mm FIXED",
         assembled, 127.0, 22.0, 1.15),
        ("02", "外侧装配", "OUTER SIDE  ·  UNIVERSAL SEAT (NO TEMPLE)",
         outer_only, -49.0, 20.0, 1.18),
        ("03", "拆解示意", "EXPLODED VIEW  ·  PAD | SEAT | O-RINGS",
         exploded, 126.0, 22.0, 1.15),
    ]

    canvas = Image.new("RGBA", (W, H), PAPER + (255,))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    margin_x, gap = 76, 30
    card_w = (W - 2 * margin_x - 2 * gap) // 3
    card_top, card_h = 168, 784
    cards_x = [margin_x + i * (card_w + gap) for i in range(3)]
    for cx in cards_x:
        sdraw.rounded_rectangle(
            (cx + 2, card_top + 12, cx + card_w - 2, card_top + card_h + 12),
            radius=28, fill=(72, 54, 36, 46))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    canvas = Image.alpha_composite(canvas, shadow)
    draw = ImageDraw.Draw(canvas)

    draw.rounded_rectangle((74, 52, 82, 128), radius=4, fill=ACCENT + (255,))
    f_title = load_font(font_cn_b, 46)
    f_ver = load_font(font_en_heavy, 28)
    f_sub = load_font(font_cn, 21)
    draw.text((102, 42), "紧凑最低成本支撑配件", font=f_title, fill=INK)
    tbox = draw.textbbox((102, 42), "紧凑最低成本支撑配件", font=f_title)
    draw.text((tbox[2] + 16, 57), "lowcost", font=f_ver, fill=ACCENT)
    draw.text(
        (104, 106),
        "单件 6.5 mm 通用 FDM 底座（左右翻面共用）· 9×5×2 mm 背胶硅胶片 · 双标准 O 形圈适配厚 1.5–4.5 / 高 3.5–6.5 mm",
        font=f_sub, fill=MUTED,
    )

    f_pill = load_font(font_cn_b, 19)
    pill_text = f"固定预紧  {preload:.2f} mm · 3 SKU"
    pb = draw.textbbox((0, 0), pill_text, font=f_pill)
    pw, ph = pb[2] - pb[0], pb[3] - pb[1]
    px1 = W - 76
    px0 = px1 - pw - 48
    py0, py1 = 64, 112
    draw.rounded_rectangle(
        (px0, py0, px1, py1), radius=24,
        fill=(235, 235, 232, 255), outline=(214, 214, 210, 255), width=2)
    draw.text((px0 + 24, py0 + (py1 - py0 - ph) // 2 - pb[1]), pill_text,
              font=f_pill, fill=(56, 56, 58))

    f_num = load_font(font_en_heavy, 19)
    f_card_cn = load_font(font_cn_b, 27)
    f_card_en = load_font(font_en, 12)
    with tempfile.TemporaryDirectory() as tmpdir:
        view_w, view_h = card_w - 36, 656
        for idx, (num, title_cn, title_en, items, azim, elev, margin) in enumerate(panels):
            cx = cards_x[idx]
            draw.rounded_rectangle(
                (cx, card_top, cx + card_w, card_top + card_h),
                radius=28, fill=CARD + (255,), outline=BORDER + (255,), width=2)
            draw.text((cx + 30, card_top + 22), num, font=f_num, fill=ACCENT)
            draw.text((cx + 74, card_top + 17), title_cn, font=f_card_cn, fill=INK)
            draw.text((cx + 31, card_top + 61), title_en, font=f_card_en, fill=MUTED)
            view = render_view(items, azim, elev, view_w * 2, view_h * 2,
                               tmpdir, f"lc_{idx}", margin=margin)
            view = view.resize((view_w, view_h), Image.Resampling.LANCZOS)
            canvas.paste(view, (cx + 18, card_top + 90))

    f_leg = load_font(font_cn, 19)
    legend = [
        ("carrier", "通用底座 LowCostSeat ×2"),
        ("pad", "平板硅胶垫 LowCostPad ×2"),
        ("band", "硅胶 O 形圈 ID 4.0×CS 1.0 ×4"),
    ]
    lx, ly = 82, 1009
    for key, label in legend:
        rgb = tuple(int(round(v * 255)) for v in pal[key])
        draw.rounded_rectangle(
            (lx, ly, lx + 24, ly + 24), radius=7,
            fill=rgb + (255,), outline=(110, 110, 112, 130), width=1)
        draw.text((lx + 36, ly - 1), label, font=f_leg, fill=INK)
        lb = draw.textbbox((lx + 36, ly - 1), label, font=f_leg)
        lx = lb[2] + 38

    f_spec = load_font(font_cn, 18)
    spec = "整副约 0.44 g · 底座约 7.0×5.0×3.5 mm · 前 6.5 mm 粘接 / 后 2.5 mm 自由软尾"
    sb = draw.textbbox((0, 0), spec, font=f_spec)
    draw.text((W - 78 - (sb[2] - sb[0]), ly + 2), spec, font=f_spec, fill=MUTED)

    f_note = load_font(font_cn, 15)
    draw.text(
        (82, 1056),
        "无螺杆、螺母、滑移垫座或保持夹；倾斜座面自带 10° 纵向楔角，贴平板硅胶片即可成楔面，绕自身长轴翻转 180° 左右通用。",
        font=f_note, fill=(132, 132, 134),
    )

    out = ROOT / "renders" / "accessory_lowcost_preview.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out, optimize=True)
    shutil.rmtree(band_tmp, ignore_errors=True)
    print(f"preview: {out.relative_to(ROOT)}")


def render_preview_mpl(p: dict) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    except Exception as exc:  # pragma: no cover
        print(f"preview skipped: {exc}")
        return

    lc = p["lowcost"]
    tt = float(p["temple_nominal"]["thickness_x_mm"])
    tw = float(p["temple_nominal"]["width_z_mm"])
    light = np.array([-0.35, -0.75, 0.62])
    light /= np.linalg.norm(light)
    colors = {
        "LowCostSeat": (0.12, 0.12, 0.13),
        "LowCostPad": (0.95, 0.93, 0.88),
        "LowCostBand": (0.25, 0.25, 0.27),
        "DummyTemple_R": (0.47, 0.51, 0.55),
    }

    def panel(ax, offsets, elev, azim, title):
        all_v = []
        for stem, offset in offsets.items():
            if stem == "DummyTemple_R":
                tm = trimesh.creation.box(extents=[tt, 27.0, tw])
                v = np.asarray(tm.vertices, float) + np.array([tt / 2.0, 7.0, tw / 2.0])
                f = np.asarray(tm.faces)
            elif stem == "LowCostBand":
                parts = []
                for idx, y_mid in enumerate(lc["band_y_mm"]):
                    m = band_tube_mesh(p, float(y_mid))
                    v = np.asarray(m.vertices, float) + np.asarray(offset, float)
                    faces = trimesh.Trimesh(vertices=v, faces=np.asarray(m.faces),
                                            process=False)
                    n = np.asarray(faces.face_normals)
                    lam = 0.42 + 0.58 * np.abs(n @ light)
                    col = np.empty((len(n), 4))
                    col[:, :3] = np.asarray(colors[stem]) * lam[:, None]
                    col[:, 3] = 1.0
                    poly = Poly3DCollection(v[np.asarray(m.faces)], facecolors=col,
                                            edgecolors="none")
                    poly.set_zsort("average")
                    ax.add_collection3d(poly)
                    all_v.append(v)
                continue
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
            col[:, 3] = 0.28 if stem == "DummyTemple_R" else 1.0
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
                (xlim[1] - xlim[0], ylim[1] - ylim[0], zlim[1] - zlim[0]), zoom=1.35
            )
        except TypeError:
            pass
        ax.set_axis_off()
        ax.set_title(title, fontsize=10.5, pad=2)

    fig = plt.figure(figsize=(15, 6.4), dpi=170)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "Compact low-cost support — one 6.5 mm universal seat + 9x5x2 mm pad + two silicone O-rings",
        fontsize=13,
    )
    ax1 = fig.add_subplot(1, 2, 1, projection="3d")
    panel(
        ax1,
        {
            "DummyTemple_R": (0.0, 0.0, 0.0),
            "LowCostSeat": (0.0, 0.0, 0.0),
            "LowCostPad": (0.0, 0.0, 0.0),
            "LowCostBand": (0.0, 0.0, 0.0),
        },
        22, 135, f"O-ring clamped assembly at {float(lc['fixed_preload_mm']):g} mm fixed preload",
    )
    ax2 = fig.add_subplot(1, 2, 2, projection="3d")
    panel(
        ax2,
        {
            "LowCostSeat": (0.0, 0.0, 0.0),
            "LowCostPad": (-3.4, 0.0, 0.0),
            "LowCostBand": (0.0, 0.0, 0.0),
        },
        22, -42, "exploded: pad + seat + two O-rings (no temple shown)",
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
    """Ray-cast the same fixed seat with several flat sheet thicknesses."""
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
    entry = next((g for g in GLASSES if g[0] == "k24m_9704"), None) or (
        GLASSES[0] if GLASSES else None
    )
    if entry is None:
        return None
    slug, _name, filename, tweaks = entry
    hsize, hcenter, S = head_stats()
    head_mesh = centered_head(hcenter)
    fit = fit_glasses(ROOT / "assets" / "glasses" / filename, tweaks,
                      hsize, hcenter, head_mesh, S)
    lc = p["lowcost"]
    sp = p["silicone_pad"]
    tt = float(p["temple_nominal"]["thickness_x_mm"])
    tw = float(p["temple_nominal"]["width_z_mm"])
    centre, e_s, e_t, normal = seat_frame(p)
    nominal_thickness = float(lc["pad_sheet_thickness_mm"])
    trials = sheet_thicknesses or (nominal_thickness,)
    L = float(lc["pad_length_y_mm"])
    H = float(lc["pad_height_z_mm"])
    front_mm = float(lc["seat_front_from_hinge_mm"])
    pad_yc = float(lc["pad_centre_local_y_mm"])
    out: dict[str, dict] = {}
    for sheet_th in trials:
        face_centre = centre - normal * float(sheet_th)
        trial_out = {}
        for side, sgn, det in (("R", 1, fit["det_r"]), ("L", -1, fit["det_l"])):
            p_near, p_far, thick_mm, height_mm, _hinge_z = det
            sx = float(np.clip(thick_mm / tt, 0.85, 1.4))
            sz = float(np.clip(height_mm / tw, 0.9, 1.5))
            R = basis(p_near, p_far, sgn)
            # The lowcost seat's local origin is 63.5 mm behind the hinge;
            # convert into the same near/far station basis as the v5 builder.
            from accessory.build_viewer_glb import NEAR_OFFSET_MM
            shift_mm = (tw * sz - height_mm) / 2.0
            p0 = (p_near + R[:, 1] * ((front_mm - NEAR_OFFSET_MM) / S)
                  - R[:, 2] * (shift_mm / S))
            # Lowcost pad centre is at local y = pad_yc, not v5 y=14.
            pts = []
            for s in np.linspace(-L / 2.0 + 0.8, L / 2.0 - 0.8, 15):
                for t in np.linspace(-H / 2.0 + 0.75, H / 2.0 - 0.75, 9):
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
                    contact >= 0.9 and 0.2 <= med <= 2.2 and over <= 0.25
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

    seat = build_seat(p)
    pad_r = build_pad(p)
    shapes = {
        "LowCostSeat": seat,
        "LowCostPad": pad_r,
    }
    info = {name: export_part(shape, name) for name, shape in sorted(shapes.items())}
    seat_flip_error = abs(
        seat.Volume() - inter_volume(mirror_x(seat), flip_top_bottom(seat, tw))
    )
    pad_flip_error = abs(
        pad_r.Volume() - inter_volume(mirror_x(pad_r), flip_top_bottom(pad_r, tw))
    )

    # Backing plate / pad / temple interference at nominal temple size.
    dummy = box(0.0, -30.0, 0.0, tt, 100.0, tw)
    collisions = {
        "seat_x_nominal_temple_mm3": round(inter_volume(seat, dummy), 6),
        "pad_x_nominal_temple_mm3": round(inter_volume(pad_r, dummy), 6),
        "seat_x_pad_mm3": round(inter_volume(seat, pad_r), 6),
    }

    centre, e_s, e_t, normal = seat_frame(p)
    thickness = float(lc["pad_sheet_thickness_mm"])
    preload = float(lc["fixed_preload_mm"])
    reach = float(sp["nominal_centre_reach_from_temple_face_mm"])
    pad_face_centre = centre - normal * thickness
    v5_face_x_at_preload = -(reach + preload)
    plane_wedge_deg = float(sp["wedge_deg"])
    plane_height_tilt_deg = float(lc.get("height_tilt_deg", 0.0))
    tilt_cos = math.sqrt(
        1.0 / (1.0 + math.tan(math.radians(plane_wedge_deg)) ** 2
               + math.tan(math.radians(plane_height_tilt_deg)) ** 2)
    )
    normal_shift_effect = thickness * (1.0 / tilt_cos - 1.0)

    seat_bb = seat.BoundingBox()
    pad_bb = pad_r.BoundingBox()
    seat_volume = float(seat.Volume())
    pad_volume = float(pad_r.Volume())
    seat_mass = seat_volume * 1e-3 * PETG_DENSITY_G_CM3
    pad_mass = pad_volume * 1e-3 * SILICONE_DENSITY_G_CM3

    # Nominal O-ring stretch & range across representative temple sizes.
    natural_len = band_natural_centerline_length(p)
    nominal_path_len = band_path_length(p)
    nominal_stretch = nominal_path_len / natural_len
    band_trials = {}
    for t_mm, h_mm in ((1.5, 3.5), (2.0, 4.0), (2.5, 4.5), (3.0, 5.0),
                       (3.5, 5.5), (4.0, 6.0), (4.5, 6.5)):
        path_len = band_path_length(p, t_mm, h_mm)
        band_trials[f"{t_mm:g}x{h_mm:g}mm"] = {
            "path_length_mm": round(path_len, 2),
            "stretch_ratio": round(path_len / natural_len, 3),
            "stretch_percent": round((path_len / natural_len - 1.0) * 100.0, 1),
        }
    slot_x0, slot_x1 = [float(v) for v in lc["band_slot_x_mm"]]
    slot_w = float(lc["band_slot_width_y_mm"])
    cord = float(lc["band_cord_diameter_mm"])
    path_center_x = float(band_path_points(p)[:, 0].min())
    band_checks = {
        "band_count_per_side": int(lc["band_count"]),
        "o_ring_nominal_size": lc["band_o_ring_size"],
        "o_ring_id_mm": float(lc["band_recommended_id_mm"]),
        "o_ring_cord_mm": cord,
        "o_ring_natural_centerline_mm": round(natural_len, 2),
        "nominal_path_length_mm": round(nominal_path_len, 2),
        "nominal_stretch_percent": round((nominal_stretch - 1.0) * 100.0, 1),
        "slot_clearance_x_center_to_wall_mm": [
            round(path_center_x - slot_x0, 3),
            round(slot_x1 - path_center_x, 3),
        ],
        "slot_width_vs_cord_clearance_mm": round(slot_w - cord, 3),
        "temple_size_stretch_trials": band_trials,
        "o_ring_volume_mm3_each": round(
            2.0 * math.pi ** 2
            * (float(lc["band_recommended_id_mm"]) / 2.0 + cord / 2.0)
            * (cord / 2.0) ** 2, 2
        ),
    }
    band_mass = (
        2.0 * int(lc["band_count"]) * band_checks["o_ring_volume_mm3_each"]
        * 1e-3 * SILICONE_DENSITY_G_CM3
    )

    head_contacts = head_contact_check(p, (1.75, thickness, 2.25))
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
        "standard_o_rings_per_pair": 4,
        "unique_skus_per_pair": 3,
        "printed_skus_per_pair": 1,
        "pad_skus_per_pair": 1,
        "o_ring_skus_per_pair": 1,
        "fasteners_per_pair": 0,
        "left_right_universal_by_flip": True,
        "seat_flip_vs_mirror_diff_mm3": round(seat_flip_error, 8),
        "pad_flip_vs_mirror_diff_mm3": round(pad_flip_error, 8),
        "fixed_preload_mm": preload,
        "pad_sheet_thickness_mm": thickness,
        "pad_size_in_sheet_plane_mm": [
            float(lc["pad_length_y_mm"]), float(lc["pad_height_z_mm"])
        ],
        "pad_bonded_length_mm": float(lc["bonded_length_y_mm"]),
        "pad_free_tail_mm": round(
            float(lc["pad_length_y_mm"]) - float(lc["bonded_length_y_mm"]), 3
        ),
        "pad_centre_from_hinge_mm": float(p["fitting_position"]["pad_centre_from_hinge_mm"]),
        "seat_front_from_hinge_mm": float(lc["seat_front_from_hinge_mm"]),
        "pad_face_centre_x_from_temple_inner_mm": round(float(pad_face_centre[0]), 3),
        "pad_face_plane_equiv_v5_travel_mm": round(
            -float(pad_face_centre[0]) - reach, 3
        ),
        "v5_face_centre_x_at_display_preload_mm": round(v5_face_x_at_preload, 3),
        "constant_normal_vs_constant_x_thickness_mm": round(normal_shift_effect, 3),
        "pad_plane_angles_deg": [plane_wedge_deg, plane_height_tilt_deg],
        "seat_length_mm": round(seat_bb.ylen, 3),
        "seat_height_mm": round(seat_bb.zlen, 3),
        "seat_outer_x_max_mm": round(seat_bb.xmax, 3),
        "seat_bbox_x_mm": [round(seat_bb.xmin, 3), round(seat_bb.xmax, 3)],
        "seat_bbox_z_mm": [round(seat_bb.zmin, 3), round(seat_bb.zmax, 3)],
        "pad_bbox_x_mm": [round(pad_bb.xmin, 3), round(pad_bb.xmax, 3)],
        "seat_volume_mm3_per_side": round(seat_volume, 2),
        "pad_volume_mm3_per_side": round(pad_volume, 2),
        "seat_volume_cm3_per_pair": round(2.0 * seat_volume * 1e-3, 4),
        "pad_volume_cm3_per_pair": round(2.0 * pad_volume * 1e-3, 4),
        "estimated_seat_mass_g_pair": round(2.0 * seat_mass, 2),
        "estimated_pad_mass_g_pair": round(2.0 * pad_mass, 2),
        "estimated_o_ring_mass_g_pair": round(band_mass, 3),
        "estimated_total_mass_g_pair": round(
            2.0 * seat_mass + 2.0 * pad_mass + band_mass, 2
        ),
        "temple_nominal_mm": {"width_z": tw, "thickness_x": tt},
        "band_checks": band_checks,
        "reference_head_contact": head_contact,
        "reference_head_contact_sheet_trials": head_contacts,
        "parts": info,
    }
    for key, value in collisions.items():
        assert value < 1e-4, f"{key} = {value} mm3 (unintended interference)"
    assert checks["all_valid"]
    assert checks["all_stl_closed"]
    assert seat_flip_error < 1e-3, f"seat is not L/R universal by flip: {seat_flip_error}"
    assert pad_flip_error < 1e-3, f"pad is not L/R universal by flip: {pad_flip_error}"
    assert abs(checks["pad_face_plane_equiv_v5_travel_mm"] - preload) < 0.12
    assert band_checks["slot_width_vs_cord_clearance_mm"] >= 0.15
    assert 0.05 <= nominal_stretch - 1.0 <= 0.55, nominal_stretch
    if head_contacts is not None:
        assert all(
            side_result["contact"]
            for trial_result in head_contacts.values()
            for side_result in trial_result.values()
        ), head_contacts

    (OUT / "VALIDATION.json").write_text(
        json.dumps(checks, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    build_assemblies(p, seat, pad_r)
    render_preview(p)

    print("compact low-cost universal parts (each used twice, flipped for L/R):")
    for name in ("LowCostSeat", "LowCostPad"):
        v = info[name]
        print(f"  {name:16s} size {v['size_mm']} mm  vol {v['volume_mm3']} mm3  "
              f"valid={v['is_valid']} single={v['is_single_solid']}")
    print(
        "checks:",
        {k: checks[k] for k in (
            "parts_per_pair", "unique_skus_per_pair", "fixed_preload_mm",
            "seat_length_mm", "seat_height_mm", "pad_size_in_sheet_plane_mm",
            "estimated_total_mass_g_pair", "nominal_stretch_percent",
            "reference_head_contact",
        ) if k in checks} | {
            "nominal_stretch_percent": band_checks["nominal_stretch_percent"]
        },
    )
    print(f"wrote 2 unique parts (STEP+STL, plus L/R assemblies) to {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
