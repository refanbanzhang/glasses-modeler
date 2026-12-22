import * as THREE from 'three';
import './style.css';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { OutlinePass } from 'three/addons/postprocessing/OutlinePass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

import { DEFAULT_PARAMETERS } from './config/parameters.js';
import { createBaseMaterials } from './utils/materials.js';
import { Glasses } from './components/glasses/Glasses.js';
import { HeadModel } from './components/head/HeadModel.js';
import { CameraControls } from './controls/CameraControls.js';
import { TransformControls } from './controls/TransformControls.js';
import { ParameterPanel } from './panels/ParameterPanel.js';
import { ComponentPanel } from './panels/ComponentPanel.js';
import { exportGLB } from './exporters/GLTFExporter.js';
import { exportSTL } from './exporters/STLExporter.js';
import { downloadBlob, previewExport } from './exporters/exportUtils.js';
import { icon } from './ui/icons.js';

const $ = (id) => document.getElementById(id);

function hydrateIcons(root = document) {
  root.querySelectorAll('[data-icon]').forEach((element) => {
    element.innerHTML = icon(element.dataset.icon, Number(element.dataset.iconSize) || 16);
  });
}

function formatShort(value) {
  return Number(value.toFixed(1)).toString();
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

hydrateIcons();

const viewportEl = $('viewport');
const canvasHost = $('canvas-host');

// -----------------------------------------------------------------------------
// 渲染器与场景
// -----------------------------------------------------------------------------
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
} catch (error) {
  console.error(error);
  canvasHost.innerHTML = `
    <div class="webgl-fallback">
      <strong>无法初始化 WebGL</strong>
      <span>请使用支持 WebGL 2 的现代浏览器（Chrome / Edge / Safari / Firefox），并确认已开启硬件加速。</span>
    </div>
  `;
  $('loading')?.remove();
  throw error;
}

let width = viewportEl.clientWidth;
let height = viewportEl.clientHeight;

renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.setSize(width, height);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.domElement.setAttribute('aria-label', '三维眼镜模型视图');
canvasHost.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color('#e8edf3');

// 影棚环境贴图，提供真实的 PBR 反射
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.035).texture;
scene.environmentIntensity = 0.74;
pmrem.dispose();

// 灯光
const hemiLight = new THREE.HemisphereLight(0xffffff, 0x9aa8ba, 0.32);
scene.add(hemiLight);

const keyLight = new THREE.DirectionalLight(0xfff1e2, 1.65);
keyLight.position.set(55, 230, 115);
keyLight.target.position.set(0, -5, -50);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(2048, 2048);
keyLight.shadow.camera.left = -125;
keyLight.shadow.camera.right = 125;
keyLight.shadow.camera.top = 125;
keyLight.shadow.camera.bottom = -125;
keyLight.shadow.camera.near = 20;
keyLight.shadow.camera.far = 560;
keyLight.shadow.camera.updateProjectionMatrix();
keyLight.shadow.bias = -0.0006;
keyLight.shadow.normalBias = 0.12;
scene.add(keyLight, keyLight.target);

const fillLight = new THREE.DirectionalLight(0xdfeaff, 0.45);
fillLight.position.set(-150, 60, 120);
scene.add(fillLight);

const rimLight = new THREE.DirectionalLight(0xffffff, 0.85);
rimLight.position.set(20, 90, -190);
scene.add(rimLight);

// 正/侧/俯视使用极小视场角，需要更远的远裁剪面
const camera = new THREE.PerspectiveCamera(30, width / height, 2, 8000);

// -----------------------------------------------------------------------------
// 眼镜模型与参数
// -----------------------------------------------------------------------------
const params = { ...DEFAULT_PARAMETERS };
const baseMaterials = createBaseMaterials();
const glasses = new Glasses(baseMaterials, params);
scene.add(glasses);

// 头部佩戴模型：独立于眼镜零件树，不参与导出
const head = new HeadModel(params);
scene.add(head);
let headVisible = true;

function headGroundY() {
  return head.loaded ? head.bottom - 0.05 : -37;
}

// -----------------------------------------------------------------------------
// 相机控制
// -----------------------------------------------------------------------------
const viewButtons = Array.from(document.querySelectorAll('.view-btn'));
function setActiveView(name) {
  for (const button of viewButtons) {
    button.classList.toggle('is-active', button.dataset.view === name);
  }
}

