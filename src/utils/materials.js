import * as THREE from 'three';

/**
 * 默认外观（颜色为 sRGB 十六进制，opacity 为 0~1）。
 * 每个零件拥有独立的材质实例，因此可以单独改色与调整透明度。
 */
export const DEFAULT_APPEARANCE = Object.freeze({
  frame: { color: '#a54b24', opacity: 1 },
  lens: { color: '#b9e0f5', opacity: 0.22 },
  bridge: { color: '#a54b24', opacity: 1 },
  temple: { color: '#a54b24', opacity: 1 },
  hinge: { color: '#b3bcc7', opacity: 1 },
  pad: { color: '#f4f8fb', opacity: 0.78 },
  arm: { color: '#b3bcc7', opacity: 1 },
  placeholder: { color: '#7d8da0', opacity: 1 },
});

/** 基础材质模板（整副眼镜共用，实例化时克隆）。 */
export function createBaseMaterials() {
  const acetate = new THREE.MeshPhysicalMaterial({
    color: 0xa54b24,
    roughness: 0.32,
    metalness: 0.0,
    clearcoat: 1.0,
    clearcoatRoughness: 0.11,
    sheen: 0.18,
    sheenRoughness: 0.45,
    sheenColor: new THREE.Color(0xffd9c2),
    envMapIntensity: 1.15,
  });

  const lens = new THREE.MeshPhysicalMaterial({
    color: 0xb9e0f5,
    roughness: 0.02,
    metalness: 0.0,
    transmission: 0.85,
    thickness: 1.5,
    ior: 1.5,
    transparent: true,
    opacity: 0.22,
    depthWrite: false,
    side: THREE.DoubleSide,
    clearcoat: 1.0,
    clearcoatRoughness: 0.02,
    envMapIntensity: 1.75,
    specularIntensity: 1.0,
  });

  const metal = new THREE.MeshStandardMaterial({
    color: 0xb3bcc7,
    roughness: 0.24,
    metalness: 0.92,
    envMapIntensity: 1.15,
  });

  const silicone = new THREE.MeshPhysicalMaterial({
    color: 0xf4f8fb,
    roughness: 0.26,
    metalness: 0.0,
    transmission: 0.18,
    thickness: 1.2,
    ior: 1.4,
    transparent: true,
    opacity: 0.78,
    depthWrite: false,
    side: THREE.DoubleSide,
    clearcoat: 0.5,
    clearcoatRoughness: 0.22,
    envMapIntensity: 1.0,
  });

  return { acetate, lens, metal, silicone };
}

/** 将外观写入材质，并保持透明材质的渲染顺序正确。 */
export function applyMaterialAppearance(material, appearance) {
  const { color, opacity } = appearance;
  if (material.color) material.color.set(color);

  const baseTransparent = material.userData.baseTransparent ?? material.transparent;
  const baseDepthWrite = material.userData.baseDepthWrite ?? material.depthWrite;
  const nextTransparent = baseTransparent || opacity < 0.999;
  const nextDepthWrite = nextTransparent ? (baseTransparent ? baseDepthWrite : false) : baseDepthWrite;

  material.opacity = opacity;
  if (material.transparent !== nextTransparent || material.depthWrite !== nextDepthWrite) {
    material.transparent = nextTransparent;
    material.depthWrite = nextDepthWrite;
    material.needsUpdate = true;
  }
  return material;
}

/** 从模板克隆出独立材质并应用初始外观。 */
export function instantiateMaterial(template, appearance) {
  const material = template.clone();
  material.userData.baseTransparent = template.transparent;
  material.userData.baseDepthWrite = template.depthWrite;
  return applyMaterialAppearance(material, appearance);
}
