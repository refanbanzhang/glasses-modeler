"""Parameter definitions for the NOSEFREE temple-pad support scheme (E).

All lengths are millimetres, angles are degrees.  ``params/E.json`` is
self-contained: it carries the shared baseline parameters plus the scheme's
own adjustment parameters.  Edit the JSON file and re-run ``generate.py`` to
rebuild the CAD, STEP assemblies and STL parts.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
PARAMS_DIR = ROOT / "params"

SCHEMES = ("E",)

MODEL_NAMES = {
    "E": "NOSEFREE_E_TEMPLE_SUPPORT",
}

SCHEME_TITLES = {
    "E": "颞侧接触垫支撑式（无鼻托）",
}

# Shared baseline.  The front frame is 142 mm overall: 132 mm of rims and
# bridge gap, plus a 5 mm hinge end-piece on each side.
COMMON_DEFAULTS: dict[str, float] = {
    "front_total_width": 142.0,
    "lens_width": 52.0,
    "lens_height": 40.0,
    "rim_gap": 16.0,
    "rim_wall": 3.0,
    "frame_thickness": 4.0,
    "lens_thickness": 1.5,
    "rim_corner_radius": 4.5,
    "frame_fillet": 0.6,
    "hinge_z": 8.0,
    "temple_length": 135.0,
    "nose_clearance": 4.0,
    "front_y": -13.5,
    "frame_tilt_deg": 3.0,
    "head_width": 152.0,
    "head_length": 190.0,
    "head_height": 195.0,
    "nasion_y": 3.0,
}

SCHEME_DEFAULTS: dict[str, dict[str, Any]] = {
    "E": {
        # temple-pad support: conformal silicone pads on the inner face of the temples
        "temple_width": 4.8,
        "temple_thickness": 3.0,
        "temple_ear_drop": 23.0,
        "temple_pad_center_y": 46.0,
        "temple_pad_center_z": 10.0,
        "temple_pad_length": 18.0,
        "temple_pad_height": 13.0,
        "temple_pad_thickness": 2.6,
        "temple_pad_gap": 0.1,
    },
}

# Parameter metadata used by docs / gallery.  (min, max, step, unit, group, label)
PARAM_META: dict[str, tuple[Any, Any, Any, str, str, str]] = {
    # shared
    "front_total_width": (136.0, 150.0, 0.5, "mm", "统一前框", "前框总宽"),
    "lens_width": (48.0, 56.0, 0.5, "mm", "统一前框", "镜片开口宽"),
    "lens_height": (36.0, 46.0, 0.5, "mm", "统一前框", "镜片开口高"),
    "rim_gap": (12.0, 22.0, 0.5, "mm", "统一前框", "两镜圈内缘间距"),
    "rim_wall": (2.5, 4.0, 0.25, "mm", "统一前框", "镜圈壁宽"),
    "frame_thickness": (3.0, 5.0, 0.25, "mm", "统一前框", "前框厚度"),
    "lens_thickness": (1.0, 2.5, 0.25, "mm", "统一前框", "镜片厚度"),
    "rim_corner_radius": (3.0, 7.0, 0.5, "mm", "统一前框", "镜圈圆角"),
    "frame_fillet": (0.3, 1.2, 0.1, "mm", "统一前框", "前框边缘圆角"),
    "hinge_z": (4.0, 14.0, 0.5, "mm", "统一前框", "高位铰链高度"),
    "temple_length": (120.0, 150.0, 1.0, "mm", "统一前框", "镜腿初始长度"),
    "nose_clearance": (3.0, 8.0, 0.5, "mm", "安全间隙", "NOSE_CLEARANCE 鼻部名义最小间隙"),
    "front_y": (-16.0, -4.0, 0.5, "mm", "安全间隙", "前框基准 Y（负值靠前）"),
    "frame_tilt_deg": (-2.0, 8.0, 0.5, "°", "安全间隙", "前倾角"),
    "head_width": (138.0, 168.0, 1.0, "mm", "头模参考", "头宽"),
    "head_length": (170.0, 210.0, 1.0, "mm", "头模参考", "头长"),
    "head_height": (175.0, 215.0, 1.0, "mm", "头模参考", "头高"),
    "nasion_y": (-5.0, 12.0, 1.0, "mm", "头模参考", "鼻根深度位置"),
    # E: temple-pad support
    "temple_width": (3.6, 6.2, 0.2, "mm", "镜腿", "镜腿宽度（竖向）"),
    "temple_thickness": (2.2, 4.2, 0.1, "mm", "镜腿", "镜腿厚度（横向）"),
    "temple_ear_drop": (16.0, 30.0, 1.0, "mm", "镜腿", "耳弯下垂深度"),
    "temple_pad_center_y": (34.0, 60.0, 1.0, "mm", "镜腿接触垫", "接触垫中心 Y"),
    "temple_pad_center_z": (2.0, 18.0, 0.5, "mm", "镜腿接触垫", "接触垫中心 Z"),
    "temple_pad_length": (12.0, 26.0, 1.0, "mm", "镜腿接触垫", "接触垫长度（沿镜腿）"),
    "temple_pad_height": (9.0, 18.0, 0.5, "mm", "镜腿接触垫", "接触垫高度"),
    "temple_pad_thickness": (1.6, 4.0, 0.2, "mm", "镜腿接触垫", "接触垫厚度"),
    "temple_pad_gap": (0.0, 0.5, 0.05, "mm", "镜腿接触垫", "与颞部名义间隙"),
}

SCHEME_PARAM_KEYS: dict[str, list[str]] = {
    "E": [
        "temple_width", "temple_thickness", "temple_ear_drop",
        "temple_pad_center_y", "temple_pad_center_z", "temple_pad_length",
        "temple_pad_height", "temple_pad_thickness", "temple_pad_gap",
    ],
}


def default_params(scheme: str) -> dict[str, Any]:
    p: dict[str, Any] = copy.deepcopy(COMMON_DEFAULTS)
    p.update(copy.deepcopy(SCHEME_DEFAULTS[scheme]))
    return p


def load_params(scheme: str, path: Path | None = None) -> dict[str, Any]:
    p = default_params(scheme)
    f = path or (PARAMS_DIR / f"{scheme}.json")
    if f.exists():
        data = json.loads(f.read_text(encoding="utf-8"))
        p.update(data.get("parameters", data))
    return p


def write_default_params() -> None:
    PARAMS_DIR.mkdir(parents=True, exist_ok=True)
    for s in SCHEMES:
        p = default_params(s)
        doc = {
            "scheme": s,
            "model_name": MODEL_NAMES[s],
            "title_cn": SCHEME_TITLES[s],
            "units": "mm / deg",
            "parameters": p,
        }
        (PARAMS_DIR / f"{s}.json").write_text(
            json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    (PARAMS_DIR / "common.json").write_text(
        json.dumps(
            {
                "description": "统一建模基准（params/E.json 中已包含这些参数）",
                "units": "mm / deg",
                "parameters": COMMON_DEFAULTS,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def scheme_param_rows(scheme: str, params: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for k in SCHEME_PARAM_KEYS[scheme]:
        mn, mx, step, unit, group, label = PARAM_META[k]
        rows.append({
            "key": k, "label": label, "value": params[k], "min": mn, "max": mx,
            "step": step, "unit": unit, "group": group,
        })
    return rows