const cameraControls = new CameraControls(camera, renderer.domElement, scene, {
  onPresetChange: (name) => setActiveView(name),
});
cameraControls.setBoundsProvider(() => {
  const box = glasses.computeVisibleBounds();
  if (head.visible) box.union(head.computeBounds());
  return box;
});
cameraControls.setGroundY(headGroundY());
cameraControls.setView('perspective', { animate: false });

// -----------------------------------------------------------------------------
// 后期合成与选中描边
// -----------------------------------------------------------------------------
const renderTarget = new THREE.WebGLRenderTarget(width, height, {
  type: THREE.HalfFloatType,
  samples: 4,
});
const composer = new EffectComposer(renderer, renderTarget);
composer.setPixelRatio(renderer.getPixelRatio());
composer.setSize(width, height);

const renderPass = new RenderPass(scene, camera);
const outlinePass = new OutlinePass(new THREE.Vector2(width, height), scene, camera);
outlinePass.edgeStrength = 4.2;
outlinePass.edgeGlow = 0.36;
outlinePass.edgeThickness = 1.25;
outlinePass.pulsePeriod = 0;
outlinePass.visibleEdgeColor.set('#ff7a3d');
outlinePass.hiddenEdgeColor.set('#ff7a3d');

const outputPass = new OutputPass();
composer.addPass(renderPass);
composer.addPass(outlinePass);
composer.addPass(outputPass);

// -----------------------------------------------------------------------------
// 选中状态、TransformControls 与零件面板
// -----------------------------------------------------------------------------
let selectedNode = null;
let componentPanel = null;
let gizmoMode = 'translate';

const selectionPill = $('selection-pill');
const selectionPillText = $('selection-pill-text');
const btnMove = $('btn-move');
const btnRotate = $('btn-rotate');

const gizmo = new TransformControls(camera, renderer.domElement, scene, cameraControls.orbit, {
  onObjectChange: () => {
    componentPanel?.syncTransformFields();
  },
});
gizmo.setMode(gizmoMode);

function nodeHasGeometry(node) {
  return Boolean(node) && glasses.collectMeshes(node).length > 0;
}

function isPlaceholderNode(node) {
  const info = node?.userData.component;
  if (!info) return false;
  return info.type === 'placeholder' || (info.phase === 2 && !nodeHasGeometry(node));
}

function updateSelectionPill() {
  if (!selectedNode) {
    selectionPill.hidden = true;
    return;
  }
  const info = selectedNode.userData.component;
  const visible = selectedNode.isEffectivelyVisible(glasses);
  selectionPill.hidden = false;
  selectionPill.classList.toggle('is-off', !visible);
  selectionPillText.innerHTML = `
    <span class="pill-state">${visible ? '已选中' : '已隐藏'}</span>
    <strong>${info.id}</strong>
    <em>${info.cn}</em>
  `;
}

function refreshSelectionVisuals() {
  const canShow =
    Boolean(selectedNode) &&
    selectedNode.isEffectivelyVisible(glasses) &&
    nodeHasGeometry(selectedNode) &&
    !isPlaceholderNode(selectedNode);

  outlinePass.selectedObjects = canShow ? [selectedNode] : [];
  if (canShow) {
    gizmo.attach(selectedNode);
    gizmo.setMode(gizmoMode);
  } else {
    gizmo.attach(null);
  }
  btnMove.disabled = !canShow;
  btnRotate.disabled = !canShow;
  updateSelectionPill();
}

function selectNode(node) {
  selectedNode = node || null;
  componentPanel?.select(selectedNode);
  refreshSelectionVisuals();
}

componentPanel = new ComponentPanel({
  treeContainer: $('component-tree'),
  inspectorContainer: $('inspector'),
  countContainer: $('component-count'),
  root: glasses,
  onSelect: (node) => selectNode(node),
  onVisibilityChange: () => refreshSelectionVisuals(),
});

// -----------------------------------------------------------------------------
// 左侧参数面板
// -----------------------------------------------------------------------------
function updateModelStats() {
  const stats = glasses.userData.stats;
  $('model-stats').innerHTML = `
    <span>前框宽 <b>${stats.totalWidth.toFixed(1)}</b> mm</span>
    <i></i>
    <span>镜高 <b>${stats.totalHeight.toFixed(1)}</b> mm</span>
    <i></i>
    <span>镜腿 <b>${formatShort(stats.templeLength)}</b> mm</span>
  `;
}

