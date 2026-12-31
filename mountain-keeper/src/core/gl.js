// 모든 재질이 함께 쓰는 값과 셰이더 조각. 하늘빛, 안개, 눈, 바람, 지형 그림자를 한 곳에서 정한다.
import * as THREE from 'three';
import { fbm, rng } from './util.js';

const S = 256;
function makeNoiseTexture() {
  const h = new Float32Array(S * S), cell = new Float32Array(S * S), r = rng(7);
  const pts = Array.from({ length: 220 }, () => [r() * S, r() * S]);
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    h[y * S + x] = fbm(x / S * 6, y / S * 6, 6, 6);
    let d1 = 1e9, d2 = 1e9;
    for (const p of pts) { let dx = Math.abs(p[0] - x), dy = Math.abs(p[1] - y); if (dx > S / 2) dx = S - dx; if (dy > S / 2) dy = S - dy; const d = dx * dx + dy * dy; if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d; }
    cell[y * S + x] = Math.min(1, (Math.sqrt(d2) - Math.sqrt(d1)) / 9);
  }
  const px = new Uint8Array(S * S * 4), at = (x, y) => h[((y + S) % S) * S + (x + S) % S], b = v => Math.max(0, Math.min(255, v * 255));
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    const i = (y * S + x) * 4;
    px[i] = b(h[y * S + x] * 0.9 + 0.5);
    px[i + 1] = b((at(x + 1, y) - at(x - 1, y)) * 2.2 + 0.5);
    px[i + 2] = b((at(x, y + 1) - at(x, y - 1)) * 2.2 + 0.5);
    px[i + 3] = b(cell[y * S + x]);
  }
  const t = new THREE.DataTexture(px, S, S);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter;
  t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t;
}

export const U = {
  uTime: { value: 0 }, uNoise: { value: makeNoiseTexture() },
  uHeight: { value: null }, uNorm: { value: null }, uMask: { value: null }, uTShadow: { value: null },
  uSunDir: { value: new THREE.Vector3(0.4, 0.6, 0.3) }, uSunCol: { value: new THREE.Color(1, 0.9, 0.7) },
  uLightDir: { value: new THREE.Vector3(0.4, 0.6, 0.3) },
  uMoonDir: { value: new THREE.Vector3(-0.4, 0.6, -0.3) },
  uZenith: { value: new THREE.Color() }, uHorizon: { value: new THREE.Color() }, uGlow: { value: new THREE.Color() },
  uNight: { value: 0 }, uCloud: { value: 0.35 },
  uFog: { value: 0.0009 }, uFogH: { value: 0.012 }, uFogBase: { value: 55 },
  uSnow: { value: 0 }, uLeaf: { value: 1 }, uWet: { value: 0 },
  uWind: { value: new THREE.Vector4(1, 0, 0.5, 0) }, // x,z 방향 · 세기 · 돌풍 위상
  uPlayer: { value: new THREE.Vector3() },
  uRoof: { value: (() => { const t = new THREE.DataTexture(new Uint8Array(64 * 16), 64, 16, THREE.RedFormat); t.needsUpdate = true; return t; })() }, // 지붕이 덮인 칸. 그 아래에는 눈이 쌓이지 않는다
  uRoofM: { value: Array.from({ length: 4 }, () => new THREE.Vector4(1e6, 1e6, 1, 0)) }, uRoofY: { value: new THREE.Vector4() },
};

