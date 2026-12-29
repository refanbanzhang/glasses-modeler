import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

/* Head + glasses viewer.
 * Head data: the original GLB (assets/male-head-base-mesh.glb) embedded as
 * base64 in #head-glb-data. It is loaded as-is: its material is opaque
 * (alphaMode OPAQUE), and nothing here makes it transparent.
 * Glasses data: the one retained GLB in assets/glasses/, embedded by the build
 * as #glasses-manifest + #glasses-glb-<slug> data blocks. Selecting a
 * frame decodes/parses it once, places it on the head (see placeGlasses)
 * and caches it; switching only swaps which cached model is in the scene.
 * Accessory data: per-glasses temple-friction accessory GLBs (built by
 * accessory/build_viewer_glb.py, embedded as #accessory-glb-<slug>),
 * already placed in centred-head coordinates on that frame's temples. The
 * manifest entry also carries the fitted temple transform so the raw model
 * stays straight in plan view and bends downward behind the ears exactly as
 * the accessory placement calculation assumes. The accessory matching the
 * selected frame is shown with it (key A).
 */

const $ = (sel) => document.querySelector(sel);

const state = {
  view: 'iso',
  autoRotate: false,
  ready: false,
  glasses: null,
  accessory: true,
  accessoryVariant: 'lowcost',
  accessoryTravelMm: 1.0,
  accessoryTravelTouched: false,
  frameScale: 1.0,
  glassesOffsetMm: { x: 0, y: 0, z: 0 },
  accessorySlideMm: 0,
  accessorySolo: false,
  accessorySoloSide: 'R',
  accessoryExplode: false,
  accessorySoloPrevAccessory: true,
};

let renderer;
let scene;
let camera;
let controls;
let modelBox = null;
let headSize = null;
let headCenter = null;
let headModel = null;
let anim = null;
let lastT = performance.now();

let glassesManifest = [];
try {
  glassesManifest = JSON.parse(($('#glasses-manifest') || {}).textContent || '[]');
} catch (e) {
  console.error('glasses manifest parse failed', e);
}
const glassesCache = new Map();
const glassesButtons = new Map();
let currentGlassesObj = null;
let glassesSwitchToken = 0;
const accessoryCache = new Map();
let currentAccessoryObj = null;
let partLabelEls = null;

const ACCESSORY_VARIANTS = {
  v5: {
    id: 'v5',
    fixed: false,
    glbIdPrefix: 'accessory-glb-',
    accessoryGlbDir: 'accessory/out/accessory_per_glasses/',
    brandSoloHtml: '支撑配件 3D <span>可调自适版</span>',
    soloPanelTitleHtml: '颞侧可调自适支撑配件 <span>双 O 圈抱紧镜腿</span>',
    soloSub: 'accessory/out/Assembly_Pair.step + 5 个自制件 + 4 个标准 O 形圈 · 0–2.5 mm 可调预紧',
    note: '可调自适版：双 O 形圈抱紧镜腿（厚 1.5–4.5 / 高 3.5–6.5 mm），顶部手拧轮 0–2.5 mm 连续预紧',
    legend: [
      { label: '夹体 Carrier', color: '#1c1c1e' },
      { label: '滑移垫座', color: '#ece9e2' },
      { label: '硅胶垫', color: '#f8f5ef' },
      { label: '保持夹', color: '#4a4a4e' },
      { label: '手拧转轮', color: '#222224' },
      { label: '硅胶 O 形圈 ×4', color: '#3a3a3c' },
      { label: 'M3 热熔螺母*', color: '#9a9a9c' },
    ],
    partLabels: [
      { key: 'Carrier', label: '夹体 Carrier（鞍座＋顶桥＋轴承塔）', color: '#1c1c1e', offset: [20, 86] },
      { key: 'PadCarriage', label: '滑移垫座 PadCarriage', color: '#ece9e2', offset: [-14, -78] },
      { key: 'SiliconePad', label: '硅胶垫 SiliconePad', color: '#f8f5ef', offset: [-30, 72] },
      { key: 'RetainingClip', label: '保持夹 RetainingClip', color: '#4a4a4e', offset: [52, -64] },
      { key: 'ThumbScrew', label: '手拧转轮 ThumbScrew', color: '#222224', offset: [94, -22] },
      { key: 'CarrierBand1', label: '硅胶 O 形圈 ×2（每侧，标准件）', color: '#3a3a3c', offset: [46, 34] },
    ],
    foot: '“拆解查看”把硅胶垫、滑移垫座、双 O 形圈、夹体、保持夹与手拧转轮沿装配方向拉开（左右成对时标注右件）。夹体由内侧鞍座＋顶桥＋抬高轴承塔组成：两道标准硅胶 O 形圈穿过鞍座竖向隧道绕镜腿抱紧，靠弹性适配不同镜腿粗细，不再用固定尺寸的 C 形卡口；鞍座内侧平面直接把垫座反力传给镜腿。*M3×4 黄铜热熔螺母与硅胶 O 形圈为采购标准件，螺母在 3D 中未建模。',
  },
  lowcost: {
    id: 'lowcost',
    fixed: true,
    glbIdPrefix: 'accessory-lowcost-glb-',
    accessoryGlbDir: 'accessory/out_lowcost/accessory_per_glasses/',
    brandSoloHtml: '支撑配件 3D <span>紧凑 O 圈版</span>',
    soloPanelTitleHtml: '颞侧支撑配件 <span>紧凑 O 圈版</span>',
    soloSub: 'accessory/out_lowcost/ · 6.5 mm 通用底座 + 9×5×2 mm 平板垫 + 每侧 2 道硅胶 O 形圈',
    note: '紧凑版：6.5 mm 通用底座＋2 mm 平板垫，双 O 形圈抱紧镜腿，适配不同粗细，固定 0.9 mm 预紧',
    legend: [
      { label: '通用底座 LowCostSeat ×2', color: '#1c1c1e' },
      { label: '平板硅胶垫 LowCostPad ×2', color: '#f8f5ef' },
      { label: '硅胶 O 形圈 ×4（标准件）', color: '#3a3a3c' },
    ],
    partLabels: [
      { key: 'LowCostSeat', label: '通用底座 LowCostSeat（左右翻转）', color: '#1c1c1e', offset: [20, 86] },
      { key: 'LowCostPad', label: '9×5×2 mm 平板硅胶垫 LowCostPad', color: '#f8f5ef', offset: [-14, -78] },
      { key: 'LowCostBand1', label: '硅胶 O 形圈（每侧 2 道）', color: '#3a3a3c', offset: [58, -54] },
    ],
    foot: '“拆解查看”把硅胶垫从倾斜座面拉开；底座由两道硅胶 O 形圈穿过竖向隧道抱紧镜腿，O 形圈可随镜腿粗细伸缩，左右用同一个底座和同一片垫翻面安装。整副 2 个打印底座＋2 片裁切垫＋4 个标准 O 形圈（ID 4.0×CS 1.0 mm；极细或极粗镜腿可换 ID 3.5/4.5），无螺杆、螺母、滑移垫座或保持夹；固定 0.9 mm 预紧。',
  },
};

const VIEWER_CONFIG_LIMITS = {
  frameSize: { min: 80, max: 110, step: 1, digits: 0 },
  accessoryTravel: { min: 0, max: 2.5, step: 0.05, digits: 2 },
  offsetX: { min: -15, max: 15, step: 0.5, digits: 1 },
  offsetY: { min: -15, max: 15, step: 0.5, digits: 1 },
  offsetZ: { min: -20, max: 30, step: 0.5, digits: 1 },
  accessorySlide: { min: -15, max: 50, step: 0.5, digits: 1 },
};
const ACCESSORY_VARIANT_IDS = Object.keys(ACCESSORY_VARIANTS);

function clampConfigNumber(value, range, fallback) {
  if (typeof value !== 'number' && typeof value !== 'string') return fallback;
  const num = Number(value);
  if (!Number.isFinite(num)) return fallback;
  return Math.min(range.max, Math.max(range.min, num));
}

function snapConfigNumber(value, range) {
  const snapped = Math.round(value / range.step) * range.step;
  return Number(snapped.toFixed(range.digits));
}

function normalizeViewerConfig(raw) {
  const src = raw && typeof raw === 'object' && !Array.isArray(raw) ? raw : {};
  const offsetSrc = src.glasses_offset_mm && typeof src.glasses_offset_mm === 'object'
    ? src.glasses_offset_mm : {};
  let glasses;
  if (Object.prototype.hasOwnProperty.call(src, 'glasses')) {
    if (src.glasses === null) glasses = null;
    else if (typeof src.glasses === 'string') glasses = src.glasses;
  }
  const frame = snapConfigNumber(
    clampConfigNumber(src.frame_size_percent, VIEWER_CONFIG_LIMITS.frameSize, 100),
    VIEWER_CONFIG_LIMITS.frameSize,
  );
  const travel = snapConfigNumber(
    clampConfigNumber(src.accessory_travel_mm, VIEWER_CONFIG_LIMITS.accessoryTravel, 1.0),
    VIEWER_CONFIG_LIMITS.accessoryTravel,
  );
  const variant = ACCESSORY_VARIANT_IDS.includes(src.accessory_variant)
    ? src.accessory_variant : 'lowcost';
  return {
    schema_version: 1,
    glasses,
    accessory_visible: typeof src.accessory_visible === 'boolean' ? src.accessory_visible : true,
    accessory_variant: variant,
    frame_size_percent: frame,
    accessory_travel_mm: travel,
    glasses_offset_mm: {
      x: snapConfigNumber(
        clampConfigNumber(offsetSrc.x, VIEWER_CONFIG_LIMITS.offsetX, 0),
        VIEWER_CONFIG_LIMITS.offsetX,
      ),
      y: snapConfigNumber(
        clampConfigNumber(offsetSrc.y, VIEWER_CONFIG_LIMITS.offsetY, 0),
        VIEWER_CONFIG_LIMITS.offsetY,
      ),
      z: snapConfigNumber(
        clampConfigNumber(offsetSrc.z, VIEWER_CONFIG_LIMITS.offsetZ, 0),
        VIEWER_CONFIG_LIMITS.offsetZ,
      ),
    },
    accessory_slide_mm: snapConfigNumber(
      clampConfigNumber(src.accessory_slide_mm, VIEWER_CONFIG_LIMITS.accessorySlide, 0),
      VIEWER_CONFIG_LIMITS.accessorySlide,
    ),
  };
}

