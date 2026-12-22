import { createRoundedRingGeometry } from '../../utils/geometry.js';

/**
 * 镜框圈：圆角矩形环体，带真实厚度与倒角。
 * 最终外廓 = (镜片宽 + 2×边宽) × (镜片高 + 2×边宽)，内孔与镜片匹配。
 */
export function buildFrameGeometry(params, layout) {
  return createRoundedRingGeometry({
    outerWidth: layout.outerWidth,
    outerHeight: layout.outerHeight,
    outerRadius: params.cornerRadius,
    innerWidth: params.lensWidth,
    innerHeight: params.lensHeight,
    innerRadius: layout.innerRadius,
    depth: params.frameThickness,
    bevelSize: 0.35,
    bevelThickness: 0.32,
    curveSegments: 22,
    holeClearance: 0.3,
  });
}
