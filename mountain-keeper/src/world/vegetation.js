// 나무, 덤불, 갈대, 바위, 풀. 모양은 모두 여기서 만들고 거리별로 나눠 그린다.
import * as THREE from 'three';
import { clamp, lerp, smooth, rng, noise2, noise3, TAU } from '../core/util.js';
import { U, patch, solid } from '../core/gl.js';
import { heightAt, slopeAt, forestAt, maskAt, shadeMask, refreshMask, streamDist, cliffZ, LAKE, POND, CABIN, STREAM, LOOKOUT, HALF, GROUND_GLSL } from './terrain.js';

// ---------- 잎 그림: R 밝기, G 잎(1)·가지(0), A 모양. 칸 0 낙엽송, 1 가문비, 2 자작, 3 덤불
function makeAtlas() {
  const Z = 2, S = 256, c = document.createElement('canvas'); c.width = S * 4 * Z; c.height = S * Z; const x = c.getContext('2d', { willReadFrequently: true }), r = rng(99);
  const leaf = v => { const g = Math.floor(v * 255); return `rgb(${g},255,0)`; }, twig = 'rgb(120,0,0)';
  const line = (a, b, p, q, w, s) => { x.strokeStyle = s; x.lineWidth = w; x.beginPath(); x.moveTo(a, b); x.lineTo(p, q); x.stroke(); };
  x.lineCap = 'round'; x.scale(Z, Z);
  const cell = (i, f) => { x.save(); x.beginPath(); x.rect(i * S, 0, S, S); x.clip(); x.translate(i * S, S / 2); f(); x.restore(); };
  cell(0, () => { // 낙엽송: 잔가지마다 바늘잎 다발
    line(2, 0, 244, 0, 5, twig); const T = [];
    for (let i = 0; i < 26; i++) { const t = i / 25, px = 10 + t * 232, sd = i % 2 ? 1 : -1, L = (1 - t * 0.75) * 104 * r.range(0.65, 1), a = sd * r.range(0.75, 1.15), ex = px + Math.cos(a) * L * 0.75, ey = Math.sin(a) * L; line(px, 0, ex, ey, 2.4, twig); for (let k = 0.16; k <= 1.02; k += 0.17) T.push([px + (ex - px) * k, ey * k]); }
    for (let i = 0; i < 17; i++) T.push([12 + i * 14, r.range(-3, 3)]);
    for (const [a, b] of T) { const l = r.range(0.55, 1); for (let k = 0; k < 12; k++) { const q = k / 12 * TAU + r(), R = r.range(7, 13.5); line(a, b, a + Math.cos(q) * R, b + Math.sin(q) * R, 1.15, leaf(l * r.range(0.8, 1))); } }
  });
  cell(1, () => { // 가문비: 촘촘한 바늘
    line(2, 0, 246, 0, 6, twig);
    for (let i = 0; i < 17; i++) { const t = i / 16, px = 6 + t * 236, sd = i % 2 ? 1 : -1, L = (1 - t * 0.8) * 112 * r.range(0.8, 1), a = sd * 0.85, ex = px + Math.cos(a) * L * 0.8, ey = Math.sin(a) * L; line(px, 0, ex, ey, 3, twig);
      for (let k = 0; k < 1.02; k += 0.034) { const qx = px + (ex - px) * k, qy = ey * k, l = r.range(0.45, 1); for (const s of [-1, 1]) { const q = Math.atan2(ey, ex - px) + s * 0.85; line(qx, qy, qx + Math.cos(q) * 10.5, qy + Math.sin(q) * 10.5, 1.35, leaf(l)); } } }
  });
  cell(2, () => { // 자작: 둥근 잎
    line(2, 0, 236, 0, 3.4, twig);
    for (let i = 0; i < 20; i++) { const t = i / 19, px = 14 + t * 220, sd = i % 2 ? 1 : -1, L = r.range(50, 108) * (1 - t * 0.5), a = sd * r.range(0.6, 1.2), ex = px + Math.cos(a) * L, ey = Math.sin(a) * L; line(px, 0, ex, ey, 1.8, twig);
      for (let k = 0.15; k < 1.06; k += 0.12) { x.fillStyle = leaf(r.range(0.5, 1)); x.save(); x.translate(px + (ex - px) * k + r.range(-7, 7), ey * k + r.range(-7, 7)); x.rotate(r() * TAU); x.beginPath(); x.ellipse(0, 0, 7.2, 5, 0, 0, TAU); x.fill(); x.restore(); } }
  });
  cell(3, () => { // 덤불: 작은 타원잎이 촘촘하다
    for (let b = 0; b < 9; b++) { const a = lerp(-0.75, 0.75, b / 8), L = r.range(170, 240); let px = 4, py = 0; for (let k = 0; k < 13; k++) { const q = a * (1 - k * 0.03) + r.range(-0.12, 0.12), nx = px + Math.cos(q) * L / 13, ny = clamp(py + Math.sin(q) * L / 13, -116, 116); line(px, py, nx, ny, 2.6, twig); px = nx; py = ny; if (k > 2) for (const s of [-1, 1, 0.4]) { x.fillStyle = leaf(r.range(0.45, 1)); x.save(); x.translate(px, py); x.rotate(q + s * 0.9); x.beginPath(); x.ellipse(10, 0, 10, 4.8, 0, 0, TAU); x.fill(); x.restore(); } } }
  });
  const d = x.getImageData(0, 0, S * 4 * Z, S * Z), p = d.data; for (let i = 0; i < p.length; i += 4) if (p[i + 3] < 20) { p[i] = 170; p[i + 1] = 255; p[i + 2] = 0; }
  const t = new THREE.DataTexture(new Uint8Array(p.buffer.slice(0)), S * 4 * Z, S * Z); t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.needsUpdate = true; return t;
}

