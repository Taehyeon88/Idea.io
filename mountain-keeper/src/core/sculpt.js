// 뼈대 둘레의 부피(SDF)를 부드럽게 합쳐 한 덩어리의 몸을 만들고, 뼈 가중치와 색, 털 길이를 함께 정한다.
import * as THREE from 'three';
import { clamp, rng, TAU } from './util.js';
import { U, patch } from './gl.js';

const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
function dCone(p, P) { // 두 끝의 굵기가 다른 캡슐
  const ax = p[0] - P.a[0], ay = p[1] - P.a[1], az = p[2] - P.a[2], b = P.ba, l2 = P.l2, t = clamp((ax * b[0] + ay * b[1] + az * b[2]) / l2), r = P.r1 + (P.r2 - P.r1) * t, sx = P.sx;
  const dx = (ax - b[0] * t) / sx, dy = ay - b[1] * t, dz = az - b[2] * t; return (Math.sqrt(dx * dx + dy * dy + dz * dz) - r) * (sx < 1 ? sx : 1);
}
function dEll(p, P) { let x = p[0] - P.c[0], y = p[1] - P.c[1], z = p[2] - P.c[2]; if (P.rx) { const c = P.cx, s = P.sn, Y = y * c + z * s; z = -y * s + z * c; y = Y; } const r = P.r, a = x / r[0], b = y / r[1], c = z / r[2], k0 = Math.sqrt(a * a + b * b + c * c), d = x / (r[0] * r[0]), e = y / (r[1] * r[1]), f = z / (r[2] * r[2]), k1 = Math.sqrt(d * d + e * e + f * f); return k1 < 1e-9 ? -Math.min(...r) : k0 * (k0 - 1) / k1; }
export function prepare(prims) { // m: 좌우 대칭
  const out = []; for (const q of prims) for (const s of q.m ? [1, -1] : [1]) {
    const P = { k: 0.05, f: 0.02, g: 0, ...q }; P.bone = s < 0 ? q.bone.replace('L', 'R') : q.bone; const mx = v => [v[0] * s, v[1], v[2]];
    if (q.c) { P.c = mx(q.c); if (q.rx) { P.cx = Math.cos(q.rx); P.sn = Math.sin(q.rx); } P.d = dEll; P.lo = P.c.map((v, i) => v - Math.max(...q.r)); P.hi = P.c.map(v => v + Math.max(...q.r)); }
    else { P.a = mx(q.a); P.b = mx(q.b); P.ba = P.b.map((v, i) => v - P.a[i]); P.l2 = dot(P.ba, P.ba) || 1e-9; P.sx = q.sx || 1; P.d = dCone; const R = Math.max(q.r1, q.r2) * Math.max(1, P.sx); P.lo = P.a.map((v, i) => Math.min(v, P.b[i]) - R); P.hi = P.a.map((v, i) => Math.max(v, P.b[i]) + R); } out.push(P); } return out;
}
function field(P, p, D) { let d = 1e9; for (let i = 0; i < P.length; i++) { const e = P[i].d(p, P[i]); if (D) D[i] = e; const k = P[i].k, h = Math.max(k - Math.abs(d - e), 0) / k; d = Math.min(d, e) - h * h * k * 0.25; } return d; }

