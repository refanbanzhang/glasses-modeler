# NOSEFREE — 无鼻托悬浮眼镜 · 四点支撑式（方案 E）

本仓库是一套 **Python 参数化 B-rep CAD 工程**（CadQuery / OpenCASCADE）。
方案 E 以四点接触替代传统鼻托：左右镜腿根部内侧的**颞侧接触垫**、左右鼻侧颧骨上缘的**竖椭圆软垫**（由细弹性托臂自镜圈内侧背面引出）共同承托整副眼镜，鼻梁 / 鼻翼 / 鼻尖完全悬空。输出包括：**整体装配体 STEP、独立零件 STEP / STL、可直接打印的居中零件 STL、BOM 表、参数表、校验报告与预览图**。所有尺寸都由 `params/E.json` 驱动，修改 JSON 后重新运行一条命令即可重建全部几何并自动复核鼻部间隙。

![E 预览](renders/E_NOSEFREE_E_FOURPOINT_SUPPORT_preview.png)

## 1. 交付物速览

| 方案 | 名称 | 模型名 | 零件数 | 整体装配 STEP（仅眼镜零件） | 仅眼镜 STL | 预览 | 校验 |
|---|---|---|---|---|---|---|---|
| E | 四点支撑式（颞侧 + 颧骨上缘） | `NOSEFREE_E_FOURPOINT_SUPPORT` | 13 | [`cad/assemblies/NOSEFREE_E_FOURPOINT_SUPPORT.step`](cad/assemblies/NOSEFREE_E_FOURPOINT_SUPPORT.step) | [`cad/assemblies/NOSEFREE_E_FOURPOINT_SUPPORT_glasses_only.stl`](cad/assemblies/NOSEFREE_E_FOURPOINT_SUPPORT_glasses_only.stl) | [预览图](renders/E_NOSEFREE_E_FOURPOINT_SUPPORT_preview.png) | 全部通过 |

- 装配 STEP **只包含眼镜零件**，不包含头部模型；头部与鼻部禁入区作为独立参考层放在 `cad/reference/`。
- 每个零件同时提供三种文件：`cad/parts/E/{id}.step`（装配坐标 B-rep）、`cad/parts/E/{id}.stl`（装配坐标网格，供装配预览/3D 打印拼装）、`cad/print/E/{id}.stl`（按包围盒中心移到原点的独立打印件）。
- 另有一份 BOM（`reports/BOM_E_*.csv`）和参数表（`reports/parameters_E.csv`，UTF-8-SIG，可直接用 Excel 打开）。
- **交互式 3D 查看器**：[`viewer.html`](viewer.html) 是单文件离线网页（three.js + 全部零件网格数据内联），双击即可在浏览器中旋转 / 缩放 / 分解模型、悬停查看零件、切换装配关系与校验页；由 `python3 -m nosefree.build_viewer` 生成，详见 4.1 节。

## 2. 目录结构

