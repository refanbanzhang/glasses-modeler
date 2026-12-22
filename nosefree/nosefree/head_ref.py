"""Head reference, nose surface sampling and NO_CONTACT envelope.

The head is loaded from the supplied ``male-head-base-mesh.glb`` and mapped
into the CAD coordinate system used by every NOSEFREE scheme:

    X : wearer left / right  (+X = wearer's left, +Y = toward face, +Z = up)
    Y : toward the wearer's face (lens plane sits near Y = front_y, face is +Y)
    Z : up (pupil line at Z = 0)

The head is a *reference only*.  It is written to a separate reference layer
and is never included in any scheme assembly or glasses-part export.
"""
from __future__ import annotations

import json
import struct
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import trimesh

from .params import COMMON_DEFAULTS, ROOT

HEAD_GLB = ROOT.parent / "src" / "assets" / "male-head-base-mesh.glb"

# Measured source-mesh calibration (glTF units, +Z is the face direction).
SOURCE_WIDTH = 1.086663
SOURCE_LENGTH = 1.3592455
SOURCE_FACE_HEIGHT = 1.3920107
SOURCE_EYE_Y = 0.23
SOURCE_NASION_Z = 0.56

# Default nose cross-section profile measured from the supplied mesh.
# z, half width, front y (before clearance)
_NOSE_LEVELS = [
    (18.0, 5.5, 2.4),
    (12.0, 6.3, 2.8),
    (6.0, 7.2, 4.2),
    (0.0, 8.2, 1.8),
    (-6.0, 9.3, -1.8),
    (-12.0, 11.0, -6.4),
    (-18.0, 13.0, -9.7),
    (-24.0, 15.0, -12.7),
    (-30.0, 16.2, -13.3),
    (-36.0, 15.8, -12.0),
    (-42.0, 13.2, -5.0),
]


def _read_glb(path: Path) -> tuple[np.ndarray, np.ndarray]:
    data = path.read_bytes()
    _, _, length = struct.unpack_from("<4sII", data, 0)
    offset = 12
    chunks: list[tuple[int, bytes]] = []
    while offset < length:
        n, t = struct.unpack_from("<II", data, offset)
        offset += 8
        chunks.append((t, data[offset:offset + n]))
        offset += n
    doc = json.loads(chunks[0][1])
    blob = chunks[1][1]
    prim = doc["meshes"][0]["primitives"][0]

    def accessor(idx: int) -> np.ndarray:
        acc = doc["accessors"][idx]
        bv = doc["bufferViews"][acc["bufferView"]]
        comp = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "<u1"}[acc["componentType"]]
        ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
        start = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        arr = np.frombuffer(blob, dtype=comp, count=acc["count"] * ncomp, offset=start)
        return arr.reshape(-1, ncomp) if ncomp > 1 else arr

    verts = accessor(prim["attributes"]["POSITION"]).astype(np.float64)
    idx = accessor(prim["indices"]).astype(np.int64)
    return verts, idx.reshape(-1, 3)


def head_mesh(params: dict[str, Any] | None = None) -> trimesh.Trimesh:
    p = {**COMMON_DEFAULTS, **(params or {})}
    verts, faces = _read_glb(HEAD_GLB)
    sx = p["head_width"] / SOURCE_WIDTH
    sy = p["head_height"] / SOURCE_FACE_HEIGHT
    sz = p["head_length"] / SOURCE_LENGTH
    x = verts[:, 0] * sx
    y = p["nasion_y"] + SOURCE_NASION_Z * sz - verts[:, 2] * sz
    z = (verts[:, 1] - SOURCE_EYE_Y) * sy
    mesh = trimesh.Trimesh(
        vertices=np.column_stack([x, y, z]), faces=faces, process=False
    )
    return mesh