// ---------- 모양 조립기
export class Geo {
  constructor() { this.p = []; this.n = []; this.u = []; this.k = []; this.i = []; }
  v(p, n, u, k) { this.p.push(p[0], p[1], p[2]); this.n.push(n[0], n[1], n[2]); this.u.push(u[0], u[1]); this.k.push(k[0], k[1], k[2]); return this.p.length / 3 - 1; }
  tube(path, seg, kind) { // path: [{p:[x,y,z], r}]
    const st = this.p.length / 3; path.forEach((q, j) => { for (let s = 0; s <= seg; s++) { const a = s / seg * TAU, c = Math.cos(a), d = Math.sin(a); this.v([q.p[0] + c * q.r, q.p[1], q.p[2] + d * q.r], [c, 0.12, d], [s / seg, q.p[1]], [kind, q.ao ?? 1, q.sw ?? 0]); } });
    for (let j = 0; j < path.length - 1; j++) for (let s = 0; s < seg; s++) { const a = st + j * (seg + 1) + s, b = a + seg + 1; this.i.push(a, b, a + 1, a + 1, b, b + 1); }
  }
  card(o, dir, side, L, W, cell, kind, ao0, ao1, sw, ctr, droop = 0) { // 가지 하나. 가운데를 꺾어 처지게 한다
    const st = this.p.length / 3; for (let a = 0; a <= 2; a++) for (let b = 0; b <= 1; b++) {
      const t = a / 2, s = b * 2 - 1, y = -droop * t * t * L, q = [o[0] + dir[0] * L * t + side[0] * W * s * 0.5, o[1] + dir[1] * L * t + side[1] * W * s * 0.5 + y, o[2] + dir[2] * L * t + side[2] * W * s * 0.5];
      let n = [q[0] - ctr[0], (q[1] - ctr[1]) * 0.7 + 0.35, q[2] - ctr[2]]; const l = Math.hypot(...n) || 1; n = n.map(e => e / l); this.v(q, n, [(cell + 0.02 + t * 0.96) / 4, 0.02 + b * 0.96], [kind, lerp(ao0, ao1, t), sw * (0.3 + t)]);
    }
    this.i.push(st, st + 2, st + 1, st + 1, st + 2, st + 3, st + 2, st + 4, st + 3, st + 3, st + 4, st + 5);
  }
  build() { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(this.n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(this.u, 2)); g.setAttribute('aV', new THREE.Float32BufferAttribute(this.k, 3)); g.setIndex(this.i); return g; }
}
// kind: 0 껍질(갈색) 1 껍질(자작) 2 낙엽송 3 가문비 4 자작잎 5 덤불 6 이끼 낀 마른 나무
function conifer(seed, H, R, lod, larch) {
  const g = new Geo(), r = rng(seed), bend = r.range(-0.3, 0.3), bz = r.range(-0.3, 0.3), tr = H * 0.021 + 0.03, at = t => [bend * t * t, H * t, bz * t * t];
  const segs = lod ? 3 : 7, path = []; for (let i = 0; i <= segs; i++) { const t = i / segs; path.push({ p: at(t), r: tr * (1 - t * 0.93) * (i === 0 ? 1.45 : 1), ao: 0.45 + 0.4 * (1 - t), sw: t * t }); } path[0].p[1] = -0.5; g.tube(path, lod ? 4 : 8, 0);
  const wh = lod ? 16 : larch ? 27 : 30, cell = larch ? 0 : 1, kind = larch ? 2 : 3, t0 = larch ? 0.2 : 0.09;
  for (let w = 0; w < wh; w++) {
    const f = w / (wh - 1), t = lerp(t0, 0.975, Math.pow(f, 0.92)), c = at(t), prof = larch ? Math.pow(1 - f, 0.72) * smooth(-0.35, 0.14, f) : Math.pow(1 - f, 0.86), n = lod ? 4 : f > 0.85 ? 4 : larch ? 5 : 6, a0 = r() * TAU;
    for (let k = 0; k < n; k++) {
      const a = a0 + k / n * TAU + r.range(-0.25, 0.25), L = (R * prof + 0.22) * r.range(0.72, 1.12), up = larch ? r.range(-0.12, 0.22) : r.range(-0.34, -0.08) + f * 0.5, h = Math.sqrt(1 - Math.min(0.8, up * up)), d = [Math.cos(a) * h, up, Math.sin(a) * h], ro = larch ? r.range(-0.95, 0.95) : r.range(-0.45, 0.45), s = [-Math.sin(a) * Math.cos(ro), Math.sin(ro), Math.cos(a) * Math.cos(ro)], W = L * (larch ? 0.80 : 0.74) * (lod ? 1.35 : 1);
      g.card(c, d, s, L, W, cell, kind, 0.34, 1, t * 0.5 + 0.1, at(t - 0.02), larch ? 0.16 : 0.22);
      if (!lod) g.card(c, d, [Math.sin(a) * Math.sin(ro), Math.cos(ro), -Math.cos(a) * Math.sin(ro)], L * 0.94, W * 0.72, cell, kind, 0.34, 0.95, t * 0.5 + 0.1, at(t - 0.02), larch ? 0.16 : 0.22);
    }
  }
  const top = at(0.95); for (let k = 0; k < (lod ? 1 : 3); k++) { const a = k / 3 * Math.PI; g.card(top, [0, 1, 0], [Math.cos(a), 0, Math.sin(a)], H * 0.075, H * 0.05, cell, kind, 0.9, 1, 0.8, at(0.9)); }
  return g.build();
}
function birch(seed, H, lod) {
  const g = new Geo(), r = rng(seed), b1 = r.range(-0.7, 0.7), b2 = r.range(-0.7, 0.7), at = t => [b1 * t * t, H * t, b2 * t * t], path = []; for (let i = 0; i <= (lod ? 3 : 8); i++) { const t = i / (lod ? 3 : 8); path.push({ p: at(t), r: 0.15 * (1 - t * 0.86) * (i ? 1 : 1.35), ao: 0.9, sw: t * t }); } path[0].p[1] = -0.5; g.tube(path, lod ? 4 : 8, 1);
  const n = lod ? 26 : 95; for (let i = 0; i < n; i++) { const t = lerp(0.34, 0.98, Math.pow((i + 0.5) / n, 0.8)), a = i * 2.39996 + r.range(-0.3, 0.3), prof = Math.sin(clamp((t - 0.25) / 0.78) * Math.PI) * 0.75 + 0.3, up = r.range(-0.1, 0.75), h = Math.sqrt(1 - up * up), L = 1.85 * prof * r.range(0.65, 1.1) * (lod ? 1.25 : 1), d = [Math.cos(a) * h, up, Math.sin(a) * h], c = at(t); g.card(c, d, [-Math.sin(a), r.range(-0.7, 0.7), Math.cos(a)], L, L * (lod ? 1.25 : 0.85), 2, 4, 0.45, 1, 0.25 + t * 0.6, at(t - 0.03), 0.28); }
  return g.build();
}
function bush(seed, lod) { const g = new Geo(), r = rng(seed), n = lod ? 7 : 26; for (let i = 0; i < n; i++) { const a = i * 2.39996, up = r.range(0.25, 0.95), h = Math.sqrt(1 - up * up), L = r.range(0.6, 1.05); g.card([Math.cos(a) * 0.1, -0.05, Math.sin(a) * 0.1], [Math.cos(a) * h, up, Math.sin(a) * h], [-Math.sin(a), r.range(-0.4, 0.4), Math.cos(a)], L, L * (lod ? 1.2 : 0.75), 3, 5, 0.25, 1, 0.4, [0, 0.2, 0], 0.2); } return g.build(); }
function reed(seed, lod) { // 갈대: 줄기, 긴 잎, 이삭
  const g = new Geo(), r = rng(seed), n = lod ? 7 : 20;
  for (let i = 0; i < n; i++) { const a = r() * TAU, R = Math.sqrt(r()) * 0.55, x = Math.cos(a) * R, z = Math.sin(a) * R, h = r.range(1.3, 2.35), lx = r.range(-0.35, 0.35), lz = r.range(-0.35, 0.35), w = lod ? 0.035 : 0.014, st = g.p.length / 3, q = r() * TAU, sx = Math.cos(q) * w, sz = Math.sin(q) * w;
    for (let k = 0; k <= 3; k++) { const t = k / 3, px = x + lx * t * t, pz = z + lz * t * t; for (const s of [-1, 1]) g.v([px + sx * s, h * t - 0.1, pz + sz * s], [0, 1, 0], [s, t], [7, 0.35 + t * 0.65, t * 1.1]); if (k) { const b = st + k * 2; g.i.push(b - 2, b - 1, b, b, b - 1, b + 1); } }
    const tx = x + lx, tz = z + lz; for (let p = 0; p < 2; p++) { const s2 = g.p.length / 3, c = Math.cos(q + p * 1.57), s = Math.sin(q + p * 1.57), W = 0.05; g.v([tx - c * W, h - 0.16, tz - s * W], [0, 1, 0], [0, 0], [8, 0.8, 1.1]); g.v([tx + c * W, h - 0.16, tz + s * W], [0, 1, 0], [1, 0], [8, 0.8, 1.1]); g.v([tx - c * W * 0.6 + lx * 0.25, h + 0.17, tz - s * W * 0.6 + lz * 0.25], [0, 1, 0], [0, 1], [8, 1, 1.3]); g.v([tx + c * W * 0.6 + lx * 0.25, h + 0.17, tz + s * W * 0.6 + lz * 0.25], [0, 1, 0], [1, 1], [8, 1, 1.3]); g.i.push(s2, s2 + 1, s2 + 2, s2 + 2, s2 + 1, s2 + 3); }
    if (!lod) for (let k = 0; k < 2; k++) { const t = r.range(0.25, 0.7), b = r() * TAU, L = r.range(0.3, 0.55), o = [x + lx * t * t, h * t, z + lz * t * t], s3 = g.p.length / 3; g.v([o[0], o[1], o[2] - 0.012], [0, 1, 0], [0, 0], [7, 0.6, t]); g.v([o[0], o[1] + 0.02, o[2] + 0.012], [0, 1, 0], [1, 0], [7, 0.6, t]); g.v([o[0] + Math.cos(b) * L, o[1] + L * 0.35, o[2] + Math.sin(b) * L], [0, 1, 0], [0.5, 1], [7, 1, 1.2]); g.i.push(s3, s3 + 1, s3 + 2); }
  } return g.build();
}
export function rockGeo(seed, detail, flat = 0.75) {
  const g = new THREE.IcosahedronGeometry(1, detail), p = g.attributes.position, r = rng(seed), planes = Array.from({ length: 9 }, () => { const v = new THREE.Vector3(r.range(-1, 1), r.range(-0.6, 1), r.range(-1, 1)).normalize(); return [v, r.range(0.62, 0.92)]; }), v = new THREE.Vector3(), key = new Map(), idx = [], P = [];
  for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const k = `${v.x.toFixed(4)},${v.y.toFixed(4)},${v.z.toFixed(4)}`; let id = key.get(k); if (id === undefined) { id = P.length / 3; key.set(k, id); let m = 1; for (const [n, d] of planes) { const q = v.dot(n); if (q > 0) m = Math.min(m, d / q); } m = m * (1 + 0.10 * noise3(v.x * 2.3 + seed, v.y * 2.3, v.z * 2.3)) + 0.03 * noise3(v.x * 7 + seed, v.y * 7, v.z * 7); P.push(v.x * m, v.y * m * flat, v.z * m); } idx.push(id); }
  const o = new THREE.BufferGeometry(); o.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); o.setIndex(idx); o.computeVertexNormals(); return o;
}

