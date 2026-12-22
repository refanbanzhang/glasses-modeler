/**
 * 几何自检脚本：在 Node 中直接构建眼镜，检查每个零件是否为闭合流形实体。
 * 运行：npm run check:geometry
 */
import * as THREE from 'three';
import { Glasses } from '../src/components/glasses/Glasses.js';
import { DEFAULT_PARAMETERS } from '../src/config/parameters.js';
import { createBaseMaterials } from '../src/utils/materials.js';
import { validateClosedMesh } from '../src/utils/geometry.js';

const materials = createBaseMaterials();
const glasses = new Glasses(materials, DEFAULT_PARAMETERS);
glasses.updateMatrixWorld(true);

let totalTriangles = 0;
let allClosed = true;

console.log('零件几何检查（默认参数）');
console.log('─'.repeat(78));
glasses.traverse((node) => {
  if (!node.isPartMesh) return;
  const stats = validateClosedMesh(node.geometry);
  totalTriangles += stats.triangles;
  if (!stats.closed) allClosed = false;
  const volume = Math.round(stats.volume);
  console.log(
    `${node.parent.name.padEnd(15)} ${stats.closed ? 'CLOSED' : 'OPEN  '}  ` +
      `tri=${String(stats.triangles).padStart(5)}  vol=${String(volume).padStart(7)} mm³  ` +
      `boundary=${stats.boundaryEdges} nonManifold=${stats.nonManifoldEdges} degenerate=${stats.degenerate}`,
  );
});

const bounds = new THREE.Box3().setFromObject(glasses);
const size = bounds.getSize(new THREE.Vector3());
console.log('─'.repeat(78));
console.log(`总三角面: ${totalTriangles}`);
console.log(`整体尺寸: ${size.x.toFixed(1)} × ${size.y.toFixed(1)} × ${size.z.toFixed(1)} mm`);
console.log(`全部闭合: ${allClosed ? 'YES' : 'NO'}`);

const extremes = [
  { name: '最小尺寸', params: { lensWidth: 44, lensHeight: 28, rimWidth: 2.5, frameThickness: 1.8, cornerRadius: 4, lensThickness: 0.8, bridgeWidth: 12, bridgeHeight: 3.5, bridgeThickness: 2.5, templeLength: 120, templeWidth: 2.8, templeThickness: 2.2, earBendAngle: 10, templeInwardAngle: 0, templeFoldAngle: 0, nosePadScale: 0.7 } },
  { name: '最大尺寸', params: { lensWidth: 62, lensHeight: 52, rimWidth: 7, frameThickness: 5, cornerRadius: 14, lensThickness: 3, bridgeWidth: 26, bridgeHeight: 8, bridgeThickness: 5, templeLength: 155, templeWidth: 6, templeThickness: 5, earBendAngle: 65, templeInwardAngle: 8, templeFoldAngle: 110, nosePadScale: 1.3 } },
  { name: '边宽大于圆角', params: { rimWidth: 7, cornerRadius: 4 } },
  { name: '折叠 90°', params: { templeFoldAngle: 90 } },
];

console.log('\n边界参数检查');
for (const test of extremes) {
  glasses.rebuild({ ...DEFAULT_PARAMETERS, ...test.params });
  glasses.updateMatrixWorld(true);
  let closedCount = 0;
  let meshCount = 0;
  const failures = [];
  glasses.traverse((node) => {
    if (!node.isPartMesh) return;
    meshCount += 1;
    const stats = validateClosedMesh(node.geometry);
    if (stats.closed) closedCount += 1;
    else failures.push(`${node.parent.name}(b=${stats.boundaryEdges},n=${stats.nonManifoldEdges},d=${stats.degenerate})`);
  });
  console.log(`  ${test.name.padEnd(10)} ${closedCount}/${meshCount} 闭合 ${failures.length ? '失败: ' + failures.join(', ') : ''}`);
}

process.exit(allClosed ? 0 : 1);
