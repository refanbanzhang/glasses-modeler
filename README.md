# glasses-modeler

查看器 `viewer.html` 现在显示原始头模型 `assets/male-head-base-mesh.glb`（不透明，`alphaMode: OPAQUE`）、自绘琥珀圆框 `assets/glasses/atelier_panto.glb`，以及后装的颞侧支撑配件 `accessory/`（v5 紧凑圆润版：夹体 20.5 mm、枕形圆角硅胶垫 10×6 mm、顶部 Ø5.2×1.6 mm 圆润浅波浪手拧轮调节 0–2.5 mm 预紧；硅胶垫采用 R2.6 轮廓与 R1.05 皮肤侧大圆角，硬质件外露棱边全部倒圆；按 `A` 开关，右侧「压紧程度」滑块调节压紧量；按 `V` 可单独查看配件 3D）。

如果目标是压低制作成本、可以放弃连续可调，另附最低成本版：每副只有 **2 个 FDM 打印卡夹＋2 片 10×6×3 mm 背胶硅胶片**，没有螺杆、螺母、滑移垫座或保持夹；夹体自带 10°/2° 倾斜座面，平板硅胶片贴上去即可复现 v5 的楔面，保留前 7.5 mm 背板和后 2.5 mm 自由软尾。设计、装配与分数量级成本见 [`accessory/LOWCOST.md`](accessory/LOWCOST.md)，模型及校验在 `accessory/out_lowcost/`，重建命令 `.venv/bin/python accessory/generate_lowcost.py`；该版本不替换网页中默认显示的 v5 可调配件。

## 自绘镜框

`assets/glasses/atelier_panto.glb` 完全由 `glasses/generate_atelier_panto.py` 参数化绘制，不依赖外部模型：琥珀色玳瑁感醋酸板材前框（上厚下薄的圆润 panto 轮廓、拱形 keyhole 鼻梁、上挑式镜角与双金钉、拉丝金铰链筒）、烟橄榄色透明镜片（3.2 mm 厚），以及从铰链向内收拢后保持平直的 3×5 mm 镜腿。

镜框按头宽 90% × 1.04 放置，实测总宽 **142.3 mm**、总高 **46.4 mm**、鼻梁净距 **20.8 mm**，框片鼻侧最小间隙 **5.32 mm**（不接触鼻子）。镜腿由 `accessory/out/glasses_fit.json` 贴合：俯视拉直，耳顶段下压搁在耳朵上方（间隙 **0.027 mm**，位于前框后 104 mm 处），耳后下弯挂在耳背（最小间隙 **0.51 mm**）；整条镜腿从铰链到末端 **119.0 mm**，末端位于前框后 122.5 mm，镜腿侧向最小间隙 **0.94 mm**。网页按 1.0 mm（2 圈）预紧位置显示配件；参考头模型上左右硅胶垫均为 100% 网格接触，压缩量右 1.16–1.52 mm（中位 1.29 mm）、左 1.18–1.61 mm（中位 1.37 mm），单侧接触面积 60 mm²。

预览图：`renders/atelier_panto_front.png`、`renders/atelier_panto_iso.png`、`renders/atelier_panto_side.png`、`renders/atelier_panto_top.png`。

重新生成镜框、配件贴合数据与查看器：

```bash
.venv/bin/python glasses/generate_atelier_panto.py
.venv/bin/python accessory/build_viewer_glb.py
.venv/bin/python -m nosefree.build_viewer
```

配件说明与试戴调校见 `accessory/README.md`。

查看器右侧「镜框大小」滑块可在 80–110% 间缩放前框和镜片（默认 100% = 142.3 mm）。缩放时左右镜腿连同其上的支撑配件作为刚体整体移动：镜腿绕耳后直段起点附近的转轴转动，前端铰链精确跟随缩放后的镜框铰链位置，镜腿本身不局部缩放、不弯曲（俯视始终为直线），配件与镜腿的相对位置不变。默认 100% 状态与支撑校验结果不变；非 100% 时配件随镜腿整体移动（减小镜框会加大压入量，增大镜框会减小压紧）。

「压紧程度」滑块控制颞侧配件的预紧行程，范围 0–2.5 mm（0.5 mm/圈，共 5 圈，默认 1.00 mm = 2.0 圈）。拖动时夹体与保持夹固定在镜腿上，左右滑移垫座和硅胶垫整体沿镜腿横向压向太阳穴，手拧转轮按对应圈数绕自身轴线旋转；读数同时显示毫米行程与圈数。0 mm 为刚轻触，推荐工作区间为 0.8–1.2 mm，2.5 mm 满行程用于展示过压，不建议实际佩戴。

「位置调整」提供眼镜左右、上下（各 ±15 mm）、前后（向前最多 30 mm、向后最多 20 mm）三个方向的整体平移滑块，以及支撑配件沿镜腿滑动的独立滑块（向前最多 50 mm、向后最多 15 mm）；所有位置变化实时显示。移动眼镜时配件随眼镜一起移动，配件沿镜腿移动只改变其夹持位置，不改变压紧量。点「归零」可把四个位置滑块恢复默认值，不影响镜框大小与压紧程度。

调整配置统一保存在 `params/viewer.json`（镜框选择、配件开关、镜框大小、压紧程度、眼镜三向平移和配件沿镜腿滑移），`viewer.html` 构建时会内嵌该配置。页面打开时自动读取当前配置；点右侧「保存调整到仓库」会把当前状态写回 `params/viewer.json`，并同步更新 `viewer.html` 内嵌配置。写入仓库需通过本地服务打开查看器：`npm start`（或 `python3 -m nosefree.serve_viewer`）；直接双击离线页面时浏览器无法写入仓库，按钮会改为下载 `viewer.json`。

旧素材 `assets/glasses/classic_round.glb` 保留在磁盘上，但不再被查看器加载；当前唯一镜框为 `atelier_panto`。保留：建模代码 `nosefree/`、参数 `params/`、头部参考 `assets/` 与 `cad/reference/`。

恢复已移除文件：`git restore --staged . && git restore .`
