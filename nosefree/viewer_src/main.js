import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

/* =====================================================================
 * NOSEFREE interactive viewer
 * Data: gzip( uint32 jsonLen | json | quantised mesh blob ) embedded in #nosefree-data
 * ===================================================================== */

const $ = (sel) => document.querySelector(sel);
const SCHEMES = ['E'];
const VIEW_KEYS = ['iso', 'front', 'side', 'top', 'nose'];
const SUBS = {
  E: '四点支撑·颞垫＋颧骨垫',
};

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmtVal = (v) => {
  if (typeof v === 'number') {
    if (Number.isInteger(v)) return String(v);
    return String(Math.round(v * 100) / 100);
  }
  return String(v);
};

const state = {
  data: null, buf: null, binStart: 0,
  scheme: 'E', view: 'iso', explode: 0,
  showHead: true, showEnv: true, showLens: true, autoRotate: false,
  selectedPart: null, hoveredPart: null,
  panelOpen: window.innerWidth >= 1000, panelTab: 'overview',
};

let renderer, scene, camera, controls, raycaster;
let headMat, envMat;
const geoCache = new Map();
let current = null;
let anim = null;
let hoverDirty = false;
let pointerNdc = new THREE.Vector2(-9, -9);
let pointerClient = { x: 0, y: 0 };
let pointerDown = null;

/* ------------------------------ data ------------------------------ */
async function decodeData() {
  const b64 = $('#nosefree-data').textContent.trim();
  const binStr = atob(b64);
  const bytes = new Uint8Array(binStr.length);
  for (let i = 0; i < binStr.length; i++) bytes[i] = binStr.charCodeAt(i);
  const ds = new DecompressionStream('gzip');
  const stream = new Blob([bytes]).stream().pipeThrough(ds);
  const ab = await new Response(stream).arrayBuffer();
  const dv = new DataView(ab);
  const jsonLen = dv.getUint32(0, true);
  const jsonText = new TextDecoder('utf-8').decode(new Uint8Array(ab, 4, jsonLen));
  const data = JSON.parse(jsonText);
  return { data, buf: ab, binStart: 4 + jsonLen };
}

function getGeometry(meshIndex) {
  if (geoCache.has(meshIndex)) return geoCache.get(meshIndex);
  const m = state.data.meshes[meshIndex];
  const buf = state.buf;
  const q = new Uint16Array(buf, state.binStart + m.vOffset, m.vCount * 3);
  const pos = new Float32Array(m.vCount * 3);
  const [bx, by, bz] = m.bmin;
  const [sx, sy, sz] = m.span;
  for (let i = 0; i < m.vCount; i++) {
    pos[3 * i] = bx + (q[3 * i] / 65535) * sx;
    pos[3 * i + 1] = by + (q[3 * i + 1] / 65535) * sy;
    pos[3 * i + 2] = bz + (q[3 * i + 2] / 65535) * sz;
  }
  const idx = m.iType === 'u32'
    ? new Uint32Array(buf, state.binStart + m.iOffset, m.iCount)
    : new Uint16Array(buf, state.binStart + m.iOffset, m.iCount);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setIndex(new THREE.BufferAttribute(idx, 1));
  g.computeVertexNormals();
  g.computeBoundingBox();
  g.computeBoundingSphere();
  geoCache.set(meshIndex, g);
  return g;
}