const LEAF_FS = /* glsl */`
varying vec3 vV; varying vec3 vTint; varying float vSeed;
vec3 leafColor(float kind, float lum, vec3 tint){
  vec3 a = vec3(0.60,0.335,0.045), b = vec3(0.70,0.44,0.09);
  if (kind > 2.5) { a = vec3(0.042,0.082,0.034); b = vec3(0.085,0.128,0.050); }
  if (kind > 3.5) { a = vec3(0.64,0.40,0.055); b = vec3(0.76,0.52,0.09); }
  if (kind > 4.5) { a = vec3(0.30,0.075,0.040); b = vec3(0.34,0.20,0.055); }
  vec3 lc = mix(a, b, tint.r); if (abs(kind - 3.0) > 0.1) lc = mix(vec3(0.150,0.100,0.066), lc, clamp(uLeaf * 1.15, 0.0, 1.0)); return lc * (0.45 + 0.72 * lum) * (0.82 + 0.36 * tint.g);
}
vec3 barkColor(float kind, vec2 u, vec3 wp){
  vec4 n = texture2D(uNoise, vec2(u.x * 2.0, u.y * 0.35)); vec4 m = texture2D(uNoise, vec2(u.x * 6.0 + n.g * 0.4, u.y * 0.30));
  vec3 c = mix(vec3(0.075,0.050,0.036), vec3(0.25,0.165,0.115), n.r * 0.6 + m.r * 0.4) * (0.74 + 0.36 * smoothstep(0.0, 0.55, m.a));
  if (kind > 0.5) { float s = smoothstep(0.62, 0.70, texture2D(uNoise, vec2(u.x * 0.7, u.y * 1.9)).r); c = mix(vec3(0.60,0.57,0.52) * (0.8 + 0.3 * n.r), vec3(0.055,0.048,0.042), s); }
  return c;
}`;
function leafMaterial(atlas) {
  const m = new THREE.MeshStandardMaterial({ map: null, side: THREE.DoubleSide, roughness: 0.85, metalness: 0, alphaTest: 0.4 }); m.alphaToCoverage = true;
  return patch(m, { key: 'leaf', uniforms: { uAtlas: { value: atlas } },
    vsPars: /* glsl */`attribute vec3 aV; attribute vec3 aTint; varying vec3 vV, vTint; varying float vSeed; varying vec2 vU;`,
    vs: /* glsl */`vV = aV; vTint = aTint; vU = uv; vec3 ip = vec3(0.0);
      #ifdef USE_INSTANCING
        ip = instanceMatrix[3].xyz;
      #else
        ip = modelMatrix[3].xyz;
      #endif
      vSeed = fract(ip.x * 0.137 + ip.z * 0.731);
      { float ph = uWind.w + ip.x * 0.12 + ip.z * 0.10; float g = texture2D(uNoise, ip.xz / 170.0 - uWind.xy * uTime * 0.02).r; float s = aV.z * uWind.z * (0.25 + g);
        vec3 wd = vec3(uWind.x, 0.0, uWind.y);
        #ifdef USE_INSTANCING
          wd = normalize(vec3(dot(instanceMatrix[0].xyz, wd), 0.0, dot(instanceMatrix[2].xyz, wd)) + 1e-5);
        #endif
        transformed += wd * s * (0.28 + 0.16 * sin(ph * 1.3)) ;
        if (aV.x > 1.5) transformed += normal * s * 0.045 * sin(uTime * 4.3 + position.x * 3.0 + position.y * 2.0 + ip.x);
        if (aV.x > 4.5) { vec3 wp0 = ip + position; float d = distance(wp0.xz, uPlayer.xz); transformed.xz += normalize(wp0.xz - uPlayer.xz + 0.001) * (1.0 - smoothstep(0.2, 1.1, d)) * 0.32 * clamp(position.y, 0.0, 1.0) * step(abs(uPlayer.y - ip.y), 2.5); } }`,
    fsPars: LEAF_FS + ' uniform sampler2D uAtlas; varying vec2 vU;',
    color: /* glsl */`float isLeaf = 0.0; float lum = 1.0; if (vV.x > 1.5) { float cd = length(vViewPosition); if (cd < 3.2 && fract(sin(dot(floor(gl_FragCoord.xy), vec2(12.9898, 78.233))) * 43758.5453) > smoothstep(1.0, 3.2, cd)) discard; }
      if (vV.x > 6.5) { vec3 rc = vV.x > 7.5 ? vec3(0.36,0.255,0.17) : mix(vec3(0.22,0.17,0.055), vec3(0.50,0.36,0.15), vU.y * 0.7 + vTint.r * 0.4); diffuseColor.rgb = rc * vV.y * (0.8 + 0.4 * vTint.g); isLeaf = 0.6;
        if (vV.x > 7.5) { float al = texture2D(uNoise, vU * vec2(1.3, 0.6) + vSeed).r; diffuseColor.a = smoothstep(0.30, 0.5, al * (1.2 - abs(vU.x - 0.5) * 1.5)); } }
      else if (vV.x > 1.5) { vec4 t = texture2D(uAtlas, vU); vec2 dd = fwidth(vU) * vec2(2048.0, 512.0); float ml = max(0.0, log2(max(dd.x, dd.y))); t.a = clamp(t.a * (1.0 + ml * 0.16), 0.0, 1.0); isLeaf = t.g; lum = t.r;
        diffuseColor.a = t.a; vec3 bk = vec3(0.10,0.066,0.045);
        float shed = abs(vV.x - 3.0) < 0.1 ? 1.0 : 0.56 + 0.44 * uLeaf; float h = texture2D(uNoise, vU * vec2(9.0, 2.3) + vSeed * 7.0 + vV.y).r;
        if (isLeaf > 0.5 && h > shed * 1.1 - 0.02) discard;
        diffuseColor.rgb = mix(bk, leafColor(vV.x, lum, vTint), isLeaf) * mix(0.30, 1.0, vV.y); }
      else diffuseColor.rgb = barkColor(vV.x, vU, wpos) * vV.y;
      { vec3 sN = normalize((vec4(normalize(vNormal), 0.0) * viewMatrix).xyz); float sn = texture2D(uNoise, wpos.xz * 0.6 + wpos.y * 0.2).r; float sc = smoothstep(0.02, 0.6, uSnow) * smoothstep(0.30, 0.75, sN.y + (sn - 0.5) * 0.9) * (vV.x < 1.5 ? 0.35 : 0.92) * smoothstep(0.35, 0.7, vV.y);
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.78,0.84,0.92), sc); isLeaf *= 1.0 - sc; }`,
    normal: 'normal = normalize(vNormal);',
    post: /* glsl */`{ float bk = pow(max(dot(-geometryViewDir, (viewMatrix * vec4(uLightDir, 0.0)).xyz), 0.0), 3.0); outgoingLight += diffuseColor.rgb * uSunCol * sunOcc(wpos) * isLeaf * (0.035 + 0.17 * bk) * vV.y; }` });
}
function leafDepth(atlas) {
  const m = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide, alphaTest: 0.45 });
  m.onBeforeCompile = s => { s.uniforms.uAtlas = { value: atlas }; s.uniforms.uLeaf = U.uLeaf; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 aV; varying vec2 vU; varying float vK;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvU = uv; vK = aV.x;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D uAtlas; uniform float uLeaf; varying vec2 vU; varying float vK;').replace('#include <map_fragment>', 'if (vK > 1.5 && vK < 6.5) { vec4 t = texture2D(uAtlas, vU); diffuseColor.a = t.a; if (t.g > 0.5 && abs(vK - 3.0) > 0.1 && fract(vU.x * 91.7 + vU.y * 37.3) > uLeaf * 0.45 + 0.57) discard; }'); };
  m.customProgramCacheKey = () => 'leafdepth'; return m;
}
function impostorMaterial(tex, kind, w, h) {
  return patch(new THREE.MeshStandardMaterial({ roughness: 0.9, alphaTest: 0.35, side: THREE.DoubleSide }), { key: 'imp' + kind, uniforms: { uImp: { value: tex }, uIS: { value: new THREE.Vector2(w, h) } },
    vsPars: 'attribute vec3 aTint; varying vec3 vTint; varying float vSeed; varying vec2 vU; varying vec3 vIN; uniform vec2 uIS;',
    vsNormal: `vec3 iT = cameraPosition - instanceMatrix[3].xyz; iT.y = 0.0; iT = normalize(iT); vec3 iR = vec3(iT.z, 0.0, -iT.x);
      float iS = length(instanceMatrix[1].xyz); objectNormal = normalize(iR * position.x * 1.1 + vec3(0.0, 0.35 + position.y * 0.3, 0.0) + iT * 0.55);`,
    vs: 'vTint = aTint; vU = uv; vSeed = fract(instanceMatrix[3].x * 0.137 + instanceMatrix[3].z * 0.731); vIN = objectNormal;',
    vsPost: `{ vec3 wp = instanceMatrix[3].xyz + (iR * position.x * uIS.x + vec3(0.0, position.y * uIS.y - 0.5, 0.0)) * iS; mvPosition = viewMatrix * vec4(wp, 1.0); gl_Position = projectionMatrix * mvPosition; }`,
    fsPars: 'varying vec3 vV; varying vec3 vTint; varying float vSeed; varying vec2 vU; varying vec3 vIN; uniform sampler2D uImp;' + LEAF_FS.replace(/varying[^;]*;/g, ''),
    color: `vec4 it = texture2D(uImp, vU); it.rg /= max(it.a, 0.08); float isLeaf = step(0.5, it.g); float h = texture2D(uNoise, vU * vec2(5.0, 9.0) + vSeed * 5.0).r;
      float shed = ${kind === 3 ? '1.0' : '0.56 + 0.44 * uLeaf'}; diffuseColor.a = it.a; if (isLeaf > 0.5 && h > shed * 1.1 - 0.02) diffuseColor.a *= 0.42; isLeaf *= step(h, shed * 1.1 - 0.02);
      diffuseColor.rgb = mix(${kind === 4 ? 'vec3(0.42,0.39,0.35)' : 'vec3(0.13,0.088,0.062)'} , leafColor(${kind}.0, 0.8, vTint) * 0.92, isLeaf) * (0.25 + 0.85 * it.r);
      float sc = smoothstep(0.02, 0.6, uSnow) * (0.35 + 0.5 * h) * isLeaf; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.78,0.84,0.92), sc); isLeaf *= 1.0 - sc;`,
    normal: 'normal = normalize((viewMatrix * vec4(vIN, 0.0)).xyz);',
    post: '{ float bk = pow(max(dot(-geometryViewDir, (viewMatrix * vec4(uLightDir, 0.0)).xyz), 0.0), 3.0); outgoingLight += diffuseColor.rgb * uSunCol * sunOcc(wpos) * isLeaf * (0.035 + 0.17 * bk); }' });
}
export const ROCK_COLOR = /* glsl */`
{ vec3 rN = normalize((vec4(normalize(vNormal), 0.0) * viewMatrix).xyz); vec3 w3 = pow(abs(rN), vec3(4.0)); w3 /= w3.x + w3.y + w3.z;
  vec4 a = texture2D(uNoise, wpos.zy / 2.3) * w3.x + texture2D(uNoise, wpos.xz / 2.3) * w3.y + texture2D(uNoise, wpos.xy / 2.3) * w3.z; vec4 b = texture2D(uNoise, wpos.zy / 0.55) * w3.x + texture2D(uNoise, wpos.xz / 0.55) * w3.y + texture2D(uNoise, wpos.xy / 0.55) * w3.z;
  vec3 c = mix(vec3(0.150,0.143,0.142), vec3(0.385,0.350,0.300), smoothstep(0.3, 0.7, a.r)) * (0.62 + 0.65 * b.r) * (0.78 + 0.25 * smoothstep(0.0, 0.3, a.a));
  c = mix(c, vec3(0.34,0.31,0.10), smoothstep(0.60, 0.72, b.r * 0.5 + a.r * 0.5) * 0.55 * smoothstep(0.0, 0.6, rN.y)); c = mix(c, vec3(0.10,0.115,0.035), smoothstep(0.55, 0.9, rN.y + (a.r - 0.5)) * 0.5);
  diffuseColor.rgb *= c; rockD = (b.gb - 0.5) * 0.8 + (a.gb - 0.5) * 0.9; }`;