def nose_clearance_envelope(params: dict[str, Any] | None = None):
    """Return a closed B-rep loft representing the NO_CONTACT forbidden zone.

    The envelope wraps the nose bridge and both alae and is expanded by
    ``nose_clearance`` from the nominal nose surface.  It is a reference-layer
    solid; no glasses part may intersect it.
    """
    import cadquery as cq

    p = {**COMMON_DEFAULTS, **(params or {})}
    # _NOSE_LEVELS is expressed in mm for the default head.
    sx = p["head_width"] / COMMON_DEFAULTS["head_width"]
    sy = p["head_height"] / COMMON_DEFAULTS["head_height"]
    c = float(p["nose_clearance"])
    dy = p["nasion_y"] - COMMON_DEFAULTS["nasion_y"]
    back_y = 24.0 + dy
    mesh = head_mesh(p)
    verts = mesh.vertices
    wires = []
    for z0, w0, _fy0 in _NOSE_LEVELS:
        z = z0 * sy
        wmax = w0 * sx
        # Measure the true frontmost surface in 15 vertical strips by casting
        # rays from the front (-Y) toward the face.
        xs_bins = np.linspace(-wmax, wmax, 15)
        orig = np.column_stack([xs_bins, np.full(xs_bins.size, -100.0), np.full(xs_bins.size, z)])
        dirs = np.tile([0.0, 1.0, 0.0], (xs_bins.size, 1))
        loc, idx, _tri = mesh.ray.intersects_location(orig, dirs, multiple_hits=False)
        fy = np.full(xs_bins.size, np.nan)
        if len(idx):
            fy[idx] = loc[:, 1]
        good = np.isfinite(fy)
        if good.sum() >= 2:
            fy = np.interp(xs_bins, xs_bins[good], fy[good])
        elif good.sum() == 1:
            fy[:] = fy[good][0]
        else:
            fy[:] = _fy0 + dy
        # smooth tiny mesh noise with a 3-point kernel
        fy_s = fy.copy()
        fy_s[1:-1] = 0.25 * fy[:-2] + 0.5 * fy[1:-1] + 0.25 * fy[2:]
        # offset along the 2-D outward normal by the nose clearance
        slope = np.gradient(fy_s, xs_bins)
        norm = np.sqrt(1.0 + slope ** 2)
        ox = xs_bins + c * slope / norm
        oy = fy_s - c / norm
        # side walls at the expanded half-width
        side_y = float(oy[-1])
        pts: list[tuple[float, float]] = [(-float(ox[-1]), back_y)]
        for x, y in zip(ox, oy):
            pts.append((float(x), float(y)))
        pts.append((float(ox[-1]), back_y))
        wires.append(
            cq.Wire.makePolygon([cq.Vector(x, y, z) for x, y in pts], close=True)
        )
    solid = cq.Solid.makeLoft(wires, ruled=True)
    solid = solid.clean()
    if solid.Volume() < 0:
        solid = solid.fix()
    return solid


def export_head_reference(out_dir: Path, params: dict[str, Any] | None = None) -> dict[str, Any]:
    import cadquery as cq

    out_dir.mkdir(parents=True, exist_ok=True)
    mesh = head_mesh(params)
    stl_path = out_dir / "REF_HEAD_generic_adult.stl"
    mesh.export(stl_path)
    env = nose_clearance_envelope(params)
    cq.exporters.export(env, str(out_dir / "REF_NO_CONTACT_nose_envelope.step"), exportType="STEP")
    cq.exporters.export(env, str(out_dir / "REF_NO_CONTACT_nose_envelope.stl"),
                        tolerance=0.05, angularTolerance=0.15)
    bb = mesh.bounds
    return {
        "head_stl": str(stl_path),
        "no_contact_step": str(out_dir / "REF_NO_CONTACT_nose_envelope.step"),
        "no_contact_stl": str(out_dir / "REF_NO_CONTACT_nose_envelope.stl"),
        "head_bounds": {
            "x": [float(bb[0][0]), float(bb[1][0])],
            "y": [float(bb[0][1]), float(bb[1][1])],
            "z": [float(bb[0][2]), float(bb[1][2])],
        },
        "head_vertices": int(len(mesh.vertices)),
        "head_triangles": int(len(mesh.faces)),
        "envelope_volume_mm3": float(env.Volume()),
        "envelope_valid": bool(env.isValid()),
    }


