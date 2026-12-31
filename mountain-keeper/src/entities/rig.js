// 뼈대를 움직이는 부분. 걸음은 속도에 맞춰 걷기, 속보, 달리기로 이어지고 발은 땅 높이를 따라간다.
import * as THREE from 'three';
import { body } from './bodies.js';
import { makeSkeleton } from '../core/sculpt.js';
import { clamp, lerp, smooth, damp, dampAng, angDiff, TAU } from '../core/util.js';

const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion(), X = new THREE.Vector3(1, 0, 0);
const S = V(), F = V(), C = V(), J = V(), u = V(), pole = V(), t1 = V(), t2 = V(), qp = Q(), q1 = Q(), q2 = Q(), q3 = Q(), m0 = new THREE.Matrix4(), e0 = new THREE.Euler();
const shadowMat = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false });

export class Rig {
  constructor(kind, scale = 1) {
    this.def = body(kind); this.kind = kind; const sk = makeSkeleton(this.def); this.b = sk.B; this.g = new THREE.Group(); this.g.scale.setScalar(scale); this.scale = scale;
    const id = new THREE.Matrix4(); this.mesh = new THREE.SkinnedMesh(this.def.near, this.def.mat); this.mesh.add(sk.root); this.mesh.bind(sk.skeleton, id); this.mesh.receiveShadow = true; this.mesh.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.8, 0), 3);
    this.sh = new THREE.SkinnedMesh(this.def.far, shadowMat); this.sh.bind(sk.skeleton, id); this.sh.castShadow = true; this.sh.boundingSphere = this.mesh.boundingSphere; this.g.add(this.mesh, this.sh); this.t = Math.random() * 100; this.phase = Math.random();
  }
  lod(d) { const n = d < (this.kind === 'yak' ? 45 : 32); if (n !== this.nearOn) { this.nearOn = n; this.mesh.geometry = n ? this.def.near : this.def.far; } this.sh.visible = d < 110; }
  dispose() { this.g.removeFromParent(); }
}
// 두 마디 + 발 마디. par: 부모 뼈의 모델 공간 행렬
function solveLeg(b1, b2, b3, r, parM, parQ, foot, fold, fwd) {
  const [j0, j1, j2, j3] = r.v, l1 = r.l1, l2 = r.l2, l3 = r.l3; S.copy(j0).sub(r.base).applyMatrix4(parM);
  t1.copy(r.d3).applyAxisAngle(X, fold); C.copy(foot).addScaledVector(t1, -l3); u.subVectors(C, S); let d = u.length(); const mx = (l1 + l2) * 0.996, mn = Math.abs(l1 - l2) * 1.05 + 0.01; u.divideScalar(d || 1); d = clamp(d, mn, mx); C.copy(S).addScaledVector(u, d);
  const a = (l1 * l1 - l2 * l2 + d * d) / (2 * d), h = Math.sqrt(Math.max(0, l1 * l1 - a * a)); pole.set(0, 0, fwd); pole.addScaledVector(u, -pole.dot(u)).normalize(); J.copy(S).addScaledVector(u, a).addScaledVector(pole, h);
  q1.setFromUnitVectors(r.d1, t2.subVectors(J, S).normalize()); q2.setFromUnitVectors(r.d2, t2.subVectors(C, J).normalize()); q3.setFromUnitVectors(r.d3, t2.subVectors(foot, C).normalize());
  b1.quaternion.copy(qp.copy(parQ).invert()).multiply(q1); b2.quaternion.copy(qp.copy(q1).invert()).multiply(q2); b3.quaternion.copy(qp.copy(q2).invert()).multiply(q3);
}
const legRest = (pts, s, base) => { const v = pts.map(p => new THREE.Vector3(p[0] * s, p[1], p[2])), seg = (a, b) => t1.subVectors(v[b], v[a]).length(); return { v, base: new THREE.Vector3(...base), l1: seg(0, 1), l2: seg(1, 2), l3: seg(2, 3), d1: V().subVectors(v[1], v[0]).normalize(), d2: V().subVectors(v[2], v[1]).normalize(), d3: V().subVectors(v[3], v[2]).normalize() }; };

