export const clamp = (v, a = 0, b = 1) => v < a ? a : v > b ? b : v;
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
export const damp = (a, b, k, dt) => lerp(a, b, 1 - Math.exp(-k * dt));
export const TAU = Math.PI * 2;
export const angDiff = (a, b) => { let d = (b - a) % TAU; if (d > Math.PI) d -= TAU; if (d < -Math.PI) d += TAU; return d; };
export const dampAng = (a, b, k, dt) => a + angDiff(a, b) * (1 - Math.exp(-k * dt));
export const moveTo = (a, b, m) => Math.abs(b - a) <= m ? b : a + Math.sign(b - a) * m;
export function rng(seed) {
  let a = seed >>> 0;
  const f = () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  f.range = (x, y) => x + f() * (y - x);
  f.int = (x, y) => Math.floor(x + f() * (y - x + 1));
  f.pick = arr => arr[Math.floor(f() * arr.length)];
  return f;
}
const P = new Uint8Array(512);
{ const r = rng(20261231), p = [...Array(256).keys()]; for (let i = 255; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [p[i], p[j]] = [p[j], p[i]]; } for (let i = 0; i < 512; i++) P[i] = p[i & 255]; }
const GX = new Float64Array(16).map((_, i) => Math.cos(i / 16 * TAU)), GY = new Float64Array(16).map((_, i) => Math.sin(i / 16 * TAU));
const fade = t => t * t * t * (t * (t * 6 - 15) + 10);
// 2차원 펄린 노이즈(-1..1 안팎). period 를 주면 그 간격으로 이어 붙는다.
export function noise2(x, y, period = 0) {
  let xi = Math.floor(x), yi = Math.floor(y); const xf = x - xi, yf = y - yi;
  let x1 = xi + 1, y1 = yi + 1;
  if (period) { xi = ((xi % period) + period) % period; yi = ((yi % period) + period) % period; x1 = (xi + 1) % period; y1 = (yi + 1) % period; }
  xi &= 255; yi &= 255; x1 &= 255; y1 &= 255;
  const u = fade(xf), v = fade(yf);
  const a = P[P[xi] + yi] & 15, b = P[P[x1] + yi] & 15, c = P[P[xi] + y1] & 15, d = P[P[x1] + y1] & 15;
  const n00 = GX[a] * xf + GY[a] * yf, n10 = GX[b] * (xf - 1) + GY[b] * yf;
  const n01 = GX[c] * xf + GY[c] * (yf - 1), n11 = GX[d] * (xf - 1) + GY[d] * (yf - 1);
  const top = n00 + (n10 - n00) * u;
  return (top + (n01 + (n11 - n01) * u - top) * v) * 1.5;
}
export function fbm(x, y, oct = 4, period = 0) { let s = 0, a = 0.5; for (let i = 0; i < oct; i++) { s += a * noise2(x, y, period); x *= 2; y *= 2; period *= 2; a *= 0.5; } return s; }
export function ridge(x, y, oct = 5) { let s = 0, a = 0.5, w = 1; for (let i = 0; i < oct; i++) { let n = 1 - Math.abs(noise2(x, y)); n *= n * w; w = clamp(n * 1.8); s += n * a; x = x * 2.03 + 11.3; y = y * 2.03 - 7.7; a *= 0.5; } return s; }
export function hash3(x, y, z) { let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(z, 1610612741); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }
// 받침에 맞는 조사를 붙인다: J('새벽', '이/가') → 새벽이
export const J = (w, p) => { const [a, b] = p.split('/'), c = w.charCodeAt(w.length - 1) - 0xac00; return w + (c >= 0 && c % 28 ? a : b); };
export function noise3(x, y, z) {
  const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z); const u = fade(x - xi), v = fade(y - yi), w = fade(z - zi);
  const l = (a, b, t) => a + (b - a) * t, h = (i, j, k) => hash3(xi + i, yi + j, zi + k);
  return l(l(l(h(0, 0, 0), h(1, 0, 0), u), l(h(0, 1, 0), h(1, 1, 0), u), v), l(l(h(0, 0, 1), h(1, 0, 1), u), l(h(0, 1, 1), h(1, 1, 1), u), v), w) * 2 - 1;
}
