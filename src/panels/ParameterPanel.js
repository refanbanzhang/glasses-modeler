import { GUI } from 'lil-gui';
import { PARAMETER_GROUPS } from '../config/parameters.js';
import { icon } from '../ui/icons.js';

/**
 * 左侧参数控制面板（基于 lil-gui）。
 * 每个参数对应一个滑块 + 数值输入，修改后立即触发模型重建。
 */
export class ParameterPanel {
  constructor({ container, params, onChange, onReset }) {
    this.container = container;
    this.params = params;
    this.onChange = onChange;
    this.onReset = onReset;
    this.controllers = new Map();
    this.build();
  }

  build() {
    this.gui = new GUI({ container: this.container, title: '尺寸参数', width: 272 });
    this.gui.domElement.classList.add('studio-gui');

    for (const group of PARAMETER_GROUPS) {
      const folder = this.gui.addFolder(group.title);
      folder.domElement.classList.add('param-folder');
      const titleEl = folder.domElement.querySelector(':scope > .lil-title');
      const unit = document.createElement('span');
      unit.className = 'folder-unit';
      unit.textContent = group.unit;
      titleEl.appendChild(unit);
      folder.open();

      for (const control of group.controls) {
        const controller = folder
          .add(this.params, control.key, control.min, control.max, control.step)
          .name(control.label)
          .onChange((value) => this.onChange(control.key, value));
        controller.domElement.classList.add('param-controller');
        controller.domElement.dataset.param = control.key;
        this.controllers.set(control.key, controller);
      }
    }

    const footer = document.createElement('div');
    footer.className = 'param-footer';
    footer.innerHTML = `
      <p class="param-note">
        <span class="param-note-dot"></span>
        真实毫米尺寸 · 1 单位 = 1 mm · 修改后实时重建几何
      </p>
      <button class="btn-reset-params" type="button">
        ${icon('reset', 15)}
        <span>恢复默认尺寸</span>
      </button>
    `;
    footer.querySelector('.btn-reset-params').addEventListener('click', () => this.onReset());
    this.container.appendChild(footer);

    // 快捷键提示固定在滚动区之外，参数列表滚动时始终可见
    const dock = document.createElement('div');
    dock.className = 'shortcut-dock';
    dock.innerHTML = `
      <div class="shortcut-title">快捷键</div>
      <div class="shortcut-grid">
        <span><kbd>W</kbd> 移动</span>
        <span><kbd>E</kbd> 旋转</span>
        <span><kbd>F</kbd> 自动居中</span>
        <span><kbd>1</kbd>–<kbd>4</kbd> 切换视角</span>
        <span><kbd>Esc</kbd> 取消选中</span>
      </div>
    `;
    const panel = this.container.parentElement;
    const panelFoot = panel?.querySelector(':scope > .panel-foot');
    if (panelFoot) panel.insertBefore(dock, panelFoot);
    else panel?.appendChild(dock);
  }

  /** 外部修改 params 后同步所有输入框显示。 */
  refresh() {
    for (const controller of this.controllers.values()) controller.updateDisplay();
  }
}
