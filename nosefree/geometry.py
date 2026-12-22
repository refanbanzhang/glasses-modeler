"""Low-level B-rep modelling helpers shared by the NOSEFREE scheme."""
from __future__ import annotations

import math
from typing import Iterable, Sequence

import cadquery as cq
from cadquery import Vector

Point = Sequence[float]


def v(p: Point) -> Vector:
    return Vector(float(p[0]), float(p[1]), float(p[2]))


def translate(shape: cq.Shape, d: Point) -> cq.Shape:
    return shape.translate(v(d))


def rbox(dx: float, dy: float, dz: float, center: Point = (0, 0, 0),
         fillet: float = 0.0, all_edges: bool = True, axis: str = "Z") -> cq.Shape:
    """Axis-aligned rounded box, centred at ``center``.

    ``all_edges=True`` rounds every edge; otherwise only edges parallel to
    ``axis`` are rounded (useful for thin plates and fork cheeks).
    """
    wp = cq.Workplane("XY").box(dx, dy, dz)
    if fillet > 0:
        if all_edges:
            try:
                wp = wp.edges().fillet(fillet)
            except Exception:
                wp = wp.edges(f"|{axis}").fillet(fillet)
        else:
            wp = wp.edges(f"|{axis}").fillet(fillet)
    return translate(wp.val(), center)


def extrude_xy(points: Sequence[tuple[float, float]], z0: float, z1: float,
               fillet: float = 0.0) -> cq.Shape:
    wp = cq.Workplane("XY").polyline(points).close().extrude(z1 - z0)
    s = translate(wp.val(), (0, 0, z0))
    if fillet > 0:
        s = s.fillet(fillet, s.Edges())
    return s


def fuse(*shapes: cq.Shape) -> cq.Shape:
    shapes = [s for s in shapes if s is not None]
    out = shapes[0].fuse(*shapes[1:])
    try:
        out = out.clean()
    except Exception:
        pass
    return out


def cut(shape: cq.Shape, *tools: cq.Shape) -> cq.Shape:
    out = shape.cut(*tools)
    try:
        out = out.clean()
    except Exception:
        pass
    return out


def cyl(p1: Point, p2: Point, radius: float) -> cq.Shape:
    a, b = v(p1), v(p2)
    d = b - a
    length = d.Length
    if length < 1e-6:
        raise ValueError("zero length cylinder")
    return cq.Solid.makeCylinder(radius, length, a, d.normalized())


def cyl_x(y: float, z: float, x0: float, x1: float, radius: float) -> cq.Shape:
    return cyl((x0, y, z), (x1, y, z), radius)


def cyl_y(x: float, z: float, y0: float, y1: float, radius: float) -> cq.Shape:
    return cyl((x, y0, z), (x, y1, z), radius)


def cyl_z(x: float, y: float, z0: float, z1: float, radius: float) -> cq.Shape:
    return cyl((x, y, z0), (x, y, z1), radius)


def sphere(center: Point, radius: float) -> cq.Shape:
    return cq.Solid.makeSphere(radius, v(center))


def slot_cutter_yz(x_center: float, y_center: float, z_center: float,
                   length: float, width: float, along: str = "Z",
                   thickness: float = 12.0) -> cq.Shape:
    """Stadium slot cut through a plate whose normal is X."""
    angle = 90 if along.upper() == "Z" else 0
    s = cq.Workplane("YZ").slot2D(length, width, angle).extrude(thickness, both=True).val()
    return translate(s, (x_center, y_center, z_center))


def slot_cutter_xz(x_center: float, y_center: float, z_center: float,
                   length: float, width: float, along: str = "X",
                   thickness: float = 12.0) -> cq.Shape:
    """Stadium slot cut through a plate whose normal is Y."""
    angle = 0 if along.upper() == "X" else 90
    s = cq.Workplane("XZ").slot2D(length, width, angle).extrude(thickness, both=True).val()
    return translate(s, (x_center, y_center, z_center))


def arc_slot_cutter_x(x_center: float, y_center: float, z_center: float,
                      radius: float, width: float, a0_deg: float, a1_deg: float,
                      thickness: float = 12.0, steps: int = 12) -> cq.Shape:
    """Curved slot in the YZ plane, cut through X."""
    ro, ri = radius + width / 2, max(0.2, radius - width / 2)
    pts: list[tuple[float, float]] = []
    for i in range(steps + 1):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * i / steps)
        pts.append((y_center + ro * math.cos(a), z_center + ro * math.sin(a)))
    for i in range(steps, -1, -1):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * i / steps)
        pts.append((y_center + ri * math.cos(a), z_center + ri * math.sin(a)))
    s = cq.Workplane("YZ").polyline(pts).close().extrude(thickness, both=True).val()
    return translate(s, (x_center, 0, 0))


def arc_slot_cutter_y(x_center: float, y_center: float, z_center: float,
                      radius: float, width: float, a0_deg: float, a1_deg: float,
                      thickness: float = 12.0, steps: int = 12) -> cq.Shape:
    """Curved slot in the XZ plane, cut through Y (angle measured from +X)."""
    ro, ri = radius + width / 2, max(0.2, radius - width / 2)
    pts: list[tuple[float, float]] = []
    for i in range(steps + 1):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * i / steps)
        pts.append((x_center + ro * math.cos(a), z_center + ro * math.sin(a)))
    for i in range(steps, -1, -1):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * i / steps)
        pts.append((x_center + ri * math.cos(a), z_center + ri * math.sin(a)))
    s = cq.Workplane("XZ").polyline(pts).close().extrude(thickness, both=True).val()
    return translate(s, (0, y_center, 0))