/* ------------------------------ three ------------------------------ */
function initThree() {
  const canvas = $('#c');
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setClearColor(0x000000, 0);

  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(28, 1, 2, 6000);
  camera.up.set(0, 0, 1);
  camera.position.set(-190, -330, 130);

  controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.085;
  controls.screenSpacePanning = true;
  controls.minDistance = 35;
  controls.maxDistance = 1600;
  controls.rotateSpeed = 0.85;
  controls.zoomSpeed = 0.9;
  controls.panSpeed = 0.85;
  controls.autoRotateSpeed = 1.5;
  controls.addEventListener('start', () => { anim = null; });

  scene.add(new THREE.HemisphereLight(0xffffff, 0x38414e, 1.25));
  const key = new THREE.DirectionalLight(0xffffff, 2.25);
  key.position.set(-150, -260, 230);
  scene.add(key);
  const fill = new THREE.DirectionalLight(0x9fc4ff, 0.95);
  fill.position.set(230, 70, 50);
  scene.add(fill);
  const rim = new THREE.DirectionalLight(0xffd2a0, 0.75);
  rim.position.set(50, 230, 150);
  scene.add(rim);

  headMat = new THREE.MeshStandardMaterial({
    color: 0xe3ddd1, roughness: 1, metalness: 0, transparent: true, opacity: 0.165,
    depthWrite: false, side: THREE.DoubleSide,
  });
  envMat = new THREE.MeshStandardMaterial({
    color: 0xe8483a, emissive: 0x4a0d08, roughness: 0.85, metalness: 0,
    transparent: true, opacity: 0.30, depthWrite: false, side: THREE.DoubleSide,
  });

  raycaster = new THREE.Raycaster();
  bindCanvasEvents(canvas);
  const ro = new ResizeObserver(() => updateLayout());
  ro.observe($('#stage'));
  updateLayout();
}

function updateLayout() {
  const stage = $('#stage');
  const w = Math.max(1, stage.clientWidth);
  const h = Math.max(1, stage.clientHeight);
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  let shift = 0;
  const panel = $('#panel');
  if (state.panelOpen && w >= 960) shift = panel.offsetWidth + 12;
  if (shift > 0) camera.setViewOffset(w, h, shift / 2, 0, w, h);
  else camera.clearViewOffset();
  camera.updateProjectionMatrix();
  state.effAspect = Math.max(0.25, (w - shift) / h);
  document.documentElement.style.setProperty('--shift', `${shift}px`);
}

function makePartMaterial(p) {
  const isLens = p.role === 'lens' || p.id.startsWith('LENS');
  const col = new THREE.Color().setRGB(p.color[0], p.color[1], p.color[2], THREE.SRGBColorSpace);
  if (isLens) {
    return new THREE.MeshStandardMaterial({
      color: col, roughness: 0.12, metalness: 0, transparent: true, opacity: 0.36,
      depthWrite: false, side: THREE.DoubleSide, flatShading: true, emissive: new THREE.Color(0x0c1d28),
    });
  }
  return new THREE.MeshStandardMaterial({
    color: col, roughness: 0.6, metalness: 0.1, flatShading: true,
    side: THREE.FrontSide, emissive: new THREE.Color(0x000000),
  });
}

function buildScheme(scheme) {
  if (current) {
    scene.remove(current.group);
    current.parts.forEach((p) => p.mesh.material.dispose());
  }
  const info = state.data.schemes[scheme];
  const group = new THREE.Group();
  const partsGroup = new THREE.Group();
  const parts = [];

  const head = new THREE.Mesh(getGeometry(state.data.head_mesh), headMat);
  head.renderOrder = 1;
  group.add(head);
  const env = new THREE.Mesh(getGeometry(state.data.envelope_mesh), envMat);
  env.renderOrder = 2;
  group.add(env);
  group.add(partsGroup);

  for (const p of info.parts) {
    const isLens = p.role === 'lens' || p.id.startsWith('LENS');
    const mat = makePartMaterial(p);
    const mesh = new THREE.Mesh(getGeometry(p.mesh), mat);
    mesh.renderOrder = isLens ? 3 : 0;
    mesh.userData.part = p;
    mesh.userData.baseEmissive = mat.emissive.getHex();
    const bb = p.bbox;
    const cx = (bb.x[0] + bb.x[1]) / 2;
    const cy = (bb.y[0] + bb.y[1]) / 2;
    const cz = (bb.z[0] + bb.z[1]) / 2;
    const dir = new THREE.Vector3(cx, cy, cz - 4);
    if (dir.length() < 1e-3) dir.set(0, 0, 1);
    dir.normalize();
    mesh.userData.explodeDir = dir;
    mesh.userData.isLens = isLens;
    partsGroup.add(mesh);
    parts.push({ meta: p, mesh, isLens });
  }
  scene.add(group);
  current = { group, partsGroup, parts, head, env, info };
  state.selectedPart = null;
  state.hoveredPart = null;
  hideTooltip();
  applyExplode();
  updateVisibility();
  refreshHighlight();
}

