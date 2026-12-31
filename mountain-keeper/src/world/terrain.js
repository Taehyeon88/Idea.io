// 분지의 높이, 물길, 절벽을 한 함수로 정하고 청크로 나눠 그린다.
import * as THREE from 'three';
import { clamp, lerp, smooth, noise2, fbm, ridge, TAU } from '../core/util.js';
import { U, patch } from '../core/gl.js';

export const SIZE = 2048, HALF = 1024, CELL = 2, N = 1025;
export const LAKE = { x: 430, z: 190, r: 165, level: 52 };
export const POND = { x: -40, z: 28, r: 40, bed: 0, low: 0, high: 0, dam: null };
export const CABIN = { x: 26, z: 214, y: 0 };
export const LOOKOUT = { x: -62, z: 0, y: 0 };
export const H = new Float32Array(N * N);
export const STREAM = []; // {x, z, y(수면), w(반폭), slope}

export const cliffZ = x => -165 + 48 * noise2(x / 230 + 3.1, 1.7) + 20 * noise2(x / 74, 9.2);
const ledge = (t, n) => { const s = clamp(t); return clamp(s + 0.055 * Math.sin(s * TAU * 3 + n * 3)); }; // 층층이 선반이 있는 절벽 단면
function base(x, z) {
  const wx = x + 55 * noise2(x / 310 + 5, z / 310), wz = z + 55 * noise2(x / 310, z / 310 + 9);
  const dl = Math.hypot(x - LAKE.x, z - LAKE.z);
  let h = 55 + dl * 0.017 + 9 * fbm(x / 240, z / 240, 3) + 2.4 * fbm(x / 52 + 7, z / 52, 3) + 0.5 * noise2(x / 11, z / 11);
  const r = Math.hypot(wx * 0.98, wz * 1.02) + 80 * noise2(x / 260 - 4, z / 260 + 2);
  h += smooth(610, 1130, r) * (90 + 330 * ridge(x / 520 + 2.2, z / 520 - 1.1, 5)) + smooth(1000, 2400, r) * 260 * ridge(x / 900, z / 900, 3);
  // 절벽 두 단. 첫 단은 산양 없이 오를 수 없다.
  const d = cliffZ(x) - z, n1 = noise2(x / 23, z / 60);
  const a = ledge(d / 17, n1) * (44 + 6 * noise2(x / 120, 4)), d2 = d - 135 - 30 * noise2(x / 150, 77);
  const b = ledge(d2 / 15, n1 + 1) * (30 + 8 * noise2(x / 90, 14));
  return h + a + b + smooth(160, 700, d) * 70 + smooth(20, 120, d) * 7 * fbm(x / 70, z / 70, 3);
}
const PTS = [[-330, -760], [-300, -600], [-215, -470], [-235, -350], [-180, -262], [-196, -190], [-190, -150], [-168, -112], [-150, -62], [-104, -14], [-40, 28], [16, 52], [70, 62], [120, 112], [190, 116], [262, 160], [330, 180], [420, 190]];
function catmull(p, t) {
  const n = p.length - 1, f = clamp(t) * n, i = Math.min(n - 1, Math.floor(f)), u = f - i;
  const a = p[Math.max(0, i - 1)], b = p[i], c = p[i + 1], d = p[Math.min(n, i + 2)];
  const q = k => 0.5 * ((2 * b[k]) + (-a[k] + c[k]) * u + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * u * u + (-a[k] + 3 * b[k] - 3 * c[k] + d[k]) * u * u * u);
  return [q(0), q(1)];
}
function each(cx, cz, r, f) {
  const i0 = Math.max(0, Math.floor((cx - r + HALF) / CELL)), i1 = Math.min(N - 1, Math.ceil((cx + r + HALF) / CELL)), j0 = Math.max(0, Math.floor((cz - r + HALF) / CELL)), j1 = Math.min(N - 1, Math.ceil((cz + r + HALF) / CELL));
  for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const x = i * CELL - HALF, z = j * CELL - HALF, d = Math.hypot(x - cx, z - cz); if (d <= r) f(j * N + i, d, x, z); }
}
export function buildTerrain() {
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) H[j * N + i] = base(i * CELL - HALF, j * CELL - HALF);
  CABIN.y = base(CABIN.x, CABIN.z) + 0.6;
  LOOKOUT.z = cliffZ(LOOKOUT.x) - 26;
  each(CABIN.x, CABIN.z, 60, (i, d) => { H[i] = lerp(H[i], CABIN.y, 1 - smooth(13, 48, d)); });
  each(LOOKOUT.x, LOOKOUT.z, 16, (i, d) => { H[i] += 2.2 * (1 - smooth(4, 16, d)); });
  // 호수와 습지
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const x = i * CELL - HALF, z = j * CELL - HALF, dx = x - LAKE.x, dz = z - LAKE.z, d = Math.hypot(dx, dz); if (d > 420) continue;
    const a = Math.atan2(dz, dx), R = LAKE.r * (1 + 0.16 * Math.sin(a * 3 + 1) + 0.09 * Math.sin(a * 5) + 0.12 * noise2(x / 60, z / 60)), q = d / R, k = j * N + i;
    const bed = LAKE.level - 7 * (1 - smooth(0.25, 0.95, q)) - 0.25;
    H[k] = lerp(H[k], bed, 1 - smooth(0.86, 1.5, q));
    const marsh = smooth(-0.2, 0.6, -dx / (d + 0.01)) * (1 - smooth(1.25, 1.75, q)) * smooth(0.84, 1.0, q); // 서쪽 물가는 갈대 습지
    if (marsh > 0) H[k] = lerp(H[k], LAKE.level + 0.12 + 0.55 * noise2(x / 13, z / 13) + smooth(1.2, 1.7, q) * 1.6, marsh * 0.92);
  }
  // 물길: 상류에서 하류로 내려가기만 하는 수면을 정하고 땅을 판다
  let y = 1e9; const cnt = 900;
  for (let i = 0; i <= cnt; i++) {
    const [x, z] = catmull(PTS, i / cnt); let h = 1e9;
    for (let a = 0; a < 6; a++) h = Math.min(h, heightAt(x + Math.cos(a) * 5, z + Math.sin(a) * 5));
    y = Math.max(Math.min(y, h - 0.35), LAKE.level - 0.02);
    STREAM.push({ x, z, y, w: 2.3 + 1.6 * i / cnt, slope: 0 });
  }
  const pd = s => Math.hypot(s.x - POND.x, s.z - POND.z);
  const pi = STREAM.reduce((b, s, i) => pd(s) < pd(STREAM[b]) ? i : b, 0);
  let out = pi; while (pd(STREAM[out]) < POND.r + 3) out++;
  let inn = pi; while (pd(STREAM[inn]) < POND.r) inn--;
  const py = STREAM[out].y;
  for (let i = inn; i <= out; i++) STREAM[i].y = py;
  for (let i = inn; i >= 0; i--) STREAM[i].y = Math.max(STREAM[i].y, py);
  POND.low = py; POND.high = py + 2.35; POND.bed = py - 0.5;
  POND.dam = { ...STREAM[out], i: out, a: Math.atan2(STREAM[out + 3].z - STREAM[out - 3].z, STREAM[out + 3].x - STREAM[out - 3].x) };
  for (let i = 0; i < STREAM.length; i++) { const p = STREAM[Math.max(0, i - 2)], q = STREAM[Math.min(cnt, i + 2)]; STREAM[i].slope = (p.y - q.y) / (Math.hypot(p.x - q.x, p.z - q.z) + 0.01); }
  const D = new Float32Array(N * N).fill(1e9), Y = new Float32Array(N * N), W = new Float32Array(N * N);
  for (const s of STREAM) each(s.x, s.z, 46, (i, d) => { if (d < D[i]) { D[i] = d; Y[i] = s.y; W[i] = s.w; } });
  each(POND.x, POND.z, 78, (i, d, x, z) => {
    const isle = 1 - smooth(6.5, 10.5, d + 1.2 * noise2(x / 4, z / 4));
    const bed = POND.low - 0.12 + 0.35 * noise2(x / 9, z / 9) - 0.25 * smooth(12, 24, d);
    const inside = 1 - smooth(POND.r - 9, POND.r + 5, d + 4 * noise2(x / 15, z / 15));
    let h = Math.max(H[i], lerp(H[i], POND.high + 1.3 + noise2(x / 12, z / 12) * 0.5, 1 - smooth(POND.r + 14, POND.r + 34, d)));
    h = lerp(h, bed, inside); H[i] = lerp(h, POND.high + 0.75, isle);
  });
  for (let i = 0; i < N * N; i++) if (D[i] < 46) {
    if (Math.hypot((i % N) * CELL - HALF - POND.x, Math.floor(i / N) * CELL - HALF - POND.z) < POND.r - 6) continue;
    const bed = Y[i] - 0.75, deep = Math.max(0, H[i] - bed), w = W[i];
    H[i] = Math.min(H[i], lerp(bed, Math.max(H[i], Y[i] + 0.5), smooth(w * 0.55, w + 2.5 + deep * 1.5, D[i])));
  }
  LOOKOUT.y = heightAt(LOOKOUT.x, LOOKOUT.z);
  makeTextures(D);
}
// 그려지는 삼각형과 같은 방식으로 높이를 읽는다
export function heightAt(x, z) {
  const fx = clamp((x + HALF) / CELL, 0, N - 1.001), fz = clamp((z + HALF) / CELL, 0, N - 1.001), i = Math.floor(fx), j = Math.floor(fz), u = fx - i, v = fz - j, k = j * N + i;
  const a = H[k], b = H[k + 1], c = H[k + N], d = H[k + N + 1];
  return u + v <= 1 ? a + (b - a) * u + (c - a) * v : d + (c - d) * (1 - u) + (b - d) * (1 - v);
}
export function normalAt(x, z, out = new THREE.Vector3(), e = 1.5) { return out.set(heightAt(x - e, z) - heightAt(x + e, z), 2 * e, heightAt(x, z - e) - heightAt(x, z + e)).normalize(); }
export const slopeAt = (x, z) => Math.hypot(heightAt(x + 1.2, z) - heightAt(x - 1.2, z), heightAt(x, z + 1.2) - heightAt(x, z - 1.2)) / 2.4;
export const streamDist = (x, z) => { let m = 1e9, b = null; for (let i = 0; i < STREAM.length; i += 2) { const s = STREAM[i], d = (s.x - x) ** 2 + (s.z - z) ** 2; if (d < m) { m = d; b = s; } } return { d: Math.sqrt(m), s: b }; };