const GRAZE = { goat: [1.05, 0.75, -0.15], yak: [0.42, 0.28, 0.0], wolf: [0.95, 0.5, 0.05], otter: [0.3, 0.1, 0.1], beaver: [0.2, 0.1, 0.1], bear: [0.62, 0.4, 0.1], deer: [1.25, 0.85, -0.35], rabbit: [0.4, 0.2, 0.1] };
export class QuadRig extends Rig {
  constructor(kind, scale) {
    super(kind, scale); const r = this.def.rest, bn = this.def.bones; this.legs = [];
    for (const [n, pts, par] of [['h', r.hl, 'body'], ['f', r.fl, 'chest']]) for (const s of [1, -1]) this.legs.push({ f: n === 'f', s, par, r: legRest(pts, s, bn[par].at), b: [1, 2, 3].map(i => this.b[n + i + (s > 0 ? 'L' : 'R')]), z: pts[3][2], x: pts[3][0] * s });
    // 순서: 뒤왼, 뒤오, 앞왼, 앞오. 걷기 / 속보 / 달리기의 박자
    this.off = [[0, 0.5, 0.25, 0.75], [0, 0.5, 0.5, 0], [0, 0.12, 0.45, 0.58]]; if (kind === 'rabbit') this.off = [[0, 0.02, 0.5, 0.56], [0, 0.02, 0.5, 0.56], [0, 0.02, 0.5, 0.56]];
    this.leg = r.fl[0][1]; this.len = r.fl[3][2] - r.hl[3][2]; this.st = { graze: 0, alert: 0, lie: 0, lookY: 0, lookP: 0, lunge: 0, ear: 0, swim: 0, sniff: 0, bow: 0 }; this.cur = { ...this.st }; this.pitch = 0; this.roll = 0; this.flick = 0; this.steps = 0; this.amp = 0; this.lp = 0;
  }
  // p: { x, y, z, yaw, v, ground(x,z), air } · this.st 에 원하는 자세를 적어 두면 부드럽게 따라간다
  update(dt, p) {
    const c = this.cur, st = this.st, b = this.b, k = this.scale; this.t += dt; const t = this.t; for (const n in st) c[n] = damp(c[n], st[n], n === 'lunge' ? 14 : n === 'lie' ? 2.2 : 5, dt);
    const v = p.v / k, L = this.leg, fr = v / Math.sqrt(9.8 * L), trot = smooth(0.42, 0.62, fr), gal = smooth(0.95, 1.3, fr), duty = lerp(lerp(0.66, 0.5, trot), 0.34, gal), stride = L * lerp(lerp(1.5, 2.6, trot), 4.4, gal) * (0.75 + 0.25 * clamp(v)); this.phase = (this.phase + v / stride * dt) % 1; this.amp = damp(this.amp, Math.max(smooth(0.02, 0.35, Math.abs(v)), smooth(0.4, 1.6, Math.abs(p.turn || 0)) * 0.5), 8, dt); if (Math.abs(v) < 0.1 && p.turn) this.phase = (this.phase + Math.abs(p.turn) * 0.28 * dt) % 1;
    if (Math.floor(this.phase * 2) !== this.lp) { this.lp = Math.floor(this.phase * 2); if (this.amp > 0.3) this.steps++; }
    const sn = Math.sin(p.yaw), cs = Math.cos(p.yaw), hl = this.len * 0.5 * k, gf = p.ground(p.x + sn * hl, p.z + cs * hl), gh = p.ground(p.x - sn * hl, p.z - cs * hl), sw = 0.16 * k, gl = p.ground(p.x + cs * sw * 2, p.z - sn * sw * 2), gr = p.ground(p.x - cs * sw * 2, p.z + sn * sw * 2);
    const air = p.air || 0; this.pitch = damp(this.pitch, air ? clamp(-(p.vy || 0) * 0.05, -0.5, 0.5) : -Math.atan2(gf - gh, hl * 2) * 0.86, 9, dt); this.roll = damp(this.roll, air ? 0 : clamp(Math.atan2(gl - gr, sw * 4), -0.5, 0.5) * 0.5 - clamp((p.turn || 0) * v * 0.022, -0.25, 0.25), 7, dt);
    const g = this.g; g.position.set(p.x, p.y, p.z); g.quaternion.setFromEuler(e0.set(this.pitch, p.yaw, this.roll, 'YXZ')); g.updateMatrix(); g.updateMatrixWorld(true); m0.copy(g.matrixWorld).invert();
    // 몸통
    const ph = this.phase * TAU, A = this.amp, br = Math.sin(t * 1.7) * 0.004, bob = A * L * (0.012 * Math.sin(ph * 2) * (1 - gal) + 0.022 * trot * (1 - gal) * Math.sin(ph * 2 + 0.8) + 0.055 * gal * Math.sin(ph + 1.2)), lieY = -c.lie * L * 0.60, rock = A * gal * 0.10 * Math.sin(ph - 0.4);
    b.body.position.copy(b.body.rest); b.body.position.y += bob + lieY - (st.crouch || 0) * L * 0.2 - c.bow * L * 0.04; b.body.position.z += c.lunge * 0.22; b.body.rotation.set(rock - c.lunge * 0.10 + c.bow * 0.18 + (p.charge || 0) * 0.05, A * 0.035 * Math.sin(ph) * (1 - gal), A * 0.025 * Math.sin(ph) * (1 - gal)); b.chest.position.copy(b.chest.rest); b.chest.rotation.set(-rock * 0.9 + c.bow * 0.16, -A * 0.03 * Math.sin(ph), 0); b.chest.scale.setScalar(1 + br);
    b.body.updateMatrix(); b.chest.updateMatrix(); const MB = b.body.matrix, MC = this.mc ||= new THREE.Matrix4(); MC.multiplyMatrices(MB, b.chest.matrix); const QC = this.qc ||= Q(); QC.copy(b.body.quaternion).multiply(b.chest.quaternion);
    // 다리
    const S2 = stride * duty * A * Math.sign(v || 1);
    this.legs.forEach((l, i) => {
      const o = lerp(lerp(this.off[0][i], this.off[1][i], trot), this.off[2][i], gal); let f = (this.phase + o) % 1, z = 0, up = 0, fold = 0;
      if (f < duty) { z = (0.5 - f / duty) * S2; fold = -z / L * 0.35; } else { const q = (f - duty) / (1 - duty), e = q * q * (3 - 2 * q); z = (e - 0.5) * S2; up = Math.sin(q * Math.PI) * L * lerp(0.13, 0.24, trot) * Math.min(1, A * 1.2); fold = Math.sin(Math.min(1, q * 1.25) * Math.PI) * lerp(0.7, 1.15, trot) * A; }
      if (c.swim > 0.3) { z = Math.sin(t * 7 + i * 1.7) * L * 0.35; up = L * 0.2; fold = 0.7 + Math.cos(t * 7 + i * 1.7) * 0.5; } if (air) { z = l.f ? L * 0.35 : -L * 0.35; up = L * 0.18; fold = l.f ? 0.9 : 0.5; }
      const lx = l.x * (1 + c.lie * 0.25), lz = l.z + z + (l.f ? 0.18 : 0.10) * c.lie * L + (l.f ? c.lunge * 0.25 * L : 0) - (l.f ? 0 : c.crouch || 0) * 0.05; F.set(lx, 0, lz).applyMatrix4(g.matrixWorld);
      const hx = F.x, hz = F.z, rg = L * k * 0.7; F.set(hx, (air || c.swim > 0.3 ? F.y : clamp(p.ground(hx, hz), F.y - rg, F.y + rg)) + up * k, hz).applyMatrix4(m0); fold += c.lie * (l.f ? 1.35 : 1.25);
      solveLeg(l.b[0], l.b[1], l.b[2], l.r, l.f ? MC : MB, l.f ? QC : b.body.quaternion, F, fold, l.f ? -1 : 1);
    });
    // 목과 머리
    const G = GRAZE[this.kind], gz = c.graze, chew = gz > 0.6 ? Math.sin(t * 5.2) * 0.035 : 0, slope = -this.pitch * 0.55, hb = A * 0.05 * Math.sin(ph * 2 + 1.4), look = clamp(c.lookY, -1.5, 1.5), al = c.alert * (1 - gz);
    b.neck.rotation.set(G[0] * gz + slope * 0.6 - al * 0.16 + hb + c.bow * 0.45 + c.lunge * 0.35 + c.sniff * 0.35 + gal * A * 0.22, look * 0.34, 0); b.neck2.rotation.set(G[1] * gz - al * 0.10 + c.bow * 0.3 + c.lookP * 0.3, look * 0.32, 0); b.head.rotation.set(G[2] * gz + chew + al * 0.16 + c.bow * 0.2 + c.lookP * 0.5 - c.lunge * 0.3 + (c.sniff ? Math.sin(t * 9) * 0.05 * c.sniff : 0), look * 0.36, look * 0.08);
    // 귀와 꼬리: 경계하면 귀를 세워 앞으로, 화나면 뒤로
    if (this.flick <= 0 && Math.random() < dt * 0.35) this.flick = 1; this.flick = Math.max(0, this.flick - dt * 4); const fl = Math.sin(this.flick * Math.PI * 3) * this.flick * 0.5, ear = c.ear;
    b.earL.rotation.set(-al * 0.25 - ear * 0.9 + fl * 0.4, -al * 0.75 + ear * 0.6 + fl, al * 0.35 - ear * 0.25); b.earR.rotation.set(-al * 0.25 - ear * 0.9, al * 0.75 - ear * 0.6, -al * 0.35 + ear * 0.25);
    const tw = Math.sin(t * (this.wag ? 9 : 1.6)) * (this.wag ? 0.55 : 0.18), tl = gal * A * 0.7 + trot * A * 0.25; b.tail.rotation.set((this.kind === 'yak' ? 0.1 : 0) + tl * (this.kind === 'yak' ? 1.2 : 0.55) + ear * -0.3 + Math.sin(ph) * A * 0.08, tw, 0); b.tail2.rotation.set(tl * 0.3, tw * 0.7 + Math.sin(t * 7) * c.swim * 0.5, 0);
  }
  headPos(o) { return this.b.head.getWorldPosition(o); }
}