function handleParamChange(key, value) {
  params[key] = value;
  glasses.rebuild(params);
  head.rebuild(params);
  if (headVisible && head.loaded) cameraControls.setGroundY(headGroundY());
  updateModelStats();
  if (selectedNode) componentPanel.syncTransformFields();
}

const parameterPanel = new ParameterPanel({
  container: $('parameter-panel'),
  params,
  onChange: handleParamChange,
  onReset: () => {
    Object.assign(params, DEFAULT_PARAMETERS);
    glasses.rebuild(params);
    head.rebuild(params);
    if (headVisible && head.loaded) cameraControls.setGroundY(headGroundY());
    parameterPanel.refresh();
    updateModelStats();
    if (selectedNode) componentPanel.syncTransformFields();
    showToast('已恢复默认尺寸参数');
  },
});

updateModelStats();

// -----------------------------------------------------------------------------
// 视口工具栏
// -----------------------------------------------------------------------------
for (const button of viewButtons) {
  button.addEventListener('click', () => cameraControls.setView(button.dataset.view));
}

$('btn-center').addEventListener('click', () => cameraControls.frameVisible({ animate: true }));

$('btn-grid').addEventListener('click', (event) => {
  const button = event.currentTarget;
  const visible = cameraControls.setGridVisible(!cameraControls.gridVisible);
  button.classList.toggle('is-active', visible);
  button.setAttribute('aria-pressed', String(visible));
});

$('btn-axes').addEventListener('click', (event) => {
  const button = event.currentTarget;
  const visible = cameraControls.setAxesVisible(!cameraControls.axesVisible);
  button.classList.toggle('is-active', visible);
  button.setAttribute('aria-pressed', String(visible));
});

function setHeadVisible(visible, { frame = true } = {}) {
  headVisible = visible;
  head.visible = visible;
  cameraControls.setGroundY(visible && head.loaded ? headGroundY() : -37);
  const button = $('btn-head');
  button.classList.toggle('is-active', visible);
  button.setAttribute('aria-pressed', String(visible));
  if (frame) cameraControls.frameVisible({ animate: true });
}

// 头部 GLB 加载完成后同步地面高度并重新取景
head.ready
  .then(() => {
    if (!headVisible) return;
    cameraControls.setGroundY(headGroundY());
    cameraControls.setView('perspective', { animate: false });
  })
  .catch((error) => {
    console.error('头部模型加载失败：', error);
    showToast('头部模型加载失败', 'error');
  });

$('btn-head').addEventListener('click', () => setHeadVisible(!headVisible));

function setGizmoMode(mode) {
  gizmoMode = mode;
  gizmo.setMode(mode);
  btnMove.classList.toggle('is-active', mode === 'translate');
  btnRotate.classList.toggle('is-active', mode === 'rotate');
}

btnMove.addEventListener('click', () => setGizmoMode('translate'));
btnRotate.addEventListener('click', () => setGizmoMode('rotate'));

// -----------------------------------------------------------------------------
// 视口点击拾取
// -----------------------------------------------------------------------------
const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
let pointerDown = null;

renderer.domElement.addEventListener('pointerdown', (event) => {
  if (event.button === 0) pointerDown = { x: event.clientX, y: event.clientY };
});

renderer.domElement.addEventListener('pointercancel', () => {
  pointerDown = null;
});

renderer.domElement.addEventListener('pointerup', (event) => {
  if (event.button !== 0 || !pointerDown) return;
  const distance = Math.hypot(event.clientX - pointerDown.x, event.clientY - pointerDown.y);
  pointerDown = null;
  if (distance > 5) return;
  if (gizmo.isInteracting()) return;

  const rect = renderer.domElement.getBoundingClientRect();
  pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
  pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);

  const meshes = glasses.collectMeshes(glasses, { visibleOnly: true });
  const hits = raycaster.intersectObjects(meshes, false);
  if (hits.length === 0) {
    selectNode(null);
    return;
  }
  let node = hits[0].object;
  while (node && !node.userData.component) node = node.parent;
  selectNode(node);
});

$('selection-clear').addEventListener('click', () => selectNode(null));