let maskPx;
export function forestAt(x, z) {
  const h = heightAt(x, z);
  let f = smooth(-0.12, 0.16, fbm(x / 170 + 21, z / 170 + 4, 3) + 0.22 * smooth(120, -350, x) + 0.16 * smooth(180, 420, z) - 0.10);
  f *= 1 - smooth(150, 205, h + 20 * noise2(x / 60, z / 60)); f *= smooth(58, 100, Math.hypot(x - CABIN.x, z - CABIN.z));
  f *= smooth(170, 265, Math.hypot(x - LAKE.x, z - LAKE.z) + 25 * noise2(x / 40, z / 40)); f *= smooth(48, 66, Math.hypot(x - POND.x, z - POND.z));
  return f;
}
function makeTextures(streamD) {
  const nrm = new Uint16Array(N * N * 4), hf = THREE.DataUtils.toHalfFloat; maskPx = new Uint8Array(N * N * 4);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const k = j * N + i, l = H[k - (i > 0 ? 1 : 0)], r = H[k + (i < N - 1 ? 1 : 0)], u = H[k - (j > 0 ? N : 0)], d = H[k + (j < N - 1 ? N : 0)];
    const nx = l - r, nz = u - d, len = Math.hypot(nx, 2 * CELL, nz), x = i * CELL - HALF, z = j * CELL - HALF;
    nrm[k * 4] = hf(nx / len); nrm[k * 4 + 1] = hf(nz / len); nrm[k * 4 + 2] = hf(clamp((l + r + u + d - H[k] * 4) * 0.25, -1, 1)); nrm[k * 4 + 3] = hf(1);
    maskPx[k * 4] = forestAt(x, z) * 255; // 숲 바닥
    maskPx[k * 4 + 1] = Math.max(1 - smooth(3, 13, streamD[k]), H[k] < LAKE.level + 2.5 && Math.hypot(x - LAKE.x, z - LAKE.z) < 330 ? 0.62 * (1 - smooth(LAKE.level - 0.5, LAKE.level + 2.5, H[k])) : 0) * 255; // 물가
    maskPx[k * 4 + 3] = H[k] < LAKE.level - 0.12 && Math.hypot(x - LAKE.x, z - LAKE.z) < 330 ? 0 : 255; // 2번 채널은 나무 그늘. 식생을 심으면서 채운다
  }
  const mk = (arr, type, fmt, f) => { const t = new THREE.DataTexture(arr, N, N, fmt, type); t.minFilter = t.magFilter = f; t.needsUpdate = true; return t; };
  U.uHeight.value = mk(H, THREE.FloatType, THREE.RedFormat, THREE.NearestFilter);
  const n = mk(nrm, THREE.HalfFloatType, THREE.RGBAFormat, THREE.LinearFilter); n.generateMipmaps = true; n.minFilter = THREE.LinearMipmapLinearFilter; n.anisotropy = 4; U.uNorm.value = n;
  U.uMask.value = mk(maskPx, THREE.UnsignedByteType, THREE.RGBAFormat, THREE.LinearFilter);
}
export function shadeMask(x, z, r, amt) { each(x, z, r, (i, d) => { const k = i * 4 + 2; maskPx[k] = Math.min(255, maskPx[k] + amt * 255 * (1 - d / r)); }); }
export function maskAt(x, z, c) { const i = clamp(Math.round((x + HALF) / CELL), 0, N - 1), j = clamp(Math.round((z + HALF) / CELL), 0, N - 1); return maskPx[(j * N + i) * 4 + c] / 255; }
export const refreshMask = () => { U.uMask.value.needsUpdate = true; };

