"""극진 가라데 스타일 자료를 만드는 도구. 필요: pip install pillow numpy opencv-python-headless (frames, pose만 opencv)

python build.py img                       moves.json + pose.json -> img/ 관절 연속 컷과 도표
python build.py frames 이름=영상.mp4 ...    실사 연속 컷 -> frames/ (git 제외). 이름은 bigmitt, kick, guard
python build.py angles 동작id              프레임별 무릎 각, 허벅지 각, 상체 기울기 출력
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
MOVES = json.loads((ROOT / 'data/moves.json').read_text(encoding='utf8'))
CLIPS = json.loads((ROOT / 'data/pose.json').read_text(encoding='utf8'))['clips']
L, R, INK, SUB, BG, GRID = '#eb6834', '#2a78d6', '#1f1f1d', '#6b6a65', '#fcfcfb', '#e4e3df'
FOE, HITLIMB = '#c9c8c3', '#8a8983'
BONES = [(5, 7), (7, 9), (6, 8), (8, 10), (5, 6), (5, 11), (6, 12), (11, 12), (11, 13), (13, 15), (12, 14), (14, 16)]


def font(s, bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/malgun%s.ttf' % ('bd' if bold else ''), s)


def pose(m, f):
    for name in (m['clip'], m.get('clip2')):
        c = CLIPS.get(name)
        if c and 0 <= f - c['start'] < len(c['kp']) and c['kp'][f - c['start']]:
            return np.array(c['kp'][f - c['start']], float)
    return None


def foe(m, f):
    c = CLIPS[m['clip']]
    k = c['kp2'][f - c['start']] if 'kp2' in c else None
    return np.array(k, float) if k else None


def angle(a, b, c):
    u, v = a - b, c - b
    return float(np.degrees(np.arccos(np.clip(u @ v / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-6), -1, 1))))


def measure(k, side):
    s = 0 if side == 'L' else 1
    hip, knee, ank = (k[j + s, :2] for j in (11, 13, 15))
    d = k[[5, 6], :2].mean(0) - k[[11, 12], :2].mean(0)
    t = knee - hip
    return angle(hip, knee, ank), float(np.degrees(np.arctan2(-t[1], abs(t[0])))), float(np.degrees(np.arctan2(d[0], -d[1])))


def strip(m):
    """한 동작의 핵심 자세를 같은 크기로 늘어놓는다. 주황 왼쪽, 파랑 오른쪽, 굵은 테두리는 접촉, 회색은 공격하는 상대, 짙은 회색은 차는 다리."""
    P = [(f, t, pose(m, f)) for f, t in m['key']]
    P = [p for p in P if p[2] is not None]
    fps = CLIPS[m['clip']]['fps']
    two = 'kp2' in CLIPS[m['clip']]
    W, H, cols = (300, 270, 4) if two else (210, 270, 6)
    rows = -(-len(P) // cols)
    im = Image.new('RGB', (W * min(cols, len(P)), 44 + rows * H), BG)
    d = ImageDraw.Draw(im)
    d.text((10, 8), m['name'], INK, font(20, True))
    # 옆으로 돌면 몸통이 짧게 찍히므로 클립 전체의 큰 값으로 배율을 맞춘다
    tor = np.percentile([np.linalg.norm(k[[5, 6], :2].mean(0) - k[[11, 12], :2].mean(0)) for *_, k in P], 70)
    z = (56 if two else 62) / tor
    mid = W * (.34 if two else .5)
    t0 = (m['hit'][-1]) / fps
    for i, (f, t, k) in enumerate(P):
        ox, oy = (i % cols) * W, 44 + (i // cols) * H
        hip = k[[11, 12], :2].mean(0)
        q = lambda j: (ox + mid + (k[j, 0] - hip[0]) * z, oy + 132 + (k[j, 1] - hip[1]) * z)
        cell = Image.new('RGB', (W, H), BG)
        cd = ImageDraw.Draw(cell)
        cd.rectangle((0, 0, W - 1, H - 1), outline=GRID)
        e = foe(m, f)
        if e is not None:
            el = lambda j: (mid + (e[j, 0] - hip[0]) * z, 132 + (e[j, 1] - hip[1]) * z)
            for a, b in BONES[:8]:      # 상대의 다리는 흐려서 자동 추적이 틀린다. 차는 다리는 strike에 손으로 찍어 둔다
                if e[a, 2] > .35 and e[b, 2] > .35:
                    cd.line((*el(a), *el(b)), fill=FOE, width=6, joint='curve')
            if e[[0, 3, 4], 2].max() > .4:
                hx, hy = np.mean([el(j) for j in (0, 3, 4) if e[j, 2] > .3], 0)
                cd.ellipse((hx - 12, hy - 14, hx + 12, hy + 14), outline=FOE, width=4)
        hit = m.get('strike', {}).get(str(f))
        if hit:
            cd.line([(mid + (x - hip[0]) * z, 132 + (y - hip[1]) * z) for x, y in hit], fill=HITLIMB, width=7, joint='curve')
        loc = lambda j: (q(j)[0] - ox, q(j)[1] - oy)
        ok = lambda j: k[j, 2] > .3
        for a, b in BONES if m.get('legs', True) else BONES[:8]:
            if ok(a) and ok(b):
                col = L if a % 2 and b % 2 else R if a % 2 == 0 and b % 2 == 0 else SUB
                cd.line((*loc(a), *loc(b)), fill=col, width=7, joint='curve')
                for j in (a, b):
                    x, y = loc(j)
                    cd.ellipse((x - 3.5, y - 3.5, x + 3.5, y + 3.5), fill=col)
        near = [j for j in (3, 4) if not two or np.linalg.norm(k[j, :2] - k[0, :2]) < .45 * tor]      # 가려진 귀는 엉뚱한 곳에 잡힌다
        head = np.mean([loc(j) for j in [0] + near], 0)
        cd.ellipse((head[0] - 13, head[1] - 15, head[0] + 13, head[1] + 15), outline=INK, width=4)
        nx, ny = loc(0)
        cd.line((head[0], head[1], nx, ny), fill=INK, width=3)
        if f in m['hit']:
            cd.rectangle((1, 1, W - 2, H - 2), outline=INK, width=3)
        cd.rectangle((3, H - 44, W - 4, H - 3), fill=BG)
        cd.text((8, H - 43), t, INK, font(15, True))
        cd.text((8, H - 23), '%+.2f초  f%d' % (f / fps - t0, f), SUB, font(13))
        im.paste(cell, (ox, oy))
    im.save(ROOT / 'img' / (m['id'] + '.png'), optimize=True)


def timeline():
    """연계의 타이밍. 묶음마다 첫 접촉을 0초로 놓는다."""
    C = MOVES['combos']
    x0, sx, rh = 150, 640, 74
    im = Image.new('RGB', (980, 110 + rh * len(C)), BG)
    d = ImageDraw.Draw(im)
    d.text((14, 10), '연계의 박자: 손은 짧게 붙고, 마지막 발 앞이 길다', INK, font(20, True))
    d.text((14, 42), '첫 접촉이 0초. 네모는 손, 큰 원은 발. 회색 띠는 강한 숨소리(추정). 숫자는 앞 타격과의 간격(초)', SUB, font(14))
    bot = 72 + rh * len(C)
    for i in range(-2, 12):
        if i % 2 == 0:
            x = x0 + 60 + i * .1 * sx
            d.line((x, 72, x, bot), fill=GRID)
            d.text((x - 10, bot + 6), '%.1f' % (i * .1), SUB, font(13))
    for i, c in enumerate(C):
        fps = CLIPS[c['clip']]['fps']
        f0 = c['hits'][0][0]
        X = lambda f: x0 + 60 + (f - f0) / fps * sx
        y = 72 + rh * i + 42
        d.text((14, y - 10), c['name'], INK, font(16, True))
        for a, b in c['breath']:
            d.rounded_rectangle((X(a), y + 23, X(b + 1), y + 28), 3, fill='#a9a8a2')
        d.line((X(f0), y, X(c['hits'][-1][0]), y), fill='#c9c8c3', width=2)
        for j, (f, s, what) in enumerate(c['hits']):
            col = L if s == 'L' else R
            r = 12 if '발' in what else 8
            box = (X(f) - r, y - r, X(f) + r, y + r)
            (d.ellipse if '발' in what else d.rectangle)(box, fill=col, outline=BG, width=2)
            d.text((X(f) - 14, y - 34), ('왼' if s == 'L' else '오') + what[0], INK, font(13))
            if j:
                p = c['hits'][j - 1][0]
                if f - p > 3:
                    d.text(((X(p) + X(f)) / 2 - 14, y + 1), '%.2f' % ((f - p) / fps), SUB, font(13))
    d.rectangle((760, 14, 774, 28), fill=L); d.text((780, 11), '왼쪽', INK, font(14))
    d.rectangle((830, 14, 844, 28), fill=R); d.text((850, 11), '오른쪽', INK, font(14))
    im.save(ROOT / 'img/combo-timing.png', optimize=True)


def knee_curve():
    """접촉을 0으로 맞춘 무릎 각. 접어 차기 4회 평균과 힘으로 찬 2회."""
    def series(clip):
        c = CLIPS[clip]
        a = np.array([measure(np.array(k, float), 'L')[0] for k in c['kp']])
        lo = int(np.argmin(np.where(np.arange(len(a)) < 16, a, 999)))
        hit = next(i for i in range(lo, len(a)) if a[i] > 145)
        return {i - hit: v for i, v in enumerate(a)}
    whip = [series(c) for c in ('bag1', 'bag2', 'bag3', 'bag4')]
    pw = [series(c) for c in ('bagpow', 'bagweight')]
    im = Image.new('RGB', (900, 470), BG)
    d = ImageDraw.Draw(im)
    d.text((14, 10), '뻗는 속도는 같다. 갈리는 곳은 맞은 다음이다', INK, font(20, True))
    d.text((14, 42), '차는 다리의 무릎 각(도). 180은 다 편 상태. 접촉이 0초. 옅은 선은 각 회차, 굵은 선은 평균', SUB, font(14))
    X = lambda i: 90 + (i + 9) / 21 * 640
    Y = lambda v: 420 - (v - 40) / 145 * 330
    for v in (60, 90, 120, 150, 180):
        d.line((90, Y(v), 730, Y(v)), fill=GRID); d.text((52, Y(v) - 9), str(v), SUB, font(13))
    for i in range(-9, 13, 3):
        d.text((X(i) - 14, 428), '%.1f' % (i / 30), SUB, font(13))
    d.line((X(0), 80, X(0), 420), fill='#a9a8a2', width=2); d.text((X(0) + 6, 72), '접촉', SUB, font(13))
    for S, col, pale, name in ((pw, L, '#f7cdb9', '힘으로 차기 2회'), (whip, R, '#bcd5f3', '접어 차기 4회')):
        for s in S:
            d.line([(X(i), Y(s[i])) for i in range(-9, 13) if i in s], fill=pale, width=2)
        rng = [i for i in range(-9, 13) if all(i in s for s in S)]
        pts = [(X(i), Y(np.mean([s[i] for s in S]))) for i in rng]
        d.line(pts, fill=col, width=4, joint='curve')
        x, y = pts[-1]
        d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=col)
        d.text((x + 12, y - 10), name, INK, font(14, True))
    im.save(ROOT / 'img/knee-curve.png', optimize=True)


def guard_curve():
    """주먹을 쳐 내는 손의 높이. 접촉을 0으로 맞추고 어깨를 0, 몸통 길이를 1로 둔다."""
    def series(clip, hit, wrist):
        c = CLIPS[clip]
        K = [np.array(k, float) for k in c['kp']]
        tor = np.median([np.linalg.norm(k[[5, 6], :2].mean(0) - k[[11, 12], :2].mean(0)) for k in K])
        y = np.array([(k[[5, 6], 1].mean() - k[wrist, 1]) / tor for k in K])
        y = np.convolve(np.pad(y, 1, 'edge'), [.25, .5, .25], 'valid')
        return {c['start'] + i - hit: v for i, v in enumerate(y)}
    good = [series('g_straight', 2849, 10), series('g_straight', 2858, 9), series('g_straight', 2893, 10), series('g_straight', 2901, 9)]
    bad = [series('g_push', 2460, 10)]
    im = Image.new('RGB', (900, 470), BG)
    d = ImageDraw.Draw(im)
    d.text((14, 10), '좋은 커트는 얕게 내려갔다가 바로 돌아온다', INK, font(20, True))
    d.text((14, 42), '쳐 내는 손목의 높이. 0은 어깨, -1은 골반. 접촉이 0초. 옅은 선은 각 회차, 굵은 선은 평균', SUB, font(14))
    X = lambda i: 90 + (i + 9) / 27 * 640
    Y = lambda v: 100 + (.5 - v) / 1.6 * 310
    for v, t in ((.25, '이마'), (0, '어깨'), (-.5, '명치'), (-1, '골반')):
        d.line((90, Y(v), 730, Y(v)), fill=GRID); d.text((46, Y(v) - 9), t, SUB, font(13))
    for i in range(-9, 19, 3):
        d.text((X(i) - 14, 428), '%.1f' % (i / 30), SUB, font(13))
    d.line((X(0), 80, X(0), 420), fill='#a9a8a2', width=2); d.text((X(0) + 6, 72), '접촉', SUB, font(13))
    for S, col, pale, name in ((bad, L, '#f7cdb9', '힘으로 누르기 1회'), (good, R, '#bcd5f3', '좋은 커트 4회')):
        for s in S if len(S) > 1 else []:
            d.line([(X(i), Y(s[i])) for i in range(-9, 19) if i in s], fill=pale, width=2)
        pts = [(X(i), Y(np.mean([s[i] for s in S if i in s]))) for i in range(-9, 19) if all(i in s for s in S)]
        d.line(pts, fill=col, width=4, joint='curve')
        x, y = pts[-1]
        d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=col)
        d.text((x + 12, y - 10), name, INK, font(14, True))
    im.save(ROOT / 'img/guard-curve.png', optimize=True)


def frames(args):
    import cv2
    vid = dict(a.split('=', 1) for a in args)
    for m in MOVES['moves']:
        v = CLIPS[m['clip']]['video']
        if v not in vid:
            continue
        cap = cv2.VideoCapture(vid[v])
        want = {f: t for f, t in m['key']}
        i, got = 0, {}
        while len(got) < len(want) and cap.grab():
            if i in want:
                got[i] = cap.retrieve()[1]
            i += 1
        cy = MOVES['videos'][v]['crop_y']
        ims = []
        for f, t in m['key']:
            g = got[f]
            if MOVES['videos'][v].get('full'):
                g = g[:, 200:1720]
            elif cy:
                g = g[cy[0]:cy[1]]
            else:
                k = pose(m, f)
                x = int(np.clip(k[[11, 12], 0].mean() if k is not None else 960, 540, 1380))
                g = g[:, x - 540:x + 540]
            p = Image.fromarray(g[:, :, ::-1])
            p = p.resize((400, round(400 * p.height / p.width)))
            d = ImageDraw.Draw(p)
            d.rectangle((0, 0, 230, 26), fill='black')
            d.text((5, 2), 'f%d %s' % (f, t), 'red' if f in m['hit'] else 'white', font(15, True))
            ims.append(p)
        cols = 4
        h = ims[0].height
        s = Image.new('RGB', (400 * cols, h * -(-len(ims) // cols)))
        for j, p in enumerate(ims):
            s.paste(p, (400 * (j % cols), h * (j // cols)))
        s.save(ROOT / 'frames' / (m['id'] + '.jpg'), quality=85)
        print(m['id'])


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'img'
    if cmd == 'img':
        for m in MOVES['moves']:
            strip(m)
        timeline()
        knee_curve()
        guard_curve()
    elif cmd == 'frames':
        frames(sys.argv[2:])
    elif cmd == 'angles':
        m = next(m for m in MOVES['moves'] if m['id'] == sys.argv[2])
        c = CLIPS[m['clip']]
        print('프레임 무릎 허벅지(수평 0, 위가 +) 상체기울기(화면 오른쪽 +)')
        for i, k in enumerate(c['kp']):
            if k:
                print(c['start'] + i, *(round(v) for v in measure(np.array(k, float), m['side'])))