```text
.
├── nosefree/                  # Python 包（建模源码）
│   ├── params.py              # 统一基准 + 方案 E 默认参数 + 参数元数据（范围/单位/中文名）
│   ├── head_ref.py            # 头部参考网格归一化 + NO_CONTACT 鼻部禁入包络（由真实头部网格射线求交生成）
│   ├── geometry.py            # 通用几何工具（圆角盒、长圆槽、螺钉、旋转、镜像等）
│   ├── frame.py               # 共用前框：双镜圈 + 上拱中梁 + 镜片 + 高位铰链柱
│   ├── fourpoint.py           # 方案 E：四点支撑（颞侧镜腿接触垫 + 鼻侧颧骨软垫 + 弹性托臂，软垫按头部实测曲面放样）
│   ├── model.py               # 方案统一装配模型（零件 / 颜色 / 装配关系 / 文件路径 → manifest）
│   ├── schemes.py             # 方案入口 build_e + NOSE_CLEARANCE 自动补偿
│   ├── validation.py          # 几何/鼻部间隙/顶点距离/软垫贴合/对称/连通/参数变体校验
│   ├── generate.py            # 导出 STEP/STL/BOM/参数表/manifest
│   ├── verify_exports.py      # 回读导出的 STEP/STL 复核
│   ├── render.py              # matplotlib 预览图（含头部参考与禁入包络）
│   ├── report.py              # 由 manifest/validation 生成本文档
│   └── build_viewer.py        # 打包零件网格 + three.js → 单文件 viewer.html
├── assets/                    # 头部参考网格原始 GLB（male-head-base-mesh.glb）
├── viewer.html                # 单文件离线交互式 3D 查看器（直接双击打开）
├── viewer_src/                # 查看器源码：main.js（three.js 场景/面板逻辑）+ template.html（界面骨架）
├── params/                    # 可编辑参数（E.json；common.json 为基准说明）
├── cad/
│   ├── assemblies/            # 整体装配 STEP + 仅眼镜 STL
│   ├── parts/E/               # 每件 STEP + 装配坐标 STL
│   ├── print/E/               # 每件居中打印 STL
│   └── reference/             # 参考层：头部网格 STL、NO_CONTACT 包络 STEP/STL（不进入眼镜导出）
├── reports/                   # validation.json / exports_check.json / BOM / 参数表
├── renders/                   # 预览图 PNG
├── package.json               # 仅打包 viewer.html 所需（three + rolldown）
└── manifest.json              # 全量机器可读清单（参数、零件、颜色、装配关系、文件路径）
```

## 3. 统一建模基准与坐标系

坐标系：**X = 佩戴者左右（+X 为佩戴者左侧）**，**Y = 指向面部（+Y 朝脸，镜框位于 −Y 一侧）**，**Z = 向上**；瞳孔线 Z = 0，镜框在 X/Z 上居中。所有尺寸单位 mm，角度单位 °。

镜框布局由 `front_total_width = 142`、`lens_width = 52`、`rim_gap = 16`、`rim_wall = 3` 推导：镜圈内缘 x = ±8，镜片开口内/外缘 x = ±11 / ±63，镜圈外缘 x = ±66，镜片中心 x = ±37，外侧铰链端块 66→71（宽 5），镜框总宽 142；镜圈外高 46（镜片开口 40 + 上下壁 3×2）。镜片厚 1.5，与开口留 0.15 mm 径向间隙；中梁**仅在上部**以弧形连接左右镜圈，没有任何向下延伸的鼻梁 / 鼻托结构。

统一基准参数（`params/E.json` 完整包含这些键）：

| 分组 | 参数键 | 中文名 | 默认值 | 建议范围 | 步长 | 单位 |
|---|---|---|---|---|---|---|
| 统一前框 | `front_total_width` | 前框总宽 | 142.0 | 136.0 ~ 150.0 | 0.5 | mm |
| 统一前框 | `lens_width` | 镜片开口宽 | 52.0 | 48.0 ~ 56.0 | 0.5 | mm |
| 统一前框 | `lens_height` | 镜片开口高 | 40.0 | 36.0 ~ 46.0 | 0.5 | mm |
| 统一前框 | `rim_gap` | 两镜圈内缘间距 | 16.0 | 12.0 ~ 22.0 | 0.5 | mm |
| 统一前框 | `rim_wall` | 镜圈壁宽 | 3.0 | 2.5 ~ 4.0 | 0.25 | mm |
| 统一前框 | `frame_thickness` | 前框厚度 | 4.0 | 3.0 ~ 5.0 | 0.25 | mm |
| 统一前框 | `lens_thickness` | 镜片厚度 | 1.5 | 1.0 ~ 2.5 | 0.25 | mm |
| 统一前框 | `rim_corner_radius` | 镜圈圆角 | 4.5 | 3.0 ~ 7.0 | 0.5 | mm |
| 统一前框 | `frame_fillet` | 前框边缘圆角 | 0.6 | 0.3 ~ 1.2 | 0.1 | mm |
| 统一前框 | `hinge_z` | 高位铰链高度 | 8.0 | 4.0 ~ 14.0 | 0.5 | mm |
| 统一前框 | `temple_length` | 镜腿初始长度 | 135.0 | 120.0 ~ 150.0 | 1.0 | mm |
| 安全间隙 | `nose_clearance` | NOSE_CLEARANCE 鼻部名义最小间隙 | 4.0 | 3.0 ~ 8.0 | 0.5 | mm |
| 安全间隙 | `front_y` | 前框基准 Y（负值靠前） | -13.5 | -16.0 ~ -4.0 | 0.5 | mm |
| 安全间隙 | `frame_tilt_deg` | 前倾角 | 3.0 | -2.0 ~ 8.0 | 0.5 | ° |
| 头模参考 | `head_width` | 头宽 | 152.0 | 138.0 ~ 168.0 | 1.0 | mm |
| 头模参考 | `head_length` | 头长 | 190.0 | 170.0 ~ 210.0 | 1.0 | mm |
| 头模参考 | `head_height` | 头高 | 195.0 | 175.0 ~ 215.0 | 1.0 | mm |
| 头模参考 | `nasion_y` | 鼻根深度位置 | 3.0 | -5.0 ~ 12.0 | 1.0 | mm |

