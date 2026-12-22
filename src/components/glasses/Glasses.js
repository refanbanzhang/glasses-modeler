import * as THREE from 'three';
import { Component } from '../Component.js';
import { DEFAULT_PARAMETERS, computeLayout } from '../../config/parameters.js';
import { DEFAULT_APPEARANCE } from '../../utils/materials.js';
import { buildFrameGeometry } from './Frame.js';
import { buildLensGeometry } from './Lens.js';
import { buildBridgeGeometry } from './Bridge.js';
import { buildHingeGeometry } from './Hinge.js';
import { buildTempleGeometry } from './Temple.js';
import { buildPadGeometry, buildPadArmGeometry } from './NosePad.js';
import { createForeheadSupport } from '../support/ForeheadSupport.js';
import { createEarSupport } from '../support/EarSupport.js';
import { createHeadStrap } from '../support/HeadStrap.js';

const DEG2RAD = Math.PI / 180;

/**
 * 整副眼镜的装配根节点。
 * 负责创建零件树、根据参数重建各零件几何体，并维护参数驱动的基准变换。
 */
export class Glasses extends Component {
  constructor(materials, params = DEFAULT_PARAMETERS) {
    super({
      id: 'Glasses',
      cn: '整副眼镜',
      icon: 'glasses',
      type: 'root',
      appearance: DEFAULT_APPEARANCE.frame,
      interactive: true,
    });

    this.materials = materials;
    this.params = { ...DEFAULT_PARAMETERS, ...params };
    this.buildTree();
    this.rebuild(this.params);
  }

  buildTree() {
    const part = (id, cn, icon, materialKey, appearance) =>
      new Component({
        id,
        cn,
        icon,
        type: 'part',
        appearance,
        material: this.materials[materialKey],
      });

    const group = (id, cn, icon, appearance, extra = {}) =>
      new Component({ id, cn, icon, type: 'group', appearance, ...extra });

    // ---- 左镜框 ----
    this.leftFrame = group('LeftFrame', '左镜框', 'frame', DEFAULT_APPEARANCE.frame);
    this.leftFrame.lens = part('Lens', '镜片', 'lens', 'lens', DEFAULT_APPEARANCE.lens);
    this.leftFrame.frameGeometry = part('FrameGeometry', '镜框圈', 'frame', 'acetate', DEFAULT_APPEARANCE.frame);
    this.leftFrame.hinge = part('Hinge', '铰链', 'hinge', 'metal', DEFAULT_APPEARANCE.hinge);
    this.leftFrame.add(this.leftFrame.lens, this.leftFrame.frameGeometry, this.leftFrame.hinge);

    // ---- 右镜框 ----
    this.rightFrame = group('RightFrame', '右镜框', 'frame', DEFAULT_APPEARANCE.frame);
    this.rightFrame.lens = part('Lens', '镜片', 'lens', 'lens', DEFAULT_APPEARANCE.lens);
    this.rightFrame.frameGeometry = part('FrameGeometry', '镜框圈', 'frame', 'acetate', DEFAULT_APPEARANCE.frame);
    this.rightFrame.hinge = part('Hinge', '铰链', 'hinge', 'metal', DEFAULT_APPEARANCE.hinge);
    this.rightFrame.add(this.rightFrame.lens, this.rightFrame.frameGeometry, this.rightFrame.hinge);

    // ---- 中梁与镜腿 ----
    this.bridge = part('Bridge', '中梁', 'bridge', 'acetate', DEFAULT_APPEARANCE.bridge);
    this.leftTemple = part('LeftTemple', '左镜腿', 'temple', 'acetate', DEFAULT_APPEARANCE.temple);
    this.rightTemple = part('RightTemple', '右镜腿', 'temple', 'acetate', DEFAULT_APPEARANCE.temple);

    // ---- 鼻托 ----
    this.nosePads = group('NosePads', '鼻托组', 'pads', DEFAULT_APPEARANCE.pad);
    this.leftNosePad = group('LeftNosePad', '左鼻托', 'pad', DEFAULT_APPEARANCE.pad);
    this.leftNosePad.pad = part('Pad', '鼻托垫', 'pad', 'silicone', DEFAULT_APPEARANCE.pad);
    this.leftNosePad.arm = part('Arm', '托叶梗', 'arm', 'metal', DEFAULT_APPEARANCE.arm);
    this.leftNosePad.add(this.leftNosePad.pad, this.leftNosePad.arm);

    this.rightNosePad = group('RightNosePad', '右鼻托', 'pad', DEFAULT_APPEARANCE.pad);
    this.rightNosePad.pad = part('Pad', '鼻托垫', 'pad', 'silicone', DEFAULT_APPEARANCE.pad);
    this.rightNosePad.arm = part('Arm', '托叶梗', 'arm', 'metal', DEFAULT_APPEARANCE.arm);
    this.rightNosePad.add(this.rightNosePad.pad, this.rightNosePad.arm);

    this.nosePads.add(this.leftNosePad, this.rightNosePad);

    // ---- 第二阶段：无鼻托支撑系统（接口预留）----
    this.supportSystem = group('SupportSystem', '无鼻托支撑', 'support', DEFAULT_APPEARANCE.placeholder, {
      phase: 2,
    });
    this.foreheadSupport = createForeheadSupport();
    this.earSupport = createEarSupport();
    this.headStrap = createHeadStrap();
    this.supportSystem.add(this.foreheadSupport, this.earSupport, this.headStrap);

    this.add(
      this.leftFrame,
      this.rightFrame,
      this.bridge,
      this.leftTemple,
      this.rightTemple,
      this.nosePads,
      this.supportSystem,
    );
  }