export const rockMat = (tint = 0xffffff, extra = '', key = '') => solid({ color: tint, roughness: 0.88 }, { key: 'rock' + key, fsPars: 'vec2 rockD;', color: ROCK_COLOR + extra, normal: 'normal = normalize(normal + (viewMatrix * vec4(rockD.x, 0.0, rockD.y, 0.0)).xyz * 0.8);' });

// ---------- 거리별 인스턴스 묶음
export class Scatter {
  constructor(scene, lods, { cap, cast = 0, tint = false } = {}) { this.items = []; this.lods = lods; this.scene = scene; this.tint = tint; this.cast = cast; this.dirty = true;
    lods.forEach((l, i) => { const g = l.geo.clone(); l.cap = l.cap || cap || 2000; if (tint) g.setAttribute('aTint', new THREE.InstancedBufferAttribute(new Float32Array(l.cap * 3), 3)); const m = new THREE.InstancedMesh(g, l.mat, l.cap); m.frustumCulled = false; m.castShadow = i <= cast && l.shadow !== false; m.receiveShadow = l.receive !== false; if (l.depth) m.customDepthMaterial = l.depth; m.count = 0; l.mesh = m; scene.add(m); }); }
  add(it) { const c = Math.cos(it.r || 0), s = Math.sin(it.r || 0), k = it.s, ky = k * (it.sy || 1); const e = [c * k, 0, -s * k, 0, 0, ky, 0, 0, s * k, 0, c * k, 0, it.x, it.y, it.z, 1]; if (it.q) { new THREE.Matrix4().compose(new THREE.Vector3(it.x, it.y, it.z), it.q, new THREE.Vector3(k, ky, k)).toArray(e); } it.m = e; it.on = it.on ?? true; it.id = this.items.length; this.items.push(it); return it; }
  update(cam) { const L = this.lods, n = L.length; for (const l of L) l.n = 0;
    for (const it of this.items) { if (!it.on) continue; const d = Math.hypot(it.x - cam.x, it.z - cam.z) / (it.v || 1); let j = 0; while (j < n && d > L[j].d) j++; if (j === n) continue; const l = L[j]; if (l.n >= l.cap) continue; l.mesh.instanceMatrix.array.set(it.m, l.n * 16); if (this.tint) l.mesh.geometry.attributes.aTint.array.set(it.t, l.n * 3); l.n++; }
    for (const l of L) { const m = l.mesh; m.count = l.n; if (!l.n) continue; const u = (a, k) => { a.clearUpdateRanges(); a.addUpdateRange(0, l.n * k); a.needsUpdate = true; }; u(m.instanceMatrix, 16); if (this.tint) u(m.geometry.attributes.aTint, 3); } }
}