- **NOSE_CLEARANCE = 4 mm**：鼻梁 / 鼻翼 / 鼻尖表面的禁入区。禁入包络 `REF_NO_CONTACT_nose_envelope` 由 `male-head-base-mesh.glb` 归一化后的真实头部网格在 11 个高度层上射线求交取表面点，再沿表面法线向外偏移 `nose_clearance` 放样成封闭实体。`schemes.py` 中的 `_effective()` 会在 `nose_clearance > 4` 时自动把前框平面再前移相应差值，保证调大间隙后仍满足名义间隙。
- **头部参考**：`assets/male-head-base-mesh.glb` 按 `head_width / head_length / head_height / nasion_y` 归一化到成人头型（12093 顶点 / 19854 三角面，非封闭网格），只用于间隙、贴合和顶点距离检查；`REF_HEAD_generic_adult.stl` 与禁入包络放在独立参考层，**不进入任何眼镜 STEP / STL 导出**。
- **镜框前倾（pantoscopic tilt）**：默认 3°，绕 (front_y, hinge_z) 的 X 轴旋转；方案 E 前框基准平面 `front_y = −13.5`，保证实际网格最小鼻部间隙 ≥ 4 mm（见第 5 节）。

## 4. 参数化修改与重建流程

```bash
python3 -m nosefree.generate          # 读取 params/E.json → 重建并导出 STEP/STL/BOM/manifest
python3 -m nosefree.validation        # 全量校验 → reports/validation.json
python3 -m nosefree.verify_exports    # 回读 STEP/STL 复核 → reports/exports_check.json
python3 -m nosefree.render            # 预览图 → renders/
python3 -m nosefree.report            # 重新生成本文档
python3 -m nosefree.build_viewer      # 重建网格并打包 → viewer.html
```

- `params/E.json` 的 `parameters` 字段可直接手改；`generate` **不会覆盖已存在的 JSON**（只在缺失时写默认值），因此改完保存后重跑 `generate` 即得到新模型。每个键的中文名、建议范围和分组见 `reports/parameters_E.csv`。
- 依赖：Python 3.13、CadQuery 2.8.0（OCP 7.9.3.1.1 / OpenCASCADE）、trimesh、numpy、scipy、rtree、matplotlib。重建 `viewer.html` 另需 Node.js 18+（在仓库根目录 `npm install` 安装 `three` 与 `rolldown`）。
- 校验脚本的 `variants` 会额外做两组参数变体重建（调整范围变体 + 基准尺寸变体），确认参数真实驱动几何而非冻结网格。

### 4.1 交互式模型查看器（`viewer.html`）

`viewer.html` 是一个**完全自包含的离线单文件**：three.js 渲染代码（rolldown 打包为 IIFE）、全部零件网格、头部参考网格与 NO_CONTACT 包络全部内联在 HTML 里，不依赖服务器或网络，双击用本地浏览器打开即可（Chrome / Edge / Safari 16+，需支持 WebGL 与 `DecompressionStream`）。