function parseEmbeddedViewerConfig() {
  const el = $('#viewer-config');
  if (!el) return null;
  try {
    return JSON.parse(el.textContent || 'null');
  } catch (err) {
    console.warn('viewer config parse failed', err);
    return null;
  }
}

async function loadViewerConfig() {
  let raw = parseEmbeddedViewerConfig();
  if (location.protocol === 'http:' || location.protocol === 'https:') {
    try {
      const res = await fetch('/api/viewer-config', { cache: 'no-store' });
      if (res.ok) raw = await res.json();
    } catch (err) {
      /* Static-only server: keep using the config embedded at build time. */
    }
  }
  return normalizeViewerConfig(raw);
}

function currentViewerConfig() {
  return normalizeViewerConfig({
    schema_version: 1,
    glasses: state.glasses,
    accessory_visible: state.accessory,
    accessory_variant: state.accessoryVariant,
    frame_size_percent: state.frameScale * 100,
    accessory_travel_mm: state.accessoryTravelMm,
    glasses_offset_mm: { ...state.glassesOffsetMm },
    accessory_slide_mm: state.accessorySlideMm,
  });
}

function applyViewerConfig(raw) {
  const config = normalizeViewerConfig(raw);
  state.accessory = config.accessory_visible;
  const tgAcc = $('#tgAccessory');
  if (tgAcc) tgAcc.classList.toggle('on', state.accessory);
  setAccessoryVariantState(config.accessory_variant);
  setFrameScale(config.frame_size_percent / 100);
  state.accessoryTravelTouched = true;
  setAccessoryTravel(config.accessory_travel_mm);
  setGlassesOffset('x', config.glasses_offset_mm.x);
  setGlassesOffset('y', config.glasses_offset_mm.y);
  setGlassesOffset('z', config.glasses_offset_mm.z);
  setAccessorySlide(config.accessory_slide_mm);
  return config;
}

function setSaveConfigStatus(text, kind = '') {
  const el = $('#saveViewerConfigStatus');
  if (!el) return;
  el.textContent = text;
  el.classList.remove('ok', 'error');
  if (kind) el.classList.add(kind);
}

function downloadViewerConfig(config) {
  const text = `${JSON.stringify(normalizeViewerConfig(config), null, 2)}\n`;
  const blob = new Blob([text], { type: 'application/json;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = 'viewer.json';
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function saveViewerConfig() {
  const button = $('#saveViewerConfig');
  const config = currentViewerConfig();
  if (button) button.disabled = true;
  setSaveConfigStatus('正在保存…');
  try {
    if (location.protocol !== 'http:' && location.protocol !== 'https:') {
      downloadViewerConfig(config);
      setSaveConfigStatus('离线页面无法写入仓库，已下载 viewer.json；请用 npm start 启动后保存', 'error');
      return;
    }
    const res = await fetch('/api/viewer-config', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: `${JSON.stringify(config, null, 2)}\n`,
    });
    if (res.status === 404 || res.status === 405 || res.status === 501) {
      downloadViewerConfig(config);
      setSaveConfigStatus('当前服务不支持写入，已下载 viewer.json；请用 npm start 启动后保存', 'error');
      return;
    }
    const data = await res.json().catch(() => ({}));
    if (!res.ok || !data.ok) {
      throw new Error(data.error || `保存失败（HTTP ${res.status}）`);
    }
    if (data.config) {
      const embedded = $('#viewer-config');
      if (embedded) embedded.textContent = `\n${JSON.stringify(data.config, null, 2)}\n`;
    }
    const stamp = new Date().toLocaleTimeString('zh-CN', { hour12: false });
    setSaveConfigStatus(`已保存 ${data.file || 'params/viewer.json'} · ${stamp}`, 'ok');
  } catch (err) {
    downloadViewerConfig(config);
    setSaveConfigStatus(`${err.message || '保存失败'}；已下载 viewer.json`, 'error');
  } finally {
    if (button) button.disabled = false;
  }
}

function decodeBase64(b64) {
  const bin = atob(b64.trim());
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes.buffer;
}

function formatSize(bytes) {
  if (!bytes) return '';
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

/* Piecewise-linear temple fit table. depth is measured in mm behind the
 * front frame; value is the outward (+X on the right temple, -X on the left)
 * translation in mm. The table is baked by accessory/build_viewer_glb.py
 * from the same head/glasses placement and used there for the accessory
 * contact check, so the viewer and the report stay geometrically identical.
 */
function piecewiseAt(table, depth) {
  if (!table || table.length < 2) return 0;
  if (depth <= table[0][0]) return table[0][1];
  if (depth >= table[table.length - 1][0]) return table[table.length - 1][1];
  let lo = 0;
  let hi = table.length - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (table[mid][0] <= depth) lo = mid; else hi = mid;
  }
  const d0 = table[lo][0], v0 = table[lo][1];
  const d1 = table[hi][0], v1 = table[hi][1];
  const t = (depth - d0) / Math.max(d1 - d0, 1e-9);
  return v0 + (v1 - v0) * t;
}

function piecewiseSlopeAt(table, depth) {
  if (!table || table.length < 2) return 0;
  if (depth <= table[0][0] || depth >= table[table.length - 1][0]) return 0;
  let lo = 0;
  let hi = table.length - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (table[mid][0] <= depth) lo = mid; else hi = mid;
  }
  const d0 = table[lo][0], v0 = table[lo][1];
  const d1 = table[hi][0], v1 = table[hi][1];
  return (v1 - v0) / Math.max(d1 - d0, 1e-9);
}

function smoothstep01(t) {
  const u = Math.min(1, Math.max(0, t));
  return u * u * (3 - 2 * u);
}

/* Fit the temple mesh without any plan-view curve: after the accessory zone
 * X is translated to a constant centreline, the rear span is lowered slightly
 * so the underside rests on the ear top (supporting the frame), the raw
 * downward ear hook is delayed so it bends behind the ear, and the hook's
 * depth span is compressed so the tip ends just behind the ear instead of
 * hanging far behind it. Positions and normals are transformed back into
 * mesh-local coordinates.
 */
function isTempleMesh(o) {
  const mats = Array.isArray(o.material) ? o.material : [o.material];
  const names = [];
  for (let p = o; p; p = p.parent) names.push(p.name || '');
  return /handle/i.test(names.join(' '))
    || mats.some((m) => /handle/i.test(m.name || ''))
    || !!(o.geometry && /^Object_1$/i.test(o.geometry.name || ''));
}

function applyTempleFit(model, fit) {
  const tf = fit && fit.temple_fit;
  if (!tf || !Array.isArray(tf.x_shift) || tf.x_shift.length < 2
      || !headSize || !headCenter) return;
  const mmPerUnit = 152 / headSize.x;
  const frontZ = headCenter.z + headSize.z * 0.43 + (fit.dz || 0);
  const xShift = tf.x_shift;
  const startDepth = Number(tf.start_depth_mm) || 0;
  const rampMm = Math.max(Number(tf.ramp_mm) || 0, 1e-9);
  const delayMm = Number(tf.delay_mm) || 0;
  const hasCompress = Number.isFinite(Number(tf.hook_compress_from_mm));
  const compressFrom = hasCompress ? Number(tf.hook_compress_from_mm) : 0;
  const compressScale = Number.isFinite(Number(tf.hook_depth_scale))
    ? Number(tf.hook_depth_scale) : 1;
  const dropMm = Number(tf.ear_rest_drop_mm) || 0;
  const dropLinear = !!tf.ear_rest_linear;
  const dropStart = Number.isFinite(Number(tf.ear_rest_start_depth_mm))
    ? Number(tf.ear_rest_start_depth_mm) : startDepth;
  const dropRamp = Math.max(Number(tf.ear_rest_ramp_mm) || 0, 1e-9);
  model.updateMatrixWorld(true);
  const invWorld = new THREE.Matrix4();
  const normalMatrix = new THREE.Matrix3();
  const invNormalMatrix = new THREE.Matrix3();
  const world = new THREE.Vector3();
  const local = new THREE.Vector3();
  const nWorld = new THREE.Vector3();
  const nLocal = new THREE.Vector3();

  model.traverse((o) => {
    if (!o.isMesh) return;
    if (!isTempleMesh(o)) return;
    o.updateWorldMatrix(true, false);
    invWorld.copy(o.matrixWorld).invert();
    normalMatrix.getNormalMatrix(o.matrixWorld);
    invNormalMatrix.copy(normalMatrix).invert();
    const pos = o.geometry.attributes.position;
    const nrm = o.geometry.attributes.normal;
    for (let i = 0; i < pos.count; i++) {
      world.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld);
      const depth = (frontZ - world.z) * mmPerUnit;
      const shiftMm = piecewiseAt(xShift, depth);
      const xSlope = piecewiseSlopeAt(xShift, depth);
      const u = (depth - startDepth) / rampMm;
      const delay = smoothstep01(u) * delayMm;
      const dDelay = (u > 0 && u < 1)
        ? delayMm * 6 * u * (1 - u) / rampMm
        : 0;
      const stretched = depth + delay;
      let newDepth = stretched;
      let compFactor = 1;
      if (hasCompress && stretched > compressFrom) {
        newDepth = compressFrom + (stretched - compressFrom) * compressScale;
        compFactor = compressScale;
      }
      const ud = (depth - dropStart) / dropRamp;
      const drop = dropLinear
        ? Math.min(1, Math.max(0, ud)) * dropMm
        : smoothstep01(ud) * dropMm;
      const dDrop = (dropMm && ud > 0 && ud < 1)
        ? (dropLinear ? dropMm / dropRamp : dropMm * 6 * ud * (1 - ud) / dropRamp)
        : 0;
      const kz = (1 + dDelay) * compFactor;
      const sgn = world.x >= 0 ? 1 : -1;
      world.x += sgn * shiftMm / mmPerUnit;
      world.z -= (newDepth - depth) / mmPerUnit;
      world.y -= drop / mmPerUnit;
      local.copy(world).applyMatrix4(invWorld);
      pos.setXYZ(i, local.x, local.y, local.z);
      if (nrm) {
        nWorld.fromBufferAttribute(nrm, i).applyMatrix3(normalMatrix).normalize();
        // J has dx'/dz = -sgn*xSlope, dy'/dz = dDrop, dz'/dz = kz.
        nWorld.z = (nWorld.z + sgn * xSlope * nWorld.x - dDrop * nWorld.y) / kz;
        nWorld.normalize();
        nLocal.copy(nWorld).applyMatrix3(invNormalMatrix).normalize();
        nrm.setXYZ(i, nLocal.x, nLocal.y, nLocal.z);
      }
    }
    pos.needsUpdate = true;
    if (nrm) nrm.needsUpdate = true;
    o.geometry.computeBoundingBox();
    o.geometry.computeBoundingSphere();
  });
}

