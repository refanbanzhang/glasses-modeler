import { STLExporter as ThreeSTLExporter } from 'three/addons/exporters/STLExporter.js';
import { analyzeExport, buildFilename, prepareExport } from './exportUtils.js';

/**
 * 导出二进制 STL。
 * 所有零件均为独立闭合实体，导出时合并为一个场景并应用世界变换。
 */
export function exportSTL(glassesRoot, selectedNode, { whole = true, visibleOnly = true } = {}) {
  const { root } = prepareExport(glassesRoot, selectedNode, { whole, visibleOnly });
  root.updateMatrixWorld(true);
  const stats = analyzeExport(root);

  const dataView = new ThreeSTLExporter().parse(root, { binary: true });
  const blob = new Blob([dataView.buffer], { type: 'model/stl' });
  return {
    blob,
    stats,
    filename: buildFilename(whole, selectedNode, 'stl'),
  };
}
