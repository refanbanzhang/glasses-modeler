/**
 * 集中管理全部建模参数。
 * 长度单位：mm，角度单位：度（°）。Three.js 中 1 单位 = 1 mm。
 */
export const DEFAULT_PARAMETERS = Object.freeze({
  // 镜框
  lensWidth: 52,
  lensHeight: 38,
  rimWidth: 4.5,
  frameThickness: 2.5,
  cornerRadius: 8,

  // 镜片
  lensThickness: 1.5,

  // 中梁
  bridgeWidth: 18,
  bridgeHeight: 5.2,
  bridgeThickness: 3.4,

  // 镜腿
  templeLength: 140,
  templeWidth: 4.2,
  templeThickness: 3.0,
  earBendAngle: 32,
  templeInwardAngle: 1.0,
  templeFoldAngle: 0,

  // 鼻托
  nosePadScale: 1.0,

  // 头部佩戴模型
  headWidth: 152,
  headLength: 190,
  headHeight: 195,
});

/**
 * 左侧参数面板的分组与取值范围。
 * key 对应 DEFAULT_PARAMETERS 中的字段。
 */
export const PARAMETER_GROUPS = [
  {
    id: 'frame',
    title: '镜框',
    unit: 'mm',
    controls: [
      { key: 'lensWidth', label: '单侧镜框宽度', min: 44, max: 62, step: 0.5 },
      { key: 'lensHeight', label: '镜框高度', min: 28, max: 52, step: 0.5 },
      { key: 'rimWidth', label: '镜框边宽', min: 2.5, max: 7, step: 0.25 },
      { key: 'frameThickness', label: '镜框厚度', min: 1.8, max: 5, step: 0.1 },
      { key: 'cornerRadius', label: '圆角半径', min: 4, max: 14, step: 0.5 },
    ],
  },
  {
    id: 'lens',
    title: '镜片',
    unit: 'mm',
    controls: [
      { key: 'lensThickness', label: '镜片厚度', min: 0.8, max: 3, step: 0.1 },
    ],
  },
  {
    id: 'bridge',
    title: '中梁',
    unit: 'mm',
    controls: [
      { key: 'bridgeWidth', label: '中梁宽度', min: 12, max: 26, step: 0.5 },
      { key: 'bridgeHeight', label: '中梁高度', min: 3.5, max: 8, step: 0.1 },
      { key: 'bridgeThickness', label: '中梁厚度', min: 2.5, max: 5, step: 0.1 },
    ],
  },
  {
    id: 'temple',
    title: '镜腿',
    unit: 'mm / °',
    controls: [
      { key: 'templeLength', label: '镜腿长度', min: 120, max: 155, step: 1 },
      { key: 'templeWidth', label: '镜腿宽度', min: 2.8, max: 6, step: 0.1 },
      { key: 'templeThickness', label: '镜腿厚度', min: 2.2, max: 5, step: 0.1 },
      { key: 'earBendAngle', label: '耳弯角度', min: 10, max: 65, step: 1 },
      { key: 'templeInwardAngle', label: '内收角度', min: 0, max: 8, step: 0.5 },
      { key: 'templeFoldAngle', label: '开合角度', min: 0, max: 110, step: 1 },
    ],
  },
  {
    id: 'nosePad',
    title: '鼻托',
    unit: '×',
    controls: [
      { key: 'nosePadScale', label: '鼻托缩放', min: 0.7, max: 1.3, step: 0.05 },
    ],
  },
  {
    id: 'head',
    title: '头部模型',
    unit: 'mm',
    controls: [
      { key: 'headWidth', label: '头宽（耳外宽）', min: 138, max: 168, step: 1 },
      { key: 'headLength', label: '头长（前后径）', min: 170, max: 210, step: 1 },
      { key: 'headHeight', label: '头高（颏顶距）', min: 175, max: 215, step: 1 },
    ],
  },
];

/** 根据参数计算装配布局（所有零件共享同一套布局数据）。 */
export function computeLayout(params) {
  const {
    lensWidth,
    lensHeight,
    rimWidth,
    frameThickness,
    cornerRadius,
    bridgeWidth,
    templeFoldAngle,
  } = params;

  const outerWidth = lensWidth + rimWidth * 2;
  const outerHeight = lensHeight + rimWidth * 2;
  const innerRadius = Math.max(1.2, cornerRadius - rimWidth);
  const frameCenterX = bridgeWidth / 2 + rimWidth + lensWidth / 2;
  const outerEdgeX = bridgeWidth / 2 + lensWidth + rimWidth * 2;
  const hingeOffsetX = 1.2;
  const hingeY = lensHeight * 0.24;
  const pivotX = outerEdgeX + hingeOffsetX;
  const pivotZ = -(frameThickness / 2 + 1.6);
  const bridgeY = Math.max(2.5, lensHeight / 2 - 8.4);

  return {
    outerWidth,
    outerHeight,
    innerRadius,
    frameCenterX,
    outerEdgeX,
    hingeY,
    pivotX,
    pivotZ,
    bridgeY,
    totalWidth: outerEdgeX * 2,
    totalHeight: outerHeight,
    foldRadians: (templeFoldAngle * Math.PI) / 180,
  };
}
