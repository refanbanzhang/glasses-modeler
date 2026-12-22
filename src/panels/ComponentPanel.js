import { icon } from '../ui/icons.js';
import { RAD2DEG } from '../utils/geometry.js';

const TYPE_LABELS = {
  root: '整体根节点',
  group: '分组节点',
  part: '独立零件',
  placeholder: '第二阶段模块',
};

const AXES = ['x', 'y', 'z'];

function formatNumber(value, digits = 2) {
  const rounded = Number(value.toFixed(digits));
  return Object.is(rounded, -0) ? '0' : String(rounded);
}

function escapeHtml(value) {
  return String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
}

/**
 * 右侧零件管理面板：
 *  - 树形结构展示整副眼镜的装配层级；
 *  - 每个节点可单独选择、显示/隐藏、改色；
 *  - 底部属性检查器支持颜色、透明度、位置、旋转编辑与重置。
 */
export class ComponentPanel {
  constructor({
    treeContainer,
    inspectorContainer,
    countContainer,
    root,
    onSelect,
    onVisibilityChange,
    onAppearanceChange,
    onTransformChange,
  }) {
    this.treeContainer = treeContainer;
    this.inspectorContainer = inspectorContainer;
    this.countContainer = countContainer;
    this.root = root;
    this.onSelect = onSelect;
    this.onVisibilityChange = onVisibilityChange;
    this.onAppearanceChange = onAppearanceChange;
    this.onTransformChange = onTransformChange;

    this.rows = new Map();
    this.selected = null;

    this.buildTree();
    this.bindInspectorEvents();
    this.renderInspector(null);
  }

  // ---------------------------------------------------------------------------
  // 零件树
  // ---------------------------------------------------------------------------

  buildTree() {
    this.treeEl = document.createElement('div');
    this.treeEl.className = 'tree';
    this.treeEl.setAttribute('role', 'tree');
    this.treeEl.appendChild(this.createNode(this.root, 0).wrapper);
    this.treeContainer.appendChild(this.treeEl);

    const components = [];
    this.root.traverse((node) => {
      if (node.userData.component) components.push(node);
    });
    this.nodeCount = components.length;
    this.meshCount = components.filter((node) => node.material).length;
    this.countContainer.textContent = `${this.meshCount} 个网格 · ${this.nodeCount} 个节点`;

    this.updateVisibilityState();
    for (const node of this.rows.keys()) this.updateRowAppearance(node);
  }

  createNode(node, depth) {
    const info = node.userData.component;
    const childComponents = node.children.filter((child) => child.userData.component);
    const hasChildren = childComponents.length > 0;
    const isPlaceholder = info.type === 'placeholder';

    const wrapper = document.createElement('div');
    wrapper.className = 'tree-node';

    const row = document.createElement('div');
    row.className = 'tree-row';
    row.style.setProperty('--depth', depth);
    row.dataset.id = info.id;
    row.tabIndex = 0;
    row.setAttribute('role', 'treeitem');

    row.innerHTML = `
      ${
        hasChildren
          ? `<button class="tree-chevron" type="button" aria-label="展开或折叠">${icon('chevron', 12)}</button>`
          : '<span class="tree-chevron is-leaf"></span>'
      }
      <span class="tree-icon">${icon(info.icon, 15)}</span>
      <span class="tree-label">
        <span class="tree-name">${escapeHtml(info.id)}</span>
        <span class="tree-cn">${escapeHtml(info.cn)}</span>
      </span>
      <span class="tree-actions"></span>
    `;

    const actions = row.querySelector('.tree-actions');
    if (isPlaceholder) {
      actions.innerHTML = `<span class="tree-tag" title="第二阶段模块">P2</span>`;
    } else {
      actions.innerHTML = `
        <label class="tree-swatch" title="修改颜色">
          <span class="tree-swatch-dot"></span>
          <input class="tree-color" type="color" value="${info.appearance.color}" aria-label="${escapeHtml(info.id)} 颜色">
        </label>
        <button class="tree-eye" type="button" title="显示 / 隐藏" aria-label="显示或隐藏 ${escapeHtml(info.id)}">${icon('eye', 15)}</button>
      `;
    }

    const refs = {
      wrapper,
      row,
      iconEl: row.querySelector('.tree-icon'),
      eyeBtn: actions.querySelector('.tree-eye'),
      swatchDot: actions.querySelector('.tree-swatch-dot'),
      colorInput: actions.querySelector('.tree-color'),
    };
    this.rows.set(node, refs);

    row.addEventListener('click', (event) => {
      if (event.target.closest('.tree-actions')) return;
      this.onSelect?.(node);
    });
    row.addEventListener('keydown', (event) => {
      if (event.target !== row) return;
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        this.onSelect?.(node);
      }
    });

