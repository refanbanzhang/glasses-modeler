import * as THREE from 'three';
import { createTubeGeometry } from '../../utils/geometry.js';

/**
 * 鼻托垫：光滑椭圆软垫，独立闭合实体。
 * 基础尺寸 8.4 × 12.6 × 2.7 mm，通过 nosePadScale 整体缩放。
 */
export function buildPadGeometry(scale = 1) {
  const geometry = new THREE.SphereGeometry(1, 32, 20);
  geometry.scale(4.2 * scale, 6.3 * scale, 1.35 * scale);
  return geometry;
}

/**
 * 托叶梗：从镜框内缘后方弯向鼻托的金属细管，两端封闭。
 */
export function buildPadArmGeometry(points, radius = 0.42) {
  return createTubeGeometry(points, radius, { tubularSegments: 24, radialSegments: 8 });
}