/* ------------------------------ views ------------------------------ */
function viewParams(scheme, view) {
  const aspect = Math.max(0.25, state.effAspect || camera.aspect || 1.6);
  const k = 0.4987 * aspect; // visible width per unit distance (fov 28 deg)
  const fit = (wNeed, base) => Math.max(base, wNeed / k);
  const V = {
    iso: { target: [0, 20, 2], dir: [-0.62, -0.74, 0.26], dist: fit(200, 350) },
    front: { target: [0, 0, 1], dir: [0, -1, 0], dist: fit(198, 238) },
    side: { target: [0, 26, 4], dir: [1, 0.04, 0.10], dist: fit(222, 380) },
    top: { target: [0, 28, 0], dir: [0, -0.22, 1], dist: fit(220, 360) },
    nose: { target: [0, -3, -2], dir: [-0.40, -0.90, 0.06], dist: fit(122, 152) },
  };
  const v = V[view] || V.iso;
  const target = new THREE.Vector3(v.target[0], v.target[1], v.target[2]);
  const pos = target.clone().add(new THREE.Vector3(v.dir[0], v.dir[1], v.dir[2]).normalize().multiplyScalar(v.dist));
  return { pos, target };
}

function setView(view, instant = false) {
  state.view = view;
  const { pos, target } = viewParams(state.scheme, view);
  if (instant) {
    camera.position.copy(pos);
    controls.target.copy(target);
    controls.update();
  } else {
    anim = {
      t: 0, dur: 0.42,
      p0: camera.position.clone(), p1: pos,
      t0: controls.target.clone(), t1: target,
    };
  }
  document.querySelectorAll('#viewBtns .tb-btn').forEach((b) => b.classList.toggle('active', b.dataset.view === view));
  updateHash();
}

/* ------------------------------ visibility / explode / highlight ------------------------------ */
function applyExplode() {
  if (!current) return;
  // spread parts radially, then slightly shrink the assembly so every part stays in frame
  const k = state.explode * 46;
  current.partsGroup.scale.setScalar(1 - 0.42 * state.explode);
  for (const p of current.parts) {
    p.mesh.position.copy(p.mesh.userData.explodeDir).multiplyScalar(k);
  }
}

function updateVisibility() {
  if (!current) return;
  current.head.visible = state.showHead;
  current.env.visible = state.showEnv;
  for (const p of current.parts) {
    if (p.isLens) p.mesh.visible = state.showLens;
  }
  $('#tgHead').classList.toggle('on', state.showHead);
  $('#tgEnv').classList.toggle('on', state.showEnv);
  $('#tgLens').classList.toggle('on', state.showLens);
  $('#tgRotate').classList.toggle('on', state.autoRotate);
}

function refreshHighlight() {
  if (!current) return;
  for (const p of current.parts) {
    const mat = p.mesh.material;
    const base = p.mesh.userData.baseEmissive;
    if (state.selectedPart === p.meta.id) mat.emissive.setHex(p.isLens ? 0x6a5a2a : 0x8a5518);
    else if (state.hoveredPart === p.meta.id) mat.emissive.setHex(p.isLens ? 0x3a4a5a : 0x4a3012);
    else mat.emissive.setHex(base);
  }
}

/* ------------------------------ pointer / hover / select ------------------------------ */
function bindCanvasEvents(canvas) {
  canvas.addEventListener('pointermove', (e) => {
    const rect = canvas.getBoundingClientRect();
    pointerNdc.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    pointerNdc.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    pointerClient.x = e.clientX;
    pointerClient.y = e.clientY;
    hoverDirty = true;
  });
  canvas.addEventListener('pointerleave', () => {
    hoverDirty = false;
    if (state.hoveredPart) { state.hoveredPart = null; refreshHighlight(); }
    hideTooltip();
  });
  canvas.addEventListener('pointerdown', (e) => {
    pointerDown = { x: e.clientX, y: e.clientY, t: performance.now() };
  });
  canvas.addEventListener('pointerup', (e) => {
    if (!pointerDown) return;
    const moved = Math.hypot(e.clientX - pointerDown.x, e.clientY - pointerDown.y);
    const dt = performance.now() - pointerDown.t;
    pointerDown = null;
    if (moved > 5 || dt > 500) return;
    // click: select part under cursor or clear
    const rect = canvas.getBoundingClientRect();
    pointerNdc.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    pointerNdc.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    const hit = pickPart();
    if (hit) selectPart(hit.userData.part.id, { reveal: true });
    else selectPart(null);
  });
}

