import * as THREE from 'three';
import { validateClosedMesh } from '../utils/geometry.js';

/**
 * 深拷贝零件子树：
 *  - 只保留 Group / Mesh，不携带控制器等辅助对象；
 *  - visibleOnly 时跳过隐藏节点及其子树；
 *  - 根节点不复制局部变换，由调用方写入导出矩阵。
 */
function cloneSubtree(source, { visibleOnly, isRoot = false, forceVisible = false }) {
  if (visibleOnly && !forceVisible && !source.visible) return null;

  if (source.isMesh) {
    const material = Array.isArray(source.material)
      ? source.material.map((item) => item.clone())
      : source.material.clone();
    const mesh = new THREE.Mesh(source.geometry, material);
    mesh.name = source.name;
    mesh.visible = true;
    mesh.castShadow = false;
    mesh.receiveShadow = false;
    mesh.userData = { ...source.userData };
    if (!isRoot) {
      mesh.position.copy(source.position);
      mesh.quaternion.copy(source.quaternion);
      mesh.scale.copy(source.scale);
    }
    return mesh;
  }

  const group = new THREE.Group();
  group.name = source.name || 'Group';
  if (!isRoot) {
    group.position.copy(source.position);
    group.quaternion.copy(source.quaternion);
    group.scale.copy(source.scale);
  }
  for (const child of source.children) {
    const cloned = cloneSubtree(child, { visibleOnly, forceVisible: false });
    if (cloned) group.add(cloned);
  }
  // 跳过没有可导出几何体的空分组（例如第二阶段的预留节点）
  if (!isRoot && group.children.length === 0) return null;
  return group;
}

function collectMeshes(root) {
  const meshes = [];
  root.traverse((node) => {
    if (node.isMesh) meshes.push(node);
  });
  return meshes;
}

/**
 * 生成用于导出的独立模型副本。
 *  - 整体导出：保留装配坐标（原点位于两镜片之间），根变换归一；
 *  - 单个零件导出：应用其相对整副眼镜的世界变换，并把包围盒中心平移到原点，
 *    方便直接送入切片软件或独立查看。
 */
export function prepareExport(glassesRoot, selectedNode, { whole = true, visibleOnly = true, recenterSelected = true } = {}) {
  glassesRoot.updateWorldMatrix(true, true);
  const source = whole ? glassesRoot : selectedNode;
  if (!source) throw new Error('未选择要导出的零件');

  const clone = cloneSubtree(source, {
    visibleOnly,
    isRoot: true,
    forceVisible: !whole,
  });

  if (!whole) {
    const rootInverse = glassesRoot.matrixWorld.clone().invert();
    const relative = new THREE.Matrix4().multiplyMatrices(rootInverse, source.matrixWorld);
    relative.decompose(clone.position, clone.quaternion, clone.scale);
  }
  clone.updateMatrixWorld(true);

  if (!whole && recenterSelected) {
    const box = new THREE.Box3().setFromObject(clone);
    if (!box.isEmpty()) {
      const center = box.getCenter(new THREE.Vector3());
      clone.position.sub(center);
      clone.updateMatrixWorld(true);
    }
  }

  const meshes = collectMeshes(clone);
  if (meshes.length === 0) throw new Error('没有可导出的可见零件');

  return { root: clone, meshes };
}

/** 导出前网格校验：闭合性、三角面数、包围盒尺寸。 */
export function analyzeExport(root) {
  root.updateMatrixWorld(true);
  const meshes = collectMeshes(root);
  const issues = [];
  let triangles = 0;
  let closedCount = 0;

  for (const mesh of meshes) {
    const result = validateClosedMesh(mesh.geometry);
    triangles += result.triangles;
    if (result.closed) closedCount += 1;
    else {
      issues.push({
        name: mesh.parent?.name || mesh.name,
        boundaryEdges: result.boundaryEdges,
        nonManifoldEdges: result.nonManifoldEdges,
        degenerate: result.degenerate,
      });
    }
  }

  const box = new THREE.Box3().setFromObject(root);
  const size = box.getSize(new THREE.Vector3());

  return {
    meshCount: meshes.length,
    triangles,
    closedCount,
    allClosed: issues.length === 0,
    issues,
    size: { x: size.x, y: size.y, z: size.z },
  };
}

export function previewExport(glassesRoot, selectedNode, options = {}) {
  const { root } = prepareExport(glassesRoot, selectedNode, options);
  return analyzeExport(root);
}

export function buildFilename(whole, selectedNode, extension) {
  const base = whole ? 'glasses-full' : `glasses-${selectedNode?.name || 'part'}`;
  return `${base}.${extension}`;
}

export function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  anchor.style.display = 'none';
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}
