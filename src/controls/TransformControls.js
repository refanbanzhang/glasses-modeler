import { TransformControls as ThreeTransformControls } from 'three/addons/controls/TransformControls.js';

/**
 * 选中零件后的三维操控手柄（移动 / 旋转）。
 * 拖动时自动禁用 OrbitControls，并把变换写回零件的用户偏移。
 */
export class TransformControls {
  constructor(camera, domElement, scene, orbit, { onObjectChange = null, onDraggingChange = null } = {}) {
    this.orbit = orbit;
    this.onObjectChange = onObjectChange;
    this.onDraggingChange = onDraggingChange;
    this.object = null;
    this.mode = 'translate';

    this.control = new ThreeTransformControls(camera, domElement);
    this.control.setSize(0.82);
    this.control.setSpace('world');
    this.helper = this.control.getHelper();
    scene.add(this.helper);

    this.control.addEventListener('dragging-changed', (event) => {
      if (this.orbit) this.orbit.enabled = !event.value;
      this.onDraggingChange?.(event.value);
    });

    this.control.addEventListener('objectChange', () => {
      if (!this.object) return;
      this.object.syncOffsetFromTransform();
      this.onObjectChange?.(this.object);
    });
  }

  attach(object) {
    if (object) {
      this.object = object;
      this.control.attach(object);
    } else {
      this.object = null;
      this.control.detach();
    }
  }

  setMode(mode) {
    this.mode = mode;
    this.control.setMode(mode);
    this.control.setSpace(mode === 'rotate' ? 'local' : 'world');
  }

  isInteracting() {
    return Boolean(this.control.dragging || this.control.axis);
  }
}