function pickPart() {
  if (!current) return null;
  raycaster.setFromCamera(pointerNdc, camera);
  const meshes = current.parts.filter((p) => p.mesh.visible).map((p) => p.mesh);
  const hits = raycaster.intersectObjects(meshes, false);
  return hits.length ? hits[0].object : null;
}

function doHover() {
  hoverDirty = false;
  if (!current || anim) return;
  const hit = pickPart();
  const id = hit ? hit.userData.part.id : null;
  if (id !== state.hoveredPart) {
    state.hoveredPart = id;
    refreshHighlight();
  }
  if (hit) {
    const meta = hit.userData.part;
    const stage = $('#stage').getBoundingClientRect();
    const tip = $('#tooltip');
    tip.innerHTML = `<b>${esc(meta.name_cn)}</b><small>${esc(meta.id)} · ${esc(meta.material_label)}</small>`;
    const x = Math.max(8, Math.min(pointerClient.x - stage.left + 14, stage.width - tip.offsetWidth - 8));
    const y = Math.max(8, Math.min(pointerClient.y - stage.top + 16, stage.height - tip.offsetHeight - 8));
    tip.style.left = `${x}px`;
    tip.style.top = `${y}px`;
    tip.style.opacity = '1';
    $('#c').style.cursor = 'pointer';
  } else {
    hideTooltip();
    $('#c').style.cursor = '';
  }
}

function hideTooltip() {
  const tip = $('#tooltip');
  if (tip) tip.style.opacity = '0';
}

function selectPart(id, opts = {}) {
  state.selectedPart = id;
  refreshHighlight();
  if (opts.reveal && id) {
    if (!state.panelOpen) setPanel(true);
    if (state.panelTab !== 'parts') { state.panelTab = 'parts'; renderTabContent(); }
    const row = document.querySelector(`.prow[data-id="${CSS.escape(id)}"]`);
    if (row) {
      row.scrollIntoView({ block: 'center', behavior: 'smooth' });
    }
  }
  document.querySelectorAll('.prow').forEach((r) => r.classList.toggle('sel', r.dataset.id === state.selectedPart));
}

/* ------------------------------ scheme switching ------------------------------ */
function switchScheme(scheme, opts = {}) {
  if (!state.data.schemes[scheme]) return;
  state.scheme = scheme;
  state.explode = 0;
  $('#explode').value = '0';
  $('#explodeVal').textContent = '0%';
  buildScheme(scheme);
  updateTabs();
  setView(state.view, true);
  renderPanel();
  if (opts.tab) { state.panelTab = opts.tab; renderTabContent(); }
  updateHash();
}

function updateHash() {
  try {
    const suffix = state.view && state.view !== 'iso' ? `,${state.view}` : '';
    history.replaceState(null, '', `#${state.scheme}${suffix}`);
  } catch (e) { /* file:// in some browsers */ }
}

/* ------------------------------ UI: tabs / toolbar / panel ------------------------------ */
function buildTabs() {
  const nav = $('#tabs');
  if (!nav) return;
  if (SCHEMES.length < 2) { nav.style.display = 'none'; return; }
  nav.innerHTML = SCHEMES.map((s, i) => {
    const info = state.data.schemes[s];
    return `<button class="tab" data-scheme="${s}" title="快捷键 ${i + 1}">
      <span class="badge">${s}</span>
      <span><span class="t-name">${esc(info.title_cn)}</span><br><span class="t-sub">${info.parts.length} 件 · ${esc(SUBS[s] || '')}</span></span>
    </button>`;
  }).join('');
  nav.querySelectorAll('.tab').forEach((btn) => btn.addEventListener('click', () => switchScheme(btn.dataset.scheme)));
}

function updateTabs() {
  document.querySelectorAll('#tabs .tab').forEach((b) => b.classList.toggle('active', b.dataset.scheme === state.scheme));
}

