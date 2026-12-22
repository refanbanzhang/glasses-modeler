import * as THREE from 'three';
import { mergeGeometries, toCreasedNormals } from 'three/addons/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

export const DEG2RAD = Math.PI / 180;
export const RAD2DEG = 180 / Math.PI;

export function clamp(value, min, max) {
  return Math.min(Math.max(value, min), max);
}

/**
 * 生成以原点为中心的圆角矩形轮廓。
 * clockwise=false 为逆时针（外轮廓），true 为顺时针（挖孔）。
 */
export function roundedRectPath(target, width, height, radius, clockwise = false) {
  const w = Math.max(width, 0.01);
  const h = Math.max(height, 0.01);
  const r = clamp(radius, 0, Math.min(w, h) / 2 - 0.001);
  const x = -w / 2;
  const y = -h / 2;

  if (!clockwise) {
    target.moveTo(x + r, y);
    target.lineTo(x + w - r, y);
    target.quadraticCurveTo(x + w, y, x + w, y + r);
    target.lineTo(x + w, y + h - r);
    target.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    target.lineTo(x + r, y + h);
    target.quadraticCurveTo(x, y + h, x, y + h - r);
    target.lineTo(x, y + r);
    target.quadraticCurveTo(x, y, x + r, y);
  } else {
    target.moveTo(x + r, y);
    target.quadraticCurveTo(x, y, x, y + r);
    target.lineTo(x, y + h - r);
    target.quadraticCurveTo(x, y + h, x + r, y + h);
    target.lineTo(x + w - r, y + h);
    target.quadraticCurveTo(x + w, y + h, x + w, y + h - r);
    target.lineTo(x + w, y + r);
    target.quadraticCurveTo(x + w, y, x + w - r, y);
    target.lineTo(x + r, y);
  }
  return target;
}

/**
 * 镜框圈：带真实前后厚度、圆角轮廓、倒角边缘与贯穿镜片孔的闭合实体。
 * ExtrudeGeometry 的倒角会在中截面外扩 bevelSize、在端面回到原始轮廓，
 * 这里对基准轮廓做反向补偿，保证成品最大外廓精确等于 outerWidth × outerHeight。
 */
export function createRoundedRingGeometry({
  outerWidth,
  outerHeight,
  outerRadius,
  innerWidth,
  innerHeight,
  innerRadius,
  depth,
  bevelSize = 0.35,
  bevelThickness = 0.35,
  curveSegments = 20,
  holeClearance = 0.3,
}) {
  const bs = Math.min(bevelSize, outerWidth * 0.06, outerHeight * 0.06, depth * 0.18);
  const bt = Math.min(bevelThickness, depth * 0.24);
  const extrudeDepth = Math.max(depth - 2 * bt, 0.1);

  const shape = new THREE.Shape();
  roundedRectPath(
    shape,
    outerWidth - 2 * bs,
    outerHeight - 2 * bs,
    Math.max(outerRadius - bs, 0.6),
    false,
  );

  const hole = new THREE.Path();
  roundedRectPath(
    hole,
    innerWidth + 2 * bs + holeClearance,
    innerHeight + 2 * bs + holeClearance,
    Math.max(innerRadius + bs + holeClearance * 0.5, 0.6),
    true,
  );
  shape.holes.push(hole);

  const geometry = new THREE.ExtrudeGeometry(shape, {
    depth: extrudeDepth,
    bevelEnabled: true,
    bevelThickness: bt,
    bevelSize: bs,
    bevelSegments: 3,
    curveSegments,
    steps: 1,
  });
  geometry.translate(0, 0, -extrudeDepth / 2);
  geometry.deleteAttribute('uv');
  return toCreasedNormals(geometry, 0.72);
}

/**
 * 镜片：带倒角边缘的圆角矩形薄片实体，最大外廓精确等于 width × height。
 */
export function createLensGeometry({
  width,
  height,
  radius,
  depth,
  bevelSize = 0.28,
  bevelThickness = 0.28,
  curveSegments = 22,
}) {
  const bs = Math.min(bevelSize, width * 0.05, height * 0.05, depth * 0.3);
  const bt = Math.min(bevelThickness, depth * 0.24);
  const extrudeDepth = Math.max(depth - 2 * bt, 0.05);

  const shape = new THREE.Shape();
  roundedRectPath(shape, width - 2 * bs, height - 2 * bs, Math.max(radius - bs, 0.5), false);

  const geometry = new THREE.ExtrudeGeometry(shape, {
    depth: extrudeDepth,
    bevelEnabled: true,
    bevelThickness: bt,
    bevelSize: bs,
    bevelSegments: 3,
    curveSegments,
    steps: 1,
  });
  geometry.translate(0, 0, -extrudeDepth / 2);
  geometry.deleteAttribute('uv');
  return toCreasedNormals(geometry, 0.8);
}

