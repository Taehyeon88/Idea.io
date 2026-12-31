// 모든 코드를 HTML 파일 하나로 묶는다. --serve 를 주면 저장할 때마다 다시 묶고 로컬 주소로 연다.
import { build } from 'esbuild';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export async function bundle() {
  const r = await build({
    entryPoints: [path.join(root, 'src/main.js')], bundle: true, minify: true, write: false,
    format: 'iife', target: 'es2022', legalComments: 'none', charset: 'utf8',
    loader: { '.css': 'text' },
  });
  const js = r.outputFiles[0].text.replace(/<\/script/g, '<\\/script');
  const html = fs.readFileSync(path.join(root, 'src/index.html'), 'utf8').replace('<!--SCRIPT-->', () => `<script>${js}</script>`);
  fs.mkdirSync(path.join(root, 'dist'), { recursive: true });
  fs.writeFileSync(path.join(root, 'dist/index.html'), html);
  return html.length;
}
const size = await bundle();
console.log(`dist/index.html ${(size / 1024).toFixed(0)} KB`);
if (process.argv.includes('--serve')) {
  let t; fs.watch(path.join(root, 'src'), { recursive: true }, () => { clearTimeout(t); t = setTimeout(() => bundle().then(() => console.log('다시 묶음'), e => console.error(e.message)), 150); });
  http.createServer((q, s) => { s.setHeader('content-type', 'text/html; charset=utf-8'); s.setHeader('cache-control', 'no-store'); fs.createReadStream(path.join(root, 'dist/index.html')).pipe(s); })
    .listen(5178, '127.0.0.1', () => console.log('http://localhost:5178'));
}