// 땅의 색. 풀의 색도 같은 함수를 써서 풀과 땅이 이어져 보인다.
export const GROUND_GLSL = /* glsl */`
vec3 grassTint(vec2 p){
  float a = texture2D(uNoise, p / 137.0).r, b = texture2D(uNoise, p / 31.0 + 0.37).r;
  vec3 c = mix(vec3(0.150,0.165,0.045), vec3(0.420,0.285,0.070), smoothstep(0.32, 0.66, a * 0.65 + b * 0.35));
  return mix(c, vec3(0.30,0.13,0.045), smoothstep(0.60, 0.80, b) * 0.55);
}`;
const FS = GROUND_GLSL + /* glsl */`
vec4 gNorm; float gRough; vec3 gDetail; float gSnow; float gRock;
vec3 ground(vec3 wp, float dist){
  vec2 uv = ((wp.xz / 2048.0 + 0.5) * 1024.0 + 0.5) / 1025.0;
  gNorm = texture2D(uNorm, uv); float cav = gNorm.z; vec4 mk = texture2D(uMask, uv);
  vec3 Nn = vec3(gNorm.x, 0.0, gNorm.y); Nn.y = sqrt(max(0.02, 1.0 - dot(Nn.xz, Nn.xz))); gNorm.xyz = Nn;
  float slope = 1.0 - Nn.y;
  vec4 n1 = texture2D(uNoise, wp.xz / 41.0), n2 = texture2D(uNoise, wp.xz / 6.1), n3 = texture2D(uNoise, wp.xz / 1.13);
  float near = 1.0 - smoothstep(12.0, 70.0, dist);
  vec3 grass = grassTint(wp.xz) * (0.72 + 0.5 * n2.r) * mix(1.0, 0.62 + 0.75 * n3.r, near);
  vec3 litter = mix(vec3(0.125,0.062,0.026), vec3(0.36,0.190,0.050), smoothstep(0.3, 0.72, n2.r * 0.6 + n3.r * 0.4)) * mix(1.0, 0.86 + 0.24 * n3.a, near);
  vec3 c = mix(grass, litter, smoothstep(0.25, 0.75, mk.r + (n1.r - 0.5) * 0.7));
  float alpine = smoothstep(135.0, 190.0, wp.y + (n1.r - 0.5) * 50.0);
  c = mix(c, mix(vec3(0.17,0.145,0.085), vec3(0.27,0.235,0.17), n2.r), alpine);
  vec3 gravel = mix(vec3(0.15,0.14,0.125), vec3(0.34,0.32,0.285), n3.r * 0.6 + n3.a * 0.35) * (0.8 + 0.4 * n2.r);
  vec3 mud = mix(vec3(0.075,0.057,0.036), vec3(0.15,0.118,0.075), n2.r);
  float wetZone = mk.g;
  c = mix(c, mud, smoothstep(0.25, 0.6, wetZone + (n2.r - 0.5) * 0.35));
  c = mix(c, gravel, smoothstep(0.72, 0.92, wetZone + (n2.r - 0.5) * 0.2));
  // 바위: 세 방향에서 무늬를 입히고 지층을 그린다
  vec3 w3 = pow(abs(Nn), vec3(3.0)); w3 /= w3.x + w3.y + w3.z;
  vec4 rx = texture2D(uNoise, wp.zy / vec2(11.0, 7.0)), rz = texture2D(uNoise, wp.xy / vec2(11.0, 7.0)), ry = texture2D(uNoise, wp.xz / 9.0);
  vec4 rf = rx * w3.x + ry * w3.y + rz * w3.z;
  vec4 rx2 = texture2D(uNoise, wp.zy / vec2(2.9, 1.7)), rz2 = texture2D(uNoise, wp.xy / vec2(2.9, 1.7));
  vec4 rd = rx2 * w3.x + n3 * w3.y + rz2 * w3.z;
  vec4 rb = texture2D(uNoise, wp.xz / 260.0 + wp.y / 900.0); float strata = texture2D(uNoise, vec2(wp.y / 61.0 + rf.r * 0.10 + rb.r * 0.55, (wp.x + wp.z) / 420.0)).r;
  vec3 rock = mix(vec3(0.150,0.143,0.142), vec3(0.400,0.360,0.305), smoothstep(0.30, 0.70, strata * 0.13 + rf.r * 0.40 + rb.r * 0.47));
  rock = mix(rock, vec3(0.33,0.22,0.125), smoothstep(0.62, 0.8, rf.r) * 0.45);
  rock *= 1.0 - 0.12 * smoothstep(0.06, 0.0, abs(strata - 0.5)); rock *= mix(0.95, 0.50 + 0.95 * rd.r, 1.0 - smoothstep(60.0, 260.0, dist)); rock *= 0.75 + 0.3 * smoothstep(0.0, 0.25, rf.a);
  float lq = wp.y / 2.9 + rf.r * 0.35 + rb.r * 5.0 + texture2D(uNoise, (wp.xz + wp.y * 0.3) / 73.0).r * 2.2, lf = fract(lq), lk = (1.0 - smoothstep(22.0, 85.0, dist)) * smoothstep(0.42, 0.62, rx2.a * w3.x + rz2.a * w3.z + rf.g * 0.5 + 0.12);
  float ledge = smoothstep(0.02, 0.12, lf) * (1.0 - smoothstep(0.12, 0.34, lf)) * lk, under = smoothstep(0.80, 0.98, lf) * lk + (1.0 - smoothstep(0.0, 0.03, lf)) * lk;
  rock *= (1.0 - 0.34 * under) * (1.0 + 0.16 * ledge); rock = mix(rock, grassTint(wp.xz) * (0.6 + 0.6 * rd.r), ledge * smoothstep(0.52, 0.66, rf.b) * 0.75);
  float rockW = smoothstep(0.17, 0.27, slope + (n2.r - 0.5) * 0.12 + (n1.r - 0.5) * 0.08);
  vec3 scree = mix(vec3(0.16,0.15,0.14), vec3(0.33,0.30,0.265), n3.a);
  c = mix(c, scree, smoothstep(0.09, 0.17, slope + (n2.r - 0.5) * 0.1) * (0.25 + 0.6 * alpine));
  c = mix(c, rock, rockW); gRock = rockW;
  c *= 1.0 - 0.55 * mk.b * (1.0 - rockW * 0.5);
  c *= 1.0 - clamp(cav * 0.8, -0.18, 0.4);
  // 눈
  float line = 232.0 - uSnow * 90.0;
  float cover = max(smoothstep(line - 26.0, line + 34.0, wp.y + (n1.r - 0.5) * 70.0), uSnow * 1.15);
  float hold = 1.0 - smoothstep(0.20, 0.42, slope + (n2.r - 0.5) * 0.16);
  hold = max(hold, (1.0 - smoothstep(0.35, 0.60, slope)) * smoothstep(0.55, 0.7, rf.r) * 0.8);
  gSnow = smoothstep(0.30, 0.66, cover * (0.60 + 0.30 * n2.r + 0.28 * n3.r + 0.25 * n1.r)) * hold;
  gSnow *= 1.0 - 0.45 * mk.b * (1.0 - smoothstep(0.7, 1.0, uSnow));
  c = mix(c, vec3(0.78, 0.835, 0.92) * (0.93 + 0.12 * n2.r), gSnow);
  gRough = mix(mix(0.96, 0.82, rockW), 0.62, gSnow);
  float wet = max(smoothstep(0.55, 0.9, wetZone), uWet * 0.6) * (1.0 - gSnow); c *= 1.0 - 0.32 * wet; gRough = mix(gRough, 0.42, wet * 0.75);
  vec2 dn = ((n3.gb - 0.5) * 0.9 * near + (n2.gb - 0.5) * 0.7) * mix(1.0, 0.35, gSnow);
  vec3 dr = vec3(0.0); dr.zy -= ((rx.gb - 0.5) * 1.6 + (rx2.gb - 0.5) * 1.3) * w3.x; dr.xy -= ((rz.gb - 0.5) * 1.6 + (rz2.gb - 0.5) * 1.3) * w3.z;
  dr.y += ledge * 0.75 - under * 0.55; gDetail = mix(vec3(-dn.x, 0.0, -dn.y), dr * 1.25, rockW * (1.0 - gSnow));
  return c;
}`;
export function buildTerrainMesh(scene) {
  const g = new THREE.Group(); scene.add(g);
  const mk = outer => patch(new THREE.MeshStandardMaterial({ metalness: 0 }), {
    key: 'terrain' + outer, fsPars: FS,
    color: outer ? /* glsl */`
      vec3 oN = normalize((vec4(normalize(vNormal), 0.0) * viewMatrix).xyz); float oS = 1.0 - oN.y;
      vec4 o1 = texture2D(uNoise, wpos.xz / 310.0), o2 = texture2D(uNoise, wpos.xz / 83.0);
      vec3 oc = mix(vec3(0.20,0.165,0.095), vec3(0.24,0.225,0.205), smoothstep(0.12, 0.3, oS + (o2.r - 0.5) * 0.2));
      oc = mix(oc, vec3(0.26,0.155,0.045), smoothstep(0.45, 0.6, o1.r) * (1.0 - smoothstep(150.0, 210.0, wpos.y)));
      gSnow = smoothstep(200.0 - uSnow * 120.0, 285.0 - uSnow * 120.0, wpos.y + (o2.r - 0.5) * 120.0) * (1.0 - smoothstep(0.38, 0.62, oS + (o2.r - 0.5) * 0.35));
      diffuseColor.rgb = mix(oc * (0.7 + 0.6 * o2.r), vec3(0.78,0.835,0.92), gSnow); gRough = 0.9;`
      : 'diffuseColor.rgb = ground(wpos, length(vViewPosition));',
    rough: 'roughnessFactor = gRough;',
    normal: outer ? '' : 'normal = normalize((viewMatrix * vec4(normalize(gNorm.xyz + gDetail), 0.0)).xyz);',
  });
  const inner = mk(0), outer = mk(1);
  const C = 64, NC = (N - 1) / C, idx = {}, chunks = []; // 청크마다 거리별 네 단계
  for (const s of [1, 2, 4, 8]) {
    const n = C / s, v = n + 1, a = [];
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const p = j * v + i; a.push(p, p + v, p + 1, p + 1, p + v, p + v + 1); }
    let k = v * v; const edge = (f, flip) => { for (let i = 0; i < n; i++) { const p = f(i), q = f(i + 1), P = k + i, Q = P + 1; flip ? a.push(p, P, q, q, P, Q) : a.push(p, q, P, q, Q, P); } k += v; };
    edge(i => i, false); edge(i => n * v + i, true); edge(i => i * v, true); edge(i => i * v + n, false);
    idx[s] = new THREE.BufferAttribute(new Uint16Array(a), 1);
  }
  const geo = (ci, cj, s) => {
    const n = C / s, v = n + 1, cnt = v * v + 4 * v, p = new Float32Array(cnt * 3), nn = new Float32Array(cnt * 3); let k = 0;
    const put = (i, j, drop) => {
      const gi = ci * C + i * s, gj = cj * C + j * s; p[k * 3] = gi * CELL - HALF; p[k * 3 + 1] = H[gj * N + gi] - drop; p[k * 3 + 2] = gj * CELL - HALF;
      const l = H[gj * N + Math.max(0, gi - 1)], r = H[gj * N + Math.min(N - 1, gi + 1)], u = H[Math.max(0, gj - 1) * N + gi], d = H[Math.min(N - 1, gj + 1) * N + gi], L = Math.hypot(l - r, 4, u - d);
      nn[k * 3] = (l - r) / L; nn[k * 3 + 1] = 4 / L; nn[k * 3 + 2] = (u - d) / L; k++;
    };
    for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) put(i, j, 0);
    const D = 1.5 * s; for (let i = 0; i <= n; i++) put(i, 0, D); for (let i = 0; i <= n; i++) put(i, n, D); for (let j = 0; j <= n; j++) put(0, j, D); for (let j = 0; j <= n; j++) put(n, j, D);
    const b = new THREE.BufferGeometry(); b.setAttribute('position', new THREE.BufferAttribute(p, 3)); b.setAttribute('normal', new THREE.BufferAttribute(nn, 3)); b.setIndex(idx[s]); b.computeBoundingSphere(); return b;
  };
  for (let j = 0; j < NC; j++) for (let i = 0; i < NC; i++) {
    const m = new THREE.Mesh(new THREE.BufferGeometry(), inner); m.receiveShadow = true; m.matrixAutoUpdate = false; g.add(m);
    chunks.push({ m, i, j, cx: (i + 0.5) * C * CELL - HALF, cz: (j + 0.5) * C * CELL - HALF, lod: 0, geos: {} });
  }
  { // 바깥 산줄기
    const p = [], ix = [], rings = 72, seg = 480;
    for (let a = 0; a <= rings; a++) for (let b = 0; b <= seg; b++) {
      const t = b / seg * TAU, q = Math.max(Math.abs(Math.cos(t)), Math.abs(Math.sin(t))), r = lerp(1016 / q, 5200, Math.pow(a / rings, 1.7)), x = Math.cos(t) * r, z = Math.sin(t) * r;
      p.push(x, base(x, z) - (a === 0 ? 14 : 0), z);
    }
    for (let a = 0; a < rings; a++) for (let b = 0; b < seg; b++) { const k = a * (seg + 1) + b; ix.push(k, k + 1, k + seg + 1, k + 1, k + seg + 2, k + seg + 1); }
    const b = new THREE.BufferGeometry(); b.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); b.setIndex(ix); b.computeVertexNormals(); const m = new THREE.Mesh(b, outer); m.frustumCulled = false; g.add(m);
  }
  const last = new THREE.Vector3(1e9, 0, 0);
  return { group: g, update(cam, force) {
    if (!force && cam.distanceToSquared(last) < 64) return; last.copy(cam);
    for (const c of chunks) {
      const d = Math.hypot(Math.max(0, Math.abs(cam.x - c.cx) - 64), Math.max(0, Math.abs(cam.z - c.cz) - 64)), l = d < 170 ? 1 : d < 380 ? 2 : d < 800 ? 4 : 8;
      if (c.lod !== l) { c.lod = l; c.m.geometry = c.geos[l] ||= geo(c.i, c.j, l); c.m.castShadow = l <= 2; }
    }
  } };
}