/** 圆角实体块（中梁、铰链连接座等）。 */
export function createRoundedBlockGeometry(width, height, depth, radius, segments = 4) {
  const safeRadius = Math.max(0.05, Math.min(radius, width / 2 - 0.02, height / 2 - 0.02, depth / 2 - 0.02));
  return new RoundedBoxGeometry(width, height, depth, segments, safeRadius);
}

/**
 * 合并多个闭合几何体（统一为 position / normal / uv 的非索引几何）。
 */
export function mergeSolidGeometries(geometries) {
  const normalized = geometries.map((source) => {
    const geometry = source.index ? source.toNonIndexed() : source.clone();
    const position = geometry.getAttribute('position');
    const normal = geometry.getAttribute('normal');
    if (!normal) geometry.computeVertexNormals();
    const count = position.count;
    if (!geometry.getAttribute('uv')) {
      geometry.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(count * 2), 2));
    }
    const clean = new THREE.BufferGeometry();
    clean.setAttribute('position', position.clone());
    clean.setAttribute('normal', geometry.getAttribute('normal').clone());
    clean.setAttribute('uv', geometry.getAttribute('uv').clone());
    geometry.dispose();
    return clean;
  });

  const merged = mergeGeometries(normalized, false);
  normalized.forEach((geometry) => geometry.dispose());
  if (!merged) throw new Error('合并几何体失败：属性不一致');
  return merged;
}

/** 计算闭合网格的有向体积（mm³），用于判断法线朝向。 */
export function computeSignedVolume(geometry) {
  const position = geometry.getAttribute('position');
  const index = geometry.getIndex();
  const a = new THREE.Vector3();
  const b = new THREE.Vector3();
  const c = new THREE.Vector3();
  let volume = 0;
  const count = index ? index.count : position.count;
  for (let i = 0; i < count; i += 3) {
    const ia = index ? index.getX(i) : i;
    const ib = index ? index.getX(i + 1) : i + 1;
    const ic = index ? index.getX(i + 2) : i + 2;
    a.fromBufferAttribute(position, ia);
    b.fromBufferAttribute(position, ib);
    c.fromBufferAttribute(position, ic);
    volume += a.dot(b.clone().cross(c)) / 6;
  }
  return volume;
}

/** 若整体绕序朝内，则翻转三角形并重算法线。 */
export function ensureOutwardWinding(geometry) {
  if (computeSignedVolume(geometry) >= 0) return geometry;
  const index = geometry.getIndex();
  if (index) {
    const array = index.array;
    for (let i = 0; i < array.length; i += 3) {
      const tmp = array[i + 1];
      array[i + 1] = array[i + 2];
      array[i + 2] = tmp;
    }
    index.needsUpdate = true;
  } else {
    for (const name of Object.keys(geometry.attributes)) {
      const attribute = geometry.getAttribute(name);
      const itemSize = attribute.itemSize;
      const array = attribute.array;
      for (let i = 0; i < attribute.count; i += 3) {
        for (let k = 0; k < itemSize; k += 1) {
          const p1 = (i + 1) * itemSize + k;
          const p2 = (i + 2) * itemSize + k;
          const tmp = array[p1];
          array[p1] = array[p2];
          array[p2] = tmp;
        }
      }
      attribute.needsUpdate = true;
    }
  }
  geometry.computeVertexNormals();
  return geometry;
}

/**
 * 由一组截面环生成带端盖的扫掠实体。
 * rings: Vector3[][]，沿切线方向排列；每个环的点按绕 +T 逆时针排列。
 */
export function createSweepGeometry(rings, { capStart = true, capEnd = true } = {}) {
  const ringCount = rings.length;
  const radialCount = rings[0].length;
  const positions = [];

  for (const ring of rings) {
    for (const point of ring) positions.push(point.x, point.y, point.z);
  }

  const indices = [];
  for (let i = 0; i < ringCount - 1; i += 1) {
    for (let j = 0; j < radialCount; j += 1) {
      const jn = (j + 1) % radialCount;
      const a = i * radialCount + j;
      const b = i * radialCount + jn;
      const c = (i + 1) * radialCount + jn;
      const d = (i + 1) * radialCount + j;
      indices.push(a, b, c, a, c, d);
    }
  }

  const addCap = (ringIndex, reverse) => {
    const ring = rings[ringIndex];
    const center = new THREE.Vector3();
    for (const point of ring) center.add(point);
    center.multiplyScalar(1 / radialCount);
    const centerIndex = positions.length / 3;
    positions.push(center.x, center.y, center.z);
    const offset = ringIndex * radialCount;
    for (let j = 0; j < radialCount; j += 1) {
      const jn = (j + 1) % radialCount;
      if (reverse) indices.push(centerIndex, offset + jn, offset + j);
      else indices.push(centerIndex, offset + j, offset + jn);
    }
  };

  if (capStart) addCap(0, true);
  if (capEnd) addCap(ringCount - 1, false);

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  geometry.deleteAttribute('uv');
  return ensureOutwardWinding(geometry);
}

