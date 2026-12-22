import { createLensGeometry } from '../../utils/geometry.js';

/**
 * 镜片：独立闭合薄片实体，带边缘倒角。
 * 外廓与镜框内孔保持 0.1mm 级装配间隙，不穿插。
 */
export function buildLensGeometry(params, layout) {
  return createLensGeometry({
    width: params.lensWidth,
    height: params.lensHeight,
    radius: layout.innerRadius,
    depth: params.lensThickness,
    bevelSize: 0.28,
    bevelThickness: 0.28,
    curveSegments: 24,
  });
}