**操作说明**

- 底部工具栏：视角 `立体 / 正面 / 侧面 / 俯视 / 鼻部特写`；开关 `头部参考`（`H`，半透明头模）、`禁入包络`（`E`，红色 NO_CONTACT 鼻部禁入区）、`镜片`（`L`）、`自动旋转`（空格）；`分解` 滑块把零件沿径向散开并等比缩小整副装配以保持全景（`R` 复位并回到立体视角）。地址栏哈希可直接深链到视角，如 `viewer.html#side`（或 `#E,side`）。
- 左键拖动旋转、滚轮缩放、右键平移；悬停零件显示名称 / 编号 / 材质提示并高亮，单击选中并自动切换到信息面板「零件」页定位到该行，`Esc` 取消选中。
- 右侧信息面板可收起（「信息面板」按钮）；五个页签：**概览**（零件数、鼻区最小间隙、顶点距离、校验通过项、设计要点、软垫贴合、导出文件路径）、**零件**（逐件中文名 / 编号 / 分组 / 材质 / 体积 / 说明，点击高亮）、**参数**（方案专属参数 + 统一基准参数的当前值 / 范围 / 单位）、**装配**（全部装配关系：转动副 / 固定 / 接触，含轴向与行程）、**校验**（9 项检查、鼻部间隙明细、参数变体、导出回读复核）。

**数据与重建**

- 页面数据来自 `manifest.json`（零件、颜色、参数、装配关系、文件路径）、`reports/validation.json`、`reports/exports_check.json` 与 `params/E.json`，由 `python3 -m nosefree.build_viewer` 重新执行 CadQuery 建模、以 0.30 mm / 0.40 rad 的容差三角化，顶点用 uint16 量化后与 JSON 头部一起 gzip 压缩并 base64 内联；js 包由仓库根目录 `node_modules/.bin/rolldown` 生成。
- 查看器是**只读展示**：改参数仍需按上面的流程重跑 `generate → validation → verify_exports → render → report → build_viewer`，查看器不提供在线改参或导出 STL/STEP；导出文件请使用 `cad/` 与 `reports/` 下的静态产物。

## 5. 方案 E 详述（零件清单 / 可调参数 / 装配关系）

### 方案 E · 四点支撑式（颞侧 + 颧骨上缘）（`NOSEFREE_E_FOURPOINT_SUPPORT`）

![E 预览](renders/E_NOSEFREE_E_FOURPOINT_SUPPORT_preview.png)

![E 四点支撑特写](renders/E_four_point_closeup.png)

**设计要点**

- 四点支撑：左右镜腿根部接触垫（颞侧，支撑点①②）+ 左右鼻侧颧骨软垫（支撑点③④），全部位于鼻部禁入包络之外
- 取消传统鼻托与鼻梁接触；中梁只在上部连接左右镜圈，鼻梁、鼻翼、鼻尖区域完全悬空
- 镜腿接触垫 18×13×2.6 mm 长条硅胶垫，枕形厚度轮廓，皮肤侧按参考头部实测颞部曲面放样，嵌于镜腿内侧保形定位座（间隙 0.10 mm）
- 颧骨软垫 8.6×19.0 mm 竖椭圆、最大厚 3.0 mm，水平切片按参考头部实测颧骨曲面放样（间隙 0.20 mm）
- Ø1.8 mm 弹性托臂自镜圈内侧背面引出，沿鼻侧向后上方弯至颧骨上缘，末端凸台与软垫嵌合（可拆换）
- 镜腿沿“颞部—耳上—耳后”空间曲线放样（圆角矩形截面），保留常规耳弯挂耳；根部经铰链螺钉与高位侧柱连接
- 四个支撑点均为独立硅胶软垫分件，无鼻梁夹持、无鼻托钢丝，可单独更换

**零件清单（共 13 件，全部为有效单一实体）**