// -----------------------------------------------------------------------------
// 导出弹窗
// -----------------------------------------------------------------------------
const modal = $('export-modal');
const exportSummary = $('export-summary');
const exportConfirm = $('export-confirm');
const exportConfirmLabel = $('export-confirm-label');
const scopeRadios = Array.from(modal.querySelectorAll('input[name="export-scope"]'));
const formatCards = Array.from(modal.querySelectorAll('.format-card'));

let modalOpen = false;
let exportScope = 'whole';
let exportFormat = 'glb';
let exportBusy = false;

function isSelectedExportable() {
  return (
    Boolean(selectedNode) &&
    selectedNode !== glasses &&
    nodeHasGeometry(selectedNode) &&
    !isPlaceholderNode(selectedNode)
  );
}

function currentExportWhole() {
  return exportScope === 'whole' || !selectedNode || selectedNode === glasses;
}

function renderExportSummary() {
  try {
    const whole = currentExportWhole();
    const stats = previewExport(glasses, selectedNode, { whole, visibleOnly: true });
    const { x, y, z } = stats.size;
    exportSummary.innerHTML = `
      <div class="summary-grid">
        <div class="summary-item"><span>网格零件</span><strong>${stats.meshCount} 个</strong></div>
        <div class="summary-item"><span>三角面</span><strong>${stats.triangles.toLocaleString('en-US')}</strong></div>
        <div class="summary-item"><span>包围盒尺寸</span><strong>${x.toFixed(1)} × ${y.toFixed(1)} × ${z.toFixed(1)} mm</strong></div>
      </div>
      <div class="mesh-check ${stats.allClosed ? 'is-ok' : 'is-warn'}">
        <span class="mesh-check-icon" data-icon="${stats.allClosed ? 'check' : 'info'}" data-icon-size="14"></span>
        <span>${
          stats.allClosed
            ? `网格校验通过：${stats.closedCount}/${stats.meshCount} 个零件为闭合实体，可直接用于 3D 打印。`
            : `网格校验提示：${stats.closedCount}/${stats.meshCount} 个零件为闭合实体，存在非闭合网格。`
        }</span>
      </div>
      <div class="summary-target">${
        whole
          ? '导出对象：整副眼镜（仅可见零件，保留装配坐标）'
          : `导出对象：${selectedNode.userData.component.id}（独立零件，包围盒已居中）`
      }</div>
    `;
    hydrateIcons(exportSummary);
  } catch (error) {
    exportSummary.innerHTML = `
      <div class="mesh-check is-warn">
        <span class="mesh-check-icon" data-icon="info" data-icon-size="14"></span>
        <span>${error?.message || '当前没有可导出的可见零件'}</span>
      </div>
    `;
    hydrateIcons(exportSummary);
  }
}

function updateExportModal() {
  const exportable = isSelectedExportable();
  const selectedRadio = scopeRadios.find((radio) => radio.value === 'selected');
  selectedRadio.disabled = !exportable;
  $('scope-selected-card').classList.toggle('is-disabled', !exportable);
  $('scope-selected-label').textContent = exportable
    ? `${selectedNode.userData.component.id} · ${selectedNode.userData.component.cn}`
    : '请先选择一个零件';

  if (!exportable && exportScope === 'selected') exportScope = 'whole';

  for (const radio of scopeRadios) {
    radio.checked = radio.value === exportScope;
    radio.closest('.scope-card').classList.toggle('is-selected', radio.checked);
  }
  for (const card of formatCards) {
    card.classList.toggle('is-selected', card.dataset.format === exportFormat);
  }
  exportConfirmLabel.textContent = `导出 ${exportFormat.toUpperCase()}`;
  renderExportSummary();
}

function openExportModal() {
  modalOpen = true;
  exportScope = 'whole';
  modal.classList.add('is-open');
  modal.setAttribute('aria-hidden', 'false');
  document.body.classList.add('modal-open');
  updateExportModal();
  setTimeout(() => $('export-close').focus(), 60);
}

function closeExportModal() {
  if (exportBusy) return;
  modalOpen = false;
  modal.classList.remove('is-open');
  modal.setAttribute('aria-hidden', 'true');
  document.body.classList.remove('modal-open');
  $('btn-export').focus();
}

$('btn-export').addEventListener('click', openExportModal);
$('export-close').addEventListener('click', closeExportModal);
$('export-cancel').addEventListener('click', closeExportModal);
modal.addEventListener('click', (event) => {
  if (event.target === modal) closeExportModal();
});

