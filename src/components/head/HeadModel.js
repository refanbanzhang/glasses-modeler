import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DEFAULT_PARAMETERS } from '../../config/parameters.js';
import headModelUrl from '../../assets/male-head-base-mesh.glb?url';

/**
 * 头部佩戴模型（male-head-base-mesh.glb）。
 *
 * 源模型为 glTF 单位：面部朝 +Z、Y 向上、左右对称于 X = 0，自带漫反射 / 法线贴图。
 * 加载后按「眼镜坐标系」归一化：瞳孔高度对齐镜片中心 y = 0，鼻根置于镜框前平面之后，
 * 使鼻托贴住鼻侧、镜腿耳弯落在耳根上方；头宽 / 头长 / 头高三项参数可独立缩放头型。
 *
 * 头部模型独立于 Glasses 零件树之外，仅用于佩戴效果参考，不参与导出。
 */

/** 源模型标定数据（glTF 单位，由网格顶点实测）。 */
const SOURCE = Object.freeze({
  width: 1.08666, // X 方向总宽（耳外缘）
  length: 1.35924, // Z 方向总长（鼻尖 → 后脑）
  faceHeight: 1.392, // 颏顶距（下巴底 → 头顶）
  eyeY: 0.23, // 瞳孔线高度
  noseRootZ: 0.56, // 鼻根（鼻梁最凹处）深度
  bottomY: -0.94241, // 颈部底面高度
});

/** 鼻根在眼镜坐标系中的目标深度：略位于镜框桥部（背面 z≈-1.7）之后。 */
const NOSE_ROOT_TARGET_Z = -3.0;

export class HeadModel extends THREE.Group {
  constructor(params = DEFAULT_PARAMETERS) {
    super();
    this.name = 'HeadModel';
    this.params = { ...DEFAULT_PARAMETERS, ...params };
    this.mesh = null;
    this.material = null;
    this.loaded = false;
    this.bottom = 0;
    this.ready = this.load();
  }

  async load() {
    const loader = new GLTFLoader();
    const gltf = await loader.loadAsync(headModelUrl);

    let sourceMesh = null;
    gltf.scene.traverse((node) => {
      if (node.isMesh && !sourceMesh) sourceMesh = node;
    });
    if (!sourceMesh) throw new Error('头部模型缺少网格数据');

    // 调整材质为哑光石膏 / 树脂头模质感（保留原始漫反射与法线贴图）
    const material = sourceMesh.material;
    material.metalness = 0;
    material.roughness = 0.62;
    material.metalnessMap = null;
    material.roughnessMap = null;
    material.aoMap = null;
    material.envMapIntensity = 0.85;
    material.needsUpdate = true;

    const geometry = sourceMesh.geometry.clone();
    geometry.computeBoundingBox();
    geometry.computeBoundingSphere();

    this.mesh = new THREE.Mesh(geometry, material);
    this.mesh.name = 'HeadMesh';
    this.mesh.castShadow = true;
    this.mesh.receiveShadow = true;
    this.mesh.frustumCulled = false;
    this.add(this.mesh);
    this.material = material;
    this.loaded = true;

    this.rebuild(this.params);
    return this;
  }

  /** 按参数更新头型缩放与佩戴位置。 */
  rebuild(nextParams = {}) {
    const p = { ...this.params, ...nextParams };
    this.params = p;
    if (!this.mesh) return this;

    const sx = p.headWidth / SOURCE.width;
    const sy = p.headHeight / SOURCE.faceHeight;
    const sz = p.headLength / SOURCE.length;

    this.mesh.scale.set(sx, sy, sz);
    this.mesh.position.set(
      0,
      -sy * SOURCE.eyeY,
      NOSE_ROOT_TARGET_Z - sz * SOURCE.noseRootZ,
    );
    this.bottom = sy * (SOURCE.bottomY - SOURCE.eyeY);
    this.updateMatrixWorld(true);
    return this;
  }

  /** 头部模型的世界坐标包围盒（用于相机取景）。 */
  computeBounds() {
    const box = new THREE.Box3();
    if (!this.mesh?.geometry) return box;
    this.updateMatrixWorld(true);
    this.mesh.geometry.computeBoundingBox();
    box.copy(this.mesh.geometry.boundingBox).applyMatrix4(this.mesh.matrixWorld);
    return box;
  }

  dispose() {
    this.mesh?.geometry.dispose();
    this.material?.dispose();
  }
}
