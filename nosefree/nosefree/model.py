"""Data containers for a generated scheme."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import cadquery as cq


MATERIALS: dict[str, dict[str, Any]] = {
    "frame": {"label": "前框 · 深空蓝醋酸板材", "color": (0.16, 0.23, 0.32), "hex": "#293B52"},
    "lens": {"label": "镜片 · 浅蓝透明 PC", "color": (0.55, 0.78, 0.92), "hex": "#8CC7EB", "alpha": 0.38},
    "temple": {"label": "承力梁/侧臂 · 钛合金", "color": (0.25, 0.52, 0.58), "hex": "#408594"},
    "metal": {"label": "滑块/转轴 · 缎面铝", "color": (0.68, 0.72, 0.76), "hex": "#ADB8C2"},
    "lock": {"label": "锁紧件 · 阳极橙", "color": (0.93, 0.56, 0.25), "hex": "#ED8F40"},
    "pad": {"label": "软垫 · 医用硅胶", "color": (0.87, 0.83, 0.76), "hex": "#DED4C2"},
    "grip": {"label": "接触垫 · 亲肤硅胶", "color": (0.90, 0.42, 0.32), "hex": "#E66B52"},
}


@dataclass
class Part:
    id: str
    name_cn: str
    name_en: str
    group: str
    solid: cq.Shape
    material: str = "metal"
    note: str = ""
    layer: str = "glasses"  # glasses | head_reference | no_contact
    role: str = "part"      # part | fastener | pad | lens

    def bbox(self) -> dict[str, list[float]]:
        bb = self.solid.BoundingBox()
        return {
            "x": [round(bb.xmin, 3), round(bb.xmax, 3)],
            "y": [round(bb.ymin, 3), round(bb.ymax, 3)],
            "z": [round(bb.zmin, 3), round(bb.zmax, 3)],
        }


@dataclass
class SchemeBuild:
    scheme: str
    model_name: str
    title_cn: str
    params: dict[str, Any]
    parts: list[Part] = field(default_factory=list)
    relations: list[dict[str, Any]] = field(default_factory=list)
    features: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def add(self, part: Part) -> Part:
        self.parts.append(part)
        return part

    def glasses_parts(self) -> list[Part]:
        return [p for p in self.parts if p.layer == "glasses"]

    def get(self, part_id: str) -> Part:
        for p in self.parts:
            if p.id == part_id:
                return p
        raise KeyError(part_id)
