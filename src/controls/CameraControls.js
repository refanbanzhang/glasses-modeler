import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

/** 视角预设：dir 为从目标指向相机的方向。 */
export const VIEW_PRESETS = Object.freeze({
  // 正/侧/俯视采用极小视场角，近似正交投影，避免镜腿因透视收缩到镜片区域内
  front: { label: '正面', dir: new THREE.Vector3(0, 0.012, 1).normalize(), margin: 1.0, fov: 3.5 },
  side: { label: '侧面', dir: new THREE.Vector3(1, 0.018, 0.012).normalize(), margin: 1.0, fov: 3.5 },
  top: { label: '俯视', dir: new THREE.Vector3(0, 1, 0.0004).normalize(), margin: 1.0, fov: 3.5 },
  perspective: { label: '45°', dir: new THREE.Vector3(0.74, 0.43, 0.78).normalize(), margin: 1.0, fov: 30 },
});

const UP = new THREE.Vector3(0, 1, 0);

function easeInOutCubic(t) {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

/**
 * 相机与视口舞台控制：
 *  - OrbitControls：左键旋转、滚轮缩放、右键平移；
 *  - 正/侧/俯/45° 视角预设与自动居中（带缓动动画）；
 *  - 地面投影、网格与坐标轴显示。
 */
export class CameraControls {
  constructor(camera, domElement, scene, { onPresetChange = null, onUserInteract = null } = {}) {
    this.camera = camera;
    this.domElement = domElement;
    this.scene = scene;
    this.onPresetChange = onPresetChange;
    this.onUserInteract = onUserInteract;

    this.orbit = new OrbitControls(camera, domElement);
    this.orbit.enableDamping = true;
    this.orbit.dampingFactor = 0.085;
    this.orbit.rotateSpeed = 0.82;
    this.orbit.zoomSpeed = 0.9;
    this.orbit.panSpeed = 0.85;
    this.orbit.screenSpacePanning = true;
    this.orbit.zoomToCursor = true;
    this.orbit.minDistance = 25;
    this.orbit.maxDistance = 6000;

    this.activePreset = null;
    this.tween = null;
    this.boundsProvider = null;
    this.groundY = -37;

    this.buildStage();

    this.orbit.addEventListener('start', () => {
      this.cancelTween();
      if (this.activePreset) {
        this.activePreset = null;
        this.onPresetChange?.(null);
      }
      this.onUserInteract?.();
    });
  }

  buildStage() {
    const groundY = this.groundY;

    // 仅接收阴影的透明地面
    this.shadowGround = new THREE.Mesh(
      new THREE.PlaneGeometry(1100, 1100),
      new THREE.ShadowMaterial({ color: 0x172436, opacity: 0.19, transparent: true }),
    );
    this.shadowGround.rotation.x = -Math.PI / 2;
    this.shadowGround.position.y = groundY;
    this.shadowGround.receiveShadow = true;
    this.shadowGround.renderOrder = -3;
    this.scene.add(this.shadowGround);

    // 10mm 网格
    this.grid = new THREE.GridHelper(640, 64, 0x9fadbf, 0xb8c4d2);
    this.grid.position.y = groundY + 0.03;
    this.grid.material.transparent = true;
    this.grid.material.opacity = 0.78;
    this.grid.material.depthWrite = false;
    this.grid.renderOrder = -2;
    this.scene.add(this.grid);

    // 坐标轴（位于地面原点）
    this.axes = new THREE.AxesHelper(46);
    this.axes.position.set(0, groundY + 0.08, 0);
    this.axes.material.transparent = true;
    this.axes.material.opacity = 0.92;
    this.axes.material.depthWrite = false;
    this.axes.renderOrder = -1;
    this.scene.add(this.axes);

    this.gridVisible = true;
    this.axesVisible = true;
  }

  setBoundsProvider(provider) {
    this.boundsProvider = provider;
  }

  setGridVisible(visible) {
    this.gridVisible = visible;
    this.grid.visible = visible;
    return visible;
  }

  /** 调整地面、网格与坐标轴的高度（佩戴头模时下沉到胸像底部）。 */
  setGroundY(y) {
    this.groundY = y;
    this.shadowGround.position.y = y;
    this.grid.position.y = y + 0.03;
    this.axes.position.y = y + 0.08;
  }

  setAxesVisible(visible) {
    this.axesVisible = visible;
    this.axes.visible = visible;
    return visible;
  }

  /**
   * 根据包围盒、观察方向与相机视场计算恰好容纳模型的距离。
   * 同时扣除顶部模型卡片与底部工具栏占用的安全区域，避免模型被浮层遮挡。
   */
  computeFit(box, dir, margin = 1.0, fov = this.camera.fov) {
    const center = box.getCenter(new THREE.Vector3());
    const forward = dir.clone().normalize();
    const right = new THREE.Vector3().crossVectors(UP, forward);
    if (right.lengthSq() < 1e-6) right.set(1, 0, 0);
    right.normalize();
    const trueUp = new THREE.Vector3().crossVectors(forward, right).normalize();

    const vw = Math.max(this.domElement.clientWidth, 1);
    const vh = Math.max(this.domElement.clientHeight, 1);
    const compact = vh < 800;
    const insetTop = compact ? 86 : 112;
    const insetBottom = compact ? 94 : 124;
    const insetX = compact ? 26 : 30;
    const usableW = Math.max(vw * 0.45, vw - insetX * 2);
    const usableH = Math.max(vh * 0.45, vh - insetTop - insetBottom);

    const vFov = THREE.MathUtils.degToRad(fov);
    const tanV = Math.tan(vFov / 2) * (usableH / vh);
    const tanH = Math.tan(vFov / 2) * (vw / vh) * (usableW / vw);

    const corner = new THREE.Vector3();
    const rel = new THREE.Vector3();
    let distance = 80;

    for (let ix = 0; ix < 2; ix += 1) {
      for (let iy = 0; iy < 2; iy += 1) {
        for (let iz = 0; iz < 2; iz += 1) {
          corner.set(
            ix ? box.max.x : box.min.x,
            iy ? box.max.y : box.min.y,
            iz ? box.max.z : box.min.z,
          );
          rel.copy(corner).sub(center);
          const x = Math.abs(rel.dot(right));
          const y = Math.abs(rel.dot(trueUp));
          const z = rel.dot(forward);
          distance = Math.max(distance, z + x / tanH, z + y / tanV);
        }
      }
    }

    return { center, distance: distance * margin };
  }

  getBounds() {
    if (this.boundsProvider) return this.boundsProvider();
    return new THREE.Box3(new THREE.Vector3(-70, -24, -140), new THREE.Vector3(70, 24, 4));
  }

  /** 切换到指定视角预设。 */
  setView(name, { animate = true, duration = 560 } = {}) {
    const preset = VIEW_PRESETS[name];
    if (!preset) return;
    const box = this.getBounds();
    const { center, distance } = this.computeFit(box, preset.dir, preset.margin, preset.fov);
    const toPosition = center.clone().addScaledVector(preset.dir, distance);

    this.activePreset = name;
    this.onPresetChange?.(name);
    this.startTween(toPosition, center, animate, duration, preset.fov);
  }

  /** 自动居中：保持当前观察方向，将可见模型重新置于视口中心并适配大小。 */
  frameVisible({ animate = true, duration = 460 } = {}) {
    const box = this.getBounds();
    const direction = new THREE.Vector3().subVectors(this.camera.position, this.orbit.target);
    if (direction.lengthSq() < 1e-6) direction.copy(VIEW_PRESETS.perspective.dir);
    direction.normalize();
    const { center, distance } = this.computeFit(box, direction, 1.0, this.camera.fov);
    const toPosition = center.clone().addScaledVector(direction, distance);

    this.activePreset = null;
    this.onPresetChange?.(null);
    this.startTween(toPosition, center, animate, duration, this.camera.fov);
  }

  /**
   * 立即结算 OrbitControls 的阻尼残余量。
   * 拖拽/滚轮结束后，阻尼惯性仍保存在 OrbitControls 内部（sphericalDelta / panOffset），
   * 若在补间期间不更新，它们会在补间结束后的第一帧继续生效，导致目标点漂移（自动居中不准）。
   */
  settleDamping() {
    const damping = this.orbit.enableDamping;
    this.orbit.enableDamping = false;
    this.orbit.update();
    this.orbit.enableDamping = damping;
  }

  startTween(toPosition, toTarget, animate, duration = 500, toFov = this.camera.fov) {
    // 先结算残余惯性，补间从稳定的最终姿态开始，结束后不再发生漂移
    this.settleDamping();
    if (!animate) {
      this.cancelTween();
      this.camera.position.copy(toPosition);
      this.orbit.target.copy(toTarget);
      this.camera.fov = toFov;
      this.camera.updateProjectionMatrix();
      this.camera.lookAt(toTarget);
      this.orbit.update();
      return;
    }
    this.tween = {
      start: performance.now(),
      duration,
      fromPosition: this.camera.position.clone(),
      toPosition,
      fromTarget: this.orbit.target.clone(),
      toTarget,
      fromFov: this.camera.fov,
      toFov,
    };
  }

  cancelTween() {
    this.tween = null;
  }

  update(now = performance.now()) {
    if (this.tween) {
      const { start, duration, fromPosition, toPosition, fromTarget, toTarget, fromFov, toFov } = this.tween;
      const t = Math.min(1, Math.max(0, (now - start) / duration));
      const eased = easeInOutCubic(t);
      this.camera.position.lerpVectors(fromPosition, toPosition, eased);
      this.orbit.target.lerpVectors(fromTarget, toTarget, eased);
      if (this.camera.fov !== fromFov + (toFov - fromFov) * eased) {
        this.camera.fov = fromFov + (toFov - fromFov) * eased;
        this.camera.updateProjectionMatrix();
      }
      this.camera.lookAt(this.orbit.target);
      if (t >= 1) {
        this.tween = null;
        this.camera.fov = toFov;
        this.camera.updateProjectionMatrix();
        this.orbit.update();
      }
      return;
    }
    this.orbit.update();
  }
}