/* Frame-size adjustment.
 *
 * Scaling the front frame around the pupil height moves each hinge in X
 * (frame width) and Y (frame height). The temples and the accessory clamped
 * on them keep their shape: each temple (with its accessory) is moved as one
 * rigid body by a 3D rotation about an axis through a pivot near its ear
 * section that maps the old hinge point exactly onto the scaled hinge point.
 * The temple is never locally scaled or bent; its straight span stays
 * straight and its shape relative to the accessory never changes.
 */
function prepareFrameResize(model, meta) {
  if (!headSize || !headCenter) return;
  model.updateMatrixWorld(true);
  const eyeY = headCenter.y + headSize.y * 0.118 + (meta.dy || 0);
  const frontZ = headCenter.z + headSize.z * 0.43 + (meta.dz || 0);
  const mmPerUnit = 152 / headSize.x;
  const meshes = [];
  const pos = new THREE.Vector3();
  const nrm = new THREE.Vector3();
  const normalMat = new THREE.Matrix3();

  model.traverse((o) => {
    if (!o.isMesh) return;
    const pAttr = o.geometry.attributes.position;
    const nAttr = o.geometry.attributes.normal;
    const invWorld = new THREE.Matrix4().copy(o.matrixWorld).invert();
    const basePos = new Float32Array(pAttr.count * 3);
    const baseNrm = nAttr ? new Float32Array(nAttr.count * 3) : null;
    normalMat.getNormalMatrix(o.matrixWorld);
    for (let i = 0; i < pAttr.count; i++) {
      pos.fromBufferAttribute(pAttr, i).applyMatrix4(o.matrixWorld);
      basePos[i * 3] = pos.x; basePos[i * 3 + 1] = pos.y; basePos[i * 3 + 2] = pos.z;
      if (nAttr) {
        nrm.fromBufferAttribute(nAttr, i).applyMatrix3(normalMat).normalize();
        baseNrm[i * 3] = nrm.x; baseNrm[i * 3 + 1] = nrm.y; baseNrm[i * 3 + 2] = nrm.z;
      }
    }
    meshes.push({ mesh: o, isHandle: isTempleMesh(o), basePos, baseNrm, invWorld });
  });

  /* Hinge point of each temple: centre of its front-most cross-section. */
  const frontCut = 2 / mmPerUnit;
  const zFront = { R: -Infinity, L: -Infinity };
  for (const { isHandle, basePos } of meshes) {
    if (!isHandle) continue;
    for (let i = 0; i < basePos.length; i += 3) {
      const key = basePos[i] >= 0 ? 'R' : 'L';
      if (basePos[i + 2] > zFront[key]) zFront[key] = basePos[i + 2];
    }
  }
  const hinge = {};
  for (const key of ['R', 'L']) {
    if (!Number.isFinite(zFront[key])) continue;
    const zCut = zFront[key] - frontCut;
    const sgn = key === 'R' ? 1 : -1;
    let xMin = Infinity, xMax = -Infinity, yMin = Infinity, yMax = -Infinity;
    for (const { isHandle, basePos } of meshes) {
      if (!isHandle) continue;
      for (let i = 0; i < basePos.length; i += 3) {
        if (basePos[i] * sgn <= 0 || basePos[i + 2] < zCut) continue;
        const x = basePos[i] * mmPerUnit;
        const y = basePos[i + 1] * mmPerUnit;
        if (x < xMin) xMin = x;
        if (x > xMax) xMax = x;
        if (y < yMin) yMin = y;
        if (y > yMax) yMax = y;
      }
    }
    if (!Number.isFinite(xMin)) continue;
    hinge[key] = {
      xh: (xMin + xMax) / 2,
      yh: (yMin + yMax) / 2,
      zh: zFront[key] * mmPerUnit,
    };
  }
  /* Pivot depth: just behind the accessory ramp, at the start of the
   * straight rear span, so the ear section stays close to its fitted seat. */
  const tf = meta.fit && meta.fit.temple_fit;
  let pivotDepthMm = 100;
  if (tf && Number.isFinite(tf.start_depth_mm) && Number.isFinite(tf.ramp_mm)) {
    pivotDepthMm = tf.start_depth_mm + tf.ramp_mm;
  }
  const rig = {
    eyeYMm: eyeY * mmPerUnit,
    mmPerUnit,
    frontZ,
    zpMm: frontZ * mmPerUnit - pivotDepthMm,
    hinge,
    slideCenterX: Array.isArray(meta.fit && meta.fit.temple_slide_center_x_mm)
      ? meta.fit.temple_slide_center_x_mm : null,
    slideMountDepthMm: Number.isFinite(meta.fit && meta.fit.temple_slide_mount_depth_mm)
      ? meta.fit.temple_slide_mount_depth_mm : null,
  };
  model.userData.frameResize = { meshes, eyeY, rig, scale: 1, applied: false };
}

/* Rigid world-space transform for one temple at a given frame scale. */
function frameResizeSideTransform(rig, key, scale) {
  const h = rig.hinge[key];
  if (!h || Math.abs(scale - 1) < 1e-7) {
    return { matrix: new THREE.Matrix4(), quat: new THREE.Quaternion() };
  }
  const hx = h.xh, hy = h.yh, hz = h.zh;
  const tx = hx * scale;
  const ty = rig.eyeYMm + (hy - rig.eyeYMm) * scale;
  const tz = hz;
  const dx = tx - hx;
  const dy = ty - hy;
  const px = Math.abs(dx) > 1e-9
    ? 0.5 * (hx + tx) - (hy - 0.5 * (hy + ty)) * dy / dx
    : hx;
  const py = hy;
  const pz = rig.zpMm;
  const vx = hx - px, vy = hy - py, vz = hz - pz;
  const wx = tx - px, wy = ty - py, wz = tz - pz;
  const ux = vy * wz - vz * wy;
  const uy = vz * wx - vx * wz;
  const uz = vx * wy - vy * wx;
  const un = Math.hypot(ux, uy, uz);
  const dot = vx * wx + vy * wy + vz * wz;
  if (un < 1e-12) {
    return { matrix: new THREE.Matrix4(), quat: new THREE.Quaternion() };
  }
  const theta = Math.atan2(un, dot);
  const axis = new THREE.Vector3(ux / un, uy / un, uz / un);
  const quat = new THREE.Quaternion().setFromAxisAngle(axis, theta);
  const rot = new THREE.Matrix4().makeRotationFromQuaternion(quat);
  const s = 1 / rig.mmPerUnit;
  const matrix = new THREE.Matrix4().makeTranslation(px * s, py * s, pz * s)
    .multiply(rot)
    .multiply(new THREE.Matrix4().makeTranslation(-px * s, -py * s, -pz * s));
  return { matrix, quat };
}

function frameResizeTransforms(rig, scale) {
  return {
    R: frameResizeSideTransform(rig, 'R', scale),
    L: frameResizeSideTransform(rig, 'L', scale),
  };
}

