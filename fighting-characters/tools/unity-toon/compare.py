"""python compare.py <Assets/Characters/이름> <저장할 그림.png> [--build]     원화와 유니티 화면을 겹쳐 점수를 낸다
비교할 그림과 시점은 그 폴더의 compare.json에 적는다. flip을 true로 두면 그림을 좌우로 뒤집어 비교한다. Unity 경로는 환경 변수 UNITY로 바꿀 수 있다. numpy와 opencv가 필요하다
윤곽 = 겹치는 넓이 / 합친 넓이.  일치 = 윤곽, 색 구역, 그늘이 모두 같은 화소의 비율"""
import json, os, subprocess, sys
from pathlib import Path
import cv2, numpy as np
sys.stdout.reconfigure(encoding='utf-8'); HERE = Path(__file__).resolve().parent
if len(sys.argv) < 3: sys.exit(__doc__)
char = (HERE / sys.argv[1]).resolve(); out = Path(sys.argv[2]).resolve(); views = json.loads((char / 'compare.json').read_text(encoding='utf-8'))['views']
UNITY = os.environ.get('UNITY', 'C:/Program Files/Unity/Hub/Editor/' + (HERE / 'ProjectSettings/ProjectVersion.txt').read_text().split()[1] + '/Editor/Unity.exe')
PAL = dict(black=(0, 0, 0), white=(255, 255, 255), skin=(253, 207, 176), skin_d=(233, 174, 144), navy=(54, 58, 103), navy_d=(28, 37, 66), coral=(213, 87, 102), coral_d=(134, 59, 66), bg=(213, 221, 219)); V = np.array(list(PAL.values()), float); GROUP = np.array([0, 1, 2, 2, 3, 3, 4, 4, 5]); H, W = 1000, 1000
rd = lambda p: cv2.cvtColor(cv2.imdecode(np.fromfile(str(p), np.uint8), 1), cv2.COLOR_BGR2RGB)


def norm(p, flip=False):
    """발끝에서 정수리까지를 1000화소로 맞춘다"""
    im = rd(p).astype(np.float32); im = im[:, ::-1].copy() if flip else im; lab = np.stack([((im - v) ** 2).sum(2) for v in V.astype(np.float32)]).argmin(0); bg = np.median(im[:20, :20].reshape(-1, 3), axis=0); m = (np.abs(im - bg).max(2) > 14).astype(np.uint8)
    _, l, s, _ = cv2.connectedComponentsWithStats(m); m = l == 1 + s[1:, 4].argmax(); lab[~m] = 8; y, x = np.where(m); k = H / (y.max() - y.min() + 1); M = np.float32([[k, 0, W / 2 - (x.min() + x.max()) / 2 * k], [0, k, 20 - y.min() * k]]); f = lambda a, i, b: cv2.warpAffine(a.astype(np.uint8), M, (W, H + 40), flags=i, borderValue=b)
    return f(im, cv2.INTER_AREA, PAL['bg']), f(lab, cv2.INTER_NEAREST, 8), f(m, cv2.INTER_NEAREST, 0) > 0


(HERE / 'Logs').mkdir(exist_ok=True); r = subprocess.run([UNITY, '-batchmode', '-projectPath', str(HERE), *(['-build'] if '--build' in sys.argv else []), '-executeMethod', 'ToonShots.Run', '-char', char.name, '-shots', ';'.join(f"cmp_{v['name']}|{v['shot']}" for v in views), '-logFile', str(HERE / 'Logs/compare.log')])
if r.returncode: sys.exit('유니티가 그림을 뽑지 못했다. Logs/compare.log를 본다. 편집기가 이 프로젝트를 열고 있으면 먼저 닫는다')
rows = []
for v in views:
    A, B = norm(char / v['drawing'], v.get('flip', False)), norm(HERE / f"Shots/cmp_{v['name']}.png"); iou = lambda d: (lambda q: (q & A[2]).sum() / (q | A[2]).sum())(np.roll(B[2], d, 1)); dx = max(range(-150, 151, 3), key=iou); bi, bl, bm = [np.roll(z, dx, 1) for z in B]
    u, both = A[2] | bm, A[2] & bm; part = both & (GROUP[A[1]] != GROUP[bl]); shade = both & ~part & (A[1] != bl); n = u.sum(); same = 1 - ((A[2] ^ bm).sum() + part.sum() + shade.sum()) / n
    print(f"{v['name']:<6} 윤곽 {iou(dx):.3f}  일치 {same:.0%}  (윤곽 밖 {(A[2] ^ bm).sum() / n:.0%}, 색 구역 {part.sum() / n:.0%}, 그늘 {shade.sum() / n:.0%})  {v.get('note', '')}")
    c = np.full((H + 40, W, 3), 255, np.uint8); c[both] = 225; c[A[2] & ~bm] = (60, 110, 230); c[bm & ~A[2]] = (235, 120, 40); c[part] = (190, 60, 170); c[shade] = (250, 205, 60); rows.append(np.concatenate([A[0], bi, c], 1)[:, 150:-150])
while len(rows) % 2: rows.append(np.full_like(rows[0], 255))
s = np.concatenate([np.concatenate(rows[i:i + 2], 1) for i in range(0, len(rows), 2)]); s = cv2.resize(s, None, fx=.45, fy=.45, interpolation=cv2.INTER_AREA); cv2.imencode('.png', s[:, :, ::-1])[1].tofile(str(out)); print(out)