| # | 零件编号 | 中文名称 | 分组 | 材质 | 体积 mm³ | 说明 |
|---|---|---|---|---|---|---|
| 1 | `FRONT_FRAME` | 无鼻托前框 | 前框 | 前框 · 深空蓝醋酸板材 | 11270 | 整体 142 mm；左右开口 52×40；两镜圈内缘间距 16；中梁仅上拱连接，不下延；含左右高位铰链侧柱。 |
| 2 | `LENS_L` | 左镜片 | 镜片 | 镜片 · 浅蓝透明 PC | 6102 | 等厚概念镜片，与镜圈留 0.15 mm 装配间隙；可独立更换。 |
| 3 | `LENS_R` | 右镜片 | 镜片 | 镜片 · 浅蓝透明 PC | 6102 | 等厚概念镜片，与镜圈留 0.15 mm 装配间隙；可独立更换。 |
| 4 | `E_HingeScrew_L` | 左铰链螺钉 | 镜腿 | 锁紧件 · 阳极橙 | 100 | 从镜腿根部外侧旋入前框高位铰链侧柱，锁紧镜腿并作为内折铰链轴。 |
| 5 | `E_Temple_L` | 左镜腿 | 镜腿 | 承力梁/侧臂 · 钛合金 | 3344 | 沿“颞部—耳上—耳后”空间曲线放样的圆角矩形截面镜腿，内侧模压出贴合颞部曲面的软垫定位座；末端为圆角耳弯；根部带铰链座。 |
| 6 | `E_TemplePad_L` | 左镜腿接触垫 | 四点接触垫 | 接触垫 · 亲肤硅胶 | 428 | 第 1 支撑点（左侧）：贴于镜腿内侧定位座，18×13×2.6 mm 硅胶长条垫，皮肤侧接触面按头部实测颞部曲面放样（名义间隙 0.10 mm）；可独立拆换。 |
| 7 | `E_PadArm_L` | 左弹性托臂 | 颧骨支撑 | 承力梁/侧臂 · 钛合金 | 131 | 根部座固定于镜圈内侧背面（X≈11, Z≈-8）；Ø1.8 mm 弹性丝沿鼻侧向后上方弯至颧骨上缘，末端圆台凸台与软垫背面嵌合。 |
| 8 | `E_CheekPad_L` | 左颧骨软垫 | 四点接触垫 | 接触垫 · 亲肤硅胶 | 272 | 第 3 支撑点（左侧）：8.6×19.0 mm 竖椭圆硅胶垫，最大厚度 3.0 mm，接触面按头部实测颧骨曲面放样，置于鼻侧颧骨上缘（X≈18.5, Z≈-6.0），名义间隙 0.20 mm；可拆换。 |
| 9 | `E_HingeScrew_R` | 右铰链螺钉 | 镜腿 | 锁紧件 · 阳极橙 | 100 | 从镜腿根部外侧旋入前框高位铰链侧柱，锁紧镜腿并作为内折铰链轴。 |
| 10 | `E_Temple_R` | 右镜腿 | 镜腿 | 承力梁/侧臂 · 钛合金 | 3344 | 沿“颞部—耳上—耳后”空间曲线放样的圆角矩形截面镜腿，内侧模压出贴合颞部曲面的软垫定位座；末端为圆角耳弯；根部带铰链座。 |
| 11 | `E_TemplePad_R` | 右镜腿接触垫 | 四点接触垫 | 接触垫 · 亲肤硅胶 | 428 | 第 2 支撑点（右侧）：贴于镜腿内侧定位座，18×13×2.6 mm 硅胶长条垫，皮肤侧接触面按头部实测颞部曲面放样（名义间隙 0.10 mm）；可独立拆换。 |
| 12 | `E_PadArm_R` | 右弹性托臂 | 颧骨支撑 | 承力梁/侧臂 · 钛合金 | 131 | 根部座固定于镜圈内侧背面（X≈-11, Z≈-8）；Ø1.8 mm 弹性丝沿鼻侧向后上方弯至颧骨上缘，末端圆台凸台与软垫背面嵌合。 |
| 13 | `E_CheekPad_R` | 右颧骨软垫 | 四点接触垫 | 接触垫 · 亲肤硅胶 | 272 | 第 4 支撑点（右侧）：8.6×19.0 mm 竖椭圆硅胶垫，最大厚度 3.0 mm，接触面按头部实测颧骨曲面放样，置于鼻侧颧骨上缘（X≈-18.5, Z≈-6.0），名义间隙 0.20 mm；可拆换。 |