function bakeImpostor(renderer, geo, atlas, w, h) {
  const rt = new THREE.WebGLRenderTarget(256, 512, { samples: 4, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter }), sc = new THREE.Scene(), cam = new THREE.OrthographicCamera(-w / 2, w / 2, h - 0.5, -0.5, 0.1, 60); cam.position.set(0, 0, 30);
  const m = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { uAtlas: { value: atlas } }, vertexShader: 'attribute vec3 aV; varying vec3 vV; varying vec2 vU; varying float vZ; void main(){ vV = aV; vU = uv; vZ = normal.z; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: 'uniform sampler2D uAtlas; varying vec3 vV; varying vec2 vU; varying float vZ; void main(){ vec4 t = texture2D(uAtlas, vU); float leaf = 0., l = .6; if (vV.x > 1.5) { if (t.a < .4) discard; leaf = t.g; l = .35 + .65 * t.r; } gl_FragColor = vec4(l * mix(.3, 1., vV.y) * (.75 + .25 * vZ), leaf, 0., 1.); }' });
  sc.add(new THREE.Mesh(geo, m)); renderer.setRenderTarget(rt); renderer.setClearColor(0xbbff00, 0); renderer.clear(); renderer.render(sc, cam); renderer.setRenderTarget(null); return rt.texture;
}