function applyFrameResize(model, scale) {
  const info = model && model.userData && model.userData.frameResize;
  if (!info) return;
  if (info.applied && Math.abs(info.scale - scale) < 1e-5) return;
  const { meshes, eyeY, rig } = info;
  const tf = frameResizeTransforms(rig, scale);
  const out = new THREE.Vector3();
  const moved = new THREE.Vector3();
  for (const { mesh, isHandle, basePos, baseNrm, invWorld } of meshes) {
    const pAttr = mesh.geometry.attributes.position;
    const nAttr = mesh.geometry.attributes.normal;
    for (let i = 0; i < pAttr.count; i++) {
      const x0 = basePos[i * 3];
      const y0 = basePos[i * 3 + 1];
      const z0 = basePos[i * 3 + 2];
      if (isHandle) {
        const t = tf[x0 >= 0 ? 'R' : 'L'];
        moved.set(x0, y0, z0).applyMatrix4(t.matrix).applyMatrix4(invWorld);
        pAttr.setXYZ(i, moved.x, moved.y, moved.z);
        if (nAttr && baseNrm) {
          out.set(baseNrm[i * 3], baseNrm[i * 3 + 1], baseNrm[i * 3 + 2]).applyQuaternion(t.quat);
          out.transformDirection(invWorld);
          const len = out.length() || 1;
          nAttr.setXYZ(i, out.x / len, out.y / len, out.z / len);
        }
      } else {
        out.set(x0 * scale, eyeY + (y0 - eyeY) * scale, z0).applyMatrix4(invWorld);
        pAttr.setXYZ(i, out.x, out.y, out.z);
        if (nAttr && baseNrm) {
          const nx = baseNrm[i * 3] / Math.max(scale, 1e-4);
          const ny = baseNrm[i * 3 + 1] / Math.max(scale, 1e-4);
          const nz = baseNrm[i * 3 + 2];
          out.set(nx, ny, nz).transformDirection(invWorld);
          const len = out.length() || 1;
          nAttr.setXYZ(i, out.x / len, out.y / len, out.z / len);
        }
      }
    }
    pAttr.needsUpdate = true;
    if (nAttr) nAttr.needsUpdate = true;
    mesh.geometry.computeBoundingBox();
    mesh.geometry.computeBoundingSphere();
  }
  info.scale = scale;
  info.applied = true;
}

/* Accessory side groups keep the accessory rigid on the temples: each side's
 * meshes are parented under a group whose matrix is the temple's rigid
 * transform, so carrier, pad and thumbscrew follow their temple together. */
function prepareAccessoryFrameGroups(obj) {
  if (!obj) return null;
  if (obj.userData.frameGroups) return obj.userData.frameGroups;
  obj.updateMatrixWorld(true);
  const groups = { R: new THREE.Group(), L: new THREE.Group() };
  groups.R.name = 'FrameScaleGroup_R';
  groups.L.name = 'FrameScaleGroup_L';
  for (const key of ['R', 'L']) {
    groups[key].matrixAutoUpdate = false;
    obj.add(groups[key]);
  }
  const meshes = [];
  obj.traverse((o) => { if (o.isMesh) meshes.push(o); });
  const center = new THREE.Vector3();
  for (const mesh of meshes) {
    let side = /_L$/.test(mesh.name) ? 'L' : /_R$/.test(mesh.name) ? 'R' : null;
    if (!side) {
      mesh.geometry.computeBoundingBox();
      mesh.geometry.boundingBox.getCenter(center).applyMatrix4(mesh.matrixWorld);
      side = center.x >= 0 ? 'R' : 'L';
    }
    groups[side].attach(mesh);
  }
  obj.userData.frameGroups = groups;
  return groups;
}

function applyAccessoryFrameResize(obj, rig, scale) {
  if (!obj || !rig) return;
  const groups = prepareAccessoryFrameGroups(obj);
  if (!groups) return;
  const tf = frameResizeTransforms(rig, scale);
  /* Slide along the fitted temple centreline before the rigid frame-scale
   * rotation: the accessory follows the small in/out bow of the front and
   * rear temple transitions and turns with its local tangent, so the clamp
   * stays seated on the arm at every slide position and frame scale. */
  const slideMm = state.accessorySlideMm;
  const pathX = rig.slideCenterX;
  const mountD = rig.slideMountDepthMm;
  const usePath = Array.isArray(pathX) && pathX.length > 1
    && Number.isFinite(mountD) && Number.isFinite(rig.frontZ);
  const sampleX = (depth) => {
    if (!usePath) return 0;
    const maxI = pathX.length - 1;
    const d = Math.min(maxI, Math.max(0, depth));
    const i0 = Math.floor(d);
    const i1 = Math.min(maxI, i0 + 1);
    const f = d - i0;
    return pathX[i0] + (pathX[i1] - pathX[i0]) * f;
  };
  const slopeAt = (depth) => {
    const e = 0.5;
    const lo = Math.max(0, depth - e);
    const hi = Math.min(pathX.length - 1, depth + e);
    return hi > lo ? (sampleX(hi) - sampleX(lo)) / (hi - lo) : 0;
  };
  for (const key of ['R', 'L']) {
    const g = groups[key];
    const sgn = key === 'R' ? 1 : -1;
    const slide = new THREE.Matrix4();
    if (Math.abs(slideMm) > 1e-9) {
      if (usePath) {
        const inv = 1 / rig.mmPerUnit;
        const d0 = mountD;
        const d1 = mountD - slideMm;
        const x0 = sgn * sampleX(d0) * inv;
        const x1 = sgn * sampleX(d1) * inv;
        const z0 = rig.frontZ - d0 * inv;
        const z1 = rig.frontZ - d1 * inv;
        const yaw0 = -Math.atan(sgn * slopeAt(d0));
        const yaw1 = -Math.atan(sgn * slopeAt(d1));
        slide.makeTranslation(x1, 0, z1)
          .multiply(new THREE.Matrix4().makeRotationY(yaw1 - yaw0))
          .multiply(new THREE.Matrix4().makeTranslation(-x0, 0, -z0));
      } else {
        slide.makeTranslation(0, 0, slideMm / mmScale());
      }
    }
    g.matrix.copy(tf[key].matrix).multiply(slide);
    g.matrixWorldNeedsUpdate = true;
  }
}

function mmScale() {
  return headSize ? 152 / headSize.x : 1;
}

function offsetText(mm, negLabel, posLabel) {
  if (Math.abs(mm) < 0.05) return '0.0 mm';
  return mm > 0
    ? `${posLabel} ${mm.toFixed(1)} mm`
    : `${negLabel} ${Math.abs(mm).toFixed(1)} mm`;
}

function updatePositionReadouts() {
  const p = state.glassesOffsetMm;
  const pairs = [
    ['#glassesOffsetXVal', p.x, '左移', '右移'],
    ['#glassesOffsetYVal', p.y, '下移', '上移'],
    ['#glassesOffsetZVal', p.z, '后移', '前移'],
    ['#accessorySlideVal', state.accessorySlideMm, '后移', '前移'],
  ];
  for (const [sel, mm, neg, pos] of pairs) {
    const out = $(sel);
    if (out) out.textContent = offsetText(mm, neg, pos);
  }
}

/* Apply whole-glasses translation and the accessory's independent slide
 * along the straight temple. Both are expressed in millimetres relative to
 * the fitted placement; world +Y is up and +Z is toward the face.
 */
function applyGlassesPosition() {
  if (!currentGlassesObj || !headSize) return;
  const base = currentGlassesObj.userData.placeBase;
  if (!base) return;
  const s = 1 / mmScale();
  const p = state.glassesOffsetMm;
  const offset = new THREE.Vector3(p.x * s, p.y * s, p.z * s);
  currentGlassesObj.position.copy(base).add(offset);
  if (currentAccessoryObj && state.accessorySolo) {
    applyAccessorySoloPose();
  } else if (currentAccessoryObj) {
    currentAccessoryObj.position.copy(offset);
    const info = currentGlassesObj.userData.frameResize;
    if (info && info.rig) applyAccessoryFrameResize(currentAccessoryObj, info.rig, state.frameScale);
  }
}

function syncPositionControls() {
  const hasGlasses = !!state.glasses;
  for (const id of ['glassesOffsetX', 'glassesOffsetY', 'glassesOffsetZ']) {
    const el = $(`#${id}`);
    if (el) el.disabled = !hasGlasses;
  }
  const slide = $('#accessorySlide');
  if (slide) slide.disabled = !hasGlasses || !state.accessory || state.accessorySolo;
  const reset = $('#resetPositions');
  if (reset) reset.disabled = !hasGlasses;
}

function setGlassesOffset(axis, mm) {
  if (!(axis in state.glassesOffsetMm)) return;
  const max = axis === 'z' ? 30 : 15;
  const min = axis === 'z' ? -20 : -15;
  const clamped = Math.min(max, Math.max(min, Number(mm) || 0));
  state.glassesOffsetMm[axis] = clamped;
  const slider = $(`#glassesOffset${axis.toUpperCase()}`);
  if (slider && Math.abs(Number(slider.value) - clamped) > 1e-6) slider.value = String(clamped);
  updatePositionReadouts();
  applyGlassesPosition();
}

function setAccessorySlide(mm) {
  const clamped = Math.min(50, Math.max(-15, Number(mm) || 0));
  state.accessorySlideMm = clamped;
  const slider = $('#accessorySlide');
  if (slider && Math.abs(Number(slider.value) - clamped) > 1e-6) slider.value = String(clamped);
  updatePositionReadouts();
  applyGlassesPosition();
}

function resetPositions() {
  state.glassesOffsetMm = { x: 0, y: 0, z: 0 };
  state.accessorySlideMm = 0;
  for (const [id, value] of [
    ['glassesOffsetX', 0], ['glassesOffsetY', 0],
    ['glassesOffsetZ', 0], ['accessorySlide', 0],
  ]) {
    const el = $(`#${id}`);
    if (el) el.value = String(value);
  }
  updatePositionReadouts();
  applyGlassesPosition();
}

function setFrameScale(scale) {
  const clamped = Math.min(1.1, Math.max(0.8, scale));
  state.frameScale = clamped;
  const pct = Math.round(clamped * 100);
  const slider = $('#frameSize');
  const val = $('#frameSizeVal');
  if (slider && Number(slider.value) !== pct) slider.value = String(pct);
  if (val) val.textContent = `${pct}%`;
  if (currentGlassesObj) applyFrameResize(currentGlassesObj, clamped);
  const rig = currentGlassesObj && currentGlassesObj.userData.frameResize
    ? currentGlassesObj.userData.frameResize.rig : null;
  if (currentAccessoryObj && rig) applyAccessoryFrameResize(currentAccessoryObj, rig, clamped);
}