for (const radio of scopeRadios) {
  radio.addEventListener('change', () => {
    if (!radio.checked) return;
    exportScope = radio.value;
    updateExportModal();
  });
}

for (const card of formatCards) {
  card.addEventListener('click', () => {
    exportFormat = card.dataset.format;
    updateExportModal();
  });
}

async function handleExport() {
  if (exportBusy) return;
  exportBusy = true;
  exportConfirm.disabled = true;
  exportConfirm.classList.add('is-busy');
  const previousLabel = exportConfirmLabel.textContent;
  exportConfirmLabel.textContent = '正在导出…';

  try {
    const options = { whole: currentExportWhole(), visibleOnly: true };
    const result =
      exportFormat === 'glb'
        ? await exportGLB(glasses, selectedNode, options)
        : exportSTL(glasses, selectedNode, options);
    downloadBlob(result.blob, result.filename);
    showToast(`已导出 ${result.filename} · ${formatBytes(result.blob.size)}`);
    exportBusy = false;
    exportConfirm.disabled = false;
    exportConfirm.classList.remove('is-busy');
    exportConfirmLabel.textContent = previousLabel;
    closeExportModal();
  } catch (error) {
    console.error(error);
    showToast(`导出失败：${error?.message || '未知错误'}`, 'error');
    exportBusy = false;
    exportConfirm.disabled = false;
    exportConfirm.classList.remove('is-busy');
    exportConfirmLabel.textContent = previousLabel;
  }
}

exportConfirm.addEventListener('click', handleExport);

// -----------------------------------------------------------------------------
// Toast 提示
// -----------------------------------------------------------------------------
function showToast(message, type = 'success') {
  const root = $('toast-root');
  const toast = document.createElement('div');
  toast.className = `toast ${type === 'error' ? 'is-error' : 'is-success'}`;
  toast.innerHTML = `<span class="toast-icon" data-icon="${type === 'error' ? 'info' : 'check'}" data-icon-size="15"></span><span class="toast-text"></span>`;
  hydrateIcons(toast);
  toast.querySelector('.toast-text').textContent = message;
  root.appendChild(toast);
  requestAnimationFrame(() => toast.classList.add('is-visible'));
  setTimeout(() => {
    toast.classList.remove('is-visible');
    setTimeout(() => toast.remove(), 260);
  }, 3200);
}

// -----------------------------------------------------------------------------
// 键盘快捷键
// -----------------------------------------------------------------------------
window.addEventListener('keydown', (event) => {
  const target = event.target;
  const typing =
    target &&
    (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable);

  if (event.key === 'Escape') {
    if (modalOpen) {
      closeExportModal();
    } else if (!typing && selectedNode) {
      selectNode(null);
    }
    return;
  }
  if (typing || modalOpen) return;

  const key = event.key.toLowerCase();
  if (key === 'w' && !btnMove.disabled) setGizmoMode('translate');
  else if (key === 'e' && !btnRotate.disabled) setGizmoMode('rotate');
  else if (key === 'f') cameraControls.frameVisible({ animate: true });
  else if (['1', '2', '3', '4'].includes(key)) {
    cameraControls.setView(['front', 'side', 'top', 'perspective'][Number(key) - 1]);
  }
});

// -----------------------------------------------------------------------------
// 自适应尺寸与渲染循环
// -----------------------------------------------------------------------------
function resize() {
  width = viewportEl.clientWidth;
  height = viewportEl.clientHeight;
  if (!width || !height) return;
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
  renderer.setSize(width, height);
  composer.setSize(width, height);
}

window.addEventListener('resize', resize);
const resizeObserver = new ResizeObserver(resize);
resizeObserver.observe(viewportEl);

let firstFrame = true;

function animate(now) {
  requestAnimationFrame(animate);
  cameraControls.update(now);
  composer.render();

  if (firstFrame) {
    firstFrame = false;
    requestAnimationFrame(() => {
      const loading = $('loading');
      if (!loading) return;
      loading.classList.add('is-done');
      setTimeout(() => loading.remove(), 600);
    });
  }
}

requestAnimationFrame(animate);

// 调试与自动化测试入口
window.__glassesApp = {
  THREE,
  glasses,
  head,
  setHeadVisible,
  params,
  camera,
  scene,
  cameraControls,
  composer,
  outlinePass,
  gizmo,
  selectNode,
  exportGLB,
  exportSTL,
  previewExport,
  getSelected: () => selectedNode,
};