if __name__ == "__main__":
    info = export_head_reference(ROOT / "cad" / "reference")
    print(json.dumps(info, ensure_ascii=False, indent=2))


# ---------------------------------------------------------------------------
# Surface sampling helpers (used by scheme E to seat its contact pads on the
# real reference head).  Results are cached per head calibration so repeated
# calls while rebuilding or validating stay cheap.
# ---------------------------------------------------------------------------
_HEAD_KEYS = ("head_width", "head_length", "head_height", "nasion_y")


@lru_cache(maxsize=8)
def _cached_head(key: tuple[float, ...]) -> trimesh.Trimesh:
    return head_mesh({k: float(v) for k, v in zip(_HEAD_KEYS, key)})


def _head_for(params: dict[str, Any]) -> trimesh.Trimesh:
    p = {**COMMON_DEFAULTS, **params}
    return _cached_head(tuple(float(p[k]) for k in _HEAD_KEYS))


def sample_head_side_x(params: dict[str, Any], y: float, z: float) -> float:
    """Outermost head surface X seen from the +X side at ``(y, z)``.

    Refers to the wearer's left half (the mesh is symmetric); callers mirror
    the value with ``side = ±1``.
    """
    mesh = _head_for(params)
    orig = np.array([[200.0, float(y), float(z)]])
    direction = np.array([[-1.0, 0.0, 0.0]])
    loc, idx, _ = mesh.ray.intersects_location(orig, direction, multiple_hits=True)
    if not len(idx):
        raise ValueError(f"head side ray missed at y={y:.2f}, z={z:.2f}")
    return float(loc[:, 0].max())


def sample_head_side_x_grid(params: dict[str, Any], ys, zs) -> np.ndarray:
    """Vectorised :func:`sample_head_side_x` for arrays of ``(y, z)`` samples."""
    mesh = _head_for(params)
    ys = np.asarray(ys, dtype=float).ravel()
    zs = np.asarray(zs, dtype=float).ravel()
    orig = np.column_stack([np.full(ys.size, 200.0), ys, zs])
    direction = np.tile([-1.0, 0.0, 0.0], (ys.size, 1))
    loc, idx, _ = mesh.ray.intersects_location(orig, direction, multiple_hits=True)
    out = np.full(ys.size, -np.inf)
    if len(idx):
        np.maximum.at(out, idx, loc[:, 0])
    if np.isinf(out).any():
        raise ValueError("head side ray missed in grid sampling")
    return out


def sample_head_front_y_grid(params: dict[str, Any], xs, zs) -> np.ndarray:
    """Vectorised :func:`sample_head_front_y` for arrays of ``(x, z)`` samples."""
    mesh = _head_for(params)
    xs = np.abs(np.asarray(xs, dtype=float).ravel())
    zs = np.asarray(zs, dtype=float).ravel()
    orig = np.column_stack([xs, np.full(xs.size, -100.0), zs])
    direction = np.tile([0.0, 1.0, 0.0], (xs.size, 1))
    loc, idx, _ = mesh.ray.intersects_location(orig, direction, multiple_hits=False)
    out = np.full(xs.size, np.nan)
    if len(idx):
        out[idx] = loc[:, 1]
    if np.isnan(out).any():
        raise ValueError("head front ray missed in grid sampling")
    return out


def sample_head_front_y(params: dict[str, Any], x: float, z: float) -> float:
    """Front-most head surface Y at ``(x, z)`` (ray cast from the glasses side)."""
    mesh = _head_for(params)
    orig = np.array([[abs(float(x)), -100.0, float(z)]])
    direction = np.array([[0.0, 1.0, 0.0]])
    loc, idx, _ = mesh.ray.intersects_location(orig, direction, multiple_hits=False)
    if not len(idx):
        raise ValueError(f"head front ray missed at x={x:.2f}, z={z:.2f}")
    return float(loc[0, 1])
