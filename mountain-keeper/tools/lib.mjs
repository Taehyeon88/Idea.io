// 만든 HTML 파일을 실제 크롬(GPU 사용)으로 열어 플레이하고 화면을 찍는 도구
import { chromium } from 'playwright-core';
import path from 'node:path';
import fs from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
export const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export async function open({ w = 1600, h = 900, hash = '' } = {}) {
  const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--force_high_performance_gpu', '--autoplay-policy=no-user-gesture-required', '--disable-gpu-vsync', '--disable-frame-rate-limit'] });
  const p = await b.newPage({ viewport: { width: w, height: h } }); const logs = [];
  await p.evaluate(async () => { document.createElement('canvas').getContext('webgl2', { powerPreference: 'high-performance' }); await new Promise(r => setTimeout(r, 1500)); }); // 첫 컨텍스트는 GPU 전환 때문에 끊긴다
  p.on('console', m => { const t = m.text(); logs.push(t); if (m.type() === 'error' || m.type() === 'warning' || /build|TEST/.test(t)) console.log(`[${m.type()}]`, t.slice(0, 1500)); }); p.on('pageerror', e => console.log('[pageerror]', e.stack?.slice(0, 1500)));
  await p.goto(pathToFileURL(path.join(root, 'dist/index.html')).href + hash); fs.mkdirSync(path.join(root, 'shots'), { recursive: true });
  return { b, p, logs, shot: n => p.screenshot({ path: path.join(root, 'shots', n + '.jpg'), type: 'jpeg', quality: 88 }) };
}
