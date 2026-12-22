import * as THREE from 'three';
import {
  clamp,
  createRoundedBlockGeometry,
  mergeSolidGeometries,
} from '../../utils/geometry.js';

/**
 * 铰链：由连接座（嵌在镜框外缘）+ 三节铰链筒 + 中心轴 + 顶部螺钉组成。
 * 几何体位于所属镜框的局部坐标系中（原点为镜框中心）。
 * 镜腿以铰链轴线为枢轴，因此修改开合角度时镜腿可绕此轴旋转。
 */
export function buildHingeGeometry(params, layout, side) {
  const localPivotX = layout.outerWidth / 2 + 1.2;
  const pivotZ = layout.pivotZ;
  const barrelRadius = 1.5;
  const barrelHeight = clamp(layout.outerHeight * 0.16, 6.2, 8.4);
  const gap = 0.36;
  const knuckleHeight = (barrelHeight - gap * 2) / 3;

  const parts = [];

  // 连接座：从镜框外缘向后伸出，与铰链筒重叠，形成真实连接
  const lugWidth = 3.1;
  const lugHeight = barrelHeight * 0.94;
  const lugDepth = params.frameThickness + 2.4;
  const lug = createRoundedBlockGeometry(lugWidth, lugHeight, lugDepth, 0.55, 4);
  lug.translate(
    side * (layout.outerWidth / 2 + 0.2),
    layout.hingeY,
    -(params.frameThickness / 2 + 0.85),
  );
  parts.push(lug);

  // 中心轴：贯穿三节铰链筒，保证筒节之间有实体连接
  const core = new THREE.CylinderGeometry(barrelRadius * 0.7, barrelRadius * 0.7, barrelHeight - 0.16, 16, 1, false);
  core.translate(side * localPivotX, layout.hingeY, pivotZ);
  parts.push(core);

  // 三节铰链筒
  for (let k = 0; k < 3; k += 1) {
    const y = layout.hingeY - barrelHeight / 2 + knuckleHeight / 2 + k * (knuckleHeight + gap);
    const knuckle = new THREE.CylinderGeometry(barrelRadius, barrelRadius, knuckleHeight, 24, 1, false);
    knuckle.translate(side * localPivotX, y, pivotZ);
    parts.push(knuckle);
  }

  // 顶部螺钉帽
  const screw = new THREE.CylinderGeometry(0.62, 0.62, 0.3, 16, 1, false);
  screw.translate(side * localPivotX, layout.hingeY + barrelHeight / 2 + 0.08, pivotZ);
  parts.push(screw);

  const merged = mergeSolidGeometries(parts);
  parts.forEach((part) => part.dispose());
  return merged;
}
