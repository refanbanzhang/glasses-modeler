import { GLTFExporter as ThreeGLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { analyzeExport, buildFilename, prepareExport } from './exportUtils.js';

/**
 * 导出二进制 glTF（.glb）。
 * 保留零件层级、名称、PBR 材质、透明度与当前姿态。
 */
export async function exportGLB(glassesRoot, selectedNode, { whole = true, visibleOnly = true } = {}) {
  const { root } = prepareExport(glassesRoot, selectedNode, { whole, visibleOnly });
  root.updateMatrixWorld(true);
  const stats = analyzeExport(root);

  const exporter = new ThreeGLTFExporter();
  const arrayBuffer = await new Promise((resolve, reject) => {
    exporter.parse(
      root,
      (result) => resolve(result),
      (error) => reject(error),
      { binary: true, onlyVisible: false, trs: true },
    );
  });

  const blob = new Blob([arrayBuffer], { type: 'model/gltf-binary' });
  return {
    blob,
    stats,
    filename: buildFilename(whole, selectedNode, 'glb'),
  };
}