/* Place a glasses model on the (already centred) head.
 * The model shares the authored convention: X across the frame, Y up, front
 * frame toward +Z, temples extending toward -Z. Placement is scale + translate:
 *  - scale so the front frame width is 90% of head width * meta.width;
 *  - X centred on the head centre;
 *  - bbox centre Y at the pupil (head centre + 11.8% of head height,
 *    measured from the head mesh: the pupil sits midway between the
 *    upper and lower lid lines at raw Y ≈ 0.228, vs bbox centre raw
 *    Y ≈ 0.004 and head height 1.892), plus meta.dy;
 *  - front of the frame at head centre depth + 43% of head depth
 *    (the measured eye-surface depth), plus meta.dz.
 */
function placeGlasses(model, meta) {
  if (!headSize || !headCenter) return;
  const box = new THREE.Box3().setFromObject(model);
  const size = box.getSize(new THREE.Vector3());
  const targetW = headSize.x * 0.9 * (meta.width || 1);
  model.scale.setScalar(targetW / Math.max(size.x, 1e-9));
  const box2 = new THREE.Box3().setFromObject(model);
  const center = box2.getCenter(new THREE.Vector3());
  const eyeY = headCenter.y + headSize.y * 0.118 + (meta.dy || 0);
  const frontZ = headCenter.z + headSize.z * 0.43 + (meta.dz || 0);
  model.position.set(-center.x, eyeY - center.y, frontZ - box2.max.z);
  model.userData.placeBase = model.position.clone();
}

function markGlassesButtons(activeSlug) {
  glassesButtons.forEach((btn, slug) => {
    btn.classList.toggle('active', slug === activeSlug);
  });
}

function currentVariantConfig() {
  return ACCESSORY_VARIANTS[state.accessoryVariant] || ACCESSORY_VARIANTS.lowcost;
}

function accessoryRigFor(slug) {
  const meta = glassesManifest.find((m) => m.slug === slug);
  if (!meta || !meta.fit) return null;
  if (currentVariantConfig().fixed) return meta.fit.lowcost_rig || null;
  return meta.fit.rig || null;
}

function fixedPreloadMm(rig) {
  const adj = rig && rig.adjuster;
  return adj && Number.isFinite(adj.default_travel_mm) ? adj.default_travel_mm : 1.0;
}

function updateAccessoryReadout(mm, pitch) {
  const fixed = currentVariantConfig().fixed;
  const value = fixed ? fixedPreloadMm(accessoryRigFor(state.glasses)) : mm;
  const turns = pitch ? value / pitch : 0;
  const text = fixed
    ? `固定 ${value.toFixed(2)} mm`
    : `${value.toFixed(2)} mm · ${turns.toFixed(1)} 圈`;
  for (const [sliderSel, valSel] of [
    ['#accessoryTravel', '#accessoryTravelVal'],
    ['#soloTravel', '#soloTravelVal'],
  ]) {
    const slider = $(sliderSel);
    const val = $(valSel);
    if (slider && Math.abs(Number(slider.value) - value) > 1e-6) slider.value = String(value);
    if (val) val.textContent = text;
  }
}

function configureAccessoryControl(rig) {
  const slider = $('#accessoryTravel');
  if (!slider) return;
  const adj = (rig && rig.adjuster) || {};
  const min = Number.isFinite(adj.min_travel_mm) ? adj.min_travel_mm : 0;
  const max = Number.isFinite(adj.max_travel_mm) ? adj.max_travel_mm : 2.5;
  const step = Number.isFinite(adj.step_mm) ? adj.step_mm : 0.05;
  const def = Number.isFinite(adj.default_travel_mm) ? adj.default_travel_mm : 1.0;
  const pitch = Number.isFinite(adj.pitch_mm) ? adj.pitch_mm : 0.5;
  slider.min = String(min);
  slider.max = String(max);
  slider.step = String(step);
  const soloSlider = $('#soloTravel');
  if (soloSlider) {
    soloSlider.min = String(min);
    soloSlider.max = String(max);
    soloSlider.step = String(step);
  }
  if (!currentVariantConfig().fixed) {
    if (!state.accessoryTravelTouched) state.accessoryTravelMm = def;
    state.accessoryTravelMm = Math.min(max, Math.max(min, state.accessoryTravelMm));
  }
  updateAccessoryReadout(state.accessoryTravelMm, pitch);
}

/* Prepare the accessory's movable parts once. GLB vertices are baked in
 * world coordinates with identity node transforms; carriage/pad translate
 * along inward_per_mm, and the thumbscrew pivots about its own shaft axis.
 * The low-cost variant is fixed: only its silicone pad separates inward when
 * exploded, while the universal clip stays put.
 */
function prepareAccessoryRig(obj, rig) {
  if (!rig || !rig.sides) return null;
  if (obj.userData.accessoryRig) return obj.userData.accessoryRig;
  const fixed = rig.variant === 'lowcost' || rig.fixed === true;
  const parts = new Map();
  obj.traverse((o) => { if (o.isMesh) parts.set(o.name, o); });
  const sideMeshes = { R: [], L: [] };
  for (const mesh of parts.values()) {
    if (/_R$/.test(mesh.name)) sideMeshes.R.push(mesh);
    else if (/_L$/.test(mesh.name)) sideMeshes.L.push(mesh);
  }
  const sides = {};
  for (const [side, s] of Object.entries(rig.sides)) {
    const movingSpecs = fixed
      ? [[`LowCostPad_${side}`, 8]]
      : [[`PadCarriage_${side}`, 5], [`SiliconePad_${side}`, 10]];
    const moving = movingSpecs
      .map(([name, explodeMm]) => {
        const mesh = parts.get(name);
        return mesh ? { mesh, base: mesh.position.clone(), explodeMm } : null;
      })
      .filter(Boolean);
    let screw = null;
    const screwMesh = parts.get(`ThumbScrew_${side}`);
    if (screwMesh && Array.isArray(s.screw_axis_origin) && Array.isArray(s.screw_axis_dir)) {
      const origin = new THREE.Vector3().fromArray(s.screw_axis_origin);
      const axis = new THREE.Vector3().fromArray(s.screw_axis_dir).normalize();
      screwMesh.position.copy(origin);
      screwMesh.geometry.translate(-origin.x, -origin.y, -origin.z);
      screwMesh.geometry.computeBoundingBox();
      screwMesh.geometry.computeBoundingSphere();
      screw = { mesh: screwMesh, axis, base: origin.clone(), baseQuat: new THREE.Quaternion() };
    }
    const clipMesh = parts.get(`RetainingClip_${side}`);
    const clip = clipMesh ? { mesh: clipMesh, base: clipMesh.position.clone() } : null;
    sides[side] = {
      moving,
      inwardPerMm: new THREE.Vector3().fromArray(s.inward_per_mm || [0, 0, 0]),
      outwardPerMm: new THREE.Vector3().fromArray(s.inward_per_mm || [0, 0, 0]).negate(),
      bakedTravelMm: Number.isFinite(s.baked_travel_mm) ? s.baked_travel_mm : 0,
      screw,
      clip,
      turnSign: Number.isFinite(s.screw_turn_sign) ? s.screw_turn_sign : 1,
    };
  }
  const info = {
    sides,
    sideMeshes,
    fixed,
    pitchMm: Number.isFinite(rig.adjuster && rig.adjuster.pitch_mm) ? rig.adjuster.pitch_mm : 0.5,
  };
  obj.userData.accessoryRig = info;
  return info;
}

function applyAccessoryRig(obj, rig, travelMm, explode = false) {
  if (!obj || !rig) return;
  const info = prepareAccessoryRig(obj, rig);
  if (!info) return;
  for (const s of Object.values(info.sides)) {
    const deltaMm = info.fixed ? 0 : travelMm - s.bakedTravelMm;
    for (const { mesh, base, explodeMm } of s.moving) {
      const offset = info.fixed
        ? (explode ? explodeMm : 0)
        : deltaMm + (explode ? explodeMm : 0);
      mesh.position.copy(base).addScaledVector(s.inwardPerMm, offset);
    }
    if (s.screw) {
      const angle = s.turnSign * (deltaMm / info.pitchMm) * Math.PI * 2;
      s.screw.mesh.quaternion.copy(s.screw.baseQuat).multiply(
        new THREE.Quaternion().setFromAxisAngle(s.screw.axis, angle));
      s.screw.mesh.position.copy(s.screw.base);
      if (explode) {
        const out = s.outwardPerMm.clone().multiplyScalar(6.2);
        s.screw.mesh.position.add(out);
      }
    }
    if (s.clip) {
      s.clip.mesh.position.copy(s.clip.base);
      if (explode) s.clip.mesh.position.addScaledVector(s.outwardPerMm, 3.4);
    }
  }
  if (state.accessorySolo && currentAccessoryObj === obj) applyAccessorySoloPose();
}

function setAccessoryTravel(mm) {
  state.accessoryTravelTouched = true;
  state.accessoryTravelMm = mm;
  const rig = accessoryRigFor(state.glasses);
  const pitch = rig && rig.adjuster ? rig.adjuster.pitch_mm : 0.5;
  updateAccessoryReadout(mm, pitch);
  if (currentAccessoryObj) {
    applyAccessoryRig(currentAccessoryObj, rig, mm, state.accessorySolo && state.accessoryExplode);
  }
}

