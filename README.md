# LUMEN STUDIO · 眼镜三维建模工坊

基于 Three.js 的浏览器端眼镜参数化三维建模器。**第一阶段**交付一副结构完整、尺寸真实的「标准成人矩形全框眼镜」——每个零件独立建模、独立管理、可实时调参、可整体或单件导出 STL / GLB；同时内置**头部佩戴模型**（`male-head-base-mesh.glb`），用于在真实头型上直观评估镜框、鼻托与镜腿的佩戴贴合度；并为**第二阶段**「无鼻托辅助承重装置」预留了零件树节点、材质与装配接口。

> 最终目标：持续迭代的在线眼镜三维设计平台，从传统眼镜出发，研发完全不接触鼻梁的承重结构，并输出可用于 3D 打印与实体测试的模型。

---

## 快速开始

环境要求：Node.js ≥ 20（开发时使用 v22），npm。

```bash
cd glasses-modeler
npm install
npm run dev            # 启动开发服务器 → http://127.0.0.1:5173
```

| 脚本 | 说明 |
| --- | --- |
| `npm run dev` | Vite 开发服务器（HMR） |
| `npm run build` | 生产构建，产物位于 `dist/`（相对路径，可直接静态托管） |
| `npm run preview` | 本地预览生产构建 |
| `npm run check:geometry` | Node 端几何自检：默认与多组边界参数下，逐件校验闭合性、三角面数与体积 |

---

## 功能一览

### 三维视口
- 左键旋转、滚轮缩放（向光标缩放）、右键平移；带阻尼与自动居中。
- 视角预设：**正面 / 侧面 / 俯视 / 45° 透视**。正、侧、俯采用 3.5° 极小视场角近似正交投影，避免透视收缩造成镜腿"投影"到镜片里；45° 使用 30° 透视。
- 自动居中（`F` 或工具栏按钮）按**当前可见零件**的包围盒重新取景（佩戴模式下包含头部模型），并扣除顶部模型卡片、底部工具栏占用的安全区，模型不会被浮层遮挡。
- 地面阴影、10 mm 网格、坐标轴可分别开关；佩戴模式下地面、网格与坐标轴自动下沉到胸像颈部底面。
- **佩戴模式**：工具栏「佩戴」按钮一键显示 / 隐藏头部模型并自动重新取景；默认开启，头部模型不参与导出。
- 选中零件以橙色描边高亮（OutlinePass），并可挂载 TransformControls 进行移动（`W`）/ 旋转（`E`）。

### 左侧 · 尺寸参数面板
基于 lil-gui，修改即实时重建对应几何体；`恢复默认尺寸` 一键回到参考值。全部长度为毫米、角度为度，**1 Three.js 单位 = 1 mm**。

| 分组 | 参数 | 默认值 | 范围 | 说明 |
| --- | --- | --- | --- | --- |
| 镜框 | 单侧镜框宽度 `lensWidth` | 52 mm | 44–62 | 镜圈内沿净宽 |
| | 镜框高度 `lensHeight` | 38 mm | 28–52 | 镜圈内沿净高 |
| | 镜框边宽 `rimWidth` | 4.5 mm | 2.5–7 | 镜圈圈壁宽度 |
| | 镜框厚度 `frameThickness` | 2.5 mm | 1.8–5 | 沿 Z 方向的真实厚度 |
| | 圆角半径 `cornerRadius` | 8 mm | 4–14 | 外轮廓圆角 |
| 镜片 | 镜片厚度 `lensThickness` | 1.5 mm | 0.8–3 | 同时驱动镜片透射厚度 |
| 中梁 | 中梁宽度 `bridgeWidth` | 18 mm | 12–26 | 两镜圈之间的净距 |
| | 中梁高度 `bridgeHeight` | 5.2 mm | 3.5–8 | |
| | 中梁厚度 `bridgeThickness` | 3.4 mm | 2.5–5 | |
| 镜腿 | 镜腿长度 `templeLength` | 140 mm | 120–155 | 铰链至腿尖 |
| | 镜腿宽度 `templeWidth` | 4.2 mm | 2.8–6 | |
| | 镜腿厚度 `templeThickness` | 3 mm | 2.2–5 | |
| | 耳弯角度 `earBendAngle` | 32° | 10–65 | 腿尖向下弯曲角度 |
| | 内收角度 `templeInwardAngle` | 1° | 0–8 | 镜腿向后内收 |
| | 开合角度 `templeFoldAngle` | 0° | 0–110 | 绕铰链轴线折叠 |
| 鼻托 | 鼻托缩放 `nosePadScale` | 1.0× | 0.7–1.3 | 鼻托垫整体缩放 |
| 头部模型 | 头宽（耳外宽）`headWidth` | 152 mm | 138–168 | 头部模型 X 方向总宽（耳外缘） |
| | 头长（前后径）`headLength` | 190 mm | 170–210 | 鼻尖至后脑的总深 |
| | 头高（颏顶距）`headHeight` | 195 mm | 175–215 | 下巴底至头顶；含颈部总高约 265 mm |

