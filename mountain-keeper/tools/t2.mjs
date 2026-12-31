import { start } from './play.mjs';
const o = await start(); await o.begin(); console.log('holes', JSON.stringify(await o.ev(() => __g.homeHoles())));
await o.pic('b_roof'); 
await o.ev(() => { __g.flags.chest = 1; Object.assign(__g.inv, { fiber: 4, flint: 2, stone: 3 }); });
// 가장 가까운 나뭇가지까지 걸어가 줍기
for (let i = 0; i < 3; i++) { const d = await o.ev(() => { const g = __g, p = g.player.pos; const q = g.things.pickables.filter(q => q.on && q.kind === 'branch').sort((a, b) => Math.hypot(a.x - p.x, a.z - p.z) - Math.hypot(b.x - p.x, b.z - p.z))[0]; const D = Math.hypot(q.x - p.x, q.z - p.z); g.player.spawn(q.x + 1, q.z + 0.5, 0); faceTo(q.x, q.z); step(8); return D; }); console.log('branch d', d.toFixed(1)); await o.st(); if (!i) await o.pic('b_pick'); await o.key('e', 50); }
await o.st('after pick'); await o.key('Tab'); await o.p.waitForTimeout(100); await o.p.locator('.rc').first().click(); await o.step(3); await o.pic('b_craft'); await o.key('Escape'); await o.st('axe');
// 나무 베기
const tr = await o.ev(() => { const g = __g, p = g.player.pos; const t = __T.RES.trees.filter(t => t.on).sort((a, b) => Math.hypot(a.x - p.x, a.z - p.z) - Math.hypot(b.x - p.x, b.z - p.z))[3]; g.player.spawn(t.x - 0.9, t.z - 1.0, 0); faceTo(t.x, t.z); g.player.yaw = g.camYaw + Math.PI; step(20); return { hp: t.hp, r: t.rad }; }); console.log('tree', JSON.stringify(tr));
await o.p.mouse.move(800, 400); await o.p.mouse.down(); await o.step(24); await o.pic('b_chop'); let n = 0; while (n++ < 40 && !(await o.ev(() => __g.trees))) await o.step(20); await o.p.mouse.up(); console.log('frames', n * 20); await o.step(50); await o.pic('b_fall'); await o.step(40); await o.pic('b_fall2'); await o.step(160); await o.pic('b_log'); await o.st('felled'); console.log(await o.ev(() => JSON.stringify(__g.things.drops.map(d => [d.id, d.x.toFixed(1), d.z.toFixed(1)]))));
await o.ev(() => { const d = __g.things.drops[0]; if (d) { __g.player.spawn(d.x + 1, d.z, 0); faceTo(d.x, d.z); step(5); } }); await o.st(); await o.key('e', 40);
// 벽난로
await o.ev(() => { const s = __g.build.stations.find(s => s.t === 'hearth'), c = __T.CABIN, d = Math.hypot(c.x - s.x, c.z - s.z); __g.player.spawn(s.x + (c.x - s.x) / d * 1.9, s.z + (c.z - s.z) / d * 1.9, 0); faceTo(s.x, s.z); step(5); }); await o.st('hearth'); await o.key('e', 80); await o.pic('b_fire', 60); await o.st('fire'); await o.ev(() => { __g.setClock(11.9); step(200); }); await o.pic('b_night', 60); await o.st('night');
await o.b.close();