function applyAccessorySoloPose() {
  if (!state.accessorySolo || !currentAccessoryObj) return;
  currentAccessoryObj.position.set(0, 0, 0);
  currentAccessoryObj.rotation.set(0, 0, 0);
  const groups = currentAccessoryObj.userData.frameGroups;
  if (groups) {
    for (const key of ['R', 'L']) {
      const g = groups[key];
      if (!g) continue;
      g.matrix.identity();
      g.matrixWorldNeedsUpdate = true;
    }
    currentAccessoryObj.updateMatrixWorld(true);
    const info = currentAccessoryObj.userData.accessoryRig
      || prepareAccessoryRig(currentAccessoryObj, accessoryRigFor(state.glasses));
    if (info && info.sideMeshes) {
      /* Measure the current (possibly exploded) bounds of each side so the
       * paired view separates the full exploded assemblies instead of just
       * their assembled centres. */
      const boxes = {};
      const tmp = new THREE.Box3();
      for (const side of ['R', 'L']) {
        const total = new THREE.Box3();
        for (const mesh of info.sideMeshes[side]) {
          mesh.geometry.computeBoundingBox();
          if (!mesh.geometry.boundingBox) continue;
          tmp.copy(mesh.geometry.boundingBox).applyMatrix4(mesh.matrixWorld);
          total.union(tmp);
        }
        if (!total.isEmpty()) boxes[side] = total;
      }
      if (state.accessorySoloSide === 'both' && boxes.R && boxes.L) {
        const gap = headSize ? (headSize.x / 152) * 20.0 : 0.14;
        groups.R.matrix.makeTranslation(gap / 2 - boxes.R.min.x, 0, 0);
        groups.L.matrix.makeTranslation(-gap / 2 - boxes.L.max.x, 0, 0);
        groups.R.matrixWorldNeedsUpdate = true;
        groups.L.matrixWorldNeedsUpdate = true;
      } else {
        const side = state.accessorySoloSide === 'L' ? 'L' : 'R';
        const box = boxes[side];
        if (box && groups[side]) {
          const cx = (box.min.x + box.max.x) / 2;
          groups[side].matrix.makeTranslation(-cx, 0, 0);
          groups[side].matrixWorldNeedsUpdate = true;
        }
      }
    }
  }
  currentAccessoryObj.updateMatrixWorld(true);
}

function applyAccessoryVisibility() {
  if (!currentAccessoryObj) return;
  if (state.accessorySolo) applyAccessorySoloPose();
  currentAccessoryObj.visible = state.accessorySolo || state.accessory;
  const info = currentAccessoryObj.userData.accessoryRig
    || prepareAccessoryRig(currentAccessoryObj, accessoryRigFor(state.glasses));
  if (!info || !info.sideMeshes) return;
  for (const side of ['R', 'L']) {
    const sideOn = !state.accessorySolo
      || state.accessorySoloSide === 'both'
      || state.accessorySoloSide === side;
    for (const mesh of info.sideMeshes[side]) mesh.visible = sideOn;
  }
}

function syncAccessoryToggleUI() {
  const btn = $('#tgAccessory');
  const vc = currentVariantConfig();
  if (btn) {
    btn.classList.toggle('on', state.accessory);
    btn.disabled = state.accessorySolo;
  }
  const slider = $('#accessoryTravel');
  if (slider) slider.disabled = vc.fixed || !state.accessory || !state.glasses;
  const slide = $('#accessorySlide');
  if (slide) slide.disabled = !state.accessory || !state.glasses || state.accessorySolo;
  const soloSlider = $('#soloTravel');
  if (soloSlider) soloSlider.disabled = vc.fixed || !state.accessorySolo;
}

function syncVariantUI() {
  const vc = currentVariantConfig();
  document.querySelectorAll('[data-variant]').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.variant === vc.id);
  });
  const note = $('#variantNote');
  if (note) note.textContent = vc.note;
  const legend = $('#soloLegend');
  if (legend) {
    legend.innerHTML = '';
    for (const item of vc.legend) {
      const span = document.createElement('span');
      const swatch = document.createElement('i');
      swatch.style.background = item.color;
      span.appendChild(swatch);
      span.appendChild(document.createTextNode(item.label));
      legend.appendChild(span);
    }
  }
  const foot = $('#soloFoot');
  if (foot) foot.textContent = vc.foot;
  const panelTitle = $('#soloPanelTitle');
  if (panelTitle) panelTitle.innerHTML = vc.soloPanelTitleHtml;
  rebuildPartLabels();
}

function setAccessoryVariantState(variant) {
  if (!ACCESSORY_VARIANTS[variant]) return false;
  const changed = state.accessoryVariant !== variant;
  state.accessoryVariant = variant;
  syncVariantUI();
  return changed;
}

async function setAccessoryVariant(variant) {
  if (!ACCESSORY_VARIANTS[variant]) return;
  const changed = setAccessoryVariantState(variant);
  if (state.glasses) configureAccessoryControl(accessoryRigFor(state.glasses));
  syncAccessoryToggleUI();
  updateSoloUI();
  if (changed && state.glasses) {
    await setAccessory(state.glasses);
    if (state.accessorySolo) setView(state.view, false);
  }
}

function updateSoloUI() {
  const vc = currentVariantConfig();
  const exploded = state.accessorySolo && state.accessoryExplode;
  document.body.classList.toggle('accessory-solo', state.accessorySolo);
  document.body.classList.toggle('accessory-exploded', exploded);
  const brandTitle = document.querySelector('#topbar .brand h1');
  const brandSub = document.querySelector('#topbar .brand p');
  if (brandTitle) {
    if (brandTitle.dataset.normalHtml === undefined) {
      brandTitle.dataset.normalHtml = brandTitle.innerHTML;
    }
    brandTitle.innerHTML = state.accessorySolo
      ? vc.brandSoloHtml
      : brandTitle.dataset.normalHtml;
  }
  if (brandSub) {
    if (brandSub.dataset.normalText === undefined) {
      brandSub.dataset.normalText = brandSub.textContent;
    }
    const normalSub = brandSub.dataset.normalText.replace(
      /accessory\/out(?:_lowcost)?\/accessory_per_glasses\//,
      vc.accessoryGlbDir,
    );
    brandSub.textContent = state.accessorySolo ? vc.soloSub : normalSub;
  }
  const soloBtn = $('#tgAccessorySolo');
  if (soloBtn) soloBtn.classList.toggle('on', state.accessorySolo);
  const breakdownBtn = $('#tgAccessoryBreakdown');
  if (breakdownBtn) {
    breakdownBtn.classList.toggle('on', exploded && state.accessorySoloSide === 'both');
  }
  document.querySelectorAll('#soloSide button').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.side === state.accessorySoloSide);
  });
  const explodeBtn = $('#soloExplode');
  if (explodeBtn) explodeBtn.classList.toggle('on', state.accessoryExplode);
}

function applySceneModeVisibility() {
  document.body.classList.toggle('accessory-solo', state.accessorySolo);
  if (headModel) headModel.visible = !state.accessorySolo;
  if (currentGlassesObj) currentGlassesObj.visible = !state.accessorySolo;
  applyAccessoryVisibility();
  syncAccessoryToggleUI();
  updateSoloUI();
}

/* Show the accessory variant baked for the selected frame (if any/on). */
async function setAccessory(slug) {
  if (currentAccessoryObj) {
    scene.remove(currentAccessoryObj);
    currentAccessoryObj = null;
  }
  if (!slug || (!state.accessory && !state.accessorySolo)) return;
  const vc = currentVariantConfig();
  const cacheKey = `${vc.id}:${slug}`;
  try {
    let obj = accessoryCache.get(cacheKey);
    if (!obj) {
      const el = $(`#${CSS.escape(vc.glbIdPrefix + slug)}`);
      if (!el) return;
      const buffer = decodeBase64(el.textContent);
      const gltf = await new GLTFLoader().parseAsync(buffer, '');
      obj = gltf.scene;
      obj.traverse((o) => {
        if (!o.isMesh) return;
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        mats.forEach((mat) => { mat.transparent = false; mat.opacity = 1; mat.depthWrite = true; mat.needsUpdate = true; });
      });
      prepareAccessoryFrameGroups(obj);
      accessoryCache.set(cacheKey, obj);
    }
    if (state.glasses !== slug || (!state.accessory && !state.accessorySolo)) return;
    applyAccessoryRig(
      obj,
      accessoryRigFor(slug),
      state.accessoryTravelMm,
      state.accessorySolo && state.accessoryExplode,
    );
    obj.visible = true;
    scene.add(obj);
    currentAccessoryObj = obj;
    if (state.accessorySolo) applyAccessorySoloPose();
    else applyGlassesPosition();
    applySceneModeVisibility();
  } catch (err) {
    console.error(`failed to load accessory for ${slug}`, err);
  }
}

function setAccessoryVisible(on) {
  if (state.accessorySolo && !on) return;
  state.accessory = on;
  applyAccessoryVisibility();
  syncAccessoryToggleUI();
  if (on && state.glasses && !currentAccessoryObj) setAccessory(state.glasses);
}

function setAccessorySoloSide(side) {
  if (!['R', 'L', 'both'].includes(side)) return;
  state.accessorySoloSide = side;
  applySceneModeVisibility();
  if (currentAccessoryObj) {
    applyAccessoryRig(
      currentAccessoryObj,
      accessoryRigFor(state.glasses),
      state.accessoryTravelMm,
      state.accessoryExplode,
    );
  }
  setView(state.view, false);
}

function setAccessoryExplode(on) {
  if (!state.accessorySolo) return;
  state.accessoryExplode = !!on;
  if (currentAccessoryObj) {
    applyAccessoryRig(
      currentAccessoryObj,
      accessoryRigFor(state.glasses),
      state.accessoryTravelMm,
      state.accessoryExplode,
    );
  }
  updateSoloUI();
  setView(state.view, false);
}