function setPanel(open) {
  state.panelOpen = open;
  $('#panel').classList.toggle('open', open);
  $('#panelToggle').classList.toggle('on', open);
  if (renderer) {
    updateLayout();
    if (current && state.data) setView(state.view, true);
  }
}

function renderPanel() {
  const info = state.data.schemes[state.scheme];
  if (!info) return;
  $('#pTag').textContent = `方案 ${info.scheme}`;
  $('#pTitle').textContent = info.title_cn;
  $('#pModel').textContent = info.model_name;
  $('#pPartCount').textContent = `(${info.parts.length})`;
  renderTabContent();
}

function renderTabContent() {
  const info = state.data.schemes[state.scheme];
  if (!info) return;
  const body = $('#panelBody');
  let html = '';
  if (state.panelTab === 'overview') html = tabOverview(info);
  else if (state.panelTab === 'parts') html = tabParts(info);
  else if (state.panelTab === 'params') html = tabParams(info);
  else if (state.panelTab === 'relations') html = tabRelations(info);
  else if (state.panelTab === 'checks') html = tabChecks(info);
  body.innerHTML = html;
  body.scrollTop = 0;
  document.querySelectorAll('#panelTabs button').forEach((b) => b.classList.toggle('active', b.dataset.tab === state.panelTab));
  if (state.panelTab === 'parts') {
    body.querySelectorAll('.prow').forEach((row) => {
      row.addEventListener('click', () => selectPart(row.dataset.id === state.selectedPart ? null : row.dataset.id));
    });
    const sel = body.querySelector('.prow.sel');
    if (sel) sel.scrollIntoView({ block: 'center' });
  }
}

function tabOverview(info) {
  const v = info.validation || {};
  const okCount = (v.checks || []).filter((c) => c.ok).length;
  const total = (v.checks || []).length;
  const pads = v.pad_contacts || [];
  const padHtml = pads.length
    ? `<div class="note"><b>软垫贴合（对真实头部网格）：</b><br>${pads.map((p) => `${esc(p.part)}：最小 ${p.min_head_distance_mm.toFixed(2)} mm，5% 分位 ${p.p05_head_distance_mm.toFixed(2)} mm`).join('<br>')}</div>`
    : `<div class="note"><b>接触件：</b>未记录皮肤接触软垫。</div>`;
  const excl = v.nose_excluded_parts || [];
  const exclHtml = excl.length
    ? `<div class="note"><b>鼻区间隙统计说明：</b>${excl.map(esc).join('、')} 按设计贴于颧骨上缘（位于鼻部禁入包络之外），不计入鼻区最小间隙；其与头部的贴合见上，禁入包络零干涉另行校验。</div>`
    : '';
  const f = info.files;
  return `
    <div class="stats">
      <div class="stat"><div class="v">${info.parts.length}<small>件</small></div><div class="k">独立零件（均为有效单一实体）</div></div>
      <div class="stat ok"><div class="v">${v.nose_actual_mm != null ? v.nose_actual_mm.toFixed(2) : '—'}<small>mm</small></div><div class="k">鼻区实际最小间隙（要求 ≥ ${v.nose_required_mm != null ? v.nose_required_mm : 4} mm）</div></div>
      <div class="stat"><div class="v">${v.vertex_distance_mm != null ? v.vertex_distance_mm.toFixed(1) : '—'}<small>mm</small></div><div class="k">顶点距离（前倾 ${v.tilt_deg != null ? v.tilt_deg : '—'}°）</div></div>
      <div class="stat ${v.all_ok ? 'ok' : ''}"><div class="v">${okCount}/${total}</div><div class="k">校验项通过${v.all_ok ? ' · 全部通过' : ''}</div></div>
    </div>
    <h3 class="sec">设计要点</h3>
    <ul class="feat">${info.features.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>
    ${padHtml}
    ${exclHtml}
    <h3 class="sec">导出文件</h3>
    <div class="filelist">
      <div><b>装配 STEP</b><span>${esc(f.assembly_step)}</span></div>
      <div><b>仅眼镜 STL</b><span>${esc(f.assembly_stl)}</span></div>
      <div><b>零件目录</b><span>${esc(f.parts_dir)}（每件 STEP + STL）</span></div>
      <div><b>打印 STL</b><span>${esc(f.print_dir)}（居中，可直接切片）</span></div>
      <div><b>预览图</b><span>${esc(f.preview_png)}</span></div>
      <div><b>BOM</b><span>${esc(f.bom_csv)}</span></div>
      <div><b>参数文件</b><span>${esc(f.params_json)}</span></div>
    </div>
    <div class="note">改参数：编辑 <code class="mono-inline">${esc(f.params_json)}</code> 的 <code class="mono-inline">parameters</code> 字段，然后在 <code class="mono-inline">nosefree/</code> 下运行 <code class="mono-inline">python3 -m nosefree.generate</code>，再运行 <code class="mono-inline">python3 -m nosefree.build_viewer</code> 重建本页。</div>
  `;
}

