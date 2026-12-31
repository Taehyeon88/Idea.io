import { start } from './play.mjs';
const o = await start(); await o.begin(); await o.ev(() => { __g.stage = 4; __g.flags.chest = 1; const L = __g.things.lick; go(L.x + 6, L.z + 48, 0); faceTo(L.x, L.z); step(120); });
await o.pic('c_far'); await o.key('c', 3); let t0 = await o.ev(() => __g.clock);
const who = () => o.ev(() => { const g = __g, a = g.near(a => a.kind === 'goat' && !a.dead, 200); window.A ||= a; faceTo(A.p.x, A.p.z); return { d: +g.dist(A).toFixed(1), tr: +A.trust.toFixed(1), al: +A.alert.toFixed(2), sig: A.sig?.k, need: A.sig?.need, st: A.st, bond: A.bond, eat: !!A.eat, fed: +A.fed.toFixed(1), pr: g.prompts.map(q => q.k + ':' + q.t).join('|') }; });
await o.p.mouse.move(800, 400); await o.p.mouse.down({ button: 'right' }); const seen = {};
let last = ''; for (let i = 0; i < 700; i++) { const w = await who(); if (w.bond) break; const line = `${w.sig}|${w.st}|${Math.round(w.tr)}`; if (line !== last) { console.log(i, JSON.stringify(w)); last = line; } if (w.sig && !seen[w.sig]) { seen[w.sig] = 1; await o.step(25); await o.pic('c_' + w.sig); }
  if (w.bond) break; if (w.need === 'back') { await o.key('s', 20); continue; } if (w.need) { await o.step(20); continue; }
  if (w.tr >= 28 && !(await o.ev(() => __g.inv.salt))) { await o.ev(() => __g.give('salt', 3)); continue; }
  if (/E:산양|E:돌소금 건/.test(w.pr)) { await o.key('e', 4); if (!seen.give) { seen.give = 1; await o.pic('c_give', 40); } else await o.step(80); continue; }
  if (w.tr >= 45 ? w.d > 2.6 : w.tr >= 28 && w.fed <= 0 ? w.d > 2.2 : w.d > 5.5) await o.key('w', 15); else await o.step(20); }
console.log('game minutes', await o.ev(t => ((__g.clock - t) / 24 * __g.cfg.day).toFixed(1), t0)); await o.p.mouse.up({ button: 'right' }); await o.pic('c_bond', 90); await o.step(300);
await o.st('bond'); await o.pic('c_after');
// 올라타서 절벽으로
await o.ev(() => { faceTo(A.p.x, A.p.z); const p = __g.player.pos; go(A.p.x + 1.2, A.p.z + 0.8, 0); faceTo(A.p.x, A.p.z); step(5); }); await o.st('mount?'); await o.key('e', 20); await o.pic('c_ride');
await o.ev(() => { __g.camYaw = 0; }); await o.p.keyboard.down('Shift'); await o.p.keyboard.down('w');
for (let i = 0; i < 60; i++) { const r = await o.ev(() => { const L = __T.LOOKOUT, p = __g.player.pos; faceTo(L.x, L.z); step(30); return [p.x, p.y, p.z, __g.player.speed].map(v => +v.toFixed(1)); }); if (i % 4 === 0) console.log(i, r.join(' ')); if (i === 6) await o.pic('c_climb1'); if (i === 12) await o.pic('c_climb2'); if (i === 18) await o.pic('c_climb3'); if (await o.ev(() => !!__g.cine)) { console.log('look at', i); break; } }
await o.p.keyboard.up('w'); await o.p.keyboard.up('Shift'); await o.pic('c_look1', 60); await o.pic('c_look2', 240); await o.pic('c_look3', 250); await o.step(200); await o.pic('c_top'); await o.st('top'); await o.b.close();