export class EagleRig extends Rig {
  constructor(scale) { super('eagle', scale); this.f = 0; this.st = { fly: 0, flap: 0, lookY: 0, alert: 0, graze: 0 }; this.cur = { ...this.st }; this.steps = 0; }
  update(dt, p) {
    this.t += dt; const c = this.cur, b = this.b, t = this.t; for (const n in this.st) c[n] = damp(c[n], this.st[n], n === 'fly' ? 4 : 5, dt); this.f += dt * lerp(5.5, 9, c.flap); const g = this.g; g.position.set(p.x, p.y, p.z); g.rotation.set(p.pitch || 0, p.yaw, p.bank || 0, 'YXZ');
    const fl = Math.sin(this.f) * c.flap * 0.75, fly = c.fly, fold = 1 - fly;
    for (const s of [1, -1]) { const S = s > 0 ? 'L' : 'R'; b['w1' + S].rotation.set(0.05 * fly - fold * 1.30, fold * 1.50 * s, (0.12 * fly + fl * 0.9) * s, 'YXZ'); b['w2' + S].rotation.set(0, fold * 0.12 * s, (Math.sin(this.f - 0.7) * c.flap * 0.5 + 0.02 - fold * 0.05) * s); b['w3' + S].rotation.set(0, (0.10 * fly) * s, (Math.sin(this.f - 1.3) * c.flap * 0.4 + 0.10 * fly) * s); b['w1' + S].scale.set(1 - fold * 0.48, 1, 1 - fold * 0.40); b['leg' + S].rotation.set(fly * 1.35, 0, 0); }
    b.body.position.copy(b.body.rest); b.body.position.y += -Math.sin(this.f) * c.flap * 0.05; b.body.rotation.set(fly * 0.42 - (1 - fly) * 0.35, 0, 0); b.neck.rotation.set(-fly * 0.2 + (1 - fly) * 0.3 + c.graze * 0.9, c.lookY * 0.5, 0); b.head.rotation.set(-fly * 0.25 + (1 - fly) * 0.1 + c.graze * 0.4, c.lookY * 0.7 + Math.sin(t * 0.7) * 0.1 * (1 - fly), 0); b.tail.rotation.set(fly * -0.1 + fl * 0.1, 0, (p.bank || 0) * -0.3);
  }
}