BOM：`reports/BOM_E_NOSEFREE_E_FOURPOINT_SUPPORT.csv`；每件 STEP/STL：`cad/parts/E/`；居中打印 STL：`cad/print/E/`。

**主要可调参数（当前值 / 建议范围）**

| 分组 | 参数键 | 中文名 | 当前值 | 建议范围 | 单位 |
|---|---|---|---|---|---|
| 镜腿 | `temple_width` | 镜腿宽度（竖向） | 4.8 | 3.6 ~ 6.2 | mm |
| 镜腿 | `temple_thickness` | 镜腿厚度（横向） | 3.0 | 2.2 ~ 4.2 | mm |
| 镜腿 | `temple_ear_drop` | 耳弯下垂深度 | 23.0 | 16.0 ~ 30.0 | mm |
| 镜腿接触垫 | `temple_pad_center_y` | 接触垫中心 Y | 46.0 | 34.0 ~ 60.0 | mm |
| 镜腿接触垫 | `temple_pad_center_z` | 接触垫中心 Z | 10.0 | 2.0 ~ 18.0 | mm |
| 镜腿接触垫 | `temple_pad_length` | 接触垫长度（沿镜腿） | 18.0 | 12.0 ~ 26.0 | mm |
| 镜腿接触垫 | `temple_pad_height` | 接触垫高度 | 13.0 | 9.0 ~ 18.0 | mm |
| 镜腿接触垫 | `temple_pad_thickness` | 接触垫厚度 | 2.6 | 1.6 ~ 4.0 | mm |
| 镜腿接触垫 | `temple_pad_gap` | 与颞部名义间隙 | 0.1 | 0.0 ~ 0.5 | mm |
| 颧骨软垫 | `cheek_pad_center_x` | 软垫中心 X（鼻侧） | 18.5 | 17.0 ~ 23.0 | mm |
| 颧骨软垫 | `cheek_pad_center_z` | 软垫中心 Z | -6.0 | -14.0 ~ 2.0 | mm |
| 颧骨软垫 | `cheek_pad_width` | 软垫宽度 | 8.6 | 6.0 ~ 11.0 | mm |
| 颧骨软垫 | `cheek_pad_height` | 软垫高度 | 19.0 | 14.0 ~ 24.0 | mm |
| 颧骨软垫 | `cheek_pad_thickness` | 软垫厚度 | 3.0 | 2.0 ~ 4.5 | mm |
| 颧骨软垫 | `cheek_pad_gap` | 与颧骨名义间隙 | 0.2 | 0.0 ~ 0.5 | mm |
| 弹性托臂 | `pad_arm_diameter` | 托臂直径 | 1.8 | 1.4 ~ 2.4 | mm |
| 弹性托臂 | `pad_arm_root_z` | 托臂根部座中心 Z | -8.0 | -13.0 ~ -3.0 | mm |

**装配关系**

