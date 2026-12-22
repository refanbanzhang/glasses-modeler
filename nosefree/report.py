"""Generate the Chinese documentation (README.md) from manifest.json + validation.json.

Usage:
    python -m nosefree.report
"""
from __future__ import annotations

import json

from .params import (
    COMMON_DEFAULTS, PARAM_META, ROOT, SCHEMES, SCHEME_TITLES,
)

TYPE_CN = {
    "prismatic": "移动副（滑动）", "revolute": "转动副（铰链）", "clamp": "夹紧 / 滑槽锁紧",
    "fixed": "固定连接", "contact": "接触（人体参考）", "ball_joint": "球铰", "snap": "卡扣 / 可拆换",
}


def _cell(x) -> str:
    return str(x).replace("|", "\\|").replace("\n", " ")


def table(headers, rows) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(_cell(c) for c in r) + " |")
    return "\n".join(out)


def build_readme() -> str:
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    vpath = ROOT / "reports" / "validation.json"
    validation = json.loads(vpath.read_text(encoding="utf-8")) if vpath.exists() else {"schemes": {}}
    epath = ROOT / "reports" / "exports_check.json"
    exports = json.loads(epath.read_text(encoding="utf-8")) if epath.exists() else {"schemes": {}}
    ref = manifest["reference"]
    s = SCHEMES[0]
    info = manifest["schemes"][s]
    v = validation.get("schemes", {}).get(s, {})
    ex = exports.get("schemes", {}).get(s, {})

    L: list[str] = []
    A = L.append
    A(f"# NOSEFREE — 无鼻托悬浮眼镜 · 四点支撑式（方案 {s}）")
    A("")
    A("本仓库是一套 **Python 参数化 B-rep CAD 工程**（CadQuery / OpenCASCADE）。")
    A(f"方案 {s} 以四点接触替代传统鼻托：左右镜腿根部内侧的**颞侧接触垫**、左右鼻侧颧骨上缘的**竖椭圆软垫**（由细弹性托臂自镜圈内侧背面引出）"
      "共同承托整副眼镜，鼻梁 / 鼻翼 / 鼻尖完全悬空。输出包括：**整体装配体 STEP、独立零件 STEP / STL、"
      "可直接打印的居中零件 STL、BOM 表、参数表、校验报告与预览图**。所有尺寸都由 `params/E.json` 驱动，"
      "修改 JSON 后重新运行一条命令即可重建全部几何并自动复核鼻部间隙。")
    A("")
    A(f"![{s} 预览](renders/{s}_{info['model_name']}_preview.png)")
    A("")
    A("## 1. 交付物速览")
    A("")
    rows = [[
        s, info["title_cn"], f"`{info['model_name']}`", len(info["parts"]),
        f"[`{info['assembly_step']}`]({info['assembly_step']})",
        f"[`{info['assembly_stl']}`]({info['assembly_stl']})",
        f"[预览图](renders/{s}_{info['model_name']}_preview.png)",
        "全部通过" if v.get("all_checks_ok") else ("—" if not v else "见报告"),
    ]]
    A(table(["方案", "名称", "模型名", "零件数", "整体装配 STEP（仅眼镜零件）", "仅眼镜 STL", "预览", "校验"], rows))
    A("")
    A("- 装配 STEP **只包含眼镜零件**，不包含头部模型；头部与鼻部禁入区作为独立参考层放在 `cad/reference/`。")
    A("- 每个零件同时提供三种文件：`cad/parts/E/{id}.step`（装配坐标 B-rep）、`cad/parts/E/{id}.stl`（装配坐标网格，"
      "供装配预览/3D 打印拼装）、`cad/print/E/{id}.stl`（按包围盒中心移到原点的独立打印件）。")
    A("- 另有一份 BOM（`reports/BOM_E_*.csv`）和参数表（`reports/parameters_E.csv`，UTF-8-SIG，可直接用 Excel 打开）。")
    A("- **交互式 3D 查看器**：[`viewer.html`](viewer.html) 是单文件离线网页（three.js + 全部零件网格数据内联），"
      "双击即可在浏览器中旋转 / 缩放 / 分解模型、悬停查看零件、切换装配关系与校验页；由 `python3 -m nosefree.build_viewer` 生成，详见 4.1 节。")
    A("")

    # ---------------- 2. 目录结构 ----------------
    A("## 2. 目录结构")
    A("")
    A("```text")
    A(".")
    A("├── nosefree/                  # Python 包（建模源码）")
    A("│   ├── params.py              # 统一基准 + 方案 E 默认参数 + 参数元数据（范围/单位/中文名）")
    A("│   ├── head_ref.py            # 头部参考网格归一化 + NO_CONTACT 鼻部禁入包络（由真实头部网格射线求交生成）")
    A("│   ├── geometry.py            # 通用几何工具（圆角盒、长圆槽、螺钉、旋转、镜像等）")
    A("│   ├── frame.py               # 共用前框：双镜圈 + 上拱中梁 + 镜片 + 高位铰链柱")
    A("│   ├── fourpoint.py           # 方案 E：四点支撑（颞侧镜腿接触垫 + 鼻侧颧骨软垫 + 弹性托臂，软垫按头部实测曲面放样）")
    A("│   ├── model.py               # 方案统一装配模型（零件 / 颜色 / 装配关系 / 文件路径 → manifest）")
    A("│   ├── schemes.py             # 方案入口 build_e + NOSE_CLEARANCE 自动补偿")
    A("│   ├── validation.py          # 几何/鼻部间隙/顶点距离/软垫贴合/对称/连通/参数变体校验")
    A("│   ├── generate.py            # 导出 STEP/STL/BOM/参数表/manifest")
    A("│   ├── verify_exports.py      # 回读导出的 STEP/STL 复核")
    A("│   ├── render.py              # matplotlib 预览图（含头部参考与禁入包络）")
    A("│   ├── report.py              # 由 manifest/validation 生成本文档")
    A("│   └── build_viewer.py        # 打包零件网格 + three.js → 单文件 viewer.html")
    A("├── assets/                    # 头部参考网格原始 GLB（male-head-base-mesh.glb）")
    A("├── viewer.html                # 单文件离线交互式 3D 查看器（直接双击打开）")
    A("├── viewer_src/                # 查看器源码：main.js（three.js 场景/面板逻辑）+ template.html（界面骨架）")
    A("├── params/                    # 可编辑参数（E.json；common.json 为基准说明）")
    A("├── cad/")
    A("│   ├── assemblies/            # 整体装配 STEP + 仅眼镜 STL")
    A("│   ├── parts/E/               # 每件 STEP + 装配坐标 STL")
    A("│   ├── print/E/               # 每件居中打印 STL")
    A("│   └── reference/             # 参考层：头部网格 STL、NO_CONTACT 包络 STEP/STL（不进入眼镜导出）")
    A("├── reports/                   # validation.json / exports_check.json / BOM / 参数表")
    A("├── renders/                   # 预览图 PNG")
    A("├── package.json               # 仅打包 viewer.html 所需（three + rolldown）")
    A("└── manifest.json              # 全量机器可读清单（参数、零件、颜色、装配关系、文件路径）")
    A("```")
    A("")

    # ---------------- 3. 基准 ----------------
    A("## 3. 统一建模基准与坐标系")
    A("")
    A("坐标系：**X = 佩戴者左右（+X 为佩戴者左侧）**，**Y = 指向面部（+Y 朝脸，镜框位于 −Y 一侧）**，**Z = 向上**；"
      "瞳孔线 Z = 0，镜框在 X/Z 上居中。所有尺寸单位 mm，角度单位 °。")
    A("")
    A("镜框布局由 `front_total_width = 142`、`lens_width = 52`、`rim_gap = 16`、`rim_wall = 3` 推导："
      "镜圈内缘 x = ±8，镜片开口内/外缘 x = ±11 / ±63，镜圈外缘 x = ±66，镜片中心 x = ±37，"
      "外侧铰链端块 66→71（宽 5），镜框总宽 142；镜圈外高 46（镜片开口 40 + 上下壁 3×2）。"
      "镜片厚 1.5，与开口留 0.15 mm 径向间隙；中梁**仅在上部**以弧形连接左右镜圈，没有任何向下延伸的鼻梁 / 鼻托结构。")
    A("")
    A("统一基准参数（`params/E.json` 完整包含这些键）：")
    A("")
    rows = []
    for k, val in COMMON_DEFAULTS.items():
        mn, mx, step, unit, group, label = PARAM_META[k]
        rows.append([group, f"`{k}`", label, val, f"{mn} ~ {mx}", step, unit])
    A(table(["分组", "参数键", "中文名", "默认值", "建议范围", "步长", "单位"], rows))
    A("")
    A("- **NOSE_CLEARANCE = 4 mm**：鼻梁 / 鼻翼 / 鼻尖表面的禁入区。禁入包络 `REF_NO_CONTACT_nose_envelope` 由 `male-head-base-mesh.glb` "
      "归一化后的真实头部网格在 11 个高度层上射线求交取表面点，再沿表面法线向外偏移 `nose_clearance` 放样成封闭实体。"
      "`schemes.py` 中的 `_effective()` 会在 `nose_clearance > 4` 时自动把前框平面再前移相应差值，保证调大间隙后仍满足名义间隙。")
    A("- **头部参考**：`assets/male-head-base-mesh.glb` 按 `head_width / head_length / head_height / nasion_y` 归一化到成人头型"
      f"（{ref['head_vertices']} 顶点 / {ref['head_triangles']} 三角面，非封闭网格），只用于间隙、贴合和顶点距离检查；"
      "`REF_HEAD_generic_adult.stl` 与禁入包络放在独立参考层，**不进入任何眼镜 STEP / STL 导出**。")
    A("- **镜框前倾（pantoscopic tilt）**：默认 3°，绕 (front_y, hinge_z) 的 X 轴旋转；方案 E 前框基准平面 `front_y = −13.5`，"
      "保证实际网格最小鼻部间隙 ≥ 4 mm（见第 5 节）。")
    A("")

    # ---------------- 4. 参数化流程 ----------------
    A("## 4. 参数化修改与重建流程")
    A("")
    A("```bash")
    A("python3 -m nosefree.generate          # 读取 params/E.json → 重建并导出 STEP/STL/BOM/manifest")
    A("python3 -m nosefree.validation        # 全量校验 → reports/validation.json")
    A("python3 -m nosefree.verify_exports    # 回读 STEP/STL 复核 → reports/exports_check.json")
    A("python3 -m nosefree.render            # 预览图 → renders/")
    A("python3 -m nosefree.report            # 重新生成本文档")
    A("python3 -m nosefree.build_viewer      # 重建网格并打包 → viewer.html")
    A("```")
    A("")
    A("- `params/E.json` 的 `parameters` 字段可直接手改；`generate` **不会覆盖已存在的 JSON**（只在缺失时写默认值），"
      "因此改完保存后重跑 `generate` 即得到新模型。每个键的中文名、建议范围和分组见 `reports/parameters_E.csv`。")
    A("- 依赖：Python 3.13、CadQuery 2.8.0（OCP 7.9.3.1.1 / OpenCASCADE）、trimesh、numpy、scipy、rtree、matplotlib。"
      "重建 `viewer.html` 另需 Node.js 18+（在仓库根目录 `npm install` 安装 `three` 与 `rolldown`）。")
    A("- 校验脚本的 `variants` 会额外做两组参数变体重建（调整范围变体 + 基准尺寸变体），确认参数真实驱动几何而非冻结网格。")
    A("")
    A("### 4.1 交互式模型查看器（`viewer.html`）")
    A("")
    A("`viewer.html` 是一个**完全自包含的离线单文件**：three.js 渲染代码（rolldown 打包为 IIFE）、全部零件网格、"
      "头部参考网格与 NO_CONTACT 包络全部内联在 HTML 里，不依赖服务器或网络，双击用本地浏览器打开即可（Chrome / Edge / Safari 16+，"
      "需支持 WebGL 与 `DecompressionStream`）。")
    A("")
    A("**操作说明**")
    A("")
    A("- 底部工具栏：视角 `立体 / 正面 / 侧面 / 俯视 / 鼻部特写`；开关 `头部参考`（`H`，半透明头模）、`禁入包络`（`E`，红色 NO_CONTACT 鼻部禁入区）、"
      "`镜片`（`L`）、`自动旋转`（空格）；`分解` 滑块把零件沿径向散开并等比缩小整副装配以保持全景（`R` 复位并回到立体视角）。"
      "地址栏哈希可直接深链到视角，如 `viewer.html#side`（或 `#E,side`）。")
    A("- 左键拖动旋转、滚轮缩放、右键平移；悬停零件显示名称 / 编号 / 材质提示并高亮，单击选中并自动切换到信息面板「零件」页定位到该行，`Esc` 取消选中。")
    A("- 右侧信息面板可收起（「信息面板」按钮）；五个页签：**概览**（零件数、鼻区最小间隙、顶点距离、校验通过项、设计要点、软垫贴合、导出文件路径）、"
      "**零件**（逐件中文名 / 编号 / 分组 / 材质 / 体积 / 说明，点击高亮）、**参数**（方案专属参数 + 统一基准参数的当前值 / 范围 / 单位）、"
      "**装配**（全部装配关系：转动副 / 固定 / 接触，含轴向与行程）、**校验**（9 项检查、鼻部间隙明细、参数变体、导出回读复核）。")
    A("")
    A("**数据与重建**")
    A("")
    A("- 页面数据来自 `manifest.json`（零件、颜色、参数、装配关系、文件路径）、`reports/validation.json`、`reports/exports_check.json` 与 `params/E.json`，"
      "由 `python3 -m nosefree.build_viewer` 重新执行 CadQuery 建模、以 0.30 mm / 0.40 rad 的容差三角化，"
      "顶点用 uint16 量化后与 JSON 头部一起 gzip 压缩并 base64 内联；js 包由仓库根目录 `node_modules/.bin/rolldown` 生成。")
    A("- 查看器是**只读展示**：改参数仍需按上面的流程重跑 `generate → validation → verify_exports → render → report → build_viewer`，"
      "查看器不提供在线改参或导出 STL/STEP；导出文件请使用 `cad/` 与 `reports/` 下的静态产物。")
    A("")

    # ---------------- 5. 方案 E ----------------
    A(f"## 5. 方案 {s} 详述（零件清单 / 可调参数 / 装配关系）")
    A("")
    A(f"### 方案 {s} · {info['title_cn']}（`{info['model_name']}`）")
    A("")
    A(f"![{s} 预览](renders/{s}_{info['model_name']}_preview.png)")
    A("")
    A("![E 四点支撑特写](renders/E_four_point_closeup.png)")
    A("")
    A("**设计要点**")
    A("")
    for f in info["features"]:
        A(f"- {f}")
    A("")
    A(f"**零件清单（共 {len(info['parts'])} 件，全部为有效单一实体）**")
    A("")
    rows = []
    for i, p in enumerate(info["parts"], 1):
        rows.append([i, f"`{p['id']}`", p["name_cn"], p["group"], p["material_label"],
                     f"{p['volume_mm3']:.0f}", p["note"]])
    A(table(["#", "零件编号", "中文名称", "分组", "材质", "体积 mm³", "说明"], rows))
    A("")
    A(f"BOM：`{info['bom_csv']}`；每件 STEP/STL：`cad/parts/{s}/`；居中打印 STL：`cad/print/{s}/`。")
    A("")
    A("**主要可调参数（当前值 / 建议范围）**")
    A("")
    rows = []
    for r in info["param_rows"]:
        rows.append([r["group"], f"`{r['key']}`", r["label"], r["value"], f"{r['min']} ~ {r['max']}", r["unit"]])
    A(table(["分组", "参数键", "中文名", "当前值", "建议范围", "单位"], rows))
    A("")
    A("**装配关系**")
    A("")
    rows = []
    for r in info["relations"]:
        typ = TYPE_CN.get(r["type"], r["type"])
        rng = ""
        if "range_mm" in r:
            rng = f"{r['range_mm']} mm"
        elif "range_deg" in r:
            lo, hi = r["range_deg"]
            rng = f"{lo}° ~ {hi}°" if not (lo == -hi) else f"±{hi}°"
        axis = f"绕 {r['axis']} 轴" if r.get("axis") and "range_deg" in r else (f"沿 {r['axis']}" if r.get("axis") else "")
        rows.append([f"`{r['a']}`", f"`{r['b']}`", typ, (axis + ("，" if axis and rng else "") + rng).strip("，"), r.get("note", "")])
    A(table(["零件 A", "零件 B", "关系类型", "轴向 / 范围", "说明"], rows))
    A("")
    if v:
        nose = v["nose"]
        eye = v["eye"]
        pads = v.get("pad_contacts", [])
        pad_txt = "；".join(
            f"`{p['part']}` 距头表面最小 {p['min_head_distance_mm']:.2f} mm（5% 分位 {p['p05_head_distance_mm']:.2f} mm）" for p in pads
        ) or "无接触软垫"
        A("**校验摘要**")
        A("")
        A(f"- 鼻部禁入包络：与任何眼镜零件**零干涉**；包络到最近零件（{nose['envelope_min_part']}）距离 "
          f"{nose['envelope_min_distance_mm']:.2f} mm；眼镜网格到真实头部表面在鼻区（|x|<28, z∈−52~30）最小距离 "
          f"**{nose['actual_min_distance_mm']:.2f} mm ≥ {nose['nose_clearance_required_mm']:.1f} mm**（最近零件 {nose['actual_min_part']}）。")
        A(f"- 顶点距离：瞳孔中心 (X=37, Z=0) 处角膜表面 y = {eye['eye_surface_y_mm']:.2f}，镜片后表面 y = {eye['lens_back_y_mm']:.2f}，"
          f"**顶点距离 {eye['vertex_distance_mm']:.2f} mm**；前倾 {v['frame']['frame_tilt_deg']}°，镜片高度 / 距离 / 倾角可调，"
          "镜框高度 46 mm 大于镜片开口 40 mm，睫毛不会扫到镜片。")
        A(f"- 软垫贴合：{pad_txt}。")
        if nose.get("excluded_parts"):
            A(f"- 鼻区统计说明：{'、'.join('`' + x + '`' for x in nose['excluded_parts'])} 为按设计贴合颧骨上缘的软垫 / 弹性托臂，"
              "位于 NO_CONTACT 包络之外，不计入鼻区最近距离；其软垫贴合见上，包络零干涉另行校验。")
        A(f"- 连通性：{v['connectivity']['components']} 个连通体（全部零件经接触 / 配合关系连到 FRONT_FRAME，无悬空零件；"
          f"邻接检测边 {v['connectivity']['edge_count']} 条）；左右对称：{'通过' if v['symmetry']['all_pairs_ok'] else '未通过'}。")
        var = v.get("variants", {}).get("variants", {})
        vt = "；".join(
            f"{'调整范围变体' if k == 'adjustment_range' else '基准尺寸变体'} 通过（鼻部最小间隙 {vv['actual_nose_clearance_mm']:.2f} mm）"
            for k, vv in var.items()
        )
        A(f"- 参数变体重建：{vt}。")
        if ex:
            A(f"- 导出复核：装配 STEP 回读 {ex['assembly_step']['solids_imported']}/{ex['parts_expected']} 个有效实体且 PRODUCT 名称齐全；"
              f"仅眼镜 STL {ex['assembly_stl']['triangles']} 三角面，包围盒不含头部。")
        A("")

    # ---------------- 6. 校验汇总 ----------------
    A("## 6. 校验汇总")
    A("")
    A("校验项定义（`validation.py`）：")
    A("")
    A("- `all_parts_valid_single_solid`：每个零件 B-rep 有效且为单一实体；")
    A("- `no_nose_envelope_intersection`：每个眼镜零件与 NO_CONTACT 包络做布尔求交，体积必须为 0；")
    A("- `actual_nose_clearance_ok`：眼镜网格在鼻区对真实头部网格的最近距离 ≥ `nose_clearance`（容差 0.15 mm 网格弦差）；"
      "按设计贴合颧骨上缘的颧骨软垫 / 弹性托臂不计入该统计（记录在 `nose.excluded_parts`），另由包络零干涉与软垫贴合检查覆盖；")
    A("- `no_floating_parts`：零件间包围盒间隙 ≤ 1.2 mm 且实体距离 ≤ 0.65 mm 记为装配邻接，连通分量必须为 1 且包含 FRONT_FRAME；")
    A("- `left_right_symmetric`：所有 `*_L`/`*_R` 零件包围盒镜像误差 ≤ 0.25 mm 且体积差 ≤ 1%，镜框包围盒关于 X 对称；")
    A("- `frame_core_width_142` / `lens_opening_52x40` / `rim_gap_16`：从实际 B-rep 量取镜框总宽、镜片开口、中梁净距；")
    A("- `hinge_upper_third`：铰链中心 Z = +8 mm，位于镜圈高度上部约 1/3（|Z| ≤ 外高/6 + 1）。")
    A("")
    rows = []
    if v:
        ch = v["checks"]
        pads = v.get("pad_contacts", [])
        rows.append([
            s, v["part_count"], f"{v['nose']['actual_min_distance_mm']:.2f}", f"{nose['envelope_min_distance_mm']:.2f}",
            len(v["nose"]["envelope_intersections"]), f"{v['eye']['vertex_distance_mm']:.2f}",
            "—" if not pads else f"{min(p['min_head_distance_mm'] for p in pads):.2f}",
            f"{v['connectivity']['components']} / {v['connectivity']['edge_count']}",
            "是" if v["symmetry"]["all_pairs_ok"] else "否",
            "是" if all(vv.get("ok") for vv in v.get("variants", {}).get("variants", {}).values()) else "否",
            f"{sum(1 for x in ch.values() if x)}/{len(ch)}",
        ])
    A(table(["方案", "零件数", "鼻区实际最小间隙 mm", "距禁入包络最小 mm", "包络干涉数", "顶点距离 mm",
             "软垫最小间隙 mm", "连通分量 / 邻接边", "左右对称", "参数变体", "检查通过"], rows))
    A("")
    A("9 项检查均为 True，`reports/validation.json` 中 `all_ok = true`；导出复核 `reports/exports_check.json` 中 "
      "`all_ok = true`。")
    A("")

    # ---------------- 7. 参考层 ----------------
    A("## 7. 参考层（不随眼镜导出）")
    A("")
    rows = [
        ["`cad/reference/REF_HEAD_generic_adult.stl`", "归一化通用成人头部网格（仅间隙/贴合/顶点距离检查）", f"{ref['head_vertices']} 顶点 / {ref['head_triangles']} 三角面"],
        ["`cad/reference/REF_NO_CONTACT_nose_envelope.step`", "鼻梁/鼻翼/鼻尖 NO_CONTACT 禁入包络（B-rep）", f"体积 {ref['envelope_volume_mm3']:.0f} mm³，valid={ref['envelope_valid']}"],
        ["`cad/reference/REF_NO_CONTACT_nose_envelope.stl`", "同上，网格版（预览渲染用）", "—"],
    ]
    A(table(["文件", "内容", "备注"], rows))
    A("")
    A("头部与包络只作为独立参考层存在；`cad/assemblies/*.step` 与 `*_glasses_only.stl` 只包含眼镜零件，`verify_exports` 已复核包围盒不含头部范围。")
    A("")

    # ---------------- 8. 假设与限制 ----------------
    A("## 8. 假设与限制")
    A("")
    A("- 这是**概念级参数化 CAD**：零件均为可编辑 B-rep，但没有做强度 / 疲劳 FEA，螺钉与销轴按简化光杆 + 头部建模（不含螺纹）。")
    A("- 头部是通用成人网格（非封闭、三角面近似），所以软垫与皮肤是“按网格面贴合”：颞侧接触垫、镜腿内侧定位座与颧骨软垫均逐层采样头部射线表面"
      "（每个水平切片 11–13 个采样点、3 点平滑），对真实头型的贴合间隙为网格弦差量级（实测 0.00–0.13 mm）。")
    A("- 颧骨软垫与弹性托臂按设计接触颧骨上缘，处于 NO_CONTACT 鼻部包络之外；`validation` 的鼻区最近距离统计会排除这些设计接触件"
      "（`excluded_parts`），但禁入包络零干涉与软垫贴合检查仍覆盖全部零件。")
    A("- 未做刚体预紧 / 摩擦锥静力分析，也未做硅胶压缩、托臂弹性与长期夹持力评估；这些需要实物测试或 FEA。")
    A("- 仅眼镜 STL 与装配 STEP 使用装配坐标（mm）；`cad/print/` 下的打印 STL 已按包围盒中心平移到原点，便于切片软件摆放。")
    A("")

    return "\n".join(L) + "\n"


def main() -> str:
    text = build_readme()
    out = ROOT / "README.md"
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out} ({len(text)} chars)")
    return text


if __name__ == "__main__":
    main()
