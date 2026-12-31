// 물건과 만드는 법. 아이콘은 32x32 SVG 조각이다.
const w1 = '#8a5a33', w2 = '#c08a52', st = '#8d8f92', st2 = '#b9bbbd', rd = '#b5432f', gn = '#6f7f3a', yl = '#d2a240', bn = '#5b3a24', wh = '#ece7dc', ir = '#5d6a78';
const p = (d, f, x = '') => `<path d="${d}" fill="${f}" ${x}/>`, l = (d, s, w) => `<path d="${d}" fill="none" stroke="${s}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`, c = (x, y, r, f) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${f}"/>`;
const haft = l('M8 27 20 8', w1, 3.4);
export const ITEMS = {
  branch: { n: '나뭇가지', w: 0.4, d: '불쏘시개로도, 도구 자루로도 쓴다.', i: l('M6 26 26 6M14 18 12 9M20 12l7 2', w1, 3) },
  log: { n: '통나무', w: 3, d: '도끼로 나무를 베어 얻는다. 널빤지로 켜거나 땔감으로 쓴다.', i: p('M5 18 21 6l7 8-16 13z', w1) + `<ellipse cx="8.5" cy="22.5" rx="4" ry="5.6" transform="rotate(-38 8.5 22.5)" fill="${w2}"/>` + c(8.5, 22.5, 1.6, w1) },
  plank: { n: '널빤지', w: 1, d: '바닥, 벽, 지붕의 재료.', i: p('M3 20 23 6l5 3L8 24z', w2) + p('M8 24 28 9v3L8 27z', w1) },
  stone: { n: '돌', w: 1, d: '개울가와 절벽 아래에 많다.', i: p('M5 20 10 9l10-3 8 9-4 11H9z', st) + p('M10 9l10-3-4 9-11 5z', st2) },
  flint: { n: '부싯돌', w: 0.4, d: '날이 서는 검은 돌. 물가에서 줍는다.', i: p('M6 24 14 6l11 8-5 13z', '#3b4046') + p('M14 6l11 8-12 3z', '#69727b') },
  fiber: { n: '갈대', w: 0.2, d: '줄기를 꼬면 끈이 된다. 호숫가 습지에 자란다.', i: l('M10 28C10 18 9 12 6 5M16 28V4M22 28c0-10 1-16 4-22', '#b99b55', 2.4) + l('M9 21h14', bn, 2.4) },
  berry: { n: '산열매', w: 0.1, food: 9, d: '붉은 덤불에서 딴다. 야크와 곰도 좋아한다.', i: c(11, 20, 5.5, rd) + c(20, 22, 5.5, '#9d3325') + c(16, 13, 5.5, '#c9543c') + l('M16 8c1-3 4-4 7-3', gn, 2.2) },
  meat: { n: '날고기', w: 0.6, food: 6, raw: 1, d: '구워 먹어야 한다. 늑대와 검독수리가 좋아한다.', i: p('M6 19c0-7 8-13 15-11 6 2 7 9 2 13-4 4-17 6-17-2z', '#a63a35') + p('M10 19c1-4 6-8 10-7 3 1 3 4 1 6-3 3-11 5-11 1z', '#cf6a5c') + c(17, 16, 2.4, wh) },
  cmeat: { n: '구운 고기', w: 0.5, food: 38, warm: 8, d: '몸이 따뜻해지는 든든한 끼니.', i: p('M6 19c0-7 8-13 15-11 6 2 7 9 2 13-4 4-17 6-17-2z', '#6d3c22') + l('M11 20l9-9M15 22l7-7', '#3d2114', 1.8) + c(24, 8, 3, wh) },
  fish: { n: '물고기', w: 0.4, food: 5, raw: 1, d: '작살로 잡거나 수달이 몰아다 준다.', i: p('M4 16c5-8 14-8 19-1l6-5v13l-6-5c-5 7-14 6-19-2z', '#7f98a3') + p('M4 16c5 2 13 3 19 0-5 7-14 8-19 0z', '#c6d2d4') + c(9, 14.5, 1.3, '#222') },
  cfish: { n: '구운 생선', w: 0.3, food: 26, warm: 5, d: '담백하다. 소금이 있으면 더 좋겠다.', i: p('M4 16c5-8 14-8 19-1l6-5v13l-6-5c-5 7-14 6-19-2z', '#a8703a') + l('M12 12l2 8M17 12l1 8', '#5c3618', 1.8) + c(8, 14.5, 1.2, wh) },
  hide: { n: '가죽', w: 0.8, d: '사슴을 사냥해 얻는다. 옷감이 된다.', i: p('M8 6l4 3h8l4-3 3 5-4 4 1 8 3 3-5 3-3-3h-6l-3 3-5-3 3-3 1-8-4-4z', '#a87347') + p('M12 12h8l1 9-5 3-5-3z', '#c08f60') },
  wool: { n: '털뭉치', w: 0.2, d: '곁을 준 야크와 산양을 빗겨 얻는다.', i: c(12, 18, 7, '#d9cfbd') + c(20, 17, 7, '#cbbfa9') + c(16, 12, 6.5, '#e8e0d1') + l('M10 18c3-3 8-3 11 0M13 13c2-2 5-2 7 0', '#a89a82', 1.4) },
  salt: { n: '돌소금', w: 0.3, d: '절벽 아래 흰 바위에서 긁어낸다. 산양이 사족을 못 쓴다.', i: p('M7 22 12 9l8-2 6 9-4 10H11z', '#efe3dc') + p('M12 9l8-2-2 10-11 5z', '#fff') + p('M18 17l8-1-4 10z', '#d9c2b8') },
  ore: { n: '쇳돌', w: 1.6, d: '붉은 줄무늬가 있는 돌. 화로에 녹인다.', i: p('M5 20 10 9l10-3 8 9-4 11H9z', '#6d6460') + l('M10 20l5-8M17 23l5-9', '#b8623a', 2.6) },
  iron: { n: '쇠', w: 1.2, d: '단단한 도구의 재료.', i: p('M4 21l4-9h14l6 9z', ir) + p('M8 12h14l3-4H12z', '#8e9ba8') },
  hay: { n: '여물', w: 0.3, d: '갈대와 열매를 버무린 먹이. 야크, 산양이 먹는다.', i: p('M5 24c2-10 6-15 11-15s9 5 11 15z', '#b99b55') + l('M9 23l4-11M16 24V10M23 23l-4-11', '#866a30', 1.6) + l('M8 18h16', bn, 2.2) },
  axe: { n: '돌도끼', w: 1.5, tool: 'axe', pow: 1, d: '나무를 벤다. 날이 닿은 쪽으로 쓰러진다.', i: haft + p('M15 5l10 2 2 8-6 1-4-4z', st) },
  pick: { n: '돌곡괭이', w: 1.6, tool: 'pick', pow: 1, d: '바위와 쇳돌을 캔다.', i: haft + p('M9 6c7-3 14 0 19 9-6-4-11-5-17-4z', st) },
  spear: { n: '작살', w: 1, tool: 'spear', pow: 1, d: '물고기를 찌르고, 몸을 지킨다.', i: l('M6 27 22 10', w1, 2.6) + p('M20 12l2-7 6-1-1 6-6 3z', st) },
  iaxe: { n: '쇠도끼', w: 1.6, tool: 'axe', pow: 2, d: '두 배 빠르게 벤다.', i: haft + p('M14 4l12 2 2 10-7 1-5-5z', ir) + p('M26 6l2 10-3 .4L22 6z', '#aab6c0') },
  ipick: { n: '쇠곡괭이', w: 1.7, tool: 'pick', pow: 2, d: '두 배 빠르게 캔다.', i: haft + p('M8 6c8-4 16 0 21 10-7-5-12-6-19-5z', ir) + l('M9 6c8-3 14 0 19 9', '#aab6c0', 1.2) },
  torch: { n: '횃불', w: 0.6, tool: 'torch', d: '어둠을 밝히고 조금 따뜻하다. 곰은 불을 피한다.', i: l('M12 28l5-14', w1, 3.4) + p('M17 3c5 4 6 8 3 12h-6c-3-4 0-7 3-12z', '#e08a2c') + p('M17 8c2 2 3 4 1 7h-3c-1-3 1-4 2-7z', '#f7d774') },
  coat: { n: '털외투', w: 2, wear: 1, d: '입고 있으면 찬바람을 훨씬 잘 견딘다.', i: p('M9 6l7 3 7-3 6 8-4 3-1-1v12H8V16l-1 1-4-3z', '#5f4632') + p('M12 6l4 4 4-4 1 3-5 5-5-5z', wh) + l('M16 14v13', wh, 2) },
};
// at: 필요한 자리(없으면 맨손). fire = 불, bench = 작업대, furnace = 화로
export const RECIPES = [
  { out: 'axe', need: { branch: 2, flint: 1, fiber: 2 } }, { out: 'pick', need: { branch: 2, stone: 3, fiber: 2 } }, { out: 'spear', need: { branch: 3, flint: 1, fiber: 1 } }, { out: 'torch', need: { branch: 1, fiber: 2 } },
  { out: 'plank', k: 4, need: { log: 1 } }, { out: 'hay', k: 2, need: { fiber: 3, berry: 1 } },
  { out: 'cmeat', need: { meat: 1 }, at: 'fire' }, { out: 'cfish', need: { fish: 1 }, at: 'fire' },
  { out: 'coat', need: { hide: 3, wool: 4, fiber: 4 }, at: 'bench' }, { out: 'iron', need: { ore: 2, log: 1 }, at: 'furnace' },
  { out: 'iaxe', need: { iron: 2, branch: 2, hide: 1 }, at: 'bench' }, { out: 'ipick', need: { iron: 2, branch: 2, hide: 1 }, at: 'bench' },
];
export const AT = { fire: '불 곁에서', bench: '작업대에서', furnace: '화로에서' };
export const BUILD = [
  { id: 'fire', n: '모닥불', need: { branch: 4, stone: 4 }, d: '몸을 녹이고 음식을 굽는다. 땔감이 떨어지면 꺼진다.' },
  { id: 'floor', n: '바닥', need: { plank: 4 }, d: '맞닿은 바닥끼리 이어 붙는다.' }, { id: 'wall', n: '벽', need: { plank: 4 }, d: '바람을 막는다.' }, { id: 'window', n: '창벽', need: { plank: 4 }, d: '창이 난 벽.' }, { id: 'door', n: '문', need: { plank: 5 }, d: 'E로 여닫는다.' }, { id: 'roof', n: '지붕', need: { plank: 4, fiber: 2 }, d: 'R로 낮은 쪽의 방향을 돌린다.' }, { id: 'fence', n: '울타리', need: { plank: 1, branch: 2 }, d: '거점의 가장자리.' },
  { id: 'bench', n: '작업대', need: { plank: 6, stone: 4 }, d: '옷과 쇠 도구를 만든다.' }, { id: 'furnace', n: '화로', need: { stone: 16, flint: 2 }, d: '쇳돌을 녹인다.' }, { id: 'bed', n: '잠자리', need: { plank: 4, fiber: 6 }, d: '아침까지 잔다. 쓰러지면 여기서 깬다.' }, { id: 'chest', n: '궤짝', need: { plank: 6 }, d: '물건을 넣어 둔다.' }, { id: 'trough', n: '여물통', need: { plank: 5 }, d: '여물을 채워 두면 거점의 동물이 신이 나서 일한다.' },
];
export const icon = id => `<svg viewBox="0 0 32 32" aria-hidden="true">${ITEMS[id]?.i || BICON[id] || ''}</svg>`;
const BICON = {
  fire: l('M6 26 26 20M6 20l20 6', w1, 3) + p('M16 3c6 6 7 11 3 16h-7c-4-6 1-9 4-16z', '#e08a2c') + p('M16 10c2 3 3 5 1 9h-3c-2-4 1-5 2-9z', '#f7d774'), floor: p('M3 18 16 11l13 7-13 7z', w2) + l('M9.5 14.5l13 7M7 16l13 7', w1, 1.2), wall: p('M5 6h22v21H5z', w2) + l('M5 11h22M5 16h22M5 21h22', w1, 1.6), window: p('M5 6h22v21H5z', w2) + p('M11 11h10v8H11z', '#a9c3cc') + l('M16 11v8M11 15h10', w1, 1.4), door: p('M5 6h22v21H5z', w2) + p('M11 10h10v17H11z', bn) + c(19, 19, 1.1, yl), roof: p('M3 22 16 8l13 14-3 3-10-11L6 25z', w1) + p('M8 23l8-9 8 9z', w2), fence: l('M7 8v19M16 8v19M25 8v19', w1, 3) + l('M4 14h24M4 21h24', w2, 2.6),
  bench: p('M3 12h26v4H3z', w2) + p('M6 16h3v11H6zM23 16h3v11h-3z', w1) + p('M13 7l7 1v4h-7z', st), furnace: p('M6 27V13l5-7h10l5 7v14z', st) + p('M12 27v-6c0-5 8-5 8 0v6z', '#2c2624') + p('M14 27c0-4 4-4 4 0z', '#e08a2c'), bed: p('M3 18h26v5H3z', w1) + p('M5 13h22v6H5z', '#8a9a6a') + p('M5 12h7v5H5z', wh) + l('M4 23v4M28 23v4', w1, 2.4), chest: p('M4 13h24v13H4z', w1) + p('M4 13c0-7 24-7 24 0z', w2) + p('M14 12h4v5h-4z', yl), trough: p('M3 14h26l-4 10H7z', w1) + p('M6 14c3-5 17-5 20 0z', '#b99b55'),
};
export const TOOLS = [{ k: 0, n: '맨손' }, { k: 'axe', n: '도끼', ids: ['iaxe', 'axe'] }, { k: 'pick', n: '곡괭이', ids: ['ipick', 'pick'] }, { k: 'spear', n: '작살', ids: ['spear'] }, { k: 'torch', n: '횃불', ids: ['torch'] }];
export const FOODS = ['cmeat', 'cfish', 'berry'];