| 零件 A | 零件 B | 关系类型 | 轴向 / 范围 | 说明 |
|---|---|---|---|---|
| `E_Temple_L` | `FRONT_FRAME` | 转动副（铰链） | 绕 Z 轴，0° ~ 95° | 镜腿根部铰链座与高位侧柱由铰链螺钉连接，可内折 0–95°（模型为展开态） |
| `E_TemplePad_L` | `E_Temple_L` | 固定连接 |  | 接触垫嵌入镜腿内侧保形定位座（背面与定位座嵌合 0.10 mm），可拆换 |
| `E_TemplePad_L` | `REF_HEAD` | 接触（人体参考） |  | 支撑点①：贴合左侧颞部皮肤（Y≈46, Z≈10），承担左右限位与防侧摆 |
| `E_PadArm_L` | `FRONT_FRAME` | 固定连接 |  | 托臂根部座贴合镜圈内侧背面并嵌入定位（X≈±11, Z≈-8），不接触鼻梁 |
| `E_CheekPad_L` | `E_PadArm_L` | 固定连接 |  | 软垫背面与托臂末端圆台凸台嵌合，可拆换 |
| `E_CheekPad_L` | `REF_HEAD` | 接触（人体参考） |  | 支撑点③：贴合鼻侧颧骨上缘（X≈18.5, Z≈-6.0），位于鼻部禁入包络之外，承担竖向承重 |
| `E_Temple_R` | `FRONT_FRAME` | 转动副（铰链） | 绕 Z 轴，0° ~ 95° | 镜腿根部铰链座与高位侧柱由铰链螺钉连接，可内折 0–95°（模型为展开态） |
| `E_TemplePad_R` | `E_Temple_R` | 固定连接 |  | 接触垫嵌入镜腿内侧保形定位座（背面与定位座嵌合 0.10 mm），可拆换 |
| `E_TemplePad_R` | `REF_HEAD` | 接触（人体参考） |  | 支撑点②：贴合右侧颞部皮肤（Y≈46, Z≈10），承担左右限位与防侧摆 |
| `E_PadArm_R` | `FRONT_FRAME` | 固定连接 |  | 托臂根部座贴合镜圈内侧背面并嵌入定位（X≈±11, Z≈-8），不接触鼻梁 |
| `E_CheekPad_R` | `E_PadArm_R` | 固定连接 |  | 软垫背面与托臂末端圆台凸台嵌合，可拆换 |
| `E_CheekPad_R` | `REF_HEAD` | 接触（人体参考） |  | 支撑点④：贴合鼻侧颧骨上缘（X≈-18.5, Z≈-6.0），位于鼻部禁入包络之外，承担竖向承重 |

**校验摘要**

- 鼻部禁入包络：与任何眼镜零件**零干涉**；包络到最近零件（E_CheekPad_R）距离 0.84 mm；眼镜网格到真实头部表面在鼻区（|x|<28, z∈−52~30）最小距离 **4.10 mm ≥ 4.0 mm**（最近零件 FRONT_FRAME）。
- 顶点距离：瞳孔中心 (X=37, Z=0) 处角膜表面 y = 20.66，镜片后表面 y = -11.58，**顶点距离 32.23 mm**；前倾 3.0°，镜片高度 / 距离 / 倾角可调，镜框高度 46 mm 大于镜片开口 40 mm，睫毛不会扫到镜片。
- 软垫贴合：`E_TemplePad_L` 距头表面最小 0.04 mm（5% 分位 0.08 mm）；`E_CheekPad_L` 距头表面最小 0.00 mm（5% 分位 0.09 mm）；`E_TemplePad_R` 距头表面最小 0.12 mm（5% 分位 0.14 mm）；`E_CheekPad_R` 距头表面最小 0.00 mm（5% 分位 0.04 mm）。
- 鼻区统计说明：`E_CheekPad_L`、`E_CheekPad_R`、`E_PadArm_L`、`E_PadArm_R` 为按设计贴合颧骨上缘的软垫 / 弹性托臂，位于 NO_CONTACT 包络之外，不计入鼻区最近距离；其软垫贴合见上，包络零干涉另行校验。
- 连通性：1 个连通体（全部零件经接触 / 配合关系连到 FRONT_FRAME，无悬空零件；邻接检测边 14 条）；左右对称：通过。
- 参数变体重建：调整范围变体 通过（鼻部最小间隙 5.42 mm）；基准尺寸变体 通过（鼻部最小间隙 5.29 mm）。
- 导出复核：装配 STEP 回读 13/13 个有效实体且 PRODUCT 名称齐全；仅眼镜 STL 169982 三角面，包围盒不含头部。

## 6. 校验汇总

校验项定义（`validation.py`）：