def screw_x(y: float, z: float, x_enter: float, x_head: float, shaft_r: float = 1.7,
            head_r: float = 3.2, head_len: float = 2.6, fillet: float = 0.35) -> cq.Shape:
    """Screw/pin along X with the head on the ``x_head`` side."""
    sign = 1.0 if x_head >= x_enter else -1.0
    shaft = cyl_x(y, z, x_enter, x_head, shaft_r)
    head = cyl_x(y, z, x_head, x_head + sign * head_len, head_r)
    head = head.fillet(fillet, [e for e in head.Edges() if abs(e.Center().x - (x_head + sign * head_len)) < 1e-4 or abs(e.Center().x - x_head) < 1e-4])
    return fuse(shaft, head)


def screw_y(x: float, z: float, y_enter: float, y_head: float, shaft_r: float = 1.7,
            head_r: float = 3.2, head_len: float = 2.6, fillet: float = 0.35) -> cq.Shape:
    sign = 1.0 if y_head >= y_enter else -1.0
    shaft = cyl_y(x, z, y_enter, y_head, shaft_r)
    head = cyl_y(x, z, y_head, y_head + sign * head_len, head_r)
    try:
        head = head.fillet(fillet, [e for e in head.Edges() if abs(e.Center().y - (y_head + sign * head_len)) < 1e-4 or abs(e.Center().y - y_head) < 1e-4])
    except Exception:
        pass
    return fuse(shaft, head)


def screw_z(x: float, y: float, z_enter: float, z_head: float, shaft_r: float = 1.7,
            head_r: float = 3.2, head_len: float = 2.6, fillet: float = 0.35) -> cq.Shape:
    sign = 1.0 if z_head >= z_enter else -1.0
    shaft = cyl_z(x, y, z_enter, z_head, shaft_r)
    head = cyl_z(x, y, z_head, z_head + sign * head_len, head_r)
    try:
        head = head.fillet(fillet, [e for e in head.Edges() if abs(e.Center().z - (z_head + sign * head_len)) < 1e-4 or abs(e.Center().z - z_head) < 1e-4])
    except Exception:
        pass
    return fuse(shaft, head)


def beam_between(p1: Point, p2: Point, width_y: float, depth_z: float,
                 fillet: float = 0.0) -> cq.Shape:
    """Rounded rectangular beam from p1 to p2.

    ``width_y`` is the local lateral size, ``depth_z`` the local thickness;
    the local X axis runs along p1 -> p2.
    """
    a, b = v(p1), v(p2)
    d = b - a
    length = d.Length
    wp = cq.Workplane("XY").box(length, width_y, depth_z)
    if fillet > 0:
        wp = wp.edges().fillet(fillet)
    s = wp.val()
    xaxis = Vector(1, 0, 0)
    target = d.normalized()
    axis = xaxis.cross(target)
    if axis.Length > 1e-8:
        angle = math.degrees(math.acos(max(-1.0, min(1.0, xaxis.dot(target)))))
        s = s.rotate(Vector(0, 0, 0), axis, angle)
    mid = (a + b) / 2
    return translate(s, (mid.x, mid.y, mid.z))


def rot_x_about(shape: cq.Shape, angle_deg: float, pivot_y: float, pivot_z: float) -> cq.Shape:
    if abs(angle_deg) < 1e-9:
        return shape
    return shape.rotate(Vector(0, pivot_y, pivot_z), Vector(1, pivot_y, pivot_z), angle_deg)


def rot_y_about(shape: cq.Shape, angle_deg: float, pivot_x: float, pivot_z: float) -> cq.Shape:
    if abs(angle_deg) < 1e-9:
        return shape
    return shape.rotate(Vector(pivot_x, 0, pivot_z), Vector(pivot_x, 1, pivot_z), angle_deg)


def rot_z_about(shape: cq.Shape, angle_deg: float, pivot_x: float, pivot_y: float) -> cq.Shape:
    if abs(angle_deg) < 1e-9:
        return shape
    return shape.rotate(Vector(pivot_x, pivot_y, 0), Vector(pivot_x, pivot_y, 1), angle_deg)


def mirror_x(shape: cq.Shape) -> cq.Shape:
    """Mirror about the YZ plane (X -> -X)."""
    return shape.mirror("YZ")


def safe_fillet(shape: cq.Shape, radius: float, edges: Iterable[cq.Edge] | None = None) -> cq.Shape:
    try:
        es = list(edges) if edges is not None else shape.Edges()
        if not es:
            return shape
        out = shape.fillet(radius, es)
        if not out.isValid():
            return shape
        return out
    except Exception:
        return shape


def rot_x_point(p: Point, angle_deg: float, pivot_y: float, pivot_z: float) -> tuple[float, float, float]:
    """Rotate a 3-D point about the X axis through (pivot_y, pivot_z)."""
    if abs(angle_deg) < 1e-12:
        return (float(p[0]), float(p[1]), float(p[2]))
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    dy, dz = p[1] - pivot_y, p[2] - pivot_z
    return (float(p[0]), float(pivot_y + dy * ca - dz * sa), float(pivot_z + dy * sa + dz * ca))


def place_cheek_local(shape: cq.Shape, origin: Point, u_xy: tuple[float, float], n_xy: tuple[float, float]) -> cq.Shape:
    """Place a shape built in local (X=u, Y=world Z, Z=n) coordinates.

    ``u_xy`` is the local X direction in the world XY plane and ``n_xy`` is
    the local Z direction in the world XY plane; local Y maps to world +Z.
    """
    phi = math.degrees(math.atan2(u_xy[1], u_xy[0]))
    s = shape.rotate(Vector(0, 0, 0), Vector(1, 0, 0), 90.0)
    s = s.rotate(Vector(0, 0, 0), Vector(0, 0, 1), phi)
    return translate(s, origin)
