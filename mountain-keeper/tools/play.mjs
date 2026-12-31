// 게임을 실제로 조작하며 장면을 찍는다. 시간은 step(프레임 수)으로만 흐른다
import { open } from './lib.mjs';
export async function start(opt = {}) {
  const o = await open({ hash: '#test', ...opt }); const p = o.p; await p.waitForFunction(() => window.__g?.ready, null, { timeout: 60000 }); await p.waitForTimeout(1800);
  await p.evaluate(() => { const g = __g; g.manual = true; window.step = (n, dt = 1 / 60) => { for (let i = 0; i < n; i++) { g.blind = i < n - 2; g.frame(dt); } g.blind = false; }; window.go = (x, z, yaw = 0, pit) => { g.player.spawn(x, z, yaw + Math.PI); g.camYaw = yaw; if (pit !== undefined) g.player.camP = pit; }; window.faceTo = (x, z) => { g.camYaw = Math.atan2(x - g.player.pos.x, z - g.player.pos.z) + Math.PI; }; window.st = () => ({ goal: g.goal?.t, day: g.day, h: +g.hour.toFixed(1), stat: Object.fromEntries(Object.entries(g.stat).map(([k, v]) => [k, Math.round(v)])), pos: [g.player.pos.x, g.player.pos.y, g.player.pos.z].map(v => +v.toFixed(1)), prompts: g.prompts.map(q => q.k + ':' + q.t), inv: JSON.stringify(g.inv), feel: +(g.feel || 0).toFixed(1), inside: +g.inside.toFixed(2), wt: g.weight().toFixed(1) }); });
  const ev = (f, a) => p.evaluate(f, a); o.ev = ev; o.step = (n, dt) => ev(([n, dt]) => step(n, dt), [n, dt]); o.st = async t => console.log(t || '', JSON.stringify(await ev(() => st())));
  o.key = async (k, n = 2) => { await p.keyboard.down(k); await o.step(n); await p.keyboard.up(k); }; o.click = async (n = 2) => { await p.mouse.move(800, 400); await p.mouse.down(); await o.step(n); await p.mouse.up(); };
  o.begin = () => ev(() => { __g.begin('new'); step(30); }); o.pic = async (n, k = 2) => { await o.step(k); await o.p.waitForTimeout(60); await o.shot(n); }; return o;
}