默认参数下整副眼镜外形约 **147.9 × 47.0 × 142.6 mm**（宽 × 高 × 深），13 个实体网格、19,020 个三角面；头部佩戴模型为 1 个带贴图的网格（19,854 个三角面），含颈部整体约 **152 × 265 × 190 mm**。

### 右侧 · 零件管理
- **零件树**：逐件显示 / 隐藏（父节点隐藏时子节点呈"祖先隐藏"态）、点击选中、颜色色板、树内直接切换显隐。
- **属性检查器**：选中零件后可改颜色（色板 + HEX）、透明度（0–100%）、位置（X/Y/Z，mm）、旋转（X/Y/Z，°），以及「重置变换」。位置与旋转是**相对参数化基准的用户偏移**：调参重建几何后偏移仍保留，重置只清除偏移。
- 占位节点（第二阶段）显示方案说明，可显隐、可选中查看，但不可单独导出。

零件树层级（与界面一致）：

```
Glasses 整副眼镜
├─ LeftFrame 左镜框
│  ├─ Lens 镜片
│  ├─ FrameGeometry 镜框圈
│  └─ Hinge 铰链
├─ RightFrame 右镜框
│  ├─ Lens 镜片
│  ├─ FrameGeometry 镜框圈
│  └─ Hinge 铰链
├─ Bridge 中梁
├─ LeftTemple 左镜腿
├─ RightTemple 右镜腿
├─ NosePads 鼻托组
│  ├─ LeftNosePad 左鼻托 ─ Pad 鼻托垫 / Arm 托叶梗
│  └─ RightNosePad 右鼻托 ─ Pad 鼻托垫 / Arm 托叶梗
└─ SupportSystem 无鼻托支撑（第二阶段，接口预留）
   ├─ ForeheadSupport 额头支撑（方案 A）
   ├─ EarSupport 耳部支撑（方案 B）
   └─ HeadStrap 头部固定带（方案 C）
```

### 导出（右上角「导出模型」）
- 仅导出眼镜零件；头部佩戴模型仅用于视口内的佩戴参考，**不参与任何格式的导出**。
- **范围**：整体模型（保留装配坐标，各零件为独立节点/独立壳体）或当前选中零件（变换到自身局部坐标并把包围盒中心移到原点，便于单独打印）。
- **格式**：
  - `GLB`：glTF 2.0 二进制。保留层级、名称（`LeftTemple` / `LeftTempleMesh` / `LeftTempleMaterial`）、PBR 材质、镜片半透明（`alphaMode: BLEND` + `KHR_materials_transmission`），适合保存与预览。
  - `STL`：二进制 STL，仅实体几何。逐三角面写入法线，每个零件为独立闭合壳体，适合 3D 打印与切片。
- 导出仅包含**当前可见**的零件，弹窗内实时显示网格数、三角面数、包围盒尺寸与闭合性校验结果（例如 `13/13 个零件为闭合实体`）。
- 文件名：`glasses-full.glb` / `glasses-LeftTemple.stl` 等。

### 快捷键
`W` 移动 · `E` 旋转 · `F` 自动居中 · `1`–`4` 切换视角 · `Esc` 取消选中。

---

## 目录结构