    const chevron = row.querySelector('.tree-chevron');
    if (hasChildren && chevron.tagName === 'BUTTON') {
      chevron.addEventListener('click', (event) => {
        event.stopPropagation();
        wrapper.classList.toggle('is-collapsed');
        row.setAttribute('aria-expanded', String(!wrapper.classList.contains('is-collapsed')));
      });
      row.setAttribute('aria-expanded', 'true');
    }

    if (refs.eyeBtn) {
      refs.eyeBtn.addEventListener('click', (event) => {
        event.stopPropagation();
        node.visible = !node.visible;
        this.updateVisibilityState();
        this.onVisibilityChange?.(node);
      });
    }

    if (refs.colorInput) {
      refs.colorInput.addEventListener('click', (event) => event.stopPropagation());
      refs.colorInput.addEventListener('input', (event) => {
        event.stopPropagation();
        this.applyColor(node, event.target.value);
      });
    }

    if (hasChildren) {
      const childrenEl = document.createElement('div');
      childrenEl.className = 'tree-children';
      for (const child of childComponents) {
        childrenEl.appendChild(this.createNode(child, depth + 1).wrapper);
      }
      wrapper.appendChild(row);
      wrapper.appendChild(childrenEl);
    } else {
      wrapper.appendChild(row);
    }

