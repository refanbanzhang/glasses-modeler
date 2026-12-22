import { Component } from '../Component.js';
import { DEFAULT_APPEARANCE } from '../../utils/materials.js';

/**
 * 方案 C · 头部环绕固定带（第二阶段）。
 * 第一阶段仅预留零件树节点与装配接口，不生成几何体。
 */
export function createHeadStrap() {
  return new Component({
    id: 'HeadStrap',
    cn: '头部固定带',
    icon: 'strap',
    type: 'placeholder',
    appearance: DEFAULT_APPEARANCE.placeholder,
    phase: 2,
    note: '连接左右镜腿末端并环绕后脑勺的弹性固定带，通过头部环绕结构分散重量并提升佩戴稳定性。第二阶段将开放带宽、张紧弧度与固定点参数。',
  });
}
