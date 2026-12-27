"""Procedurally draw the Atelier Panto glasses frame.

The frame is authored completely from code: a tapered panto rim with a
keyhole bridge, upswept end pieces, slim temples, transparent lenses, and
brushed-gold hinge barrels and rivets.  Units in this file are raw model
units (1.0 = 100 mm at the viewer's fitted 142.3 mm frame width).

Output:
    assets/glasses/atelier_panto.glb

Run:
    .venv/bin/python glasses/generate_atelier_panto.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh
from scipy.interpolate import PchipInterpolator
from trimesh.visual import TextureVisuals
from trimesh.visual.material import PBRMaterial

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "glasses" / "atelier_panto.glb"

# Overall frame layout (raw units; the viewer scales total width to 142.3 mm).
HALF_W = 0.7115
BRIDGE_GAP_HALF = 0.104
RIM_T = 0.038
LENS_W = 0.464
LENS_H = 0.388
LENS_CX = BRIDGE_GAP_HALF + RIM_T + LENS_W / 2.0
LENS_CY = 0.002
FRAME_HALF_DEPTH = 0.0215
MODEL_FRONT_Z = 0.022

# Temple section and placement.
TEMPLE_THICK = 0.030
TEMPLE_HEIGHT = 0.050
TEMPLE_X_OUTER = 0.695
TEMPLE_X_STRAIGHT = 0.6505
TEMPLE_Y_STRAIGHT = 0.176
TEMPLE_FRONT_DEPTH_MM = 3.5
TEMPLE_TIP_DEPTH_MM = 125.0


def panto_curve(
    a: float,
    b: float,
    cx: float,
    cy: float,
    n: int = 160,
    taper: float = 0.085,
) -> np.ndarray:
    """Closed tapered panto outline, counter-clockwise in XY."""
    theta = np.linspace(0.0, 2.0 * np.pi, n, endpoint=False)
    c = np.cos(theta)
    s = np.sin(theta)
    exponent = 2.04 + 0.09 * s
    sx = np.sign(c) * np.abs(c) ** (2.0 / exponent)
    sy = np.sign(s) * np.abs(s) ** (2.0 / exponent)
    width_scale = 1.0 - taper * np.maximum(0.0, -s) ** 1.5
    return np.column_stack((cx + a * sx * width_scale, cy + b * sy))


def outward_normals(points: np.ndarray) -> np.ndarray:
    """Outward 2D normals for a counter-clockwise closed curve."""
    tangent = np.roll(points, -1, axis=0) - np.roll(points, 1, axis=0)
    normals = np.column_stack((tangent[:, 1], -tangent[:, 0]))
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    return normals / np.maximum(lengths, 1e-12)


def set_pbr(mesh: trimesh.Trimesh, material: PBRMaterial) -> trimesh.Trimesh:
    mesh.visual = TextureVisuals(
        uv=np.zeros((len(mesh.vertices), 2), dtype=float),
        material=material,
    )
    return mesh


def ensure_outward(mesh: trimesh.Trimesh, *, crisp: bool = False) -> trimesh.Trimesh:
    mesh = mesh.copy()
    if mesh.is_watertight and mesh.volume < 0:
        mesh.invert()
    if crisp:
        mesh.unmerge_vertices()
    return mesh


def sweep_rim(side: int, curve_n: int = 160, profile_n: int = 18) -> trimesh.Trimesh:
    """Sweep a softly squared acetate section around one lens opening."""
    theta = np.linspace(0.0, 2.0 * np.pi, curve_n, endpoint=False)
    lens_edge = panto_curve(LENS_W / 2.0, LENS_H / 2.0, LENS_CX, LENS_CY, curve_n)
    normals = outward_normals(lens_edge)
    thickness = RIM_T + 0.0035 * np.sin(theta)
    mid = lens_edge + normals * (thickness[:, None] * 0.5)

    phi = np.linspace(0.0, 2.0 * np.pi, profile_n, endpoint=False)
    cp = np.cos(phi)
    sp = np.sin(phi)
    exponent = 4.2
    pu = np.sign(cp) * np.abs(cp) ** (2.0 / exponent)
    pv = np.sign(sp) * np.abs(sp) ** (2.0 / exponent)

    vertices = []
    for i in range(curve_n):
        radial = pu * (thickness[i] * 0.5)
        z = pv * FRAME_HALF_DEPTH
        x = mid[i, 0] + normals[i, 0] * radial
        y = mid[i, 1] + normals[i, 1] * radial
        vertices.append(np.column_stack((x, y, z)))
    vertices = np.vstack(vertices)

    faces = []
    for i in range(curve_n):
        ni = (i + 1) % curve_n
        for j in range(profile_n):
            nj = (j + 1) % profile_n
            a = i * profile_n + j
            b = ni * profile_n + j
            c = ni * profile_n + nj
            d = i * profile_n + nj
            faces.append((a, b, c))
            faces.append((a, c, d))
    mesh = trimesh.Trimesh(vertices=vertices, faces=np.asarray(faces), process=True)
    if side < 0:
        mesh.apply_scale((-1.0, 1.0, 1.0))
    return ensure_outward(mesh)


def build_bridge(
    xs: np.ndarray,
    tops: np.ndarray,
    bottoms: np.ndarray,
    z0: float,
    z1: float,
) -> trimesh.Trimesh:
    """Bridge extrusion with smooth top/bottom strips and crisp edges."""
    n = len(xs)
    groups = []

    def add_grid(points: np.ndarray) -> tuple[int, int]:
        offset = sum(len(g) for g in groups)
        groups.append(np.asarray(points, dtype=float))
        return offset, len(points)

    front_top = np.column_stack((xs, tops, np.full(n, z1)))
    front_bottom = np.column_stack((xs, bottoms, np.full(n, z1)))
    back_top = np.column_stack((xs, tops, np.full(n, z0)))
    back_bottom = np.column_stack((xs, bottoms, np.full(n, z0)))
    strip_top_back = np.column_stack((xs, tops, np.full(n, z0)))
    strip_top_front = np.column_stack((xs, tops, np.full(n, z1)))
    strip_bottom_back = np.column_stack((xs, bottoms, np.full(n, z0)))
    strip_bottom_front = np.column_stack((xs, bottoms, np.full(n, z1)))
    left_cap = np.array(
        [
            [xs[0], tops[0], z0],
            [xs[0], bottoms[0], z0],
            [xs[0], tops[0], z1],
            [xs[0], bottoms[0], z1],
        ]
    )
    right_cap = np.array(
        [
            [xs[-1], tops[-1], z0],
            [xs[-1], tops[-1], z1],
            [xs[-1], bottoms[-1], z0],
            [xs[-1], bottoms[-1], z1],
        ]
    )

    ft, _ = add_grid(np.vstack((front_top, front_bottom)))
    fb = ft + n
    bk_t, _ = add_grid(np.vstack((back_top, back_bottom)))
    bk_b = bk_t + n
    stb, _ = add_grid(np.vstack((strip_top_back, strip_top_front)))
    stf = stb + n
    sbb, _ = add_grid(np.vstack((strip_bottom_back, strip_bottom_front)))
    sbf = sbb + n
    lc, _ = add_grid(left_cap)
    rc, _ = add_grid(right_cap)

    faces = []
    for i in range(n - 1):
        faces += [
            # Front and back faces.
            (ft + i, fb + i, ft + i + 1),
            (ft + i + 1, fb + i, fb + i + 1),
            (bk_t + i, bk_t + i + 1, bk_b + i),
            (bk_t + i + 1, bk_b + i + 1, bk_b + i),
            # Smooth top and bottom strips.
            (stb + i, stf + i, stb + i + 1),
            (stb + i + 1, stf + i, stf + i + 1),
            (sbb + i, sbb + i + 1, sbf + i),
            (sbb + i + 1, sbf + i + 1, sbf + i),
        ]
    faces += [
        (lc + 0, lc + 1, lc + 2),
        (lc + 2, lc + 1, lc + 3),
        (rc + 0, rc + 1, rc + 2),
        (rc + 1, rc + 3, rc + 2),
    ]
    vertices = np.vstack(groups)
    mesh = trimesh.Trimesh(vertices=vertices, faces=np.asarray(faces), process=True)
    return ensure_outward(mesh)


def make_bridge() -> trimesh.Trimesh:
    half_span = 0.170
    xs = np.linspace(-half_span, half_span, 57)
    u = np.abs(xs) / half_span
    center = 0.094 - 0.009 * u**1.5
    thickness = 0.032 - 0.006 * u**2
    tops = center + thickness * 0.5
    bottoms = center - thickness * 0.5
    return build_bridge(
        xs,
        tops,
        bottoms,
        -FRAME_HALF_DEPTH * 0.97,
        FRAME_HALF_DEPTH * 0.97,
    )


def chaikin_closed(points: list[tuple[float, float]], iterations: int = 4) -> np.ndarray:
    pts = np.asarray(points, dtype=float)
    for _ in range(iterations):
        q = 0.75 * pts + 0.25 * np.roll(pts, -1, axis=0)
        r = 0.25 * pts + 0.75 * np.roll(pts, -1, axis=0)
        merged = np.empty((2 * len(pts), 2), dtype=float)
        merged[0::2] = q
        merged[1::2] = r
        pts = merged
    return pts


def extrude_star_polygon(points: np.ndarray, z0: float, z1: float) -> trimesh.Trimesh:
    """Extrude a star-shaped XY polygon by a centre fan, then crisp edges."""
    pts = np.asarray(points, dtype=float)
    area = 0.5 * np.sum(
        pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]
    )
    if area < 0:
        pts = pts[::-1].copy()
    n = len(pts)
    center = pts.mean(axis=0)
    vertices = np.vstack(
        (
            np.column_stack((pts, np.full(n, z1))),
            np.column_stack((pts, np.full(n, z0))),
            [[center[0], center[1], z1]],
            [[center[0], center[1], z0]],
        )
    )
    cf, cb = 2 * n, 2 * n + 1
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces += [
            (cf, i, j),
            (cb, n + j, n + i),
            (i, n + i, j),
            (j, n + i, n + j),
        ]
    mesh = trimesh.Trimesh(vertices=vertices, faces=np.asarray(faces), process=True)
    return ensure_outward(mesh, crisp=True)


def build_endpiece(side: int) -> trimesh.Trimesh:
    control = [
        (0.612, 0.092),
        (0.618, 0.056),
        (0.646, 0.060),
        (0.680, 0.082),
        (0.702, 0.116),
        (0.705, 0.148),
        (0.704, 0.173),
        (0.696, 0.190),
        (0.675, 0.196),
        (0.651, 0.193),
        (0.628, 0.174),
        (0.615, 0.134),
    ]
    outline = chaikin_closed(control, iterations=4)
    mesh = extrude_star_polygon(outline, -FRAME_HALF_DEPTH, FRAME_HALF_DEPTH)
    if side < 0:
        mesh.apply_scale((-1.0, 1.0, 1.0))
        mesh = ensure_outward(mesh, crisp=True)
    return mesh


def build_lens(side: int) -> trimesh.Trimesh:
    outline = panto_curve(
        LENS_W / 2.0 - 0.0015,
        LENS_H / 2.0 - 0.0015,
        LENS_CX,
        LENS_CY,
        n=120,
    )
    mesh = extrude_star_polygon(outline, -0.0155, 0.0155)
    if side < 0:
        mesh.apply_scale((-1.0, 1.0, 1.0))
        mesh = ensure_outward(mesh, crisp=True)
    return mesh


def smootherstep(t: np.ndarray | float) -> np.ndarray | float:
    u = np.clip(t, 0.0, 1.0)
    return u**3 * (10.0 + u * (-15.0 + 6.0 * u))


def build_temple(side: int) -> trimesh.Trimesh:
    depths = np.unique(
        np.concatenate(
            (
                np.linspace(TEMPLE_FRONT_DEPTH_MM, 32.0, 44),
                np.linspace(32.0, 106.0, 76),
                np.linspace(106.0, TEMPLE_TIP_DEPTH_MM, 42),
            )
        )
    )
    transition = smootherstep(
        (depths - TEMPLE_FRONT_DEPTH_MM) / (31.5 - TEMPLE_FRONT_DEPTH_MM)
    )
    cx = TEMPLE_X_OUTER + (TEMPLE_X_STRAIGHT - TEMPLE_X_OUTER) * transition

    hook_d = np.array([106.0, 109.0, 112.0, 115.0, 118.0, 121.0, 123.0, 125.0])
    hook_y = np.array([0.176, 0.175, 0.168, 0.145, 0.105, 0.055, 0.005, -0.042])
    cy = np.where(depths >= hook_d[0], PchipInterpolator(hook_d, hook_y)(depths), TEMPLE_Y_STRAIGHT)

    taper = smootherstep((depths - 108.0) / (TEMPLE_TIP_DEPTH_MM - 108.0))
    thickness = TEMPLE_THICK * (1.0 - 0.22 * taper)
    height = TEMPLE_HEIGHT * (1.0 - 0.20 * taper)
    tip_round = 1.0 - 0.42 * smootherstep(
        (depths - (TEMPLE_TIP_DEPTH_MM - 4.0)) / 4.0
    )
    thickness *= tip_round
    height *= tip_round

    z = MODEL_FRONT_Z - depths / 100.0
    profile_n = 20
    phi = np.linspace(0.0, 2.0 * np.pi, profile_n, endpoint=False)
    cp = np.cos(phi)
    sp = np.sin(phi)
    exponent = 4.2
    pu = np.sign(cp) * np.abs(cp) ** (2.0 / exponent)
    pv = np.sign(sp) * np.abs(sp) ** (2.0 / exponent)

    rings = []
    for i in range(len(depths)):
        x_ring = side * cx[i] + pu * (thickness[i] * 0.5)
        y_ring = cy[i] + pv * (height[i] * 0.5)
        z_ring = np.full(profile_n, z[i])
        rings.append(np.column_stack((x_ring, y_ring, z_ring)))
    ring_verts = np.vstack(rings)
    start_center = np.array([[side * cx[0], cy[0], z[0]]])
    end_center = np.array([[side * cx[-1], cy[-1], z[-1]]])
    vertices = np.vstack((ring_verts, start_center, end_center))
    n_rings = len(depths)
    start_idx = n_rings * profile_n
    end_idx = start_idx + 1

    faces = []
    for i in range(n_rings - 1):
        for j in range(profile_n):
            nj = (j + 1) % profile_n
            a = i * profile_n + j
            b = (i + 1) * profile_n + j
            c = (i + 1) * profile_n + nj
            d = i * profile_n + nj
            faces.append((a, b, c))
            faces.append((a, c, d))
    for j in range(profile_n):
        nj = (j + 1) % profile_n
        faces.append((start_idx, nj, j))
        faces.append((end_idx, (n_rings - 1) * profile_n + j, (n_rings - 1) * profile_n + nj))

    mesh = trimesh.Trimesh(vertices=vertices, faces=np.asarray(faces), process=True)
    return ensure_outward(mesh)


def build_hardware() -> trimesh.Trimesh:
    parts = []
    for side in (1, -1):
        barrel = trimesh.creation.cylinder(radius=0.0110, height=0.040, sections=28)
        barrel.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2.0, [1, 0, 0]))
        barrel.apply_translation([side * 0.7005, TEMPLE_Y_STRAIGHT, -0.0185])
        parts.append(barrel)
        for px, py in ((0.655, 0.122), (0.676, 0.150)):
            pin = trimesh.creation.cylinder(radius=0.0048, height=0.0032, sections=20)
            pin.apply_translation([side * px, py, 0.0204])
            parts.append(pin)
    return trimesh.util.concatenate(parts)


def build() -> Path:
    acetate = PBRMaterial(
        name="Havana Acetate",
        baseColorFactor=[0.165, 0.058, 0.021, 1.0],
        metallicFactor=0.04,
        roughnessFactor=0.18,
    )
    lens_mat = PBRMaterial(
        name="Smoke Olive Lens",
        baseColorFactor=[0.34, 0.41, 0.36, 0.18],
        metallicFactor=0.0,
        roughnessFactor=0.04,
        doubleSided=True,
        alphaMode="BLEND",
    )
    gold = PBRMaterial(
        name="Brushed Gold",
        baseColorFactor=[0.72, 0.46, 0.15, 1.0],
        metallicFactor=0.95,
        roughnessFactor=0.22,
    )

    frame_parts = [
        sweep_rim(1),
        sweep_rim(-1),
        make_bridge(),
        build_endpiece(1),
        build_endpiece(-1),
    ]
    frame = set_pbr(trimesh.util.concatenate(frame_parts), acetate)
    lenses = set_pbr(
        trimesh.util.concatenate([build_lens(1), build_lens(-1)]),
        lens_mat,
    )
    handles = set_pbr(
        trimesh.util.concatenate([build_temple(1), build_temple(-1)]),
        acetate,
    )
    hardware = set_pbr(build_hardware(), gold)

    # Centre the assembly vertically on the designed pupil line (y = 0) so
    # the viewer's bbox-centre placement aligns the pupils exactly.
    all_v = np.vstack([m.vertices for m in (frame, lenses, handles, hardware)])
    x_mid = 0.5 * (all_v[:, 0].min() + all_v[:, 0].max())
    y_mid = 0.5 * (all_v[:, 1].min() + all_v[:, 1].max())
    for mesh in (frame, lenses, handles, hardware):
        mesh.apply_translation([-x_mid, -y_mid, 0.0])

    scene = trimesh.Scene()
    scene.add_geometry(frame, node_name="Frame", geom_name="Frame")
    scene.add_geometry(lenses, node_name="Lenses", geom_name="Lenses")
    scene.add_geometry(hardware, node_name="Hardware", geom_name="Hardware")
    scene.add_geometry(handles, node_name="Handles", geom_name="Handles")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    scene.export(str(OUT), file_type="glb")

    bounds = np.vstack([m.vertices for m in scene.geometry.values()])
    print(
        f"wrote {OUT.relative_to(ROOT)}: {OUT.stat().st_size / 1024:.1f} KB, "
        f"bounds {bounds.min(axis=0).round(4).tolist()} .. "
        f"{bounds.max(axis=0).round(4).tolist()}"
    )
    for mesh in (frame, lenses, hardware, handles):
        print(
            f"  {mesh.metadata.get('name', 'mesh')}: {len(mesh.vertices)} verts, "
            f"{len(mesh.faces)} faces"
        )
    return OUT


if __name__ == "__main__":
    build()
