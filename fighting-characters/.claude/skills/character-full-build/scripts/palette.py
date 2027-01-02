"""원화의 색을 템플릿 팔레트 값으로 맞춘다. 그림 모델은 정확한 HEX를 지키지 못한다
python palette.py 원본.png 결과.png --tone 6:335-16 --tone 12:195-275@.18,.17 [--box 12:0,500,832,1216] [--skip x0,y0,x1,y1]
--tone 번호:색상각 시작-끝[@최소 채도,최소 밝기]   그 범위의 색을 팔레트 번호의 밝은 면과 그늘 두 톤으로 바꾼다. 색상각은 0~360이고 0을 넘겨도 된다
--box  번호:x0,y0,x1,y1   그 번호를 이 사각형 안에서만 바꾼다. 피부와 비슷한 색(짚, 사슴 갈색)에는 꼭 쓴다
--skip 사각형              이 안은 건드리지 않는다
--flatten 20 [--shade .9]  그늘이 얼룩덜룩할 때. 이 크기(px)보다 넓게 번진 어두움은 걷어 내고 주름만 그늘로 남긴다. --shade를 올리면 주름이 늘어난다
--tone 없이 실행하면 그림에 있는 색상각의 분포를 보여 준다"""
import argparse, colorsys, re, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd
sys.stdout.reconfigure(encoding='utf-8')
T = (Path(__file__).resolve().parents[4] / 'references/캐릭터_창작_템플릿.md').read_text(encoding='utf-8')
PAL = {int(n): (name.strip(), l, d) for n, name, l, d in re.findall(r'^\|\s*(\d+)\s*\|([^|]+)\|\s*#(\w{6})\s*\|\s*#(\w{6})\s*\|', T, re.M)}; rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255
if len(PAL) != 12: sys.exit(f'템플릿에서 팔레트 12색을 읽지 못했다({len(PAL)}색)')
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('src'); p.add_argument('out', nargs='?'); p.add_argument('--tone', action='append', default=[]); p.add_argument('--box', action='append', default=[]); p.add_argument('--skip', action='append', default=[]); p.add_argument('--flatten', type=int, default=0); p.add_argument('--shade', type=float, default=.8); a = p.parse_args()
im = np.asarray(Image.open(a.src).convert('RGB')).astype(float) / 255; mx, mn = im.max(2), im.min(2); d = mx - mn; V = mx; S = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0); r, g, b = im[..., 0], im[..., 1], im[..., 2]; dd = np.maximum(d, 1e-6)
H = np.where(mx == r, (g - b) / dd % 6, np.where(mx == g, (b - r) / dd + 2, (r - g) / dd + 4)) * 60
bg = np.abs(im - np.median(im[:20, :20].reshape(-1, 3), 0)).max(2) < .085
if not a.tone:
    m = (S > .18) & (V > .12) & ~bg; h = np.bincount((H[m] // 10).astype(int), minlength=36)
    for i in np.where(h > .003 * m.sum())[0]: q = m & (H // 10 == i); print(f'{i * 10:3d}~{i * 10 + 10:3d}도  {h[i] / m.sum():5.1%}  채도 {np.median(S[q]):.2f}  밝기 {np.median(V[q]):.2f}')
    print('팔레트:', ', '.join(f'{n} {x[0]} {colorsys.rgb_to_hsv(*rgb(x[1]))[0] * 360:.0f}도' for n, x in PAL.items())); sys.exit()
if not a.out: p.error('결과 파일 이름이 없다')
if Path(a.out).resolve() == Path(a.src).resolve(): p.error('원본에 덮어쓰지 않는다. 다른 이름을 쓴다')
box = lambda s: tuple(map(int, s.split(','))); out = im.copy(); skip = np.zeros(V.shape, bool)
for s in a.skip: x0, y0, x1, y1 = box(s); skip[y0:y1, x0:x1] = True
lim = {}
for s in a.box: n, q = s.split(':'); x0, y0, x1, y1 = box(q); lim.setdefault(int(n), np.zeros(V.shape, bool))[y0:y1, x0:x1] = True
used = {t.split(':')[0] for t in a.tone}
if {str(n) for n in lim} - used: p.error(f'--box의 번호 {sorted(lim)}가 --tone에 없다')
for t in a.tone:
    q = re.fullmatch(r'(\d+):(\d+)-(\d+)(?:@([\d.]+),([\d.]+))?', t)
    if not q or int(q[1]) not in PAL: p.error(f'--tone {t}를 읽지 못했다')
    n, lo, hi = int(q[1]), int(q[2]), int(q[3]); sm, vm = float(q[4] or .35), float(q[5] or .2); name, L, D = PAL[n]; L, D = rgb(L), rgb(D)
    m = ((H >= lo) & (H <= hi) if lo <= hi else (H >= lo) | (H <= hi)) & (S > sm) & (V > vm) & ~bg & ~skip & lim.get(n, True); lab, c = nd.label(m); m &= (np.bincount(lab.ravel()) > 40)[lab]
    if not m.any(): print(f'{n} {name}: 해당하는 색이 없다'); continue
    ref = np.percentile(V[m], 88); light = m & (V > a.shade * ref); core = m & (V > .45 * ref)
    if a.flatten:      # compare each pixel with its surroundings inside the coloured area, so a wide gradient drops out and the folds stay
        w = core.astype(float); near = nd.gaussian_filter(V * w, a.flatten / 2) / np.maximum(nd.gaussian_filter(w, a.flatten / 2), 1e-3); light = core & (V > a.shade * near)
    shade = nd.binary_dilation(nd.binary_opening(core & ~light, iterations=2), iterations=2) & core & ~light
    out[m] = (L * np.clip(V / (a.shade * ref), 0, 1)[..., None])[m]; out[light] = L; out[shade] = D      # what is neither stays a blend toward the black line
    print(f'{n} {name}: 인물의 {m.sum() / (~bg).sum():.0%} (밝은 면 {light.sum() / m.sum():.0%}, 그늘 {shade.sum() / m.sum():.0%})')
Path(a.out).parent.mkdir(parents=True, exist_ok=True); Image.fromarray((out * 255).round().astype(np.uint8)).save(a.out); print(a.out)
