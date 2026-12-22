"""Assemble the NOSEFREE four-point support scheme (E)."""
from __future__ import annotations

from typing import Any

from .fourpoint import build_e as _build_e
from .model import SchemeBuild


def _effective(p: dict[str, Any]) -> dict[str, Any]:
    """Internal parameters with automatic front-plane compensation.

    Raising ``nose_clearance`` above the 4 mm baseline moves the whole front
    frame forward by the same amount, so the editable NOSE_CLEARANCE parameter
    always keeps its nominal clearance without manual re-positioning.
    """
    q = dict(p)
    extra = max(0.0, float(p["nose_clearance"]) - 4.0)
    q["front_y"] = float(p["front_y"]) - extra
    return q


def build_e(p: dict[str, Any]) -> SchemeBuild:
    b = _build_e(_effective(p))
    b.params = dict(p)
    return b


BUILDERS = {"E": build_e}
