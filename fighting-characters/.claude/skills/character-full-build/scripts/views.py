"""네 방향 원화를 재고, 기준 옆모습을 정한다
python views.py check 정면.png 좌측.png 우측.png 후면.png --out 확인.png
    네 장의 키를 맞춰 나란히 놓고 같은 높이의 눈금을 긋는다. 정면과 후면은 윤곽이 같아야 한다. 좌우는 달라도 된다
python views.py pick left|right 정면.png 좌측.png 우측.png 후면.png --out 저장할/앞부분
    사용자가 고른 옆면이 화면 오른쪽을 보게 한다. 좌측을 고르면 네 장을 모두 뒤집고 좌우 이름을 바꾼다
좌측 그림은 캐릭터가 화면 왼쪽을, 우측 그림은 오른쪽을 본다. 배경은 단색이어야 한다"""
import argparse, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageOps
from scipy import ndimage as nd
sys.stdout.reconfigure(encoding='utf-8'); N = 1000; NAMES = ('front', 'left', 'right', 'back')


def figure(im):
    """배경과 이어지지 않은 가장 큰 덩어리 = 인물"""
    a = np.asarray(im.convert('RGB')).astype(int); bg = np.median(np.concatenate([a[:20, :20].reshape(-1, 3), a[:20, -20:].reshape(-1, 3)]), 0)
    l, n = nd.label(np.abs(a - bg).max(2) > 18)
    if not n: sys.exit('인물을 찾지 못했다. 배경이 단색인지 본다')
    return nd.binary_fill_holes(l == 1 + np.bincount(l.ravel())[1:].argmax()) & (np.abs(a - bg).max(2) > 18)


def norm(im):
    """정수리에서 발끝까지를 1000화소로, 가로 가운데는 정수리 둘레의 중심으로"""
    m = figure(im); y, x = np.where(m); y0, y1 = y.min(), y.max(); k = N / (y1 - y0 + 1); w, h = round(im.width * k), round(im.height * k); top = round(y0 * k)
    mm = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize((w, h))) > 127; c = np.asarray(im.convert('RGB').resize((w, h), Image.LANCZOS)); mid = round((x.min() + x.max()) / 2 * k); W = 700
    M, C = np.zeros((N, 2 * W), bool), np.full((N, 2 * W, 3), c[2, 2], np.uint8); s0, s1 = max(0, mid - W), min(w, mid + W); d = s0 - (mid - W); r = mm[top:top + N, s0:s1]
    M[:len(r), d:d + s1 - s0] = r; C[:len(r), d:d + s1 - s0] = c[top:top + N, s0:s1][:len(r)]; return M, C, y1 - y0 + 1


def iou(a, b):
    """가로로 밀어 가장 잘 겹치는 곳에서 잰다"""
    f = lambda d: (lambda q: (q & a).sum() / (q | a).sum())(np.roll(b, d, 1)); d = max(range(-120, 121, 2), key=f); return f(d), d


def width(m): return np.array([(lambda x: x[-1] - x[0] + 1 if len(x) else 0)(np.where(r)[0]) for r in m])


def check(ims, out):
    V = [norm(i) for i in ims]; F, L, R, B = V; bad = 0; hs = [v[2] for v in V]; say = lambda ok, t: print(('통과  ' if ok else '확인  ') + t)
    k = max(hs) / min(hs); say(k < 1.02, f'그림 속 키(화소): ' + ', '.join(f'{n} {h}' for n, h in zip(('정면', '좌측', '우측', '후면'), hs)) + f'. 차이 {k - 1:.1%} (2% 안쪽)')
    s, d = iou(F[0], B[0][:, ::-1]); say(s >= .97, f'정면과 뒤집은 후면의 윤곽 {s:.3f} (0.97 이상. 레이는 0.86이었고 모델이 양쪽에 다 맞지 않았다)')
    wf, wb = width(F[0]), width(B[0])
    for y in range(25, N, 50):
        a, b = wf[y - 15:y + 15].mean(), wb[y - 15:y + 15].mean()
        if abs(a - b) > max(12, .06 * a): print(f'        위에서 {y / 10:.0f}% 높이: 정면 폭 {a:.0f}, 후면 폭 {b:.0f}')
    s, d = iou(L[0], R[0][:, ::-1]); c = np.abs(L[1].astype(int) - np.roll(R[1][:, ::-1], d, 1)).max(2)[L[0]]; same = (c < 24).mean()
    if s > .99 and same > .97: print(f'확인  우측이 좌측을 뒤집은 그림이다(윤곽 {s:.3f}, 색 {same:.0%}). 좌우는 따로 그려야 한다')
    else: print(f'참고  좌측과 뒤집은 우측의 윤곽 {s:.3f}. 머리, 소품, 옷이 달라서 생긴 차이는 괜찮다. 가슴, 등, 다리의 굵기와 키 높이가 다르면 고친다')
    G = np.concatenate([v[1][:, 200:-200] for v in V], 1); im = Image.fromarray(G); q = ImageDraw.Draw(im)
    for i in range(0, 21): q.line([(0, min(N - 1, i * N // 20)), (im.width, min(N - 1, i * N // 20))], fill=(230, 60, 60) if i % 2 == 0 else (240, 170, 170)); i % 2 or q.text((4, min(N - 14, i * N // 20 + 2)), f'{100 - i * 5}%', fill=(200, 0, 0))
    im.save(out); print('눈으로 볼 그림:', out, '\n턱, 어깨, 허리띠, 가랑이, 옷 밑단이 네 장에서 같은 눈금에 있는지, 좌우가 정말 옆면인지(먼 쪽 가슴과 두 발이 함께 보이면 돌아간 그림) 본다')


def pick(side, ims, out, force):
    f = ImageOps.mirror if side == 'left' else (lambda i: i); F, L, R, B = [f(i) for i in ims]
    if side == 'left': L, R = R, L
    turn = Image.fromarray(np.concatenate([norm(i)[1][:, 200:-200] for i in (F, L, R, B)], 1)); S = {**dict(zip(NAMES, (F, L, R, B))), 'body-left': ImageOps.mirror(R), 'turnaround': turn}      # everything is ready before the first file is written
    old = [f'{out}-{n}.png' for n in S if Path(f'{out}-{n}.png').exists()]
    if old and not force: sys.exit(f'이미 있다: {", ".join(old)}. 새 이름을 쓰거나 --force를 붙인다')
    for n, i in S.items(): i.save(f'{out}-{n}.png'); print(f'{out}-{n}.png')
    print(f'기준 옆모습은 {out}-right.png이다. {out}-body-left.png는 그것을 왼쪽으로 돌린 것이고 더미의 references.left에 쓴다')
    if side == 'left': print('뒤집었으므로 글자, 문양, 도복의 여밈 방향, 한쪽에만 있는 소품을 확인한다')


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest='mode', required=True)
for m in ('check', 'pick'):
    q = s.add_parser(m)
    if m == 'pick': q.add_argument('side', choices=('left', 'right')); q.add_argument('--force', action='store_true')
    for n in NAMES: q.add_argument(n)
    q.add_argument('--out', required=True)
a = p.parse_args(); Path(a.out).parent.mkdir(parents=True, exist_ok=True); ims = [Image.open(getattr(a, n)).convert('RGB') for n in NAMES]
check(ims, a.out) if a.mode == 'check' else pick(a.side, ims, a.out, a.force)