/**
 * 沿 Catmull-Rom 曲线生成圆截面细管（用于鼻托托叶梗），两端封闭。
 * 使用平行输运标架，避免曲线扭转。
 */
export function createTubeGeometry(points, radius, { tubularSegments = 24, radialSegments = 8 } = {}) {
  const curve = new THREE.CatmullRomCurve3(points, false, 'centripetal', 0.5);
  const centers = curve.getSpacedPoints(tubularSegments);
  const tangents = [];
  for (let i = 0; i <= tubularSegments; i += 1) {
    tangents.push(curve.getTangentAt(i / tubularSegments).normalize());
  }

  let normal = new THREE.Vector3(1, 0, 0);
  if (Math.abs(normal.dot(tangents[0])) > 0.9) normal.set(0, 1, 0);
  normal.addScaledVector(tangents[0], -normal.dot(tangents[0])).normalize();

  const rings = [];
  const quaternion = new THREE.Quaternion();
  let previousTangent = tangents[0].clone();

  for (let i = 0; i <= tubularSegments; i += 1) {
    const tangent = tangents[i];
    if (i > 0) {
      quaternion.setFromUnitVectors(previousTangent, tangent);
      normal.applyQuaternion(quaternion).normalize();
      previousTangent.copy(tangent);
    }
    // 重新正交化，消除累计误差
    normal.addScaledVector(tangent, -normal.dot(tangent)).normalize();
    const binormal = new THREE.Vector3().crossVectors(tangent, normal).normalize();
    const ring = [];
    for (let j = 0; j < radialSegments; j += 1) {
      const theta = (j / radialSegments) * Math.PI * 2;
      const point = centers[i].clone();
      point.addScaledVector(normal, Math.cos(theta) * radius);
      point.addScaledVector(binormal, Math.sin(theta) * radius);
      ring.push(point);
    }
    rings.push(ring);
  }

  return createSweepGeometry(rings, { capStart: true, capEnd: true });
}

/**
 * 网格闭合性检查：每条无向边必须恰好被两个三角形共享，且不存在退化三角形。
 * 返回体积（mm³）与统计信息，供导出前校验使用。
 */
export function validateClosedMesh(geometry, tolerance = 1e-3) {
  const position = geometry.getAttribute('position');
  const index = geometry.getIndex();
  const vertexIds = new Map();
  const ids = new Array(position.count);

  const quantize = (value) => Math.round(value / tolerance);

  for (let i = 0; i < position.count; i += 1) {
    const key = `${quantize(position.getX(i))}:${quantize(position.getY(i))}:${quantize(position.getZ(i))}`;
    let id = vertexIds.get(key);
    if (id === undefined) {
      id = vertexIds.size;
      vertexIds.set(key, id);
    }
    ids[i] = id;
  }

  const edges = new Map();
  const addEdge = (a, b) => {
    const key = a < b ? `${a}_${b}` : `${b}_${a}`;
    edges.set(key, (edges.get(key) ?? 0) + 1);
  };

  let triangles = 0;
  let degenerate = 0;
  const count = index ? index.count : position.count;
  const volume = computeSignedVolume(geometry);

  for (let i = 0; i < count; i += 3) {
    const a = ids[index ? index.getX(i) : i];
    const b = ids[index ? index.getX(i + 1) : i + 1];
    const c = ids[index ? index.getX(i + 2) : i + 2];
    triangles += 1;
    if (a === b || b === c || a === c) {
      degenerate += 1;
      continue;
    }
    addEdge(a, b);
    addEdge(b, c);
    addEdge(c, a);
  }

  let boundaryEdges = 0;
  let nonManifoldEdges = 0;
  for (const countValue of edges.values()) {
    if (countValue === 1) boundaryEdges += 1;
    else if (countValue !== 2) nonManifoldEdges += 1;
  }

  return {
    closed: triangles > 0 && degenerate === 0 && boundaryEdges === 0 && nonManifoldEdges === 0,
    triangles,
    degenerate,
    boundaryEdges,
    nonManifoldEdges,
    volume,
    vertices: vertexIds.size,
  };
}