function tabParts(info) {
  const rows = info.parts.map((p) => {
    const hex = '#' + p.color.map((c) => Math.round(c * 255).toString(16).padStart(2, '0')).join('');
    const sel = state.selectedPart === p.id ? ' sel' : '';
    return `<div class="prow${sel}" data-id="${esc(p.id)}">
      <span class="dot" style="background:${hex};${p.role === 'lens' ? 'opacity:.65' : ''}"></span>
      <div>
        <div><span class="pn">${esc(p.name_cn)}</span><span class="pi">${esc(p.id)}</span></div>
        <div class="pm">${esc(p.group)} · ${esc(p.material_label)} · ${Math.round(p.volume_mm3)} mm³</div>
        <div class="pnote">${esc(p.note)}</div>
      </div>
    </div>`;
  }).join('');
  return `<div class="note" style="margin-top:0">点击列表或 3D 中的零件可高亮；拖动底部“分解”滑块可查看独立零件装配关系。</div><div class="plist" style="margin-top:8px">${rows}</div>`;
}

function paramTable(rows) {
  return `<table class="ptable"><thead><tr><th>参数 / 键</th><th>当前</th><th>范围</th></tr></thead><tbody>${
    rows.map((r) => `<tr>
      <td><div class="lbl">${esc(r.label)}</div><div class="k">${esc(r.key)}</div></td>
      <td class="v">${fmtVal(r.value)}</td>
      <td class="r">${fmtVal(r.min)} ~ ${fmtVal(r.max)} ${esc(r.unit)}</td>
    </tr>`).join('')
  }</tbody></table>`;
}

function tabParams(info) {
  return `
    <div class="note" style="margin-top:0">以下为当前生成所用的参数值。修改 <code class="mono-inline">${esc(info.files.params_json)}</code> 后重新运行 <code class="mono-inline">python3 -m nosefree.generate</code> 即可重建几何并重新校验。</div>
    <h3 class="sec">方案专属参数（${info.params.length} 项）</h3>
    ${paramTable(info.params)}
    <h3 class="sec">统一基准参数（${info.common_params.length} 项）</h3>
    ${paramTable(info.common_params)}
  `;
}

function tabRelations(info) {
  const cards = info.relations.map((r) => {
    const cls = r.type === 'contact' ? ' contact' : (r.type === 'fixed' ? ' fixed' : '');
    return `<div class="rel">
      <div class="rt"><span class="rn">${esc(r.a)}</span><span class="arrow">↔</span><span class="rn">${esc(r.b)}</span><span class="chip${cls}">${esc(r.type_cn)}</span>${r.range ? `<span class="rr">${esc(r.range)}</span>` : ''}</div>
      <div class="rd">${esc(r.note)}</div>
    </div>`;
  }).join('');
  return `<div class="note" style="margin-top:0">装配关系共 ${info.relations.length} 条。<br>左键拖动旋转，滚轮缩放，右键平移；点击零件可定位到“零件”页。</div><div style="margin-top:8px">${cards}</div>`;
}