export const GLSL_SHARED = /* glsl */`
uniform float uTime; uniform sampler2D uNoise, uTShadow, uNorm, uMask;
uniform vec3 uSunDir, uSunCol, uLightDir, uMoonDir, uZenith, uHorizon, uGlow; uniform float uNight, uCloud, uFog, uFogH, uFogBase, uSnow, uLeaf, uWet;
uniform vec4 uWind; uniform vec3 uPlayer; uniform sampler2D uRoof; uniform vec4 uRoofM[4], uRoofY;
float roofed(vec3 w){
  for (int i = 0; i < 4; i++) { vec2 d = w.xz - uRoofM[i].xy; if (abs(d.x) + abs(d.y) > 40.0) continue; vec2 l = vec2(d.x * uRoofM[i].z - d.y * uRoofM[i].w, d.x * uRoofM[i].w + d.y * uRoofM[i].z), c = floor(l / 3.0 + 0.5) + 8.0; float y = w.y - (i == 0 ? uRoofY.x : i == 1 ? uRoofY.y : i == 2 ? uRoofY.z : uRoofY.w);
    if (y > -0.1 && y < 2.5 && c.x > -0.5 && c.x < 15.5 && c.y > -0.5 && c.y < 15.5 && texelFetch(uRoof, ivec2(int(c.x) + i * 16, int(c.y)), 0).r > 0.5) return 1.0; }
  return 0.0;
}
vec3 skyBase(vec3 d){
  float h = max(d.y, 0.0);
  vec3 c = mix(uHorizon, uZenith, 1.0 - exp(-h * 3.4));
  float s = max(dot(d, uSunDir), 0.0);
  float low = exp(-h * 5.0);
  c += uGlow * (pow(s, 6.0) * 0.35 * (0.35 + low) + pow(s, 48.0) * 0.55 + pow(s, 400.0) * 0.9);
  float m = max(dot(d, uMoonDir), 0.0);
  c += vec3(0.10,0.14,0.22) * uNight * (pow(m, 24.0) * 0.25 + pow(m, 300.0) * 0.6);
  return c;
}
vec3 atmos(vec3 col, vec3 wp, vec3 cam){
  vec3 v = wp - cam; float dist = length(v); vec3 d = v / max(dist, 0.001);
  float dy = max(abs(v.y), 0.01) * (v.y < 0.0 ? -1.0 : 1.0);
  float hInt = exp(-max(cam.y - uFogBase, -20.0) * uFogH) * (1.0 - exp(-dy * uFogH)) / (dy * uFogH);
  float f = 1.0 - exp(-dist * uFog * (0.35 + 1.6 * clamp(hInt, 0.0, 3.0)));
  vec3 fc = skyBase(normalize(vec3(d.x, max(d.y, 0.0) * 0.6 + 0.03, d.z)));
  return mix(col, fc, clamp(f, 0.0, 0.985));
}
float sunOcc(vec3 wp){
  vec2 uv = wp.xz / 2048.0 + 0.5;
  vec2 ts = texture2D(uTShadow, uv).rg; // r: 해가 드는 정도, g: 그림자가 닿는 높이
  float t = (any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) ? 1.0 : max(ts.r, smoothstep(ts.g - 1.0, ts.g + 5.0, wp.y));
  float c = texture2D(uNoise, (wp.xz + uLightDir.xz / max(uLightDir.y, 0.15) * (400.0 - wp.y)) / 1700.0 + uWind.xy * uTime * 0.0012).r;
  return t * mix(1.0, 0.42, smoothstep(0.62 - uCloud * 0.42, 0.78 - uCloud * 0.36, c));
}
`;
const WPOS = /* glsl */`
vec3 fragWorld(){ return cameraPosition - (vec4(vViewPosition, 0.0) * viewMatrix).xyz; }
`;

// 표준 재질에 공통 셰이더를 끼운다. h: { vsPars, vsNormal, vs, vsPost, fsPars, color, normal, rough, emissive, post, uniforms, key }
export function patch(mat, h = {}) {
  mat.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, U, h.uniforms || {});
    let v = sh.vertexShader, f = sh.fragmentShader;
    v = v.replace('#include <common>', '#include <common>\nuniform float uTime, uSnow, uLeaf; uniform vec4 uWind; uniform vec3 uPlayer; uniform sampler2D uNoise, uNorm, uMask; uniform highp sampler2D uHeight;\n' + (h.vsPars || ''));
    if (h.vsNormal) v = v.replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n' + h.vsNormal);
    if (h.vs) v = v.replace('#include <begin_vertex>', '#include <begin_vertex>\n' + h.vs);
    if (h.vsPost) v = v.replace('#include <project_vertex>', '#include <project_vertex>\n' + h.vsPost);
    f = f.replace('#include <common>', '#include <common>\n' + GLSL_SHARED + WPOS + (h.fsPars || ''));
    f = f.replace('#include <color_fragment>', '#include <color_fragment>\nvec3 wpos = fragWorld();\n' + (h.color || ''));
    if (h.rough) f = f.replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + h.rough);
    if (h.normal) f = f.replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + h.normal);
    if (h.emissive) f = f.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + h.emissive);
    const lb = THREE.ShaderChunk.lights_fragment_begin.replace('getSunLightInfo( sunLight, directLight );', 'getSunLightInfo( sunLight, directLight ); directLight.color *= sunOcc(wpos);');
    f = f.replace('#include <lights_fragment_begin>', lb);
    if (h.post) f = f.replace('#include <opaque_fragment>', h.post + '\n#include <opaque_fragment>');
    f = f.replace('#include <fog_fragment>', 'gl_FragColor.rgb = atmos(gl_FragColor.rgb, wpos, cameraPosition);');
    sh.vertexShader = v; sh.fragmentShader = f;
  };
  mat.customProgramCacheKey = () => h.key || 'base';
  return mat;
}
// 건물, 바위, 도구처럼 위쪽에 눈이 쌓이는 일반 물체
export const SNOW_COLOR = /* glsl */`
{ vec3 sN = normalize((vec4(normalize(vNormal), 0.0) * viewMatrix).xyz);
  float sn = texture2D(uNoise, wpos.xz * 0.31).r;
  float sw = smoothstep(0.55, 0.8, sN.y + (sn - 0.5) * 0.5) * smoothstep(0.02, 0.5, uSnow + smoothstep(195.0, 245.0, wpos.y)); if (sw > 0.01) sw *= 1.0 - roofed(wpos);
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.80, 0.85, 0.92), sw * SNOW_K); }
`;
export function solid(opts, h = {}) {
  const m = new THREE.MeshStandardMaterial({ roughness: 0.9, metalness: 0, ...opts });
  const k = h.snow === undefined ? 1 : h.snow;
  return patch(m, { ...h, color: (h.color || '') + (k ? SNOW_COLOR.replace('SNOW_K', k.toFixed(2)) : ''), key: (h.key || 'solid') + k });
}
