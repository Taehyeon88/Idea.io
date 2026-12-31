import { start } from './play.mjs';
const o = await start(); await o.pic('a_title'); await o.begin(); await o.pic('a_start');
await o.st('start');
// 문 앞으로 걸어가 열고 들어간다
await o.key('w', 90); await o.st('walk'); await o.key('e', 30); await o.key('w', 60); await o.st('in'); await o.pic('a_in', 60);
const c = await o.ev(() => { const s = __g.build.stations.find(s => s.t === 'chest'); return [s.x, s.z, CABIN = 0]; }).catch(() => null);
await o.ev(() => { const g = __g, s = g.build.stations.find(s => s.t === 'chest'), [cx, cz] = [__T.CABIN.x, __T.CABIN.z]; const d = Math.hypot(cx - s.x, cz - s.z); g.player.spawn(s.x + (cx - s.x) / d * 1.3, s.z + (cz - s.z) / d * 1.3, 0); faceTo(s.x, s.z); step(10); });
await o.st('chest?'); await o.pic('a_room'); await o.key('e', 5); await o.pic('a_chest'); await o.key('Escape'); await o.key('Tab'); await o.pic('a_bag'); await o.key('m'); await o.pic('a_map'); await o.key('j'); await o.pic('a_book'); await o.key('Escape'); await o.key('`'); await o.pic('a_debug'); await o.key('`'); await o.key('Escape'); await o.pic('a_menu');
await o.b.close();