function tabChecks(info) {
  const v = info.validation || {};
  if (!v.checks) return '<div class="note">尚无校验数据，请先运行 python3 -m nosefree.validation。</div>';
  const checks = v.checks.map((c) => `<div class="chk"><span class="ic ${c.ok ? 'ok' : 'bad'}">${c.ok ? '✓' : '!'}</span><span>${esc(c.label)}</span></div>`).join('');
  const pads = (v.pad_contacts || []).map((p) => `${esc(p.part)} ${p.min_head_distance_mm.toFixed(2)} mm`).join('；') || '—';
  const variants = (v.variants || []).map((vv) => {
    const ov = Object.entries(vv.overrides || {}).map(([k, val]) => `${k}=${val}`).join(', ');
    return `<div class="kv"><span>${esc(vv.name)}${vv.nose_mm != null ? `（鼻部间隙 ${vv.nose_mm.toFixed(2)} mm）` : ''}</span><b>${vv.ok ? '通过' : '未通过'}</b></div>
      <div class="note" style="margin:4px 0 8px;font-size:10.5px">${esc(ov)}</div>`;
  }).join('');
  const ex = v.export || {};
  return `
    <h3 class="sec">9 项几何 / 装配检查</h3>
    ${checks}
    <h3 class="sec">鼻部间隙与佩戴参数</h3>
    <div class="kv"><span>鼻区实际最小间隙</span><b>${v.nose_actual_mm.toFixed(2)} mm ≥ ${v.nose_required_mm} mm</b></div>
    <div class="kv"><span>最近零件</span><b>${esc(v.nose_actual_part)}</b></div>
    ${(v.nose_excluded_parts && v.nose_excluded_parts.length) ? `<div class="kv"><span>鼻区统计排除（贴合颧骨的设计接触件）</span><b>${v.nose_excluded_parts.map(esc).join('、')}</b></div>` : ''}
    <div class="kv"><span>距 NO_CONTACT 包络最小距离</span><b>${v.envelope_min_mm.toFixed(2)} mm（${esc(v.envelope_min_part)}）</b></div>
    <div class="kv"><span>与禁入包络干涉数</span><b>${v.envelope_intersections}</b></div>
    <div class="kv"><span>顶点距离（瞳孔中心 → 镜片后表面）</span><b>${v.vertex_distance_mm.toFixed(2)} mm</b></div>
    <div class="kv"><span>前倾角 / 镜框总宽 / 中梁净距</span><b>${v.tilt_deg}° / ${v.frame_core_width_mm} / ${v.rim_gap_mm} mm</b></div>
    <div class="kv"><span>软垫对头部网格最小距离</span><b>${pads}</b></div>
    <div class="kv"><span>连通分量 / 邻接边</span><b>${v.components} / ${v.edges}</b></div>
    <div class="kv"><span>左右镜像对称</span><b>${v.symmetric ? '通过' : '未通过'}</b></div>
    <h3 class="sec">参数变体重建</h3>
    ${variants}
    <h3 class="sec">导出文件回读复核</h3>
    <div class="kv"><span>装配 STEP 实体数</span><b>${ex.solids ?? '—'} / ${ex.expected ?? '—'}${ex.names_ok ? '，名称齐全' : ''}</b></div>
    <div class="kv"><span>仅眼镜 STL 三角面</span><b>${ex.stl_tris != null ? ex.stl_tris.toLocaleString() : '—'}${ex.head_excluded ? '，不含头部' : ''}</b></div>
    <div class="kv"><span>导出复核结果</span><b>${ex.ok ? '通过' : '—'}</b></div>
  `;
}