// bones: { 이름: { p: 부모, at: [x,y,z] } }
export function sculpt({ bones, prims, cell, extra, paint, wide = 26 }) {
  const P = prepare(prims), names = Object.keys(bones), bi = Object.fromEntries(names.map((n, i) => [n, i]));
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (const q of P) for (let i = 0; i < 3; i++) { lo[i] = Math.min(lo[i], q.lo[i] - cell * 2.5); hi[i] = Math.max(hi[i], q.hi[i] + cell * 2.5); }
  const n = lo.map((v, i) => Math.ceil((hi[i] - v) / cell) + 1), sy = n[0], sz = n[0] * n[1], F = new Float32Array(sz * n[2]), p = [0, 0, 0];
  // 먼 칸은 건너뛰며 채운다
  for (let k = 0; k < n[2]; k++) for (let j = 0; j < n[1]; j++) for (let i = 0; i < n[0];) { p[0] = lo[0] + i * cell; p[1] = lo[1] + j * cell; p[2] = lo[2] + k * cell; const d = field(P, p), skip = Math.max(1, Math.floor(Math.abs(d) / cell * 0.55)); for (let s = 0; s < skip && i < n[0]; s++, i++) F[i + j * sy + k * sz] = d; }
  const id = new Int32Array(F.length).fill(-1), pos = [], idx = [], E = [[0, 1], [0, 2], [0, 4], [1, 3], [1, 5], [2, 3], [2, 6], [3, 7], [4, 5], [4, 6], [5, 7], [6, 7]], g = new Float32Array(8);
  for (let k = 0; k < n[2] - 1; k++) for (let j = 0; j < n[1] - 1; j++) for (let i = 0; i < n[0] - 1; i++) {
    const o = i + j * sy + k * sz; let m = 0; for (let c = 0; c < 8; c++) { const v = F[o + (c & 1) + ((c >> 1) & 1) * sy + ((c >> 2) & 1) * sz]; g[c] = v; if (v < 0) m |= 1 << c; } if (m === 0 || m === 255) continue;
    let x = 0, y = 0, z = 0, c = 0; for (const [a, b] of E) { if (((m >> a) & 1) === ((m >> b) & 1)) continue; const t = g[a] / (g[a] - g[b]); x += (a & 1) + ((b & 1) - (a & 1)) * t; y += ((a >> 1) & 1) + (((b >> 1) & 1) - ((a >> 1) & 1)) * t; z += ((a >> 2) & 1) + (((b >> 2) & 1) - ((a >> 2) & 1)) * t; c++; }
    id[o] = pos.length / 3; pos.push(lo[0] + (i + x / c) * cell, lo[1] + (j + y / c) * cell, lo[2] + (k + z / c) * cell);
  }
  const Q = (a, b, c, d, f) => f ? idx.push(a, b, c, c, b, d) : idx.push(a, c, b, b, c, d);
  for (let k = 1; k < n[2] - 1; k++) for (let j = 1; j < n[1] - 1; j++) for (let i = 1; i < n[0] - 1; i++) { const o = i + j * sy + k * sz, s = F[o] < 0;
    if (s !== F[o + 1] < 0) Q(id[o - sy - sz], id[o - sz], id[o - sy], id[o], s); if (s !== F[o + sy] < 0) Q(id[o - 1 - sz], id[o - 1], id[o - sz], id[o], s); if (s !== F[o + sz] < 0) Q(id[o - 1 - sy], id[o - sy], id[o - 1], id[o], s); }
  const V = pos.length / 3, nor = new Float32Array(V * 3), col = new Float32Array(V * 3), fur = new Float32Array(V * 3), si = new Uint16Array(V * 4), sw = new Float32Array(V * 4), D = new Float32Array(P.length), W = new Float32Array(names.length), h = cell * 0.7;
  for (let v = 0; v < V; v++) {
    const x = pos[v * 3], y = pos[v * 3 + 1], z = pos[v * 3 + 2]; let nx = field(P, [x + h, y, z]) - field(P, [x - h, y, z]), ny = field(P, [x, y + h, z]) - field(P, [x, y - h, z]), nz = field(P, [x, y, z + h]) - field(P, [x, y, z - h]); const l = Math.hypot(nx, ny, nz) || 1; nx /= l; ny /= l; nz /= l; nor.set([nx, ny, nz], v * 3);
    field(P, [x, y, z], D); let mn = 1e9; for (const d of D) mn = Math.min(mn, d); W.fill(0); let cw = 0; const c = [0, 0, 0]; let fl = 0, gl = 0;
    for (let i = 0; i < P.length; i++) { const e = D[i] - mn; W[bi[P[i].bone]] += Math.exp(-e * wide); const w = Math.exp(-e * (P[i].cs || 70)); cw += w; c[0] += P[i].col[0] * w; c[1] += P[i].col[1] * w; c[2] += P[i].col[2] * w; fl += P[i].f * w; gl += P[i].g * w; }
    let C = [c[0] / cw, c[1] / cw, c[2] / cw], FL = fl / cw; if (paint) { const r = paint(C, [x, y, z], [nx, ny, nz], FL); if (r) { C = r.c || C; if (r.f !== undefined) FL = r.f; } }
    col.set(C, v * 3); fur[v * 3] = FL; fur[v * 3 + 1] = gl / cw; fur[v * 3 + 2] = 1;
    const top = [...W.keys()].sort((a, b) => W[b] - W[a]).slice(0, 4); let s = 0; for (const t of top) s += W[t]; top.forEach((t, i) => { si[v * 4 + i] = t; sw[v * 4 + i] = W[t] / s; });
  }
  const parts = [{ pos: new Float32Array(pos), nor, col, fur, si, sw, idx }];
  for (const e of extra || []) { const q = e.geo.index ? e.geo : e.geo, c = q.attributes.position.count, b = bi[e.bone]; const cc = new Float32Array(c * 3), ff = new Float32Array(c * 3), i4 = new Uint16Array(c * 4), w4 = new Float32Array(c * 4), pp = q.attributes.position.array, vc = q.attributes.color;
    for (let i = 0; i < c; i++) { cc.set(vc ? [vc.getX(i), vc.getY(i), vc.getZ(i)] : e.col, i * 3); ff[i * 3] = 0; ff[i * 3 + 1] = e.gloss || 0; ff[i * 3 + 2] = 1; if (e.weights) { const w = e.weights(pp[i * 3], pp[i * 3 + 1], pp[i * 3 + 2]); w.forEach(([n2, k], j) => { i4[i * 4 + j] = bi[n2]; w4[i * 4 + j] = k; }); } else { i4[i * 4] = b; w4[i * 4] = 1; } }
    parts.push({ pos: pp, nor: q.attributes.normal.array, col: cc, fur: ff, si: i4, sw: w4, idx: q.index ? [...q.index.array] : [...Array(c).keys()] }); }
  const cat = (k, T, m) => { const L = parts.reduce((s, q) => s + q[k].length, 0), o = new T(L); let a = 0; for (const q of parts) { o.set(q[k], a); a += q[k].length; } return new THREE.BufferAttribute(o, m); };
  const geo = new THREE.InstancedBufferGeometry(); geo.setAttribute('position', cat('pos', Float32Array, 3)); geo.setAttribute('normal', cat('nor', Float32Array, 3)); geo.setAttribute('aCol', cat('col', Float32Array, 3)); geo.setAttribute('aFur', cat('fur', Float32Array, 3)); geo.setAttribute('skinIndex', cat('si', Uint16Array, 4)); geo.setAttribute('skinWeight', cat('sw', Float32Array, 4));
  let base = 0; const I = []; for (const q of parts) { for (const i of q.idx) I.push(i + base); base += q.pos.length / 3; } geo.setIndex(I);
  const lod = c => { const q = new THREE.InstancedBufferGeometry(); q.index = geo.index; for (const k in geo.attributes) q.setAttribute(k, geo.attributes[k]); q.instanceCount = c; return q; };
  return { bones, names, geo: lod, verts: base };
}
export function makeSkeleton(def) { // 뼈의 기본 회전은 모두 0. 기준 위치만 다르다
  const B = {}, list = def.names.map(n => { const b = new THREE.Bone(); b.name = n; return B[n] = b; }); let root;
  for (const n of def.names) { const d = def.bones[n], p = d.p && def.bones[d.p]; B[n].position.set(d.at[0] - (p ? p.at[0] : 0), d.at[1] - (p ? p.at[1] : 0), d.at[2] - (p ? p.at[2] : 0)); B[n].rest = B[n].position.clone(); if (p) B[d.p].add(B[n]); else root = B[n]; }
  root.updateMatrixWorld(true); return { B, root, skeleton: new THREE.Skeleton(list) };
}

