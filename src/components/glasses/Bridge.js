import { createRoundedBlockGeometry } from '../../utils/geometry.js';

/**
 * 中梁：两端嵌入左右镜框的圆角实体块。
 * 总长度 = 中梁净宽 + 2×嵌入量，保证与镜框无缝连接。
 */
export function buildBridgeGeometry(params, layout) {
  const embed = Math.min(1.7, params.rimWidth * 0.55);
  const width = params.bridgeWidth + embed * 2;
  const radius = Math.min(params.bridgeHeight, params.bridgeThickness) * 0.44;
  return createRoundedBlockGeometry(
    width,
    params.bridgeHeight,
    params.bridgeThickness,
    radius,
    4,
  );
}