export const RES = { trees: null, bushes: null, reeds: null, rocks: null, ores: null, picks: null };
export function buildVegetation(scene, renderer, q) {
  const atlas = makeAtlas(), mat = leafMaterial(atlas), depth = leafDepth(atlas), quad = new THREE.PlaneGeometry(1, 1).translate(0, 0.5, 0), kinds = [];
  const types = [ // [가까운 모양, 먼 모양, 폭, 높이, 잎 종류]
    { f: l => conifer(11, 15, 3.1, l, true), w: 7.6, h: 16.8, k: 2, hp: 5 }, { f: l => conifer(23, 12, 2.7, l, true), w: 6.6, h: 13.6, k: 2, hp: 4 }, { f: l => conifer(37, 17.5, 3.0, l, true), w: 7.6, h: 19.5, k: 2, hp: 6 },
    { f: l => conifer(51, 14, 2.6, l, false), w: 6.4, h: 15.8, k: 3, hp: 5 }, { f: l => conifer(67, 9, 2.2, l, false), w: 5.4, h: 10.4, k: 3, hp: 4 }, { f: l => birch(81, 9.5, l), w: 6.0, h: 11.6, k: 4, hp: 3 }];
  const near = q.treeNear, mid = q.treeMid;
  for (const t of types) { const g0 = t.f(0), g1 = t.f(1), tx = bakeImpostor(renderer, g0, atlas, t.w, t.h); t.near = g0; t.sc = new Scatter(scene, [{ geo: g0, mat, depth, d: near, cap: 900 }, { geo: g1, mat, depth, d: mid, cap: 3500 }, { geo: quad, mat: impostorMaterial(tx, t.k, t.w, t.h), d: 3000, cap: 14000, shadow: false, receive: false }], { cast: 1, tint: true }); kinds.push(t); }
  const r = rng(4242), trees = [];
  const put = (x, z, ti, s) => { const t = types[ti], it = t.sc.add({ x, y: heightAt(x, z) - 0.15, z, r: r() * TAU, s, sy: r.range(0.9, 1.12), t: [r(), r(), r()] }); it.type = ti; it.hp = t.hp; it.h = t.h * s; it.rad = 0.28 * s; trees.push(it); shadeMask(x, z, 3.4 * s, 0.42); return it; };
  const st = 6.6; for (let z = -HALF + 20; z < HALF - 20; z += st) for (let x = -HALF + 20; x < HALF - 20; x += st) {
    const px = x + r.range(-0.48, 0.48) * st, pz = z + r.range(-0.48, 0.48) * st, a = r(), b = r(), f = forestAt(px, pz); if (a > f * 0.86 + 0.012) continue; if (maskAt(px, pz, 1) > 0.25) continue; const sl = slopeAt(px, pz); if (sl > 0.75) continue;
    const h = heightAt(px, pz); if (h > 225 || Math.hypot(px - CABIN.x, pz - CABIN.z) < 30 || Math.hypot(px - LOOKOUT.x, pz - LOOKOUT.z) < 30 || (Math.abs(px - LOOKOUT.x) < 34 && pz > LOOKOUT.z && pz < LOOKOUT.z + 62)) continue; const hi = smooth(120, 200, h), n = noise2(px / 90 + 40, pz / 90);
    let ti = b < 0.33 ? 0 : b < 0.62 ? 1 : 2; if (n + r.range(-0.25, 0.25) > 0.28 || hi > r()) ti = r() < 0.6 ? 3 : 4; else if (n < -0.3 && r() < 0.65) ti = 5; put(px, pz, ti, r.range(0.72, 1.2) * (1 - hi * 0.42));
  }
  RES.trees = trees; RES.treeTypes = types;
  // 덤불(열매), 갈대
  const bG = [bush(5, 0), bush(5, 1)], bs = new Scatter(scene, [{ geo: bG[0], mat, depth, d: 45, cap: 700 }, { geo: bG[1], mat, d: 190, cap: 3000 }], { cast: 0, tint: true }); RES.bushes = bs;
  for (let i = 0; i < 9000; i++) { const x = r.range(-900, 900), z = r.range(-900, 900), f = forestAt(x, z), h = heightAt(x, z); if (r() > 0.25 + 0.75 * f * (1 - f) * 4 || slopeAt(x, z) > 0.55 || h > 190 || maskAt(x, z, 1) > 0.3 || Math.hypot(x - CABIN.x, z - CABIN.z) < 17) continue; const b = bs.add({ x, y: h, z, r: r() * TAU, s: r.range(0.7, 1.5), t: [r(), r(), r()] }); b.berry = r() < 0.42; }
  const rG = [reed(3, 0), reed(3, 1)], rs = new Scatter(scene, [{ geo: rG[0], mat, depth, d: 38, cap: 2600 }, { geo: rG[1], mat, d: 330, cap: 9000 }], { cast: 0, tint: true }); RES.reeds = rs;
  for (let i = 0; i < 46000; i++) { const a = r() * TAU, d = r.range(95, 330), x = LAKE.x + Math.cos(a) * d, z = LAKE.z + Math.sin(a) * d, h = heightAt(x, z), dep = LAKE.level - h; if (dep > 0.75 || dep < -0.55 || noise2(x / 17, z / 17) < -0.12 || r() < 0.3) continue; rs.add({ x, y: h, z, r: r() * TAU, s: r.range(0.75, 1.25), t: [r(), r(), r()] }); }
  // 바위
  const rm = rockMat(), shapes = [rockGeo(1, 7), rockGeo(2, 7, 0.9), rockGeo(3, 7, 0.6)], low = [rockGeo(1, 2), rockGeo(2, 2, 0.9), rockGeo(3, 2, 0.6)], rocks = [];
  const rsc = shapes.map((g, i) => new Scatter(scene, [{ geo: g, mat: rm, d: 60, cap: 700 }, { geo: low[i], mat: rm, d: 900, cap: 5000 }], { cast: 1 }));
  const rock = (x, z, s, sink = 0.3) => { const k = r.int(0, 2), q = new THREE.Quaternion().setFromEuler(new THREE.Euler(r.range(-0.3, 0.3), r() * TAU, r.range(-0.3, 0.3))), it = rsc[k].add({ x, y: heightAt(x, z) - s * sink * 0.4, z, s, q, v: 0.5 + s * 0.8 }); it.rad = s * 0.82; it.top = it.y + s * [0.72, 0.85, 0.56][k]; if (s > 0.55) { rocks.push(it); shadeMask(x, z, s * 1.7, 0.35); } return it; };
  for (let i = 0; i < 5200; i++) { const x = r.range(-960, 960), z = r.range(-960, 960), sl = slopeAt(x, z), d = cliffZ(x) - z, talus = smooth(-34, -4, d) * (1 - smooth(-4, 4, d)); if (Math.hypot(x - CABIN.x, z - CABIN.z) < 19 || Math.hypot(x - LOOKOUT.x, z - LOOKOUT.z) < 7) continue; if (r() > 0.10 + talus * 0.9 + smooth(0.3, 0.6, sl) * 0.5) continue; if (sl > 1.7) continue; rock(x, z, Math.pow(r(), 2.4) * 2.4 + 0.3); }
  for (let i = 0; i < 420; i++) { const x = r.range(-960, 960), z = cliffZ(x) + r.range(2, 34); if (Math.hypot(x - STREAM[330].x, z - STREAM[330].z) < 12) continue; rock(x, z, Math.pow(r(), 2) * 3.2 + 0.5); }
  for (let i = 0; i < STREAM.length; i += 2) { const s = STREAM[i]; for (const k of [-1, 1]) if (r() < 0.62 && Math.hypot(s.x - POND.x, s.z - POND.z) > POND.r) { const a = r() * TAU, d = s.w * r.range(0.75, 1.9), n = STREAM[Math.min(900, i + 3)], l = Math.hypot(n.x - s.x, n.z - s.z) || 1; rock(s.x - (n.z - s.z) / l * d * k, s.z + (n.x - s.x) / l * d * k, r.range(0.22, 0.75) * (s.slope > 0.25 ? 1.7 : 1), 0.8); } }
  RES.rocks = rocks; RES.rockScatters = rsc; refreshMask();
  const groups = [...types.map(t => t.sc), bs, rs, ...rsc], last = new THREE.Vector3(1e9, 0, 0);
  return { mat, depth, atlas, types, groups, grass: buildGrass(scene, q), update(cam, force) { if (!force && !this.dirty && cam.distanceToSquared(last) < 25) return; last.copy(cam); this.dirty = false; for (const g of groups) g.update(cam); }, dirty: true };
}