// ---------- 털: 같은 몸을 겹겹이 부풀려 그린다
function furTexture() { const S = 256, px = new Uint8Array(S * S * 4), r = rng(5), h = new Float32Array(S * S), l = new Float32Array(S * S); for (let i = 0; i < 5200; i++) { const x = r() * S, y = r() * S, H = 0.25 + 0.75 * r(), L = r(), R = r.range(1.3, 2.5); for (let a = -3; a <= 3; a++) for (let b = -3; b <= 3; b++) { const d = Math.hypot(a, b) / R; if (d > 1) continue; const k = ((Math.floor(y) + b + S) % S) * S + (Math.floor(x) + a + S) % S, v = H * (1 - d * d * 0.65); if (v > h[k]) { h[k] = v; l[k] = L; } } } for (let i = 0; i < S * S; i++) { px[i * 4] = h[i] * 255; px[i * 4 + 1] = l[i] * 255; px[i * 4 + 3] = 255; } const t = new THREE.DataTexture(px, S, S); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.needsUpdate = true; return t; }
const uFurTex = { value: null };
export function furMaterial(layers, { droop = 0.5, comb = 0.45, scale = 4, cloth = 0 } = {}) {
  uFurTex.value ||= furTexture();
  const m = patch(new THREE.MeshStandardMaterial({ roughness: 0.9, side: THREE.FrontSide }), { key: 'fur' + cloth, uniforms: { uFurTex, uLayers: { value: layers }, uDroop: { value: droop }, uComb: { value: comb }, uFScale: { value: scale } },
    vsPars: 'attribute vec3 aCol, aFur; uniform float uLayers, uDroop, uComb; varying vec3 vC, vF, vP, vNb; varying float vL;',
    vs: `{ float L = float(gl_InstanceID) / max(uLayers, 1.0); vL = L; vC = aCol; vF = aFur; vP = position; vNb = normal; float len = aFur.x; if (L > 0.0) { vec3 cd = vec3(0.0, -uDroop * L, -uComb); cd -= normal * dot(cd, normal) * 0.75; transformed += (normal * (1.0 - 0.35 * uComb) + cd * (0.35 + L * 0.65)) * len * L; transformed.xz += vec2(sin(uTime * 2.3 + position.y * 4.0 + position.z * 3.0), cos(uTime * 1.9 + position.x * 5.0)) * len * L * L * 0.10 * uWind.z; } }`,
    fsPars: 'uniform sampler2D uFurTex; uniform float uFScale; varying vec3 vC, vF, vP, vNb; varying float vL;',
    color: `vec3 an = abs(normalize(vNb)); vec2 fu = an.x > an.y && an.x > an.z ? vP.zy * vec2(1.0, 0.55) : an.y > an.z ? vP.xz * vec2(1.0, 0.55) : vP.xy * vec2(1.0, 0.55); vec4 ft = texture2D(uFurTex, fu * uFScale); float fv = texture2D(uNoise, fu * 1.7).r;
      if (vL > 0.0 && (vF.x < 0.003 || ft.r * (0.75 + 0.5 * fv) < vL)) discard;
      float hasF = smoothstep(0.004, 0.02, vF.x); diffuseColor.rgb = vC * mix(1.0, mix(0.42, 1.16, vL) * (0.78 + 0.42 * ft.g), hasF) * (0.86 + 0.28 * fv);
      ${cloth ? `if (hasF < 0.5 && vF.y < 0.5) { vec2 wv = fu * 210.0; float w2 = sin(wv.x) * sin(wv.y); float fd = 1.0 - smoothstep(2.0, 7.0, length(vViewPosition)); diffuseColor.rgb *= 1.0 + 0.13 * w2 * fd; }` : ''}
      { vec3 sN = normalize((vec4(normalize(vNormal), 0.0) * viewMatrix).xyz); float sc = smoothstep(0.35, 1.0, uSnow) * smoothstep(0.62, 0.95, sN.y + (fv - 0.5) * 0.7) * 0.6 * hasF; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.8,0.85,0.92), sc); }`,
    rough: 'roughnessFactor = mix(0.92, 0.12, clamp(vF.y, 0.0, 1.0));',
    post: `{ float rim = pow(1.0 - max(dot(geometryNormal, geometryViewDir), 0.0), 3.0); float bk = max(dot(-geometryViewDir, (viewMatrix * vec4(uLightDir, 0.0)).xyz), 0.0); outgoingLight += diffuseColor.rgb * uSunCol * sunOcc(wpos) * rim * (0.05 + 0.35 * bk) * hasF; }` });
  return m;
}
// 뿔, 꼬리처럼 굽은 관. path 는 점의 배열, rad(t) 는 굵기, ring 은 마디의 깊이
export function tube(path, rad, seg = 8, steps = 24, ring = 0, colA = [0.2, 0.17, 0.13], colB = colA) {
  const c = new THREE.CatmullRomCurve3(path.map(p => new THREE.Vector3(...p))), fr = c.computeFrenetFrames(steps), P = [], N = [], C = [], I = [], v = new THREE.Vector3();
  for (let i = 0; i <= steps; i++) { const t = i / steps, o = c.getPointAt(t), r = rad(t) * (1 + ring * Math.sin(t * steps * 1.9)); for (let j = 0; j <= seg; j++) { const a = j / seg * TAU; v.copy(fr.normals[i]).multiplyScalar(Math.cos(a)).addScaledVector(fr.binormals[i], Math.sin(a)); P.push(o.x + v.x * r, o.y + v.y * r, o.z + v.z * r); N.push(v.x, v.y, v.z); const k = 1 - Math.max(0, ring * 4 * Math.sin(t * steps * 1.9)) * 0.5; C.push(...[0, 1, 2].map(q => (colA[q] + (colB[q] - colA[q]) * t) * k)); } }
  for (let i = 0; i < steps; i++) for (let j = 0; j < seg; j++) { const a = i * (seg + 1) + j, b = a + seg + 1; I.push(a, a + 1, b, b, a + 1, b + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.setIndex(I); return g;
}
export const ball = (x, y, z, r, sx = 1, sy = 1, sz = 1) => new THREE.SphereGeometry(r, 14, 10).scale(sx, sy, sz).translate(x, y, z);
