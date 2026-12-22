import * as THREE from 'three';
import { DEG2RAD, clamp, createSweepGeometry } from '../../utils/geometry.js';

const UP = new THREE.Vector3(0, 1, 0);

function smoothstep(edge0, edge1, value) {
  const t = clamp((value - edge0) / (edge1 - edge0), 0, 1);
  return t * t * (3 - 2 * t);
}

/** 超椭圆截面：n=2 为椭圆，n>2 趋近圆角矩形。 */
function superEllipse(theta, width, height, exponent = 3.0) {
  const c = Math.cos(theta);
  const s = Math.sin(theta);
  const x = Math.sign(c) * Math.pow(Math.abs(c), 2 / exponent) * (width / 2);
  const y = Math.sign(s) * Math.pow(Math.abs(s), 2 / exponent) * (height / 2);
  return [x, y];
}

/**
 * 镜腿：沿“直线段 + 耳弯圆弧”中心线扫掠超椭圆截面生成。
 * 局部坐标原点位于铰链轴线：
 *   - 镜腿从 z=0 向 -Z 延伸；
 *   - 水平方向按内收角向头部内侧轻微收拢；
 *   - 末端为圆弧下弯的耳弯，并以圆润端头收尾。
 * 返回几何体长度严格沿中心线等于 templeLength。
 */
export function buildTempleGeometry(params, side) {
  const L = params.templeLength;
  const bendAngle = params.earBendAngle * DEG2RAD;
  const inward = params.templeInwardAngle * DEG2RAD;
  const bendLength = clamp(L * 0.28, 22, 46);
  const straightLength = L - bendLength;
  const bendRadius = bendLength / Math.max(bendAngle, 1e-4);

  // 水平前进方向（朝后并略向内收）
  const u = new THREE.Vector3(-side * Math.sin(inward), 0, -Math.cos(inward));
  const down = new THREE.Vector3(0, -1, 0);

  const straightSegments = 10;
  const bendSegments = 26;
  const samples = [];

  for (let i = 0; i <= straightSegments; i += 1) {
    const s = (i / straightSegments) * straightLength;
    const center = u.clone().multiplyScalar(s);
    samples.push({ s, center, tangent: u.clone() });
  }
  for (let i = 1; i <= bendSegments; i += 1) {
    const l = (i / bendSegments) * bendLength;
    const phi = l / bendRadius;
    const advance = straightLength + bendRadius * Math.sin(phi);
    const drop = bendRadius * (1 - Math.cos(phi));
    const center = u.clone().multiplyScalar(advance).addScaledVector(down, drop);
    const tangent = u.clone().multiplyScalar(Math.cos(phi)).addScaledVector(down, Math.sin(phi)).normalize();
    samples.push({ s: straightLength + l, center, tangent });
  }

  const radialSegments = 20;
  const tipLength = 4.2;

  const sectionFor = (s) => {
    const frontBlend = 1 - smoothstep(0, 9, s);
    const widthScale = 1 + 0.3 * frontBlend;
    const thicknessScale = 1 + 0.22 * frontBlend;
    let tip = 1;
    if (s > L - tipLength) {
      const t = clamp((s - (L - tipLength)) / tipLength, 0, 1);
      tip = 0.12 + 0.88 * Math.sqrt(Math.max(0, 1 - t * t));
    }
    return {
      width: params.templeWidth * widthScale * tip,
      height: params.templeThickness * thicknessScale * tip,
    };
  };

  const rings = samples.map(({ s, center, tangent }) => {
    // N × B = T，保证截面环绕切线逆时针排列
    const normal = new THREE.Vector3().crossVectors(tangent, UP).normalize();
    const binormal = new THREE.Vector3().crossVectors(tangent, normal).normalize();
    const { width, height } = sectionFor(s);
    const ring = [];
    for (let j = 0; j < radialSegments; j += 1) {
      const theta = (j / radialSegments) * Math.PI * 2;
      const [sx, sy] = superEllipse(theta, width, height, 3.0);
      const point = center.clone().addScaledVector(normal, sx).addScaledVector(binormal, sy);
      ring.push(point);
    }
    return ring;
  });

  return createSweepGeometry(rings, { capStart: true, capEnd: true });
}