  /** 按参数重新生成全部零件几何体，并同步参数驱动的基准位置。 */
  rebuild(nextParams = {}) {
    const p = { ...this.params, ...nextParams };
    this.params = p;
    const layout = computeLayout(p);
    this.layout = layout;

    // ---- 镜框与镜片 ----
    this.leftFrame.setBaseTransform([layout.frameCenterX, 0, 0]);
    this.rightFrame.setBaseTransform([-layout.frameCenterX, 0, 0]);

    this.leftFrame.frameGeometry.updateGeometry(buildFrameGeometry(p, layout));
    this.rightFrame.frameGeometry.updateGeometry(buildFrameGeometry(p, layout));

    this.leftFrame.lens.updateGeometry(buildLensGeometry(p, layout));
    this.rightFrame.lens.updateGeometry(buildLensGeometry(p, layout));
    this.leftFrame.lens.material.thickness = p.lensThickness;
    this.rightFrame.lens.material.thickness = p.lensThickness;

    this.leftFrame.hinge.updateGeometry(buildHingeGeometry(p, layout, 1));
    this.rightFrame.hinge.updateGeometry(buildHingeGeometry(p, layout, -1));

    // ---- 中梁 ----
    this.bridge.updateGeometry(buildBridgeGeometry(p, layout));
    this.bridge.setBaseTransform([0, layout.bridgeY, 0]);

    // ---- 镜腿（枢轴位于铰链轴线）----
    this.leftTemple.updateGeometry(buildTempleGeometry(p, 1));
    this.leftTemple.setBaseTransform(
      [layout.pivotX, layout.hingeY, layout.pivotZ],
      [0, layout.foldRadians, 0],
    );
    this.rightTemple.updateGeometry(buildTempleGeometry(p, -1));
    this.rightTemple.setBaseTransform(
      [-layout.pivotX, layout.hingeY, layout.pivotZ],
      [0, -layout.foldRadians, 0],
    );

    // ---- 鼻托 ----
    const scale = p.nosePadScale;
    const padX = p.bridgeWidth / 2 + 2.4 + (scale - 1) * 1.5;
    const padY = -p.lensHeight * 0.18;
    const padZ = -(p.frameThickness / 2 + 4.25 + 1.35 * scale);

    for (const side of [1, -1]) {
      const padGroup = side === 1 ? this.leftNosePad : this.rightNosePad;
      padGroup.pad.updateGeometry(buildPadGeometry(scale));
      padGroup.pad.setBaseTransform(
        [side * padX, padY, padZ],
        [0, -side * 24 * DEG2RAD, side * 8 * DEG2RAD],
      );

      const start = new THREE.Vector3(
        side * (p.bridgeWidth / 2 + p.rimWidth * 0.55),
        -p.lensHeight * 0.08,
        -(p.frameThickness / 2 - 0.3),
      );
      const c1 = new THREE.Vector3(
        side * (p.bridgeWidth / 2 + p.rimWidth * 0.55 + 0.4),
        -p.lensHeight * 0.11,
        -(p.frameThickness / 2 + 2.1),
      );
      const c2 = new THREE.Vector3(
        side * (padX - 2.4 * scale),
        padY + 4.4 * scale,
        padZ + 0.8 * scale,
      );
      const end = new THREE.Vector3(
        side * (padX - 1.1 * scale),
        padY + 3.0 * scale,
        padZ + 0.9 * scale,
      );
      padGroup.arm.updateGeometry(buildPadArmGeometry([start, c1, c2, end], 0.42));
      padGroup.arm.setBaseTransform([0, 0, 0]);
    }

    this.userData.stats = {
      totalWidth: layout.totalWidth,
      totalHeight: layout.totalHeight,
      templeLength: p.templeLength,
      lensWidth: p.lensWidth,
      lensHeight: p.lensHeight,
      bridgeWidth: p.bridgeWidth,
      frameThickness: p.frameThickness,
      templeThickness: p.templeThickness,
    };

    return this;
  }

  /** 按零件 id 查找节点（同名节点返回第一个匹配项）。 */
  findComponent(id) {
    let result = null;
    this.traverse((node) => {
      if (!result && node.userData.component?.id === id) result = node;
    });
    return result;
  }

  /** 收集节点下所有实际承载几何体的网格。 */
  collectMeshes(node = this, { visibleOnly = false } = {}) {
    const meshes = [];
    node.traverse((child) => {
      if (!child.isPartMesh) return;
      if (visibleOnly) {
        let cursor = child;
        while (cursor) {
          if (!cursor.visible) return;
          if (cursor === node) break;
          cursor = cursor.parent;
        }
      }
      meshes.push(child);
    });
    return meshes;
  }

  /** 计算当前可见零件的包围盒（模型局部坐标）。 */
  computeVisibleBounds() {
    this.updateMatrixWorld(true);
    const box = new THREE.Box3();
    const meshBox = new THREE.Box3();
    const meshes = this.collectMeshes(this, { visibleOnly: true });
    for (const mesh of meshes) {
      if (!mesh.geometry.getAttribute('position')) continue;
      mesh.geometry.computeBoundingBox();
      meshBox.copy(mesh.geometry.boundingBox).applyMatrix4(mesh.matrixWorld);
      box.union(meshBox);
    }
    if (box.isEmpty()) {
      box.set(new THREE.Vector3(-70, -24, -140), new THREE.Vector3(70, 24, 4));
    }
    return box;
  }
}