```
glasses-modeler/
├─ index.html                    界面骨架（三栏布局、弹窗、图标挂载点）
├─ vite.config.js
├─ scripts/
│  └─ check-geometry.mjs         Node 端闭合性自检（含边界参数组合）
└─ src/
   ├─ main.js                    应用装配：渲染器、光照、头部模型加载、选中/拾取、导出弹窗、快捷键
   ├─ style.css                  设计系统与全部界面样式
   ├─ assets/
   │  └─ male-head-base-mesh.glb 头部佩戴模型（含漫反射 / 法线贴图）
   ├─ config/
   │  └─ parameters.js           集中建模参数、分组范围、computeLayout 布局计算
   ├─ components/
   │  ├─ Component.js            所有可管理节点的基类（Group + 独立 Mesh + 外观/偏移）
   │  ├─ head/
   │  │  └─ HeadModel.js         头部佩戴模型：GLTFLoader 加载、归一化对齐与参数缩放
   │  ├─ glasses/
   │  │  ├─ Glasses.js           根节点：零件树、rebuild、可见包围盒
   │  │  ├─ Frame.js             镜框圈（带倒角补偿的圆角环挤出）
   │  │  ├─ Lens.js              镜片（独立圆角薄板）
   │  │  ├─ Bridge.js            中梁（圆角块，两端嵌入镜圈）
   │  │  ├─ Hinge.js             铰链（铰链座 + 芯轴 + 三节链节 + 螺钉，合并为单一闭合体）
   │  │  ├─ Temple.js            镜腿（参数化中心线扫掠：直段 + 耳弯圆弧 + 超椭圆截面）
   │  │  └─ NosePad.js           鼻托垫 + 托叶梗（球面压扁 + 平行输运管）
   │  └─ support/
   │     ├─ ForeheadSupport.js   方案 A 占位（第二阶段）
   │     ├─ EarSupport.js        方案 B 占位
   │     └─ HeadStrap.js         方案 C 占位
   ├─ controls/
   │  ├─ CameraControls.js       OrbitControls 封装、视角预设、居中补间、网格/坐标轴/地面
   │  └─ TransformControls.js    TransformControls 封装（与 OrbitControls 互斥、写回偏移）
   ├─ panels/
   │  ├─ ParameterPanel.js       lil-gui 参数面板
   │  └─ ComponentPanel.js       零件树 + 属性检查器
   ├─ exporters/
   │  ├─ exportUtils.js          子树克隆、可见性过滤、居中、统计
   │  ├─ STLExporter.js          二进制 STL
   │  └─ GLTFExporter.js         GLB
   ├─ ui/
   │  └─ icons.js                内联 SVG 图标
   └─ utils/
      ├─ geometry.js             圆角路径、挤出、扫掠、管体、闭合性校验
      └─ materials.js            材质模板与外观应用
```

---

## 几何约定与精度

- **单位**：1 单位 = 1 mm；场景 Y 轴向上，X 轴向右，镜片朝 +Z，镜腿向 −Z 延伸。`LeftFrame` 位于 +X（从正面看是佩戴者的左侧）。左右零件由同一套建模函数通过 `side = ±1` 生成，天然对称。
- **零件独立**：整副眼镜不是单个 Geometry。每个实体零件拥有自己的 `BufferGeometry` 与独立材质实例（`MeshPhysicalMaterial` 醋酸板材、透射镜片、金属铰链、硅胶鼻托），可单独换色、调透明度、显隐、变换与导出。
- **真实厚度与自然曲线**：
  - 镜框 / 镜片用 `ExtrudeGeometry` + 圆角轮廓，并对倒角做尺寸补偿（轮廓按 `bevelSize` 内缩、挤出深度取 `depth − 2·bevelThickness`），保证外廓尺寸与厚度就是参数值；用 `toCreasedNormals` 保留平面与圆角的清晰转折。
  - 镜腿是沿参数化中心线扫掠的实体：直段 + 耳弯圆弧，超椭圆截面（指数 3），前段加宽、腿尖收窄，平行输运标架避免扭转。
  - 鼻托垫为压扁椭球，托叶梗为过 4 个控制点的平行输运管。
