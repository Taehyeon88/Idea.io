// 호수, 연못, 개울, 폭포. 화면에 이미 그려진 풍경을 비추고 굴절시킨다. 추워지면 고인 물이 언다.
import * as THREE from 'three';
import { U, GLSL_SHARED } from '../core/gl.js';
import { LAKE, POND, STREAM } from './terrain.js';

const FS = GLSL_SHARED + /* glsl */`
uniform sampler2D tC, tD; uniform vec2 uRes; uniform mat4 uInv, uProj, uView; uniform float uFreeze, uMode; uniform vec3 uAmb;
varying vec3 vW; varying vec2 vUv; varying float vSlope;
vec3 viewAt(vec2 u){ float d = texture2D(tD, u).r; vec4 p = uInv * vec4(vec3(u, d) * 2.0 - 1.0, 1.0); return p.xyz / p.w; }
void main(){
  vec2 uv = gl_FragCoord.xy / uRes; vec3 cam = cameraPosition; vec3 V = normalize(cam - vW); float dist = length(cam - vW);
  float turb = 0.0; vec3 N; float t = uTime;
  if (uMode < 0.5) {
    vec2 w = uWind.xy; vec2 a = texture2D(uNoise, vW.xz / 7.0 + w * t * 0.045).gb - 0.5, b = texture2D(uNoise, vW.xz / 2.3 - w.yx * t * 0.07).gb - 0.5, c = texture2D(uNoise, vW.xz / 31.0 + w * t * 0.02).gb - 0.5;
    N = normalize(vec3(a.x * 0.8 + b.x * 0.45 + c.x * 0.5, 0.0, a.y * 0.8 + b.y * 0.45 + c.y * 0.5) * (0.10 + 0.16 * uWind.z) + vec3(0.0, 1.0, 0.0));
  } else {
    turb = smoothstep(0.035, 0.45, vSlope); float sp = 0.9 + 3.6 * turb;
    vec2 q = vec2(vUv.x * 3.2, vUv.y); vec2 a = texture2D(uNoise, vec2(q.x / 5.0, (q.y - t * sp) / 9.0)).gb - 0.5, b = texture2D(uNoise, vec2(q.x / 2.1 + 0.3, (q.y - t * sp * 1.35) / 4.0)).gb - 0.5;
    N = normalize(vec3(a.x + b.x, 0.0, a.y + b.y) * (0.45 + 0.6 * turb) + vec3(0.0, 1.0, 0.0));
  }
  float ice = 0.0; vec4 cr = texture2D(uNoise, vW.xz / 9.0);
  if (uFreeze > 0.0) { ice = smoothstep(0.0, 0.18, uFreeze * 1.25 - texture2D(uNoise, vW.xz / 19.0).r * 0.9); N = normalize(mix(N, vec3((cr.gb - 0.5) * 0.10, 1.0).xzy, ice)); }
  vec3 bg0 = viewAt(uv); float vz = -(uView * vec4(vW, 1.0)).z; float thick = max(0.0, -bg0.z - vz);
  vec2 off = N.xz * 0.045 * clamp(thick, 0.0, 1.5) / (1.0 + vz * 0.06) * (1.0 - ice * 0.7); vec2 ru = clamp(uv + off, 0.001, 0.999);
  vec3 bg = viewAt(ru); if (-bg.z < vz) { ru = uv; bg = bg0; } thick = max(0.0, -bg.z - vz);
  vec3 base = texture2D(tC, ru).rgb; float occ = sunOcc(vW);
  vec3 scat = (uAmb * 0.42 + uSunCol * occ * max(uLightDir.y, 0.05) * 0.10) * vec3(0.075, 0.17, 0.15);
  vec3 abs3 = exp(-thick * vec3(0.62, 0.27, 0.24)); vec3 col = base * abs3 + scat * (1.0 - abs3);
  // 화면 공간 반사
  vec3 R = reflect(-V, N); R.y = abs(R.y) + 0.01; vec3 refl = skyBase(normalize(R));
  vec3 vo = (uView * vec4(vW, 1.0)).xyz, vd = normalize((uView * vec4(R, 0.0)).xyz); float st = 0.25 + vz * 0.02, k = st * fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(0.0671, 0.00583)))), prev = 0.0;
  for (int i = 0; i < 34; i++) { prev = k; k += st; st *= 1.16; vec3 p = vo + vd * k; vec4 c = uProj * vec4(p, 1.0); if (c.w < 0.1) break; vec2 u = c.xy / c.w * 0.5 + 0.5; if (u.x < 0.0 || u.x > 1.0 || u.y < 0.0 || u.y > 1.0) break;
    float dz = viewAt(u).z - p.z; if (dz > 0.0 && dz < st * 2.4 + 0.6) { float lo = prev, hi = k; for (int j = 0; j < 5; j++) { float m = 0.5 * (lo + hi); vec3 pm = vo + vd * m; vec4 cm = uProj * vec4(pm, 1.0); u = cm.xy / cm.w * 0.5 + 0.5; if (viewAt(u).z > pm.z) hi = m; else lo = m; } vec2 e = smoothstep(vec2(0.0), vec2(0.1), u) * smoothstep(vec2(0.0), vec2(0.1), 1.0 - u); if (texture2D(tD, u).r < 0.99999) refl = mix(refl, texture2D(tC, u).rgb, e.x * e.y); break; } }
  float F = 0.02 + 0.98 * pow(1.0 - max(dot(N, V), 0.0), 5.0); F = clamp(F * (1.0 - turb * 0.5), 0.0, 0.95);
  vec3 iceC = (uAmb * 0.75 + uSunCol * occ * max(uLightDir.y, 0.05) * 0.32); vec3 iceA = mix(vec3(0.16,0.27,0.32), vec3(0.52,0.64,0.70), smoothstep(0.35, 0.75, cr.r));
  iceA = mix(iceA, vec3(0.85,0.92,0.96), smoothstep(0.10, 0.0, texture2D(uNoise, vW.xz / 14.0 + cr.gb * 0.03).a) * 0.75); iceA = mix(iceA, vec3(0.80,0.85,0.92), smoothstep(0.55, 0.9, uSnow * 0.75 + cr.r * 0.5));
  col = mix(col, mix(base * exp(-thick * vec3(1.4, 0.7, 0.6)), iceC * iceA, 0.72), ice);
  col = mix(col, refl, F * mix(1.0, 0.55, ice));
  vec3 Hh = normalize(uLightDir + V); col += uSunCol * occ * pow(max(dot(N, Hh), 0.0), 520.0) * 2.4 * (1.0 - ice * 0.6);
  float edge = 1.0 - smoothstep(0.0, uMode < 0.5 ? 0.10 : 0.16, thick); float fn = texture2D(uNoise, uMode < 0.5 ? vW.xz / 1.7 + t * 0.03 : vec2(vUv.x * 1.6, (vUv.y - t * (1.6 + 3.8 * turb)) / 2.6)).r;
  float foam = edge * smoothstep(0.50, 0.66, fn) * 0.22 * (1.0 - ice); if (uMode > 0.5) { float f2 = texture2D(uNoise, vec2(vUv.x * 0.8 + 0.2, (vUv.y - t * (1.2 + 5.0 * turb)) / 7.0)).r; foam += turb * smoothstep(0.62 - turb * 0.42, 0.80 - turb * 0.2, fn * 0.55 + f2 * 0.5); }
  col = mix(col, uAmb * 0.62 + uSunCol * occ * 0.20, clamp(foam, 0.0, 0.93));
  float a = uMode < 0.5 ? max(ice, smoothstep(0.0, 0.07, thick)) : smoothstep(0.0, 0.10, thick + turb * 0.3) * smoothstep(0.0, 0.06, vUv.x) * smoothstep(1.0, 0.94, vUv.x);
  gl_FragColor = vec4(atmos(col, vW, cam), a);
}`;
export class Water {
  constructor(scene) {
    this.common = { tC: { value: null }, tD: { value: null }, uRes: { value: new THREE.Vector2() }, uInv: { value: new THREE.Matrix4() }, uProj: { value: new THREE.Matrix4() }, uView: { value: new THREE.Matrix4() }, uAmb: { value: new THREE.Color() } };
    const mk = (mode, fr) => new THREE.ShaderMaterial({ uniforms: { ...U, ...this.common, uMode: { value: mode }, uFreeze: fr }, transparent: true, side: THREE.DoubleSide,
      vertexShader: 'attribute float slope; varying vec3 vW; varying vec2 vUv; varying float vSlope; void main(){ vUv = uv; vSlope = slope; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }', fragmentShader: FS });
    this.lakeIce = { value: 0 }; this.pondIce = { value: 0 }; const none = { value: 0 };
    const disc = (r, n) => { const g = new THREE.CircleGeometry(r, n); g.rotateX(-Math.PI / 2); g.setAttribute('slope', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count), 1)); return g; };
    this.lake = new THREE.Mesh(disc(300, 64), mk(0, this.lakeIce)); this.lake.position.set(LAKE.x, LAKE.level, LAKE.z);
    this.pond = new THREE.Mesh(disc(POND.r + 12, 48), mk(0, this.pondIce)); this.pond.position.set(POND.x, POND.low, POND.z);
    const p = [], uv = [], sl = [], ix = []; let L = 0; const M = 6;
    STREAM.forEach((s, i) => {
      const a = STREAM[Math.max(0, i - 2)], b = STREAM[Math.min(STREAM.length - 1, i + 2)], dx = b.x - a.x, dz = b.z - a.z, l = Math.hypot(dx, dz) || 1; if (i) L += Math.hypot(s.x - STREAM[i - 1].x, s.z - STREAM[i - 1].z, s.y - STREAM[i - 1].y);
      const w = s.w + 2.6; for (let k = 0; k <= M; k++) { const q = (k / M * 2 - 1) * w; p.push(s.x - dz / l * q, s.y + (1 - (q / w) ** 2) * 0.05, s.z + dx / l * q); uv.push(k / M, L); sl.push(Math.max(0, s.slope)); }
      if (i) for (let k = 0; k < M; k++) { const q = i * (M + 1) + k, r = q - M - 1; ix.push(r, q, r + 1, r + 1, q, q + 1); }
    });
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('slope', new THREE.Float32BufferAttribute(sl, 1)); g.setIndex(ix);
    this.stream = new THREE.Mesh(g, mk(1, none)); this.stream.frustumCulled = false; this.stream.renderOrder = 1; this.lake.renderOrder = 2; this.pond.renderOrder = 3; scene.add(this.lake, this.pond, this.stream); this.level = 0;
  }
  prepare(post, camera, amb) { const c = this.common; c.tC.value = post.A.texture; c.tD.value = post.A.depthTexture; c.uRes.value.set(post.w, post.h); c.uInv.value.copy(camera.projectionMatrixInverse); c.uProj.value.copy(camera.projectionMatrix); c.uView.value.copy(camera.matrixWorldInverse); c.uAmb.value.copy(amb.color).multiplyScalar(amb.intensity * 0.42); }
  setPond(t) { this.level = t; this.pond.position.y = POND.low - 0.03 + (POND.high - POND.low) * t; }
  // 그 자리의 수면 높이. 물이 없으면 -Infinity
  surfaceAt(x, z) {
    let y = -Infinity; if (Math.hypot(x - LAKE.x, z - LAKE.z) < 300) y = LAKE.level;
    if (Math.hypot(x - POND.x, z - POND.z) < POND.r + 10) y = Math.max(y, this.pond.position.y);
    if (x > -345 && x < 330) { let m = 1e9, b = null; for (let i = 0; i < STREAM.length; i += 3) { const s = STREAM[i], d = (s.x - x) ** 2 + (s.z - z) ** 2; if (d < m) { m = d; b = s; } } if (b && m < (b.w + 1.6) ** 2) y = Math.max(y, b.y); }
    return y;
  }
  iceAt(x, z) { if (this.pondIce.value > 0.92 && Math.hypot(x - POND.x, z - POND.z) < POND.r + 10) return this.pond.position.y; if (this.lakeIce.value > 0.92 && Math.hypot(x - LAKE.x, z - LAKE.z) < 300) return LAKE.level; return -Infinity; }
}
