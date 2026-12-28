"""Persistent viewer adjustment configuration.

The JSON file in ``params/viewer.json`` is the source of truth for the
viewer's user-adjustable state (selected frame, visibility, frame size,
accessory preload, position offsets and accessory slide).
"""
from __future__ import annotations

import json
import math
import os
import tempfile
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "params" / "viewer.json"
SCHEMA_VERSION = 1

FRAME_SIZE_MIN = 80
FRAME_SIZE_MAX = 110
ACCESSORY_TRAVEL_MIN = 0.0
ACCESSORY_TRAVEL_MAX = 2.5
ACCESSORY_VARIANTS = ("v5", "lowcost")
ACCESSORY_VARIANT_DEFAULT = "lowcost"
OFFSET_RANGES = {
    "x": (-15.0, 15.0),
    "y": (-15.0, 15.0),
    "z": (-20.0, 30.0),
}
ACCESSORY_SLIDE_RANGE = (-15.0, 50.0)


def default_viewer_config(default_glasses: str | None = None) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "glasses": default_glasses,
        "accessory_visible": True,
        "accessory_variant": ACCESSORY_VARIANT_DEFAULT,
        "frame_size_percent": 100,
        "accessory_travel_mm": 1.0,
        "glasses_offset_mm": {"x": 0.0, "y": 0.0, "z": 0.0},
        "accessory_slide_mm": 0.0,
    }


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _number(value: Any, name: str, default: float, *, strict: bool) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        if strict:
            raise ValueError(f"{name} must be a number")
        return default
    result = float(value)
    if not math.isfinite(result):
        if strict:
            raise ValueError(f"{name} must be finite")
        return default
    return result


def _snap(value: float, step: float, digits: int) -> float:
    return round(round(value / step) * step, digits)


def normalize_viewer_config(
    raw: Any,
    *,
    allowed_glasses: Iterable[str] | None = None,
    default_glasses: str | None = None,
    strict: bool = True,
) -> dict[str, Any]:
    """Validate, clamp and snap a viewer config to the slider ranges."""
    if not isinstance(raw, dict):
        if strict:
            raise ValueError("config must be a JSON object")
        raw = {}

    defaults = default_viewer_config(default_glasses)

    version = raw.get("schema_version", SCHEMA_VERSION)
    if isinstance(version, bool) or not isinstance(version, int) or version != SCHEMA_VERSION:
        if strict:
            raise ValueError(f"unsupported schema_version: {version!r}")
        version = SCHEMA_VERSION

    if "glasses" in raw:
        glasses = raw["glasses"]
        if glasses is not None and not isinstance(glasses, str):
            if strict:
                raise ValueError("glasses must be a string or null")
            glasses = defaults["glasses"]
    else:
        glasses = defaults["glasses"]
    if allowed_glasses is not None:
        allowed = set(allowed_glasses)
        if glasses is not None and glasses not in allowed:
            if strict:
                raise ValueError(f"unknown glasses model: {glasses}")
            glasses = defaults["glasses"]

    visible = raw.get("accessory_visible", defaults["accessory_visible"])
    if not isinstance(visible, bool):
        if strict:
            raise ValueError("accessory_visible must be a boolean")
        visible = defaults["accessory_visible"]

    variant = raw.get("accessory_variant", defaults["accessory_variant"])
    if variant not in ACCESSORY_VARIANTS:
        if strict:
            raise ValueError(f"unknown accessory_variant: {variant!r}")
        variant = defaults["accessory_variant"]

    frame_percent = _number(
        raw.get("frame_size_percent", defaults["frame_size_percent"]),
        "frame_size_percent",
        defaults["frame_size_percent"],
        strict=strict,
    )
    frame_percent = int(round(_clamp(frame_percent, FRAME_SIZE_MIN, FRAME_SIZE_MAX)))

    travel = _number(
        raw.get("accessory_travel_mm", defaults["accessory_travel_mm"]),
        "accessory_travel_mm",
        defaults["accessory_travel_mm"],
        strict=strict,
    )
    travel = _snap(
        _clamp(travel, ACCESSORY_TRAVEL_MIN, ACCESSORY_TRAVEL_MAX),
        0.05,
        2,
    )

    offset_raw = raw.get("glasses_offset_mm", {})
    if not isinstance(offset_raw, dict):
        if strict:
            raise ValueError("glasses_offset_mm must be an object")
        offset_raw = {}
    offsets: dict[str, float] = {}
    for axis in ("x", "y", "z"):
        value = _number(
            offset_raw.get(axis, 0.0),
            f"glasses_offset_mm.{axis}",
            0.0,
            strict=strict,
        )
        lo, hi = OFFSET_RANGES[axis]
        offsets[axis] = _snap(_clamp(value, lo, hi), 0.5, 1)

    slide = _number(
        raw.get("accessory_slide_mm", defaults["accessory_slide_mm"]),
        "accessory_slide_mm",
        defaults["accessory_slide_mm"],
        strict=strict,
    )
    slide_lo, slide_hi = ACCESSORY_SLIDE_RANGE
    slide = _snap(_clamp(slide, slide_lo, slide_hi), 0.5, 1)

    return {
        "schema_version": SCHEMA_VERSION,
        "glasses": glasses,
        "accessory_visible": visible,
        "accessory_variant": variant,
        "frame_size_percent": frame_percent,
        "accessory_travel_mm": travel,
        "glasses_offset_mm": offsets,
        "accessory_slide_mm": slide,
    }


def load_viewer_config(
    path: Path = CONFIG_PATH,
    *,
    allowed_glasses: Iterable[str] | None = None,
    default_glasses: str | None = None,
    strict: bool = True,
) -> dict[str, Any]:
    if not path.exists():
        return normalize_viewer_config(
            default_viewer_config(default_glasses),
            allowed_glasses=allowed_glasses,
            default_glasses=default_glasses,
            strict=False,
        )
    raw = json.loads(path.read_text(encoding="utf-8"))
    return normalize_viewer_config(
        raw,
        allowed_glasses=allowed_glasses,
        default_glasses=default_glasses,
        strict=strict,
    )


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=str(path.parent),
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def write_viewer_config(
    raw: Any,
    path: Path = CONFIG_PATH,
    *,
    allowed_glasses: Iterable[str] | None = None,
    default_glasses: str | None = None,
) -> dict[str, Any]:
    config = normalize_viewer_config(
        raw,
        allowed_glasses=allowed_glasses,
        default_glasses=default_glasses,
        strict=True,
    )
    atomic_write_text(path, json.dumps(config, ensure_ascii=False, indent=2) + "\n")
    return config
