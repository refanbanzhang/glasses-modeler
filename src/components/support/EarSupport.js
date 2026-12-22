import { Component } from '../Component.js';
import { DEFAULT_APPEARANCE } from '../../utils/materials.js';

/**
 * 方案 B · 耳部承重耳挂（第二阶段）。
 * 第一阶段仅预留零件树节点与装配接口，不生成几何体。
 */
export function createEarSupport() {
  return new Component({
    id: 'EarSupport',
    cn: '耳部支撑',
    icon: 'ear',
    type: 'placeholder',
    appearance: DEFAULT_APPEARANCE.placeholder,
    phase: 2,
    note: '通过贴合耳廓上缘的耳挂结构分担重量，减少传统镜腿对耳后单点的局部压力。第二阶段将开放耳挂位置与角度参数。',
  });
}