function bindUI() {
  // panel tabs
  document.querySelectorAll('#panelTabs button').forEach((b) => {
    b.addEventListener('click', () => { state.panelTab = b.dataset.tab; renderTabContent(); });
  });
  // panel open / close
  const syncPanelBtn = () => { $('#panelToggle').classList.toggle('on', state.panelOpen); };
  $('#panelToggle').addEventListener('click', () => { setPanel(!state.panelOpen); syncPanelBtn(); });
  $('#panelClose').addEventListener('click', () => { setPanel(false); syncPanelBtn(); });
  setPanel(state.panelOpen);
  syncPanelBtn();

  // view buttons
  document.querySelectorAll('#viewBtns .tb-btn').forEach((b) => {
    b.addEventListener('click', () => setView(b.dataset.view));
  });

  // toggles
  $('#tgHead').addEventListener('click', () => { state.showHead = !state.showHead; updateVisibility(); });
  $('#tgEnv').addEventListener('click', () => { state.showEnv = !state.showEnv; updateVisibility(); });
  $('#tgLens').addEventListener('click', () => { state.showLens = !state.showLens; updateVisibility(); });
  $('#tgRotate').addEventListener('click', () => { state.autoRotate = !state.autoRotate; updateVisibility(); });

  // explode
  const ex = $('#explode');
  ex.addEventListener('input', () => {
    state.explode = Number(ex.value) / 100;
    $('#explodeVal').textContent = `${ex.value}%`;
    applyExplode();
  });

  // keyboard
  window.addEventListener('keydown', (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const tag = (e.target && e.target.tagName) || '';
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
    if (e.key === 'h' || e.key === 'H') { state.showHead = !state.showHead; updateVisibility(); }
    else if (e.key === 'e' || e.key === 'E') { state.showEnv = !state.showEnv; updateVisibility(); }
    else if (e.key === 'l' || e.key === 'L') { state.showLens = !state.showLens; updateVisibility(); }
    else if (e.key === 'r' || e.key === 'R') {
      state.explode = 0; ex.value = '0'; $('#explodeVal').textContent = '0%'; applyExplode(); setView('iso');
    }
    else if (e.key === ' ') { state.autoRotate = !state.autoRotate; updateVisibility(); e.preventDefault(); }
    else if (e.key === 'Escape') { selectPart(null); }
  });
}

/* ------------------------------ loop / boot ------------------------------ */
let lastT = performance.now();

function tick() {
  requestAnimationFrame(tick);
  const now = performance.now();
  const dt = Math.min(0.05, (now - lastT) / 1000);
  lastT = now;
  if (anim) {
    anim.t += dt / anim.dur;
    const k = Math.min(1, anim.t);
    const e = 1 - Math.pow(1 - k, 3);
    camera.position.lerpVectors(anim.p0, anim.p1, e);
    controls.target.lerpVectors(anim.t0, anim.t1, e);
    if (k >= 1) anim = null;
  }
  if (hoverDirty) doHover();
  controls.autoRotate = state.autoRotate && !anim;
  controls.update(dt);
  renderer.render(scene, camera);
}

function showFatal(err) {
  const el = $('#fatal');
  el.style.display = 'grid';
  el.innerHTML = `无法初始化三维查看器：${esc(err && err.message ? err.message : err)}<br>请使用支持 WebGL 与 DecompressionStream 的现代浏览器（Chrome / Edge / Safari 16+）。`;
  $('#loading').classList.add('hide');
}

async function boot() {
  try {
    const { data, buf, binStart } = await decodeData();
    state.data = data;
    state.buf = buf;
    state.binStart = binStart;
    initThree();
    buildTabs();
    bindUI();

    const hash = decodeURIComponent(location.hash.replace(/^#/, ''));
    const [hs, hv] = hash.split(',');
    state.scheme = 'E';
    state.view = VIEW_KEYS.includes(hv) ? hv : (VIEW_KEYS.includes(hs) ? hs : 'iso');
    updateLayout();
    switchScheme(state.scheme, { initial: true });
    // expose for debugging / automated screenshots
    window.__nosefree = {
      state, switchScheme, setView, setPanel,
      selectPart: (id) => selectPart(id, { reveal: true }),
      setExplode: (v) => { state.explode = v; $('#explode').value = String(Math.round(v * 100)); $('#explodeVal').textContent = `${Math.round(v * 100)}%`; applyExplode(); },
      toggle: (key, val) => { state[key] = val; updateVisibility(); },
      debug: () => ({ scene, camera, controls, current }),
      ready: true,
    };
    window.addEventListener('hashchange', () => {
      const [hs, hv] = decodeURIComponent(location.hash.replace(/^#/, '')).split(',');
      const v = VIEW_KEYS.includes(hv) ? hv : (VIEW_KEYS.includes(hs) ? hs : null);
      if (v && v !== state.view) setView(v);
    });
    requestAnimationFrame(() => {
      $('#loading').classList.add('hide');
    });
    tick();
  } catch (err) {
    console.error(err);
    showFatal(err);
  }
}

boot();
