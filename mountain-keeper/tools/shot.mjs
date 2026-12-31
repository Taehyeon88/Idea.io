import { start } from './play.mjs';
const { b, p, shot, logs } = await start();
await p.evaluate(() => step(10)); await shot('g_title');
await p.evaluate(() => { __g.begin('new'); step(90); }); await shot('g_start');
console.log(await p.evaluate(() => JSON.stringify({ ms: __g.fps, goal: __g.goal.t, pos: __g.player.pos, n: __g.animals.length, tris: __g.renderer.info.render })));
await b.close();