- `all_parts_valid_single_solid`：每个零件 B-rep 有效且为单一实体；
- `no_nose_envelope_intersection`：每个眼镜零件与 NO_CONTACT 包络做布尔求交，体积必须为 0；
- `actual_nose_clearance_ok`：眼镜网格在鼻区对真实头部网格的最近距离 ≥ `nose_clearance`（容差 0.15 mm 网格弦差）；按设计贴合颧骨上缘的颧骨软垫 / 弹性托臂不计入该统计（记录在 `nose.excluded_parts`），另由包络零干涉与软垫贴合检查覆盖；
- `no_floating_parts`：零件间包围盒间隙 ≤ 1.2 mm 且实体距离 ≤ 0.65 mm 记为装配邻接，连通分量必须为 1 且包含 FRONT_FRAME；
- `left_right_symmetric`：所有 `*_L`/`*_R` 零件包围盒镜像误差 ≤ 0.25 mm 且体积差 ≤ 1%，镜框包围盒关于 X 对称；
- `frame_core_width_142` / `lens_opening_52x40` / `rim_gap_16`：从实际 B-rep 量取镜框总宽、镜片开口、中梁净距；
- `hinge_upper_third`：铰链中心 Z = +8 mm，位于镜圈高度上部约 1/3（|Z| ≤ 外高/6 + 1）。

| 方案 | 零件数 | 鼻区实际最小间隙 mm | 距禁入包络最小 mm | 包络干涉数 | 顶点距离 mm | 软垫最小间隙 mm | 连通分量 / 邻接边 | 左右对称 | 参数变体 | 检查通过 |
|---|---|---|---|---|---|---|---|---|---|---|
| E | 13 | 4.10 | 0.84 | 0 | 32.23 | 0.00 | 1 / 14 | 是 | 是 | 9/9 |

9 项检查均为 True，`reports/validation.json` 中 `all_ok = true`；导出复核 `reports/exports_check.json` 中 `all_ok = true`。

## 7. 参考层（不随眼镜导出）

| 文件 | 内容 | 备注 |
|---|---|---|
| `cad/reference/REF_HEAD_generic_adult.stl` | 归一化通用成人头部网格（仅间隙/贴合/顶点距离检查） | 12093 顶点 / 19854 三角面 |
| `cad/reference/REF_NO_CONTACT_nose_envelope.step` | 鼻梁/鼻翼/鼻尖 NO_CONTACT 禁入包络（B-rep） | 体积 46933 mm³，valid=True |
| `cad/reference/REF_NO_CONTACT_nose_envelope.stl` | 同上，网格版（预览渲染用） | — |

头部与包络只作为独立参考层存在；`cad/assemblies/*.step` 与 `*_glasses_only.stl` 只包含眼镜零件，`verify_exports` 已复核包围盒不含头部范围。

## 8. 假设与限制

- 这是**概念级参数化 CAD**：零件均为可编辑 B-rep，但没有做强度 / 疲劳 FEA，螺钉与销轴按简化光杆 + 头部建模（不含螺纹）。
- 头部是通用成人网格（非封闭、三角面近似），所以软垫与皮肤是“按网格面贴合”：颞侧接触垫、镜腿内侧定位座与颧骨软垫均逐层采样头部射线表面（每个水平切片 11–13 个采样点、3 点平滑），对真实头型的贴合间隙为网格弦差量级（实测 0.00–0.13 mm）。
- 颧骨软垫与弹性托臂按设计接触颧骨上缘，处于 NO_CONTACT 鼻部包络之外；`validation` 的鼻区最近距离统计会排除这些设计接触件（`excluded_parts`），但禁入包络零干涉与软垫贴合检查仍覆盖全部零件。
- 未做刚体预紧 / 摩擦锥静力分析，也未做硅胶压缩、托臂弹性与长期夹持力评估；这些需要实物测试或 FEA。
- 仅眼镜 STL 与装配 STEP 使用装配坐标（mm）；`cad/print/` 下的打印 STL 已按包围盒中心平移到原点，便于切片软件摆放。

