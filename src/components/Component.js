import * as THREE from 'three';
import { applyMaterialAppearance, instantiateMaterial } from '../utils/materials.js';

/**
 * 所有可管理零件（包括分组节点）的统一基类。
 * 每个节点本身是一个 Group：
 *  - 有独立几何体的零件在内部持有一个 Mesh 子节点；
 *  - 分组节点只负责组织层级与整体变换。
 * 这样零件树、选中高亮、TransformControls 与导出都可以用同一套逻辑处理。
 */
export class Component extends THREE.Group {
  constructor({
    id,
    cn,
    icon = 'part',
    type = 'part',
    appearance,
    material = null,
    geometry = null,
    interactive = true,
    phase = 1,
    note = '',
  }) {
    super();
    this.name = id;
    this.userData.component = {
      id,
      cn,
      icon,
      type,
      interactive,
      phase,
      note,
      appearance: { color: appearance.color, opacity: appearance.opacity },
      basePosition: new THREE.Vector3(),
      baseRotation: new THREE.Euler(),
      offsetPosition: new THREE.Vector3(),
      offsetRotation: new THREE.Euler(),
    };

    if (material) {
      this.material = instantiateMaterial(material, appearance);
      this.material.name = `${id}Material`;
      this.mesh = new THREE.Mesh(geometry ?? new THREE.BufferGeometry(), this.material);
      this.mesh.name = `${id}Mesh`;
      this.mesh.userData.isPartMesh = true;
      this.mesh.isPartMesh = true;
      this.add(this.mesh);
      this.updateMeshShadowFlags();
    }
  }

  get info() {
    return this.userData.component;
  }

  /** 替换零件几何体，同时保留材质、外观与用户变换。 */
  updateGeometry(geometry) {
    if (!this.mesh) return;
    const previous = this.mesh.geometry;
    this.mesh.geometry = geometry;
    if (previous && previous !== geometry) previous.dispose();
  }

  updateMeshShadowFlags() {
    if (!this.mesh || !this.material) return;
    const solid = !this.material.transparent;
    this.mesh.castShadow = solid;
    this.mesh.receiveShadow = solid;
  }

  /** 设置参数驱动的基准位置与基准旋转（弧度）。 */
  setBaseTransform(position = [0, 0, 0], rotation = [0, 0, 0]) {
    const info = this.info;
    info.basePosition.set(position[0], position[1], position[2]);
    info.baseRotation.set(rotation[0], rotation[1], rotation[2]);
    this.applyBaseTransform();
  }

  /** 将基准变换与用户偏移合成为当前局部变换。 */
  applyBaseTransform() {
    const info = this.info;
    this.position.copy(info.basePosition).add(info.offsetPosition);
    this.rotation.set(
      info.baseRotation.x + info.offsetRotation.x,
      info.baseRotation.y + info.offsetRotation.y,
      info.baseRotation.z + info.offsetRotation.z,
    );
  }

  /** TransformControls 拖动后，把当前变换写回用户偏移。 */
  syncOffsetFromTransform() {
    const info = this.info;
    info.offsetPosition.copy(this.position).sub(info.basePosition);
    info.offsetRotation.set(
      this.rotation.x - info.baseRotation.x,
      this.rotation.y - info.baseRotation.y,
      this.rotation.z - info.baseRotation.z,
    );
  }

  setOffsetPosition(axis, value) {
    const info = this.info;
    info.offsetPosition[axis] = value - info.basePosition[axis];
    this.applyBaseTransform();
  }

  setOffsetRotationDegrees(axis, degrees) {
    const info = this.info;
    info.offsetRotation[axis] = THREE.MathUtils.degToRad(degrees) - info.baseRotation[axis];
    this.applyBaseTransform();
  }

  resetOffset() {
    const info = this.info;
    info.offsetPosition.set(0, 0, 0);
    info.offsetRotation.set(0, 0, 0);
    this.applyBaseTransform();
  }

  /** 修改颜色或透明度，并递归同步到所有子零件。 */
  setAppearance(patch) {
    const info = this.info;
    info.appearance = { ...info.appearance, ...patch };
    if (this.material) {
      applyMaterialAppearance(this.material, info.appearance);
      this.updateMeshShadowFlags();
    }
    for (const child of this.children) {
      if (child.userData.component) child.setAppearance(patch);
    }
  }

  /** 判断该节点自身或祖先是否被隐藏。 */
  isEffectivelyVisible(root = null) {
    let node = this;
    while (node) {
      if (!node.visible) return false;
      if (node === root) break;
      node = node.parent;
    }
    return true;
  }
}
