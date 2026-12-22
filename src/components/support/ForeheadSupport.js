import { Component } from '../Component.js';
import { DEFAULT_APPEARANCE } from '../../utils/materials.js';

/**
 * 方案 A · 额头承重支撑（第二阶段）。
 * 第一阶段仅预留零件树节点与装配接口，不生成几何体。
 */
export function createForeheadSupport() {
  return new Component({
    id: 'ForeheadSupport',
    cn: '额头支撑',
    icon: 'forehead',
    type: 'placeholder',
    appearance: DEFAULT_APPEARANCE.placeholder,
    phase: 2,
    note: '在镜框上方增加支撑臂与柔性额头软垫，将重量从鼻梁转移到额头。第二阶段将接入可调高度、角度与前后位置的参数化几何。',
  });
}
