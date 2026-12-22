"""Round-trip verification of the exported CAD files.

Checks, for the scheme in manifest.json:
  * assembly STEP re-imports with OpenCASCADE and contains one solid per part
  * every part id appears as a PRODUCT name in the STEP assembly
  * glasses-only STL has no triangles outside the glasses bounding box (head excluded)
  * per-part STEP re-imports as a valid single solid; STL files are non-empty
Writes reports/exports_check.json.

Usage:
    python -m nosefree.verify_exports
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import cadquery as cq
import trimesh

from .params import MODEL_NAMES, ROOT, SCHEMES

CAD = ROOT / "cad"
REPORTS = ROOT / "reports"


def _product_names(step_path: Path) -> list[str]:
    txt = step_path.read_text(errors="ignore")
    return re.findall(r"PRODUCT\('([^']*)'", txt)


def check_scheme(scheme: str, info: dict) -> dict:
    name = info["model_name"]
    part_ids = [p["id"] for p in info["parts"]]
    res: dict = {"scheme": scheme, "model_name": name, "parts_expected": len(part_ids)}

    # --- assembly STEP -------------------------------------------------
    asm_path = ROOT / info["assembly_step"]
    names = _product_names(asm_path)
    imp = cq.importers.importStep(str(asm_path))
    solids = imp.solids().vals()
    valid = sum(1 for s in solids if s.isValid())
    res["assembly_step"] = {
        "file": info["assembly_step"],
        "size_mb": round(asm_path.stat().st_size / 1e6, 2),
        "product_names": names,
        "all_parts_named": all(pid in names for pid in part_ids),
        "missing_names": [pid for pid in part_ids if pid not in names],
        "solids_imported": len(solids),
        "solids_valid": valid,
        "solid_count_ok": len(solids) == len(part_ids),
    }

    # --- glasses-only STL ----------------------------------------------
    stl_path = ROOT / info["assembly_stl"]
    m = trimesh.load(str(stl_path), force="mesh")
    b = m.bounds
    gx = max(abs(b[0][0]), abs(b[1][0]))
    # glasses-only bbox: |x| <= 90, y within [-35, 180], z within [-60, 80]; head is much larger (|x|~76 but y to 177, z to -164)
    res["assembly_stl"] = {
        "file": info["assembly_stl"],
        "size_mb": round(stl_path.stat().st_size / 1e6, 2),
        "triangles": int(len(m.faces)),
        "bounds": {"x": [round(float(b[0][0]), 2), round(float(b[1][0]), 2)],
                   "y": [round(float(b[0][1]), 2), round(float(b[1][1]), 2)],
                   "z": [round(float(b[0][2]), 2), round(float(b[1][2]), 2)]},
        "no_head_included": bool(b[0][2] > -70 and b[0][1] > -40 and b[1][1] < 185 and gx < 90),
    }

    # --- per part ------------------------------------------------------
    per_part = []
    for p in info["parts"]:
        step_p = ROOT / p["files"]["step"]
        stl_p = ROOT / p["files"]["stl"]
        prt_p = ROOT / p["files"]["print_stl"]
        imp_p = cq.importers.importStep(str(step_p))
        ps = imp_p.solids().vals()
        per_part.append({
            "id": p["id"],
            "step_solids": len(ps),
            "step_valid": bool(len(ps) == 1 and ps[0].isValid()),
            "step_kb": round(step_p.stat().st_size / 1e3, 1),
            "stl_kb": round(stl_p.stat().st_size / 1e3, 1),
            "print_stl_kb": round(prt_p.stat().st_size / 1e3, 1),
        })
    res["parts"] = per_part
    res["parts_ok"] = all(x["step_valid"] and x["stl_kb"] > 1 and x["print_stl_kb"] > 1 for x in per_part)
    res["ok"] = bool(
        res["assembly_step"]["all_parts_named"] and res["assembly_step"]["solid_count_ok"]
        and valid == len(part_ids) and res["assembly_stl"]["no_head_included"] and res["parts_ok"]
    )
    return res


def main() -> dict:
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    out = {"schemes": {}}
    for s in SCHEMES:
        r = check_scheme(s, manifest["schemes"][s])
        out["schemes"][s] = r
        a = r["assembly_step"]
        b = r["assembly_stl"]
        print(f"[{s}] {r['model_name']}: STEP solids {a['solids_imported']}/{r['parts_expected']} valid {a['solids_valid']} "
              f"names_ok={a['all_parts_named']} | glasses STL {b['triangles']} tris head_excluded={b['no_head_included']} "
              f"| parts_ok={r['parts_ok']} => OK={r['ok']}")
    out["all_ok"] = all(v["ok"] for v in out["schemes"].values())
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "exports_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ALL EXPORTS OK:", out["all_ok"])
    return out


if __name__ == "__main__":
    main()