async function setAccessorySolo(on) {
  if (state.accessorySolo === on) return;
  if (on) {
    if (!currentAccessoryObj) {
      const slug = state.glasses || (glassesManifest[0] && glassesManifest[0].slug) || null;
      if (!slug) return;
      if (state.glasses !== slug) await setGlasses(slug);
      else await setAccessory(slug);
    }
    if (!currentAccessoryObj) return;
    state.accessorySoloPrevAccessory = state.accessory;
    state.accessory = true;
    state.accessorySolo = true;
    state.accessoryExplode = false;
    if (currentAccessoryObj) {
      applyAccessoryRig(
        currentAccessoryObj,
        accessoryRigFor(state.glasses),
        state.accessoryTravelMm,
        false,
      );
    }
    applySceneModeVisibility();
    setView(state.view, false);
  } else {
    state.accessorySolo = false;
    state.accessoryExplode = false;
    state.accessory = state.accessorySoloPrevAccessory;
    if (currentAccessoryObj) {
      applyAccessoryRig(
        currentAccessoryObj,
        accessoryRigFor(state.glasses),
        state.accessoryTravelMm,
        false,
      );
    }
    applySceneModeVisibility();
    applyGlassesPosition();
    setView(state.view, false);
  }
}

async function showAccessoryBreakdown() {
  if (!state.accessorySolo) await setAccessorySolo(true);
  if (!state.accessorySolo) return;
  state.accessorySoloSide = 'both';
  state.accessoryExplode = true;
  if (currentAccessoryObj) {
    applyAccessoryRig(
      currentAccessoryObj,
      accessoryRigFor(state.glasses),
      state.accessoryTravelMm,
      true,
    );
  }
  applySceneModeVisibility();
  updateSoloUI();
  setView(state.view, false);
}

function rebuildPartLabels() {
  const host = $('#partLabels');
  if (!host) return;
  host.innerHTML = '';
  partLabelEls = currentVariantConfig().partLabels.map((part) => {
    const el = document.createElement('div');
    el.className = 'part-label';
    const swatch = document.createElement('i');
    swatch.style.background = part.color;
    const text = document.createElement('span');
    text.textContent = part.label;
    el.appendChild(swatch);
    el.appendChild(text);
    host.appendChild(el);
    return { ...part, el };
  });
}

function updatePartLabels() {
  if (!partLabelEls || !currentAccessoryObj) return;
  const stage = $('#stage');
  const w = stage.clientWidth;
  const h = stage.clientHeight;
  const side = state.accessorySoloSide === 'L' ? 'L' : 'R';
  const info = currentAccessoryObj.userData.accessoryRig
    || prepareAccessoryRig(currentAccessoryObj, accessoryRigFor(state.glasses));
  if (!info) return;
  const world = new THREE.Vector3();
  for (const part of partLabelEls) {
    const mesh = currentAccessoryObj.getObjectByName(`${part.key}_${side}`);
    if (!mesh || !mesh.geometry.boundingBox) {
      part.el.style.display = 'none';
      continue;
    }
    mesh.geometry.boundingBox.getCenter(world).applyMatrix4(mesh.matrixWorld);
    world.project(camera);
    if (world.z > 1 || world.z < -1) {
      part.el.style.display = 'none';
      continue;
    }
    const x = (world.x * 0.5 + 0.5) * w + part.offset[0];
    const y = (-world.y * 0.5 + 0.5) * h + part.offset[1];
    part.el.style.display = 'flex';
    part.el.style.transform = `translate(${x}px, ${y}px) translate(-50%, -50%)`;
  }
}

async function setGlasses(slug) {
  const token = ++glassesSwitchToken;
  const prevSlug = state.glasses;
  const meta = slug ? glassesManifest.find((m) => m.slug === slug) : null;
  markGlassesButtons(slug || '__none__');
  state.glasses = slug;
  configureAccessoryControl(meta && meta.fit ? accessoryRigFor(slug) : null);
  const accSlider = $('#accessoryTravel');
  if (accSlider) accSlider.disabled = !slug || !state.accessory || currentVariantConfig().fixed;
  syncPositionControls();
  if (!meta) {
    if (currentGlassesObj) scene.remove(currentGlassesObj);
    currentGlassesObj = null;
    setAccessory(null);
    return;
  }
  const btn = glassesButtons.get(slug);
  const nameEl = btn ? btn.querySelector('.gb-name') : null;
  const origName = nameEl ? nameEl.textContent : '';
  if (btn) btn.disabled = true;
  if (nameEl) nameEl.textContent = '加载中…';
  try {
    let obj = glassesCache.get(slug);
    if (!obj) {
      const el = $(`#glasses-glb-${CSS.escape(slug)}`);
      if (!el) throw new Error(`missing embedded data for ${slug}`);
      const buffer = decodeBase64(el.textContent);
      const gltf = await new GLTFLoader().parseAsync(buffer, '');
      if (token !== glassesSwitchToken) return;
      obj = gltf.scene;
      placeGlasses(obj, meta);
      applyTempleFit(obj, meta.fit);
      prepareFrameResize(obj, meta);
      glassesCache.set(slug, obj);
    }
    if (token !== glassesSwitchToken) return;
    applyFrameResize(obj, state.frameScale);
    if (currentGlassesObj && currentGlassesObj !== obj) scene.remove(currentGlassesObj);
    scene.add(obj);
    currentGlassesObj = obj;
    applyGlassesPosition();
    await setAccessory(slug);
  } catch (err) {
    console.error(`failed to load glasses ${slug}`, err);
    if (nameEl) nameEl.textContent = `${origName}（加载失败）`;
    state.glasses = prevSlug;
    markGlassesButtons(prevSlug || '__none__');
  } finally {
    if (btn) btn.disabled = false;
    if (nameEl && nameEl.textContent === '加载中…') nameEl.textContent = origName;
  }
}

function buildGlassesPanel() {
  const list = $('#glassesList');
  if (!list) return;
  const addButton = (slug, keyHint, name, size) => {
    const btn = document.createElement('button');
    btn.className = 'glasses-btn';
    btn.dataset.glasses = slug;
    btn.innerHTML = `<span class="gb-key">${keyHint}</span><span class="gb-name"></span><span class="gb-size">${size}</span>`;
    btn.querySelector('.gb-name').textContent = name;
    btn.title = name;
    btn.addEventListener('click', () => { setGlasses(slug === '__none__' ? null : slug); });
    list.appendChild(btn);
    glassesButtons.set(slug, btn);
  };
  addButton('__none__', '0', '不戴眼镜', '');
  glassesManifest.forEach((meta, i) => {
    addButton(meta.slug, String(i + 1), meta.name, formatSize(meta.size));
  });
}

function fitDistance() {
  if (!modelBox) return 5;
  const size = new THREE.Vector3();
  modelBox.getSize(size);
  const aspect = Math.max(0.25, camera.aspect || 1.6);
  const vFov = THREE.MathUtils.degToRad(camera.fov) / 2;
  const fitH = (size.y / 2) / Math.tan(vFov);
  const fitW = (size.x / 2) / (Math.tan(vFov) * aspect);
  const fitD = (size.z / 2) / Math.tan(vFov);
  return Math.max(fitH, fitW, fitD) * 1.45;
}

function accessorySoloBox() {
  if (!currentAccessoryObj) return null;
  currentAccessoryObj.updateMatrixWorld(true);
  const info = currentAccessoryObj.userData.accessoryRig
    || prepareAccessoryRig(currentAccessoryObj, accessoryRigFor(state.glasses));
  const box = new THREE.Box3();
  const tmp = new THREE.Box3();
  const meshes = [];
  if (info && info.sideMeshes) {
    for (const side of ['R', 'L']) {
      if (state.accessorySoloSide === 'both' || state.accessorySoloSide === side) {
        meshes.push(...info.sideMeshes[side]);
      }
    }
  } else {
    currentAccessoryObj.traverse((o) => { if (o.isMesh) meshes.push(o); });
  }
  for (const mesh of meshes) {
    if (!mesh.visible) continue;
    mesh.geometry.computeBoundingBox();
    if (!mesh.geometry.boundingBox) continue;
    tmp.copy(mesh.geometry.boundingBox).applyMatrix4(mesh.matrixWorld);
    box.union(tmp);
  }
  return box.isEmpty() ? null : box;
}

function viewFocus() {
  if (state.accessorySolo) {
    const box = accessorySoloBox();
    if (box) {
      const target = box.getCenter(new THREE.Vector3());
      const radius = Math.max(0.002, box.getSize(new THREE.Vector3()).length() / 2);
      const vFov = THREE.MathUtils.degToRad(camera.fov) / 2;
      const hFov = Math.atan(Math.tan(vFov) * Math.max(0.25, camera.aspect || 1.6));
      const distance = radius / Math.max(0.08, Math.sin(Math.min(vFov, hFov))) * 1.28;
      return { target, distance: Math.max(0.06, distance) };
    }
  }
  return { target: new THREE.Vector3(0, 0, 0), distance: fitDistance() };
}

function setView(view, instant = false) {
  state.view = view;
  // Model as supplied: Y up, face toward +Z.
  const dirs = {
    iso: new THREE.Vector3(-0.62, 0.34, 1),
    front: new THREE.Vector3(0, 0.04, 1),
    side: new THREE.Vector3(1, 0.06, 0.10),
    top: new THREE.Vector3(0, 1, 0.38),
  };
  const dir = (dirs[view] || dirs.iso).normalize();
  const focus = viewFocus();
  const pos = dir.multiplyScalar(focus.distance).add(focus.target);
  if (instant) {
    camera.position.copy(pos);
    controls.target.copy(focus.target);
    controls.update();
    anim = null;
  } else {
    anim = {
      t: 0, dur: 0.42,
      p0: camera.position.clone(), p1: pos,
      t0: controls.target.clone(), t1: focus.target.clone(),
    };
  }
  document.querySelectorAll('#viewBtns .tb-btn').forEach((b) => {
    b.classList.toggle('active', b.dataset.view === view);
  });
  try { history.replaceState(null, '', `#${view}`); } catch (e) { /* file:// */ }
}