// 산이 드리우는 큰 그림자를 낮은 해상도로 따로 계산한다
export class TerrainShadow {
  constructor() {
    this.rt = new THREE.WebGLRenderTarget(512, 512, { type: THREE.HalfFloatType, format: THREE.RGFormat, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    U.uTShadow.value = this.rt.texture; this.cam = new THREE.Camera(); this.scene = new THREE.Scene(); this.dir = new THREE.Vector3(9, 9, 9);
    this.mat = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { uHeight: U.uHeight, uDir: { value: new THREE.Vector3() } }, depthTest: false,
      vertexShader: 'in vec3 position; out vec2 v; void main(){ v = position.xy*.5+.5; gl_Position = vec4(position.xy,0.,1.); }',
      fragmentShader: `precision highp float; precision highp sampler2D; in vec2 v; out vec2 o; uniform sampler2D uHeight; uniform vec3 uDir;
      float H(vec2 p){ vec2 f = clamp((p + 1024.) / 2., vec2(0.), vec2(1023.)); ivec2 i = ivec2(f); vec2 u = fract(f); return mix(mix(texelFetch(uHeight,i,0).r,texelFetch(uHeight,i+ivec2(1,0),0).r,u.x),mix(texelFetch(uHeight,i+ivec2(0,1),0).r,texelFetch(uHeight,i+ivec2(1,1),0).r,u.x),u.y); }
      void main(){ vec2 p = v * 2048. - 1024.; float h0 = H(p); vec2 d = normalize(uDir.xz + 1e-5); float k = max(uDir.y, .01) / length(uDir.xz + 1e-5);
        float top = -100., t = 5.; for(int i=0;i<90;i++){ vec2 q = p + d*t; if(any(greaterThan(abs(q),vec2(1023.)))) break; top = max(top, H(q) - t*k); t *= 1.055; t += 1.; }
        o = vec2(1. - smoothstep(0.5, 5.0, top - h0), top); }` });
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)); const m = new THREE.Mesh(g, this.mat); m.frustumCulled = false; this.scene.add(m);
  }
  update(r, dir) { if (this.dir.distanceToSquared(dir) < 0.00002) return; this.dir.copy(dir); this.mat.uniforms.uDir.value.copy(dir); const t = r.getRenderTarget(); r.setRenderTarget(this.rt); r.render(this.scene, this.cam); r.setRenderTarget(t); }
}