- **闭合实体**：所有网格在生成时统一校验有向体积并修正绕序；`scripts/check-geometry.mjs` 用"每条无向边恰好被两个三角面共享、无退化面"逐件验证。默认参数与极端参数（最小、最大、边宽大于圆角、折叠 90°）下均为 13/13 闭合。
- **装配关系**：镜片嵌入镜圈止口（留 0.3 mm 装配间隙，不穿插）；中梁两端各嵌入镜圈 `min(1.7, 0.55·rimWidth)`；铰链座贴合镜框外缘，镜腿绕铰链轴线（`pivotX, hingeY, pivotZ`）旋转，开合角度即绕该轴转动。

---

## 头部佩戴模型

`src/components/head/HeadModel.js` 通过 `GLTFLoader` 异步加载 `src/assets/male-head-base-mesh.glb`（Vite 以 `?url` 资产方式打包，开发与生产构建均可用），并按眼镜坐标系归一化：

- **源模型标定**（glTF 单位，由网格顶点实测）：面部朝 +Z、Y 向上、左右对称于 X = 0；总宽 1.08666（耳外缘）、鼻尖至后脑 1.35924、颏顶距 1.392、颈部底面 y = −0.94241；瞳孔线 y = 0.230，鼻根深度 z = 0.560。
- **对齐规则**：瞳孔线缩放后对齐镜片中心 `y = 0`；鼻根置于 `z = −3 mm`（略在镜框桥部背面之后），使鼻托贴合鼻侧、镜腿耳弯落在耳根上方；`x = 0` 左右对称。
- **参数缩放**：`headWidth / headLength / headHeight` 分别以源模型的宽 / 长 / 颏顶距为基准做非均匀缩放，缩放锚点固定在瞳孔线与鼻根，因此调整头型时眼镜的佩戴位置保持稳定。地面高度随 `headHeight` 自动更新。
- **材质**：保留 GLB 自带的漫反射与法线贴图，关闭金属度与 ORM 贴图，粗糙度 0.62，呈现哑光石膏 / 树脂头模质感；投射并接收阴影。
- **独立性**：头部模型直接挂在场景根下，不属于 `Glasses` 零件树，因此不会出现在零件树、拾取、变换控件与导出结果中；`window.__glassesApp.head` 与 `setHeadVisible(bool)` 可用于脚本控制。

---

## 第二阶段：无鼻托支撑装置扩展指南

`SupportSystem` 下的三个节点已按统一 `Component` 接口预置为占位节点（`type: 'placeholder'`），树、显隐、检查器与导出过滤都已兼容它们。接入真实几何的步骤：

1. **实现零件工厂**：以 `src/components/support/ForeheadSupport.js` 为例，把 `createForeheadSupport()` 从占位改为真实零件：
   ```js
   export function createForeheadSupport() {
     return new Component({
       id: 'ForeheadSupport', cn: '额头支撑', icon: 'forehead',
       type: 'part',                              // 改为 part 即参与选中、变换、导出
       material: materials.silicone,              // 材质模板（需由 Glasses 传入）
       appearance: DEFAULT_APPEARANCE.pad,
     });
   }
   ```
2. **编写几何构建函数**（如 `buildForeheadSupportGeometry(params, layout)`）：用 `src/utils/geometry.js` 的 `createRoundedBlockGeometry` / `createSweepGeometry` / `createTubeGeometry` 生成闭合网格，软垫与支架可分为两个子零件。
3. **在 `Glasses.rebuild()` 中更新**：`this.foreheadSupport.updateGeometry(...)`，并用 `setBaseTransform()` 设置由参数驱动的基准位置/旋转（例如高度、前后位置、倾角）。这样参数重建后用户手动微调（`offsetPosition / offsetRotation`）依然保留。
4. **在 `src/config/parameters.js` 中增加参数与分组**：加入 `DEFAULT_PARAMETERS`、`PARAMETER_GROUPS`，必要时扩展 `computeLayout()`（如 `foreheadY`、`foreheadZ`、`headCircumference`）。
5. **组合方案**：各支撑为独立节点，可同时显示（如额头 + 耳部组合）；如需"整体支撑模式"开关，可在 `rebuild()` 里按模式设置各支撑的 `visible` 与基准位置。
6. **验证**：把新零件加入 `scripts/check-geometry.mjs` 的校验列表，确认在参数极值下仍为闭合实体，再导出 STL 切片验证可打印性。

