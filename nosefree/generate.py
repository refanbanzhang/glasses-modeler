"""Generate the NOSEFREE four-point support scheme (E): STEP assembly, part STEP/STL, print STL, BOM and manifest.

Usage:
    python -m nosefree.generate
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import time
from pathlib import Path
from typing import Any

import cadquery as cq

from .head_ref import export_head_reference
from .model import MATERIALS, Part, SchemeBuild
from .params import (
    MODEL_NAMES, PARAMS_DIR, ROOT, SCHEME_PARAM_KEYS, SCHEME_TITLES, SCHEMES,
    load_params, scheme_param_rows, write_default_params,
)
from .schemes import BUILDERS

CAD = ROOT / "cad"
REPORTS = ROOT / "reports"


def _color(mat: str) -> cq.Color:
    r, g, b = MATERIALS[mat]["color"]
    return cq.Color(r, g, b, MATERIALS[mat].get("alpha", 1.0))


def export_assembly_step(build: SchemeBuild, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    asm = cq.Assembly(name=build.model_name)
    for part in build.glasses_parts():
        asm.add(part.solid, name=part.id, color=_color(part.material))
    asm.save(str(path))


def export_part_files(build: SchemeBuild, scheme: str) -> dict[str, dict[str, str]]:
    parts_dir = CAD / "parts" / scheme
    print_dir = CAD / "print" / scheme
    parts_dir.mkdir(parents=True, exist_ok=True)
    print_dir.mkdir(parents=True, exist_ok=True)
    out: dict[str, dict[str, str]] = {}
    for part in build.glasses_parts():
        step_p = parts_dir / f"{part.id}.step"
        stl_p = parts_dir / f"{part.id}.stl"
        prt_p = print_dir / f"{part.id}.stl"
        cq.exporters.export(part.solid, str(step_p), exportType="STEP")
        cq.exporters.export(part.solid, str(stl_p), tolerance=0.08, angularTolerance=0.15)
        bb = part.solid.BoundingBox()
        center = ((bb.xmin + bb.xmax) / 2.0, (bb.ymin + bb.ymax) / 2.0, (bb.zmin + bb.zmax) / 2.0)
        centered = part.solid.translate((-center[0], -center[1], -center[2]))
        cq.exporters.export(centered, str(prt_p), tolerance=0.08, angularTolerance=0.15)
        out[part.id] = {
            "step": str(step_p.relative_to(ROOT)),
            "stl": str(stl_p.relative_to(ROOT)),
            "print_stl": str(prt_p.relative_to(ROOT)),
        }
    return out


def export_assembly_stl(build: SchemeBuild, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    comp = cq.Compound.makeCompound([p.solid for p in build.glasses_parts()])
    cq.exporters.export(comp, str(path), tolerance=0.08, angularTolerance=0.15)


def write_bom(build: SchemeBuild, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["方案", "零件编号", "中文名称", "English name", "分组", "材质", "类型", "数量",
                    "体积 mm³", "包围盒 X", "包围盒 Y", "包围盒 Z", "说明"])
        for p in build.glasses_parts():
            bb = p.solid.BoundingBox()
            w.writerow([
                build.scheme, p.id, p.name_cn, p.name_en, p.group, MATERIALS[p.material]["label"],
                p.role, 1, round(float(p.solid.Volume()), 1),
                f"{bb.xmin:.1f}..{bb.xmax:.1f}", f"{bb.ymin:.1f}..{bb.ymax:.1f}", f"{bb.zmin:.1f}..{bb.zmax:.1f}",
                p.note,
            ])


def write_params_csv(scheme: str, p: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["方案", "参数", "中文名称", "当前值", "单位", "最小", "最大", "步长", "分组"])
        for row in scheme_param_rows(scheme, p):
            w.writerow([scheme, row["key"], row["label"], row["value"], row["unit"], row["min"], row["max"], row["step"], row["group"]])
        # shared params as well
        from .params import COMMON_DEFAULTS, PARAM_META
        for k in COMMON_DEFAULTS:
            mn, mx, step, unit, group, label = PARAM_META[k]
            w.writerow([scheme, k, label, p[k], unit, mn, mx, step, group])


def generate(schemes: list[str] | None = None) -> dict[str, Any]:
    schemes = schemes or list(SCHEMES)
    # create default JSON only when missing (never overwrite user edits)
    for s in schemes:
        if not (PARAMS_DIR / f"{s}.json").exists():
            write_default_params()
            break
    if not (PARAMS_DIR / "common.json").exists():
        write_default_params()

    CAD.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    ref_info = export_head_reference(CAD / "reference")
    for k in ("head_stl", "no_contact_step", "no_contact_stl"):
        try:
            ref_info[k] = str(Path(ref_info[k]).resolve().relative_to(ROOT))
        except ValueError:
            pass

    manifest: dict[str, Any] = {"reference": ref_info, "schemes": {}}
    for s in schemes:
        t0 = time.time()
        p = load_params(s)
        build = BUILDERS[s](p)
        name = MODEL_NAMES[s]
        asm_step = CAD / "assemblies" / f"{name}.step"
        asm_stl = CAD / "assemblies" / f"{name}_glasses_only.stl"
        export_assembly_step(build, asm_step)
        export_assembly_stl(build, asm_stl)
        files = export_part_files(build, s)
        write_bom(build, REPORTS / f"BOM_{s}_{name}.csv")
        write_params_csv(s, p, REPORTS / f"parameters_{s}.csv")

        parts = []
        for part in build.glasses_parts():
            mat = MATERIALS[part.material]
            bb = part.solid.BoundingBox()
            parts.append({
                "id": part.id, "name_cn": part.name_cn, "name_en": part.name_en,
                "group": part.group, "material": part.material, "material_label": mat["label"],
                "color": mat["hex"], "alpha": mat.get("alpha", 1.0), "role": part.role, "note": part.note,
                "volume_mm3": round(float(part.solid.Volume()), 1),
                "bbox": {"x": [round(bb.xmin, 2), round(bb.xmax, 2)],
                         "y": [round(bb.ymin, 2), round(bb.ymax, 2)],
                         "z": [round(bb.zmin, 2), round(bb.zmax, 2)]},
                "files": files[part.id],
            })
        manifest["schemes"][s] = {
            "scheme": s, "model_name": name, "title_cn": SCHEME_TITLES[s],
            "parameters": p, "param_rows": scheme_param_rows(s, p),
            "parts": parts, "features": build.features, "relations": build.relations,
            "assembly_step": str(asm_step.relative_to(ROOT)),
            "assembly_stl": str(asm_stl.relative_to(ROOT)),
            "bom_csv": str((REPORTS / f"BOM_{s}_{name}.csv").relative_to(ROOT)),
            "seconds": round(time.time() - t0, 1),
        }
        print(f"[{s}] {name}: {len(parts)} parts, STEP + STL exported in {time.time()-t0:.1f}s")

    mpath = ROOT / "manifest.json"
    mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scheme", choices=list(SCHEMES), action="append")
    args = ap.parse_args()
    generate(args.scheme)