function updateLayout() {
  const stage = $('#stage');
  const w = Math.max(1, stage.clientWidth);
  const h = Math.max(1, stage.clientHeight);
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}

function initThree() {
  const canvas = $('#c');
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setClearColor(0x000000, 0);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;

  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(35, 1, 0.01, 100);
  camera.position.set(-1.6, 0.9, 2.6);

  controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.085;
  controls.screenSpacePanning = true;
  controls.minDistance = 0.04;
  controls.maxDistance = 30;
  controls.autoRotateSpeed = 1.5;
  controls.addEventListener('start', () => { anim = null; });

  scene.add(new THREE.HemisphereLight(0xffffff, 0x38414e, 1.15));
  const key = new THREE.DirectionalLight(0xffffff, 2.0);
  key.position.set(-1.5, 2.2, 2.6);
  scene.add(key);
  const fill = new THREE.DirectionalLight(0x9fc4ff, 0.8);
  fill.position.set(2.3, 0.6, 0.6);
  scene.add(fill);
  const rim = new THREE.DirectionalLight(0xffd2a0, 0.65);
  rim.position.set(0.5, 1.4, -2.2);
  scene.add(rim);

  document.querySelectorAll('#viewBtns .tb-btn').forEach((b) => {
    b.addEventListener('click', () => setView(b.dataset.view));
  });
  $('#tgRotate').addEventListener('click', () => {
    state.autoRotate = !state.autoRotate;
    $('#tgRotate').classList.toggle('on', state.autoRotate);
  });
  const tgAcc = $('#tgAccessory');
  if (tgAcc) tgAcc.addEventListener('click', () => setAccessoryVisible(!state.accessory));
  const tgSolo = $('#tgAccessorySolo');
  if (tgSolo) tgSolo.addEventListener('click', () => { setAccessorySolo(!state.accessorySolo); });
  const tgBreakdown = $('#tgAccessoryBreakdown');
  if (tgBreakdown) tgBreakdown.addEventListener('click', () => {
    if (state.accessorySolo && state.accessoryExplode && state.accessorySoloSide === 'both') {
      setAccessorySolo(false);
    } else {
      showAccessoryBreakdown();
    }
  });
  const soloExit = $('#soloExit');
  if (soloExit) soloExit.addEventListener('click', () => { setAccessorySolo(false); });
  document.querySelectorAll('#soloSide button').forEach((btn) => {
    btn.addEventListener('click', () => setAccessorySoloSide(btn.dataset.side));
  });
  document.querySelectorAll('[data-variant]').forEach((btn) => {
    btn.addEventListener('click', () => { setAccessoryVariant(btn.dataset.variant); });
  });
  const soloExplode = $('#soloExplode');
  if (soloExplode) soloExplode.addEventListener('click', () => {
    setAccessoryExplode(!state.accessoryExplode);
  });
  const soloTravel = $('#soloTravel');
  if (soloTravel) soloTravel.addEventListener('input', () => {
    setAccessoryTravel(Number(soloTravel.value));
  });
  const sizeSlider = $('#frameSize');
  if (sizeSlider) {
    setFrameScale(state.frameScale);
    sizeSlider.addEventListener('input', () => setFrameScale(Number(sizeSlider.value) / 100));
  }
  const posBindings = [
    ['#glassesOffsetX', (v) => setGlassesOffset('x', v)],
    ['#glassesOffsetY', (v) => setGlassesOffset('y', v)],
    ['#glassesOffsetZ', (v) => setGlassesOffset('z', v)],
    ['#accessorySlide', (v) => setAccessorySlide(v)],
  ];
  for (const [sel, fn] of posBindings) {
    const el = $(sel);
    if (el) el.addEventListener('input', () => fn(Number(el.value)));
  }
  const resetPos = $('#resetPositions');
  if (resetPos) resetPos.addEventListener('click', resetPositions);
  const saveConfigBtn = $('#saveViewerConfig');
  if (saveConfigBtn) saveConfigBtn.addEventListener('click', () => { saveViewerConfig(); });
  window.addEventListener('keydown', (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const tag = (e.target && e.target.tagName) || '';
    const isRange = tag === 'INPUT' && e.target && e.target.type === 'range';
    if ((tag === 'INPUT' && !isRange) || tag === 'TEXTAREA' || tag === 'SELECT' || tag === 'BUTTON') return;
    if (isRange && /^(Arrow|Home|End|Page)/.test(e.key)) return;
    if (e.key === 'r' || e.key === 'R') setView('iso');
    else if (e.key === 'v' || e.key === 'V') setAccessorySolo(!state.accessorySolo);
    else if (e.key === 'd' || e.key === 'D') {
      if (state.accessorySolo && state.accessoryExplode && state.accessorySoloSide === 'both') {
        setAccessorySolo(false);
      } else {
        showAccessoryBreakdown();
      }
    }
    else if ((e.key === 'e' || e.key === 'E') && state.accessorySolo) {
      setAccessoryExplode(!state.accessoryExplode);
    }
    else if (e.key === 'a' || e.key === 'A') {
      if (!state.accessorySolo) setAccessoryVisible(!state.accessory);
    }
    else if (e.key === 'b' || e.key === 'B') {
      setAccessoryVariant(state.accessoryVariant === 'lowcost' ? 'v5' : 'lowcost');
    }
    else if (/^[0-1]$/.test(e.key) && !state.accessorySolo) {
      const idx = Number(e.key);
      setGlasses(idx === 0 ? null : (glassesManifest[idx - 1] || {}).slug || null);
    }
    else if (e.key === ' ') {
      state.autoRotate = !state.autoRotate;
      $('#tgRotate').classList.toggle('on', state.autoRotate);
      e.preventDefault();
    }
  });

  syncVariantUI();
  const ro = new ResizeObserver(() => updateLayout());
  ro.observe($('#stage'));
  updateLayout();
}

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
  controls.autoRotate = state.autoRotate && !anim;
  controls.update(dt);
  if (state.accessorySolo && state.accessoryExplode) updatePartLabels();
  renderer.render(scene, camera);
}

function showFatal(err) {
  const el = $('#fatal');
  el.style.display = 'grid';
  el.innerHTML = `无法初始化三维查看器：${String(err && err.message ? err.message : err)}<br>请使用支持 WebGL 的现代浏览器（Chrome / Edge / Safari）。`;
  $('#loading').classList.add('hide');
}

async function boot() {
  try {
    initThree();
    const buffer = decodeBase64($('#head-glb-data').textContent);
    const loader = new GLTFLoader();
    const gltf = await loader.parseAsync(buffer, '');
    const model = gltf.scene;
    headModel = model;

    // Keep the supplied material opaque, exactly as authored (OPAQUE).
    model.traverse((obj) => {
      if (!obj.isMesh) return;
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      mats.forEach((mat) => {
        mat.transparent = false;
        mat.opacity = 1;
        mat.depthWrite = true;
        mat.needsUpdate = true;
      });
    });

    modelBox = new THREE.Box3().setFromObject(model);
    const center = new THREE.Vector3();
    modelBox.getCenter(center);
    model.position.sub(center);
    scene.add(model);
    modelBox = new THREE.Box3().setFromObject(model);
    headSize = modelBox.getSize(new THREE.Vector3());
    headCenter = modelBox.getCenter(new THREE.Vector3());

    const hash = decodeURIComponent(location.hash.replace(/^#/, ''));
    const view = ['iso', 'front', 'side', 'top'].includes(hash) ? hash : 'iso';
    updateLayout();
    setView(view, true);
    buildGlassesPanel();
    const savedConfig = applyViewerConfig(await loadViewerConfig());
    if (glassesManifest.length) {
      const wanted = new URLSearchParams(location.search).get('glasses');
      let initialSlug = null;
      if (wanted && glassesManifest.some((m) => m.slug === wanted)) {
        initialSlug = wanted;
      } else if (savedConfig.glasses === null) {
        initialSlug = null;
      } else if (
        typeof savedConfig.glasses === 'string'
        && glassesManifest.some((m) => m.slug === savedConfig.glasses)
      ) {
        initialSlug = savedConfig.glasses;
      } else {
        initialSlug = glassesManifest[0].slug;
      }
      await setGlasses(initialSlug)
        .catch((err) => console.error('initial glasses load failed', err));
    } else {
      markGlassesButtons('__none__');
    }
    const accSlider = $('#accessoryTravel');
    if (accSlider) {
      accSlider.disabled = !state.accessory || currentVariantConfig().fixed;
      accSlider.addEventListener('input', () => setAccessoryTravel(Number(accSlider.value)));
    }
    configureAccessoryControl(accessoryRigFor(state.glasses));
    updatePositionReadouts();
    syncPositionControls();
    applyGlassesPosition();
    applySceneModeVisibility();
    state.ready = true;
    window.__headViewer = {
      state, setView, setGlasses, setAccessoryVisible, setAccessoryVariant, setAccessoryTravel, setFrameScale,
      setAccessorySolo, setAccessorySoloSide, setAccessoryExplode,
      setGlassesOffset, setAccessorySlide, resetPositions, loadViewerConfig,
      applyViewerConfig, currentViewerConfig, saveViewerConfig,
      glassesManifest, glassesCache, accessoryCache,
      debug: () => ({ scene, camera, controls, model, headModel, modelBox, headSize, headCenter, currentGlassesObj, currentAccessoryObj }),
      ready: true,
    };
    $('#loading').classList.add('hide');
    tick();
  } catch (err) {
    console.error(err);
    showFatal(err);
  }
}

boot();