坐标参考：额头位于镜框上方、朝 +Z 前上方；耳部位于镜腿耳弯处（约 `z ≈ −(templeLength − bendLength)`，`y ≈ hingeY − 弯后下降量`）；头带自两侧镜腿后端绕向 −Z 后方。第二阶段可先做静态参考姿态，不引入物理仿真。

---

## 无鼻托悬浮眼镜 · 四点支撑式（`nosefree/`，第二阶段）

`nosefree/` 是与本前端建模器并列的 **Python 参数化 B-rep CAD 工程**（CadQuery / OpenCASCADE），仅保留 NEOJIN 风格的**四点支撑式（方案 E）**：

| 方案 | 模型名 | 支撑原理 |
| --- | --- | --- |
| E | `NOSEFREE_E_FOURPOINT_SUPPORT` | 四点支撑：左右镜腿根部内侧的颞侧接触垫（长条硅胶，贴于镜腿内侧定位座并按参考头部实测颞部曲面放样）+ 左右鼻侧颧骨上缘的竖椭圆软垫（Ø1.8 mm 弹性托臂自镜圈内侧背面引出，软垫按实测颧骨曲面放样）；四垫均可独立拆换，中梁只在上拱连接两镜圈，无鼻托 |

- 统一基准：镜框总宽 142、镜片开口 52×40、中梁净距 16、框厚 4、圈壁 3（mm）；鼻梁 / 鼻翼 / 鼻尖完全悬空。
- 输出：整体装配 STEP（仅眼镜零件）、13 件零件各自的 STEP + 装配 STL + 居中打印 STL、BOM CSV、参数表 CSV、校验报告与预览图；参数在 `nosefree/params/E.json` 中修改。
- 头部模型与 `NOSE_CLEARANCE = 4 mm` 的 NO_CONTACT 鼻部禁入包络放在独立参考层 `nosefree/cad/reference/`，不进入眼镜导出。
- **交互式单文件查看器**：`nosefree/viewer.html`（three.js 与全部零件网格内联，双击离线打开）。可切换 `立体 / 正面 / 侧面 / 俯视 / 鼻部特写` 视角，开关头部参考 `H` / 禁入包络 `E` / 镜片 `L` / 自动旋转（空格），用「分解」滑块查看零件散开关系（`R` 复位）；悬停显示零件名称与材质，点击高亮并在右侧面板定位；面板含概览 / 零件 / 参数 / 装配 / 校验五页。仅供只读查看与汇报演示，改参或导出仍走 CAD 流程。
- 支撑点特写图：`nosefree/renders/E_four_point_closeup.png`（颞侧接触垫定位座 / 颧骨软垫 + 托臂 + 禁入包络）。
- 重建与校验：`cd nosefree && python3 -m nosefree.generate && python3 -m nosefree.validation && python3 -m nosefree.report && python3 -m nosefree.build_viewer`（最后一条重建 `viewer.html`，依赖仓库根目录的 `rolldown`）。完整零件清单、可调参数、装配关系与校验结果见 [`nosefree/README.md`](nosefree/README.md)。

---

## 自检与调试

- `npm run check:geometry`：不启动浏览器即可验证全部零件的闭合性、面数、体积与整体尺寸。
- 浏览器控制台中的 `window.__glassesApp` 暴露了 `THREE, glasses, head, setHeadVisible, params, camera, scene, cameraControls, composer, outlinePass, gizmo, selectNode, exportGLB, exportSTL, previewExport, getSelected`，便于脚本化验证或调试。

## 已知限制（第一阶段范围）

- 不包含物理仿真、受力分析或参数化镜片度数曲面（镜片为等厚薄板）。
- 鼻托保留为传统结构，仅作对照与第二阶段替换；鼻托位置由参数推导，不支持单独平移左右鼻托（可用检查器偏移微调）。
- 导出为静态几何，不包含约束/装配关系；GLB 保留节点层级，STL 为各零件独立壳体的合并文件。
- 头部佩戴模型为外部单一网格资产，不做参数化改形（仅整体三轴缩放），也不参与网格闭合性自检与导出；鼻托、镜腿与头部的贴合为静态几何对齐，不含受力或弹性形变仿真。