    return refs;
  }

  updateVisibilityState() {
    for (const [node, refs] of this.rows) {
      const ownVisible = node.visible;
      const effectivelyVisible = node.isEffectivelyVisible(this.root);
      refs.row.classList.toggle('is-hidden', !ownVisible);
      refs.row.classList.toggle('is-ancestor-hidden', ownVisible && !effectivelyVisible);
      if (refs.eyeBtn) {
        refs.eyeBtn.innerHTML = icon(ownVisible ? 'eye' : 'eyeOff', 15);
        refs.eyeBtn.title = ownVisible ? '隐藏零件' : '显示零件';
        refs.eyeBtn.classList.toggle('is-off', !ownVisible);
      }
    }
  }

  updateRowAppearance(node) {
    const refs = this.rows.get(node);
    if (!refs) return;
    const info = node.userData.component;
    if (refs.swatchDot) refs.swatchDot.style.background = info.appearance.color;
    if (refs.colorInput) refs.colorInput.value = info.appearance.color;
    if (refs.iconEl) {
      refs.iconEl.style.color = info.type === 'placeholder' ? 'var(--text-faint)' : info.appearance.color;
    }
  }

  // ---------------------------------------------------------------------------
  // 选中与属性检查器
  // ---------------------------------------------------------------------------

  select(node) {
    this.selected = node;
    for (const [rowNode, refs] of this.rows) {
      refs.row.classList.toggle('is-selected', rowNode === node);
      refs.row.setAttribute('aria-selected', String(rowNode === node));
    }
    if (node) this.revealNode(node);
    this.renderInspector(node);
  }

  revealNode(node) {
    let cursor = node.parent;
    while (cursor && cursor !== this.root) {
      const refs = this.rows.get(cursor);
      if (refs) {
        refs.wrapper.classList.remove('is-collapsed');
        refs.row.setAttribute('aria-expanded', 'true');
      }
      cursor = cursor.parent;
    }
  }

  hasDescendantMesh(node) {
    let found = false;
    node.traverse((child) => {
      if (child.isPartMesh) found = true;
    });
    return found;
  }

  renderInspector(node) {
    if (!node) {
      this.inspectorContainer.innerHTML = `
        <div class="inspector-empty">
          <span class="empty-icon">${icon('cube', 26)}</span>
          <p class="empty-title">选择一个零件</p>
          <p class="empty-desc">在视口中点击模型，或在零件树中点击节点，即可调整外观与变换。</p>
        </div>
      `;
      return;
    }

    const info = node.userData.component;
    const isPlaceholder = info.type === 'placeholder' || (info.phase === 2 && !this.hasDescendantMesh(node));

    if (isPlaceholder) {
      const note =
        info.note ||
        '无鼻托辅助承重系统将在第二阶段实现，当前已预留 ForeheadSupport、EarSupport、HeadStrap 三个模块及其装配位置。';
      const children = node.children
        .filter((child) => child.userData.component)
        .map((child) => `<span class="placeholder-chip">${escapeHtml(child.userData.component.id)}</span>`)
        .join('');
      this.inspectorContainer.innerHTML = `
        <div class="inspector-head">
          <div class="inspector-title">
            <span class="inspector-icon is-placeholder">${icon(info.icon, 17)}</span>
            <div>
              <div class="inspector-name">${escapeHtml(info.id)}</div>
              <div class="inspector-cn">${escapeHtml(info.cn)} · 第二阶段</div>
            </div>
          </div>
        </div>
        <div class="placeholder-card">
          <div class="phase-badge">${icon('clock', 13)} PHASE 02 · 接口预留</div>
          <p>${escapeHtml(note)}</p>
          ${children ? `<div class="placeholder-chips">${children}</div>` : ''}
          <div class="placeholder-foot">${icon('info', 13)} 当前版本聚焦标准眼镜；节点与层级已就绪，可直接接入后续参数化建模。</div>
        </div>
      `;
      return;
    }

    const color = info.appearance.color;
    const opacity = info.appearance.opacity;
    const typeLabel = TYPE_LABELS[info.type] || '零件';
    const typeBadge = info.type === 'root' ? 'ROOT' : info.type === 'group' ? 'GROUP' : 'PART';

    const axisFields = (prefix, values, unit) =>
      AXES.map(
        (axis, index) => `
          <label class="axis-field axis-${axis}">
            <span class="axis-tag">${axis.toUpperCase()}</span>
            <input type="number" step="0.1" data-field="${prefix}-${axis}" value="${formatNumber(values[index], 2)}" aria-label="${prefix} ${axis.toUpperCase()}">
          </label>
        `,
      ).join('');

    const positionValues = AXES.map((axis) => node.position[axis]);
    const rotationValues = AXES.map((axis) => node.rotation[axis] * RAD2DEG);

    this.inspectorContainer.innerHTML = `
      <div class="inspector-head">
        <div class="inspector-title">
          <span class="inspector-icon" style="color:${color}; background:${color}1f">${icon(info.icon, 17)}</span>
          <div>
            <div class="inspector-name">${escapeHtml(info.id)}</div>
            <div class="inspector-cn">${escapeHtml(info.cn)} · ${typeLabel}</div>
          </div>
        </div>
        <span class="type-badge">${typeBadge}</span>
      </div>

      <div class="inspector-section">
        <div class="section-label">外观 <span>APPEARANCE</span></div>
        <div class="field-row">
          <label class="field-label">颜色</label>
          <div class="color-field">
            <span class="color-chip" style="background:${color}">
              <input type="color" data-field="color" value="${color}" aria-label="颜色">
            </span>
            <input class="hex-input" type="text" data-field="hex" value="${color.toUpperCase()}" maxlength="7" spellcheck="false" aria-label="颜色十六进制值">
          </div>
        </div>
        <div class="field-row">
          <label class="field-label">透明度</label>
          <div class="opacity-field">
            <input type="range" data-field="opacity" min="0" max="1" step="0.01" value="${opacity}" aria-label="透明度">
            <span class="opacity-value" data-role="opacity-value">${Math.round(opacity * 100)}%</span>
          </div>
        </div>
      </div>

      <div class="inspector-section">
        <div class="section-head">
          <div class="section-label">位置 <span>POSITION · mm</span></div>
          <button class="btn-text" type="button" data-action="reset-transform">${icon('reset', 12)}<span>重置变换</span></button>
        </div>
        <div class="axis-grid">${axisFields('pos', positionValues)}</div>
      </div>

      <div class="inspector-section">
        <div class="section-head">
          <div class="section-label">旋转 <span>ROTATION · °</span></div>
        </div>
        <div class="axis-grid">${axisFields('rot', rotationValues)}</div>
      </div>

      <div class="inspector-hint">
        ${icon('info', 13)}
        <span>变换基于父级坐标系。手动调整会作为偏移保存，修改左侧参数重建几何时不会丢失。</span>
      </div>
    `;
  }

  bindInspectorEvents() {
    this.inspectorContainer.addEventListener('input', (event) => {
      const target = event.target;
      const field = target.dataset?.field;
      if (!this.selected || !field) return;

      if (field === 'color') {
        this.applyColor(this.selected, target.value);
      } else if (field === 'opacity') {
        this.applyOpacity(this.selected, Number.parseFloat(target.value));
      }
    });

    this.inspectorContainer.addEventListener('change', (event) => {
      const target = event.target;
      const field = target.dataset?.field;
      if (!this.selected || !field) return;

      if (field === 'hex') {
        const value = target.value.trim();
        if (/^#[0-9a-fA-F]{6}$/.test(value)) {
          this.applyColor(this.selected, value.toLowerCase());
        } else {
          target.value = this.selected.userData.component.appearance.color.toUpperCase();
        }
      } else if (field === 'opacity') {
        this.applyOpacity(this.selected, Number.parseFloat(target.value));
      } else if (field.startsWith('pos-')) {
        const axis = field.slice(4);
        const value = Number.parseFloat(target.value);
        if (Number.isFinite(value)) {
          this.selected.setOffsetPosition(axis, value);
          this.onTransformChange?.(this.selected);
          target.value = formatNumber(this.selected.position[axis], 2);
        }
      } else if (field.startsWith('rot-')) {
        const axis = field.slice(4);
        const value = Number.parseFloat(target.value);
        if (Number.isFinite(value)) {
          this.selected.setOffsetRotationDegrees(axis, value);
          this.onTransformChange?.(this.selected);
          target.value = formatNumber(this.selected.rotation[axis] * RAD2DEG, 2);
        }
      }
    });

    this.inspectorContainer.addEventListener('click', (event) => {
      const button = event.target.closest('[data-action="reset-transform"]');
      if (!button || !this.selected) return;
      this.selected.resetOffset();
      this.onTransformChange?.(this.selected);
      this.syncTransformFields();
    });
  }

  applyColor(node, color) {
    if (!/^#[0-9a-fA-F]{6}$/.test(color)) return;
    const normalized = color.toLowerCase();
    node.setAppearance({ color: normalized });

    node.traverse((child) => {
      if (child.userData.component) this.updateRowAppearance(child);
    });

    if (this.selected === node) {
      const info = node.userData.component;
      const colorInput = this.inspectorContainer.querySelector('[data-field="color"]');
      const hexInput = this.inspectorContainer.querySelector('[data-field="hex"]');
      const chip = this.inspectorContainer.querySelector('.color-chip');
      const titleIcon = this.inspectorContainer.querySelector('.inspector-icon');
      if (colorInput) colorInput.value = normalized;
      if (hexInput && document.activeElement !== hexInput) hexInput.value = normalized.toUpperCase();
      if (chip) chip.style.background = normalized;
      if (titleIcon) {
        titleIcon.style.color = normalized;
        titleIcon.style.background = `${normalized}1f`;
      }
    }
    this.onAppearanceChange?.(node, { color: normalized });
  }

  applyOpacity(node, opacity) {
    if (!Number.isFinite(opacity)) return;
    const value = Math.min(1, Math.max(0, opacity));
    node.setAppearance({ opacity: value });
    if (this.selected === node) {
      const slider = this.inspectorContainer.querySelector('[data-field="opacity"]');
      const label = this.inspectorContainer.querySelector('[data-role="opacity-value"]');
      if (slider && document.activeElement !== slider) slider.value = String(value);
      if (label) label.textContent = `${Math.round(value * 100)}%`;
    }
    this.onAppearanceChange?.(node, { opacity: value });
  }

  /** TransformControls 拖动或参数重建后，同步检查器中的数值。 */
  syncTransformFields() {
    if (!this.selected || !this.inspectorContainer) return;
    const node = this.selected;
    for (const axis of AXES) {
      const posInput = this.inspectorContainer.querySelector(`[data-field="pos-${axis}"]`);
      if (posInput && document.activeElement !== posInput) {
        posInput.value = formatNumber(node.position[axis], 2);
      }
      const rotInput = this.inspectorContainer.querySelector(`[data-field="rot-${axis}"]`);
      if (rotInput && document.activeElement !== rotInput) {
        rotInput.value = formatNumber(node.rotation[axis] * RAD2DEG, 2);
      }
    }
  }
}