// ---------- 주인공
const HL = [[0.095, 0.92, 0], [0.105, 0.50, 0.015], [0.105, 0.09, -0.01], [0.105, 0, -0.01]];
export class KeeperRig extends Rig {
  constructor() {
    super('keeper', 1); const bn = this.def.bones; this.legs = [1, -1].map(s => ({ s, r: legRest(HL, s, bn.hips.at), b: [1, 2, 3].map(i => this.b['h' + i + (s > 0 ? 'L' : 'R')]), sk: this.b['sk1' + (s > 0 ? 'L' : 'R')] })); this.st = { crouch: 0, ride: 0, swim: 0, sit: 0, aim: 0, cold: 0, hold: 0, reach: 0, torch: 0, sleep: 0 }; this.cur = { ...this.st }; this.act = null; this.amp = 0; this.lean = 0; this.side = 0; this.steps = 0; this.lp = 0; this.land = 0; this.lookY = 0; this.lookP = 0;
  }
  play(name, dur) { this.act = { name, t: 0, dur }; }
  update(dt, p) {
    const c = this.cur, b = this.b, st = this.st; this.t += dt; const t = this.t; for (const n in st) c[n] = damp(c[n], st[n], n === 'aim' ? 12 : 8, dt);
    const v = p.v, run = smooth(2.4, 4.6, v), stride = lerp(1.35, 2.75, run) * lerp(1, 0.75, c.crouch); if (!p.air) this.phase = (this.phase + v / stride * dt) % 1; this.amp = damp(this.amp, smooth(0.05, 0.6, v) * (1 - c.ride), 10, dt); if (Math.floor(this.phase * 2) !== this.lp) { this.lp = Math.floor(this.phase * 2); if (this.amp > 0.4 && !p.air) this.steps++; }
    this.lean = damp(this.lean, clamp((p.acc || 0) * 0.035, -0.2, 0.25) + run * 0.16, 6, dt); this.side = damp(this.side, clamp(-(p.turn || 0) * v * 0.012, -0.16, 0.16), 6, dt); this.land = Math.max(0, this.land - dt * 3.2);
    const A = this.amp * (p.air ? 0 : 1), ph = this.phase * TAU, g = this.g, air = p.air ? 1 : 0; this.airK = damp(this.airK || 0, air, 12, dt);
    g.position.set(p.x, p.y, p.z); g.quaternion.setFromEuler(e0.set(p.pitch || 0, p.yaw, p.roll || 0, 'YXZ')); g.updateMatrixWorld(true); m0.copy(g.matrixWorld).invert();
    const drop = c.crouch * 0.34 + this.land * 0.16 + c.sit * 0.62; let act = this.act, a = 0; if (act) { act.t += dt / act.dur; if (act.t >= 1) act = this.act = null; else a = act.t; }
    const strike = act && /chop|mine|stab/.test(act.name), wind = strike ? (a < 0.42 ? smooth(0, 0.42, a) : 1 - smooth(0.42, 0.56, a)) : 0, hit = strike ? smooth(0.42, 0.54, a) * (1 - smooth(0.66, 1, a)) : 0, gather = act && /gather|give|place/.test(act.name) ? Math.sin(Math.PI * a) : 0;
    b.hips.position.copy(b.hips.rest); b.hips.position.y += -drop + A * (0.022 * Math.cos(ph * 2) - 0.02) * (1 + run) - gather * (act?.name === 'gather' ? 0.34 : 0.05); b.hips.position.z -= c.crouch * 0.08; b.hips.rotation.set(this.lean * 0.4 + c.crouch * 0.22 + c.swim * 1.1 + gather * 0.25, Math.sin(ph) * A * 0.12 + (wind * 0.35 - hit * 0.3), -Math.sin(ph) * A * 0.04 + this.side);
    b.spine.rotation.set(this.lean * 0.5 + c.crouch * 0.35 + gather * 0.35 + hit * 0.32 - wind * 0.12 + Math.sin(t * 1.6) * 0.012, -Math.sin(ph) * A * 0.12 + wind * 0.28 - hit * 0.28, this.side * 0.6); b.chest.rotation.set(c.crouch * 0.15 + hit * 0.2 - wind * 0.1 + c.cold * 0.12, -Math.sin(ph) * A * 0.12 + wind * 0.25 - hit * 0.3, 0);
    const sh = c.cold * Math.sin(t * 43) * 0.012, lk = clamp(this.lookY, -1.15, 1.15); b.neck.rotation.set(-this.lean * 0.4 - c.crouch * 0.25 - c.swim * 0.6 + c.cold * 0.15, lk * 0.35 + sh, 0); b.head.rotation.set(-this.lean * 0.4 - c.crouch * 0.3 - c.swim * 0.5 + this.lookP * 0.6 - gather * 0.15, lk * 0.55, sh);
    b.hips.updateMatrix();
    this.legs.forEach((l, i) => {
      let f = (this.phase + (i ? 0.5 : 0)) % 1, z = 0, up = 0, fold = 0; const duty = lerp(0.60, 0.40, run), S2 = stride * duty * A;
      if (f < duty) { const q = f / duty; z = (0.5 - q) * S2; fold = q > 0.62 ? (q - 0.62) * 1.7 * A : -(1 - q / 0.25 > 0 ? (1 - q / 0.25) : 0) * 0.28 * A; up = q > 0.62 ? (q - 0.62) * 0.12 * A : 0; } else { const q = (f - duty) / (1 - duty), e = q * q * (3 - 2 * q); z = (e - 0.5) * S2; up = Math.sin(q * Math.PI) * lerp(0.13, 0.34, run) * A; fold = lerp(0.65, -0.28, q) * A + Math.sin(q * Math.PI) * 0.5 * run * A; }
      z += (i ? -0.10 : 0.12) * c.crouch + (i ? -1 : 1) * 0.16 * Math.max(wind, hit) + run * -0.03; let x = 0.105 * l.s * (1 + c.crouch * 0.35 + (strike ? 0.35 : 0));
      if (c.swim > 0.4) { z = -0.5 + Math.sin(t * 6 + i * 3.1) * 0.14; up = 0.25; fold = 0.9; }
      F.set(x, 0, z); if (this.airK > 0.02) { const az = i ? -0.20 : 0.16, ay = 0.16 + (i ? 0.10 : 0.02); z = lerp(z, az, this.airK); up = lerp(up, ay, this.airK); fold = lerp(fold, i ? 0.8 : 0.35, this.airK); }
      const hx = p.x + Math.cos(p.yaw) * x + Math.sin(p.yaw) * z, hz = p.z - Math.sin(p.yaw) * x + Math.cos(p.yaw) * z; let gy = p.air || c.swim > 0.4 || c.ride > 0.3 ? p.y : clamp(p.ground(hx, hz), p.y - 0.42, p.y + 0.45); F.set(hx, gy + up, hz).applyMatrix4(m0);
      if (c.ride > 0.02) { t2.set((p.saddle || 0.33) * l.s, 0.36, 0.16); F.lerp(t2, c.ride); fold = lerp(fold, 0.15, c.ride); } if (c.sit > 0.02) { t2.set(0.16 * l.s, 0.05, 0.42); F.lerp(t2, c.sit); fold = lerp(fold, -0.3, c.sit); }
      solveLeg(l.b[0], l.b[1], l.b[2], l.r, b.hips.matrix, b.hips.quaternion, F, fold, 1);
      // 코트 자락은 허벅지를 반쯤 따라간다
      l.sk.quaternion.copy(b.hips.quaternion).invert().multiply(q1.setFromUnitVectors(l.r.d1, t2.subVectors(J, S).normalize())); l.sk.quaternion.slerp(qp.identity(), 0.42 - c.ride * 0.2);
    });
    // 팔: [어깨 x, 어깨 z(벌림), 팔꿈치 x]
    const sw = Math.sin(ph) * A, armR = [sw * lerp(0.45, 0.95, run), -0.06, -lerp(0.18, 1.35, run) - Math.max(0, sw) * 0.3], armL = [-sw * lerp(0.45, 0.95, run), 0.06, -lerp(0.18, 1.35, run) - Math.max(0, -sw) * 0.3]; const mix = (arm, to, k) => { for (let i = 0; i < 3; i++) arm[i] = lerp(arm[i], to[i], clamp(k)); };
    mix(armR, [-0.35, -0.12, -0.9], c.crouch * 0.6); mix(armL, [-0.35, 0.12, -0.9], c.crouch * 0.6); mix(armR, [-0.35, 0.18, -1.45], c.cold * 0.75 * (1 - run)); mix(armL, [-0.35, -0.18, -1.45], c.cold * 0.75 * (1 - run)); mix(armR, [-0.62, 0.05, -0.75], c.ride); mix(armL, [-0.62, -0.05, -0.75], c.ride); mix(armR, [0.55, -0.55, -0.4], this.airK * 0.7); mix(armL, [0.3, 0.6, -0.5], this.airK * 0.7); mix(armR, [-1.15 + sw * 0.1, -0.25, -0.55], c.torch); mix(armR, [-0.1 + sw * 0.35, -0.10, -0.55], c.hold * (1 - run * 0.7) * (1 - c.torch));
    if (c.swim > 0.05) { const q = t * 3.2; mix(armR, [-2.4 + Math.sin(q) * 0.7, -0.35 + Math.cos(q) * 0.5, -0.3], c.swim); mix(armL, [-2.4 + Math.sin(q) * 0.7, 0.35 - Math.cos(q) * 0.5, -0.3], c.swim); } mix(armR, [-1.35, 0.05, -0.18], c.reach); mix(armR, [-1.0, -0.35, -1.6], c.aim);
    if (act) { const n = act.name; if (n === 'chop') { mix(armR, [-2.15, -0.55, -0.95], wind); mix(armL, [-1.7, 0.15, -1.25], wind); mix(armR, [-0.72, 0.35, -0.12], hit); mix(armL, [-0.95, -0.35, -0.35], hit); } else if (n === 'mine') { mix(armR, [-2.75, -0.18, -0.8], wind); mix(armL, [-2.6, 0.15, -0.9], wind); mix(armR, [-0.62, 0.12, -0.1], hit); mix(armL, [-0.66, -0.12, -0.2], hit); } else if (n === 'stab') { mix(armR, [0.5, -0.3, -1.7], wind); mix(armR, [-1.5, 0.08, -0.05], hit); } else if (n === 'gather') { mix(armR, [-1.0, 0.02, -0.25], gather); mix(armL, [-0.9, 0.0, -0.4], gather); } else if (n === 'give') mix(armR, [-1.42, 0.06, -0.12], Math.min(1, gather * 1.5)); else if (n === 'throw') { mix(armR, [-2.6, -0.4, -1.2], a < 0.4 ? smooth(0, 0.4, a) : 1 - smooth(0.4, 0.55, a)); mix(armR, [-1.1, 0.1, -0.1], smooth(0.4, 0.55, a) * (1 - smooth(0.7, 1, a))); } else if (n === 'eat') { const q = Math.sin(Math.PI * a); mix(armR, [-1.35, 0.35, -2.05], Math.min(1, q * 1.7)); } else if (n === 'place') mix(armR, [-1.2, 0.1, -0.3], gather); }
    const dn = 0.2 * (1 - this.airK) * (1 - c.swim) * (1 - c.ride) * (act ? 0.3 : 1); b.a1R.rotation.set(armR[0], 0, armR[1] + dn); b.a2R.rotation.set(armR[2], 0, 0); b.a1L.rotation.set(armL[0], 0, armL[1] - dn); b.a2L.rotation.set(armL[2], 0, 0); b.a3R.rotation.set(strike ? wind * 0.35 - hit * 0.25 : 0, 0, 0); b.a3L.rotation.set(0, 0, 0);
  }
  get striking() { const a = this.act; return a && a.t > 0.47 && !a.done ? (a.done = true) : false; }
}