// ---------- 풀: 카메라를 따라다니는 칸에 심고 높이는 셰이더에서 읽는다
function buildGrass(scene, q) {
  const out = []; const ring = (tile, count, blades, segs, w, hgt, near, idx) => {
    const p = [], n = [], u = [], ix = [], r = rng(8 + idx); for (let b = 0; b < blades; b++) { const a = r() * TAU, R = r() * 0.16 * (idx ? 2.4 : 1), bx = Math.cos(a) * R, bz = Math.sin(a) * R, f = r() * TAU, lean = r.range(0.12, 0.5), h = hgt * r.range(0.6, 1.1), cx = Math.cos(f), cz = Math.sin(f), st = p.length / 3;
      for (let s = 0; s <= segs; s++) { const t = s / segs, y = h * t * (1 - lean * t * 0.25), o = lean * h * t * t; if (s < segs) for (const e of [-1, 1]) { p.push(bx - cz * o + cx * w * e * (1 - t * 0.45), y, bz + cx * o + cz * w * e * (1 - t * 0.45)); n.push(-cz * 0.4, 0.9, cx * 0.4); u.push(t, b / blades); } else { p.push(bx - cz * o, y, bz + cx * o); n.push(-cz * 0.4, 0.9, cx * 0.4); u.push(1, b / blades); } }
      for (let s = 0; s < segs; s++) { const k = st + s * 2; if (s < segs - 1) ix.push(k, k + 1, k + 2, k + 2, k + 1, k + 3); else ix.push(k, k + 1, k + 2); } }
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); g.setIndex(ix);
    const o = new Float32Array(count * 4), side = Math.ceil(Math.sqrt(count)); for (let i = 0; i < count; i++) { o[i * 4] = ((i % side) + r()) / side * tile; o[i * 4 + 1] = (Math.floor(i / side) + r()) / side * tile; o[i * 4 + 2] = r() * TAU; o[i * 4 + 3] = r(); } g.setAttribute('aO', new THREE.InstancedBufferAttribute(o, 4)); g.instanceCount = count;
    const m = patch(new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, roughness: 0.9 }), { key: 'grass' + idx, uniforms: { uTile: { value: tile }, uNear: { value: near } },
      vsPars: `attribute vec4 aO; uniform float uTile, uNear; varying vec2 vG; varying vec3 vRoot; varying float vR;
        float hAt(vec2 p){ vec2 f = clamp((p + 1024.0) * 0.5, vec2(0.0), vec2(1023.0)); ivec2 i = ivec2(f); vec2 u = fract(f); float b = texelFetch(uHeight, i + ivec2(1,0), 0).r, c = texelFetch(uHeight, i + ivec2(0,1), 0).r; if (u.x + u.y <= 1.0) { float a = texelFetch(uHeight, i, 0).r; return a + (b - a) * u.x + (c - a) * u.y; } float d = texelFetch(uHeight, i + ivec2(1,1), 0).r; return d + (c - d) * (1.0 - u.x) + (b - d) * (1.0 - u.y); }`,
      vsNormal: `vec2 gp = aO.xy + floor((cameraPosition.xz - aO.xy) / uTile + 0.5) * uTile; vec2 guv = ((gp / 2048.0 + 0.5) * 1024.0 + 0.5) / 1025.0; vec4 gm = textureLod(uMask, guv, 0.0); vec4 gn = textureLod(uNorm, guv, 0.0); float gy = hAt(gp);
        float gl = length(gp - cameraPosition.xz); float gdens = textureLod(uNoise, gp / 23.0, 0.0).r; float ghi = textureLod(uNoise, gp / 61.0 + 0.2, 0.0).r;
        float gs = (0.55 + 0.75 * ghi + 0.35 * aO.w) * smoothstep(0.24, 0.42, gdens + 0.16 - gm.r * 0.28); gs *= 1.0 - gm.r * 0.45; gs *= 1.0 - smoothstep(0.62, 0.86, gm.g + (gdens - 0.5) * 0.25); gs *= 1.0 - smoothstep(0.10, 0.22, dot(gn.xy, gn.xy) * 0.55); gs *= 1.0 - smoothstep(150.0, 215.0, gy) * 0.85; gs *= smoothstep(0.35, 0.75, gm.a); gs *= 1.0 - uSnow * 0.62;
        gs *= 1.0 - smoothstep(uTile * 0.40, uTile * 0.5, gl); gs *= ${idx ? 'smoothstep(uNear * 0.75, uNear, gl)' : '1.0'}; float gc = cos(aO.z), gz = sin(aO.z); mat2 gr = mat2(gc, gz, -gz, gc);
        objectNormal = normalize(vec3(gn.x, sqrt(max(0.05, 1.0 - dot(gn.xy, gn.xy))), gn.y) * 1.6 + vec3((gr * normal.xz).x, 0.2, (gr * normal.xz).y) * 0.6);`,
      vs: `{ float t = uv.x; vec3 b = position * gs; b.xz = gr * b.xz; float gu = textureLod(uNoise, gp / 60.0 - uWind.xy * uTime * 0.05, 0.0).r; float s = uWind.z * (0.12 + 0.75 * smoothstep(0.3, 0.75, gu)); vec2 wv = uWind.xy * s * t * t * 0.55 * gs + vec2(sin(uTime * 3.1 + gp.x * 1.7), cos(uTime * 2.7 + gp.y * 1.9)) * 0.035 * t * uWind.z * gs; b.xz += wv; b.y -= dot(wv, wv) * 0.8;
        vec2 dp = gp - uPlayer.xz; float dd = length(dp); float push = (1.0 - smoothstep(0.15, 0.85, dd)) * step(abs(uPlayer.y - gy), 1.2); b.xz += dp / max(dd, 0.05) * push * 0.42 * t * gs; b.y *= 1.0 - push * 0.6;
        transformed = b + vec3(gp.x, gy - 0.03, gp.y); vG = vec2(t, gs); vRoot = vec3(gp.x, gy, gp.y); vR = fract(aO.w * 7.3 + uv.y); if (gs < 0.05) transformed = vec3(0.0, -9999.0, 0.0); }`,
      fsPars: GROUND_GLSL + 'varying vec2 vG; varying vec3 vRoot; varying float vR;',
      color: `vec3 gcol = grassTint(vRoot.xz) * (0.85 + 0.35 * vR); gcol = mix(gcol, vec3(0.50,0.38,0.16), smoothstep(0.72, 0.95, vR) * 0.6); diffuseColor.rgb = gcol * mix(0.36, 1.45, vG.x); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.78,0.84,0.92), smoothstep(0.1, 0.8, uSnow) * (0.35 + 0.5 * vG.x));`,
      normal: 'normal = normalize(vNormal);',
      post: '{ float bk = pow(max(dot(-geometryViewDir, (viewMatrix * vec4(uLightDir, 0.0)).xyz), 0.0), 4.0); outgoingLight += diffuseColor.rgb * uSunCol * sunOcc(wpos) * (0.02 + 0.20 * bk) * vG.x * (1.0 - uSnow * 0.7); }' });
    const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.receiveShadow = idx === 0; mesh.castShadow = false; mesh.matrixAutoUpdate = false; scene.add(mesh); out.push(mesh);
  };
  ring(46, q.grass, 5, 3, 0.012, 0.42, 0, 0); ring(190, q.grass, 4, 2, 0.040, 0.48, 20, 1); return out;
}
