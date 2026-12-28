"""Procedurally draw the K24M/GC82 9704 round glasses frame.

Recreates the reference photo from code:
  * glossy black acetate round rims (50 mm lens, 23 mm bridge, 3.4 mm rim);
  * graphite-grey metal saddle bridge, endpieces and slim temples;
  * clear demo lenses with a cool blue anti-reflective tint;
  * polished silver hinge barrels / screws and clear adjustable nose pads.

Units are raw model units (1.0 = 100 mm at the viewer's fitted 142.3 mm
frame width).  The model is normalised so the front frame is centred on the
pupil line (Y = 0) and the front-most surface sits at Z = +0.022.

Output:
    assets/glasses/k24m_9704.glb

Run:
    .venv/bin/python glasses/generate_k24m_9704.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation
from trimesh.visual import TextureVisuals
from trimesh.visual.material import PBRMaterial

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "glasses" / "k24m_9704.glb"

# ---------------------------------------------------------------------------
# Reference dimensions (raw units; viewer scales total width to 142.3 mm at
# frame_size 100%, i.e. ~1.01 physical mm per raw unit).
# ---------------------------------------------------------------------------
LENS_W = 0.500           # 50 mm lens width (marked "50" on the demo lens)
LENS_H = 0.470           # 47 mm lens height (near-round panto)
BRIDGE_GAP = 0.230       # 23 mm bridge gap (marked 50□23)
RIM_T = 0.034            # 3.4 mm radial rim width
FRAME_HALF_DEPTH = 0.022 # 4.4 mm front-back depth
MODEL_FRONT_Z = 0.022
BRIDGE_HALF_SPAN = 0.111

LENS_CX = BRIDGE_GAP / 2.0 + LENS_W / 2.0
LENS_CY = 0.0

# Temple section and placement.  The hinge/straight centre line follows the
# same run as the reference-fit pipeline expects (straight section, ear top,
# hook behind the ear); the section is a slim rounded rectangle.  The front
# end sits at the hinge knuckle (outer face touching the silver barrel) and
# eases gently inward to the straight clamped span over a long run, so the
# temple reads as a straight, smooth arm in plan view (and stays smooth when
# the viewer rotates it rigidly for frame-size scaling).
TEMPLE_THICK = 0.030
TEMPLE_HEIGHT = 0.052
TEMPLE_X_OUTER = 0.665
TEMPLE_X_STRAIGHT = 0.6525
TEMPLE_Y_STRAIGHT = 0.176
TEMPLE_FRONT_DEPTH_MM = 3.5
TEMPLE_STRAIGHT_START_DEPTH_MM = 50.0
TEMPLE_TIP_DEPTH_MM = 125.0
HINGE_BARREL_RADIUS = 0.0075


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
def srgb_to_linear(channel: float) -> float:
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def hex_linear(value: str) -> list[float]:
    text = value.lstrip("#")
    return [srgb_to_linear(int(text[i:i + 2], 16) / 255.0) for i in (0, 2, 4)]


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


# ---------------------------------------------------------------------------
# 2D curves and extrusions
# ---------------------------------------------------------------------------
def panto_curve(
    a: float,
    b: float,
    cx: float,
    cy: float,
    n: int = 160,
    taper: float = 0.028,
    exponent_base: float = 2.06,
) -> np.ndarray:
    """Closed near-round panto outline, counter-clockwise in XY."""
    theta = np.linspace(0.0, 2.0 * np.pi, n, endpoint=False)
    c = np.cos(theta)
    s = np.sin(theta)
    exponent = exponent_base + 0.05 * s
    sx = np.sign(c) * np.abs(c) ** (2.0 / exponent)
    sy = np.sign(s) * np.abs(s) ** (2.0 / exponent)
    width_scale = 1.0 - taper * np.maximum(0.0, -s) ** 1.5
    return np.column_stack((cx + a * sx * width_scale, cy + b * sy))


def outward_normals(points: np.ndarray) -> np.ndarray:
    tangent = np.roll(points, -1, axis=0) - np.roll(points, 1, axis=0)
    normals = np.column_stack((tangent[:, 1], -tangent[:, 0]))
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    return normals / np.maximum(lengths, 1e-12)


def sweep_rim(side: int, curve_n: int = 180, profile_n: int = 20) -> trimesh.Trimesh:
    """Sweep a rounded glossy-acetate rim around one near-round lens."""
    theta = np.linspace(0.0, 2.0 * np.pi, curve_n, endpoint=False)
    lens_edge = panto_curve(LENS_W / 2.0, LENS_H / 2.0, LENS_CX, LENS_CY, curve_n)
    normals = outward_normals(lens_edge)
    thickness = RIM_T + 0.0025 * np.sin(theta)
    mid = lens_edge + normals * (thickness[:, None] * 0.5)

    phi = np.linspace(0.0, 2.0 * np.pi, profile_n, endpoint=False)
    cp = np.cos(phi)
    sp = np.sin(phi)
    exponent = 3.9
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
    """Curved-band bridge extrusion with smooth top/bottom strips."""
    n = len(xs)
    groups = []

    def add_grid(points: np.ndarray) -> int:
        offset = sum(len(g) for g in groups)
        groups.append(np.asarray(points, dtype=float))
        return offset

    front_top = np.column_stack((xs, tops, np.full(n, z1)))
    front_bottom = np.column_stack((xs, bottoms, np.full(n, z1)))
    back_top = np.column_stack((xs, tops, np.full(n, z0)))
    back_bottom = np.column_stack((xs, bottoms, np.full(n, z0)))
    strip_top_back = back_top
    strip_top_front = front_top
    strip_bottom_back = back_bottom
    strip_bottom_front = front_bottom
    left_cap = np.array([
        [xs[0], tops[0], z0],
        [xs[0], bottoms[0], z0],
        [xs[0], tops[0], z1],
        [xs[0], bottoms[0], z1],
    ])
    right_cap = np.array([
        [xs[-1], tops[-1], z0],
        [xs[-1], tops[-1], z1],
        [xs[-1], bottoms[-1], z0],
        [xs[-1], bottoms[-1], z1],
    ])

    ft = add_grid(np.vstack((front_top, front_bottom)))
    fb = ft + n
    bk_t = add_grid(np.vstack((back_top, back_bottom)))
    bk_b = bk_t + n
    stb = add_grid(np.vstack((strip_top_back, strip_top_front)))
    stf = stb + n
    sbb = add_grid(np.vstack((strip_bottom_back, strip_bottom_front)))
    sbf = sbb + n
    lc = add_grid(left_cap)
    rc = add_grid(right_cap)

    faces = []
    for i in range(n - 1):
        faces += [
            (ft + i, fb + i, ft + i + 1),
            (ft + i + 1, fb + i, fb + i + 1),
            (bk_t + i, bk_t + i + 1, bk_b + i),
            (bk_t + i + 1, bk_b + i + 1, bk_b + i),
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
    xs = np.linspace(-BRIDGE_HALF_SPAN, BRIDGE_HALF_SPAN, 65)
    u = np.abs(xs) / BRIDGE_HALF_SPAN
    tops = 0.072 + 0.012 * (1.0 - u**2)
    bottoms = -0.024 + 0.050 * (1.0 - u**2)
    return build_bridge(xs, tops, bottoms, -0.021, 0.021)


def chaikin_closed(points: list[tuple[float, float]], iterations: int = 2) -> np.ndarray:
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
    """Extrude a star-shaped XY polygon with crisp front/back faces."""
    pts = np.asarray(points, dtype=float)
    area = 0.5 * np.sum(
        pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1]
    )
    if area < 0:
        pts = pts[::-1].copy()
    n = len(pts)
    center = pts.mean(axis=0)
    vertices = np.vstack((
        np.column_stack((pts, np.full(n, z1))),
        np.column_stack((pts, np.full(n, z0))),
        [[center[0], center[1], z1]],
        [[center[0], center[1], z0]],
    ))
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


# ---------------------------------------------------------------------------
# Frame parts
# ---------------------------------------------------------------------------
def build_endpiece(side: int) -> trimesh.Trimesh:
    """Squared graphite hinge block at the upper-outer rim corner."""
    control = [
        (0.565, 0.115),
        (0.615, 0.110),
        (0.655, 0.130),
        (0.685, 0.165),
        (0.701, 0.205),
        (0.705, 0.238),
        (0.696, 0.248),
        (0.660, 0.245),
        (0.620, 0.230),
        (0.580, 0.205),
        (0.552, 0.172),
        (0.548, 0.140),
    ]
    outline = chaikin_closed(control, iterations=2)
    mesh = extrude_star_polygon(outline, -0.021, 0.021)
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
        n=140,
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
    depths = np.unique(np.concatenate((
        np.linspace(TEMPLE_FRONT_DEPTH_MM, TEMPLE_STRAIGHT_START_DEPTH_MM, 74),
        np.linspace(TEMPLE_STRAIGHT_START_DEPTH_MM, 106.0, 60),
        np.linspace(106.0, TEMPLE_TIP_DEPTH_MM, 44),
    )))
    transition = smootherstep(
        (depths - TEMPLE_FRONT_DEPTH_MM)
        / (TEMPLE_STRAIGHT_START_DEPTH_MM - TEMPLE_FRONT_DEPTH_MM)
    )
    cx = TEMPLE_X_OUTER + (TEMPLE_X_STRAIGHT - TEMPLE_X_OUTER) * transition

    hook_d = np.array([106.0, 109.0, 112.0, 115.0, 118.0, 121.0, 123.0, 125.0])
    hook_y = np.array([0.176, 0.175, 0.168, 0.145, 0.105, 0.055, 0.005, -0.042])
    cy = np.where(depths >= hook_d[0], PchipInterpolator(hook_d, hook_y)(depths), TEMPLE_Y_STRAIGHT)

    taper = smootherstep((depths - 108.0) / (TEMPLE_TIP_DEPTH_MM - 108.0))
    thickness = TEMPLE_THICK * (1.0 - 0.20 * taper)
    height = TEMPLE_HEIGHT * (1.0 - 0.18 * taper)
    tip_round = 1.0 - 0.42 * smootherstep((depths - (TEMPLE_TIP_DEPTH_MM - 4.0)) / 4.0)
    thickness *= tip_round
    height *= tip_round

    z = MODEL_FRONT_Z - depths / 100.0
    profile_n = 24
    phi = np.linspace(0.0, 2.0 * np.pi, profile_n, endpoint=False)
    cp = np.cos(phi)
    sp = np.sin(phi)
    exponent = 3.6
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


def cylinder_between(p1, p2, radius: float, sections: int = 14) -> trimesh.Trimesh:
    a = np.asarray(p1, dtype=float)
    b = np.asarray(p2, dtype=float)
    d = b - a
    length = float(np.linalg.norm(d))
    cyl = trimesh.creation.cylinder(radius=radius, height=length, sections=sections)
    z = np.array([0.0, 0.0, 1.0])
    u = d / max(length, 1e-12)
    axis = np.cross(z, u)
    s = float(np.linalg.norm(axis))
    c = float(z @ u)
    if s < 1e-9:
        R = np.eye(3) if c > 0 else Rotation.from_rotvec([np.pi, 0.0, 0.0]).as_matrix()
    else:
        R = Rotation.from_rotvec(axis / s * np.arctan2(s, c)).as_matrix()
    T = np.eye(4)
    T[:3, :3] = R
    T[:3, 3] = (a + b) / 2.0
    cyl.apply_transform(T)
    return cyl


def build_hardware() -> tuple[trimesh.Trimesh, list[trimesh.Trimesh]]:
    """Silver hinge barrels, screws and pad arms; plus clear silicone pads."""
    metal = []
    pads = []
    for side in (1, -1):
        # Vertical hinge barrel joining the endpiece and temple.  It sits
        # against the outer face of the temple's front cross-section.
        barrel_x = TEMPLE_X_OUTER + TEMPLE_THICK / 2.0 + HINGE_BARREL_RADIUS
        barrel = trimesh.creation.cylinder(radius=HINGE_BARREL_RADIUS, height=0.026, sections=22)
        barrel.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2.0, [1, 0, 0]))
        barrel.apply_translation([side * barrel_x, TEMPLE_Y_STRAIGHT, -0.013])
        metal.append(barrel)

        # Small outer hinge screw head / cap visible from the side.  Its
        # outer face stays at x = 0.710 so the frame's overall width (and the
        # viewer's placement scale) matches the reference 142.3 mm.
        cap = trimesh.creation.cylinder(radius=0.0045, height=0.010, sections=18)
        cap.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2.0, [0, 1, 0]))
        cap.apply_translation([side * 0.705, 0.205, -0.002])
        metal.append(cap)

        # Front-face hinge rivet on the graphite endpiece.
        pin = trimesh.creation.cylinder(radius=0.0040, height=0.0024, sections=18)
        pin.apply_translation([side * 0.674, 0.196, 0.0212])
        metal.append(pin)

        # Nose-pad mounting block on the inner lower rim.
        mount = trimesh.creation.box(extents=(0.018, 0.022, 0.018))
        mount.apply_translation([side * 0.101, -0.017, -0.004])
        metal.append(mount)

        # Bent pad arm: rim -> inward/down/back to the pad.
        arm_pts = [
            (side * 0.101, -0.017, -0.010),
            (side * 0.095, -0.024, -0.030),
            (side * 0.090, -0.029, -0.050),
            (side * 0.088, -0.032, -0.066),
        ]
        for p0, p1 in zip(arm_pts[:-1], arm_pts[1:]):
            metal.append(cylinder_between(p0, p1, 0.0032, sections=10))
        for p in arm_pts[1:]:
            joint = trimesh.creation.icosphere(subdivisions=1, radius=0.0032)
            joint.apply_translation(p)
            metal.append(joint)

        # Transparent adjustable silicone nose pad: thin oval pad whose broad
        # face looks toward the nose (inner X), tilted slightly inward.
        pad = trimesh.creation.icosphere(subdivisions=3, radius=1.0)
        pad.apply_scale((0.0085, 0.041, 0.024))
        rot = Rotation.from_euler("z", -side * np.radians(6.0)).as_matrix()
        T = np.eye(4)
        T[:3, :3] = rot
        T[:3, 3] = [side * 0.088, -0.034, -0.072]
        pad.apply_transform(T)
        pads.append(pad)

    return trimesh.util.concatenate(metal), pads


def build() -> Path:
    black = PBRMaterial(
        name="Gloss Black Acetate",
        baseColorFactor=hex_linear("#0d0d10") + [1.0],
        metallicFactor=0.03,
        roughnessFactor=0.15,
    )
    graphite = PBRMaterial(
        name="Graphite Metal Trim",
        baseColorFactor=hex_linear("#54555a") + [1.0],
        metallicFactor=0.42,
        roughnessFactor=0.30,
    )
    temple_mat = PBRMaterial(
        name="Graphite Temple Acetate",
        baseColorFactor=hex_linear("#44454b") + [1.0],
        metallicFactor=0.18,
        roughnessFactor=0.25,
    )
    silver = PBRMaterial(
        name="Polished Silver Hardware",
        baseColorFactor=hex_linear("#c8ccd3") + [1.0],
        metallicFactor=0.35,
        roughnessFactor=0.26,
    )
    lens_mat = PBRMaterial(
        name="Clear Demo Lens",
        baseColorFactor=[0.60, 0.70, 0.82, 0.13],
        metallicFactor=0.0,
        roughnessFactor=0.03,
        doubleSided=True,
        alphaMode="BLEND",
    )
    pad_mat = PBRMaterial(
        name="Clear Silicone Nose Pad",
        baseColorFactor=[0.88, 0.91, 0.94, 0.50],
        metallicFactor=0.0,
        roughnessFactor=0.18,
        doubleSided=True,
        alphaMode="BLEND",
    )

    frame = set_pbr(
        trimesh.util.concatenate([sweep_rim(1), sweep_rim(-1)]),
        black,
    )
    trim = set_pbr(
        trimesh.util.concatenate([
            make_bridge(),
            build_endpiece(1),
            build_endpiece(-1),
        ]),
        graphite,
    )
    lenses = set_pbr(
        trimesh.util.concatenate([build_lens(1), build_lens(-1)]),
        lens_mat,
    )
    handles = set_pbr(
        trimesh.util.concatenate([build_temple(1), build_temple(-1)]),
        temple_mat,
    )
    metal, pad_parts = build_hardware()
    hardware = set_pbr(metal, silver)
    nose_pads = set_pbr(trimesh.util.concatenate(pad_parts), pad_mat)

    meshes = [frame, trim, lenses, hardware, nose_pads, handles]
    # Centre on the designed pupil line (Y = 0) and keep the frame front at
    # MODEL_FRONT_Z so the viewer places the front face flush to the face.
    all_v = np.vstack([m.vertices for m in meshes])
    x_mid = 0.5 * (all_v[:, 0].min() + all_v[:, 0].max())
    y_mid = 0.5 * (all_v[:, 1].min() + all_v[:, 1].max())
    z_front = float(all_v[:, 2].max())
    for mesh in meshes:
        mesh.apply_translation([-x_mid, -y_mid, MODEL_FRONT_Z - z_front])

    scene = trimesh.Scene()
    scene.add_geometry(frame, node_name="Frame", geom_name="Frame")
    scene.add_geometry(trim, node_name="Trim", geom_name="Trim")
    scene.add_geometry(lenses, node_name="Lenses", geom_name="Lenses")
    scene.add_geometry(hardware, node_name="Hardware", geom_name="Hardware")
    scene.add_geometry(nose_pads, node_name="NosePads", geom_name="NosePads")
    scene.add_geometry(handles, node_name="Handles", geom_name="Handles")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    scene.export(str(OUT), file_type="glb")

    bounds = np.vstack([m.vertices for m in scene.geometry.values()])
    print(
        f"wrote {OUT.relative_to(ROOT)}: {OUT.stat().st_size / 1024:.1f} KB, "
        f"bounds {bounds.min(axis=0).round(4).tolist()} .. "
        f"{bounds.max(axis=0).round(4).tolist()}"
    )
    for name, mesh in (
        ("Frame", frame), ("Trim", trim), ("Lenses", lenses),
        ("Hardware", hardware), ("NosePads", nose_pads), ("Handles", handles),
    ):
        print(f"  {name}: {len(mesh.vertices)} verts, {len(mesh.faces)} faces")
    return OUT


if __name__ == "__main__":
    build()
