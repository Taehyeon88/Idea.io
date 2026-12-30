"""마네킹 액션 그림 엔진. 자세를 관절 각도와 발 위치로 적으면 연속 컷(PNG)과 GIF를 그린다.

좌표: x는 오른쪽, y는 위쪽, 바닥은 y=0. 각도는 0=바라보는 앞쪽, 90=위, -90=아래.
왼쪽을 보는 인물(face=-1)은 각도를 자동으로 뒤집는다.
"""
import math
from PIL import Image, ImageDraw, ImageFont

L = dict(thigh=54, shin=52, torso=60, neck=19, upper=33, fore=31, foot=15)
BG, GROUND, INK = '#F6F2EA', '#CFC6B8', '#1B1A22'
CORAL, NAVY = '#D55766', '#363A67'
SKIN, HAIR = '#EBC7AC', '#26222B'
STYLE = {
    'A': dict(gi='#363A67', far='#1C2542', belt='#D55766', line='#10142A'),
    'D': dict(gi='#E7DBCA', far='#C1AE9E', belt='#2B221E', line='#5A4C43'),
}
SS = 2  # 확대해서 그린 뒤 줄여 계단을 없앤다
FONT = 'C:/Windows/Fonts/malgun.ttf'
FONTB = 'C:/Windows/Fonts/malgunbd.ttf'

STANCE = dict(y=93, t=87, h=88, ua=-52, fa=62, ub=-78, fb=66, pa=30, pb=-30)


def font(size, bold=False):
    return ImageFont.truetype(FONTB if bold else FONT, size)


def pol(p, a, r):
    return (p[0] + r * math.cos(math.radians(a)), p[1] + r * math.sin(math.radians(a)))


def ang(p, q):
    return math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))


def near(a, ref):
    while a - ref > 180: a -= 360
    while a - ref < -180: a += 360
    return a


def ik(root, tgt, l1, l2, side):
    """두 마디 관절. side=+1이면 시계 반대쪽으로 굽는다."""
    d = max(8, min(math.dist(root, tgt), l1 + l2 - .5))
    a = ang(root, tgt)
    c = max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))
    b = math.degrees(math.acos(c))
    a1 = a + side * b
    mid = pol(root, a1, l1)
    return a1, ang(mid, pol(root, a, d))


class Fig:
    """그 자리에서 자세 하나를 풀어 관절 위치로 바꾼다."""
    def __init__(self, pose, face, who):
        self.p, self.face, self.who = pose, pose.get('face', face), who
        self.solve()

    def w(self, a):
        return a if self.face == 1 else 180 - a

    def solve(self):
        p, j = self.p, {}
        hip = (p['x'], p['y'])
        neck = pol(hip, self.w(p['t']), L['torso'])
        j['hip'], j['neck'] = hip, neck
        j['sh'] = pol(hip, self.w(p['t']), L['torso'] * .9)
        j['head'] = pol(neck, self.w(p['h']), L['neck'])
        j['belly'] = pol(hip, self.w(p['t']), L['torso'] * .38)
        j['chest'] = pol(hip, self.w(p['t']), L['torso'] * .74)
        for s in 'ab':
            j['e' + s] = pol(j['sh'], self.w(p['u' + s]), L['upper'])
            j['h' + s] = pol(j['e' + s], self.w(p['f' + s]), L['fore'])
            if p.get('p' + s) is not None:
                gx = p['p' + s]
                a1, a2 = ik(hip, (gx, 5 + p.get('l' + s, 0)), L['thigh'], L['shin'], self.face * p.get('side' + s, 1))
                p['t' + s], p['s' + s] = near(self.w(a1), p.get('t' + s, -90)), near(self.w(a2), p.get('s' + s, -90))
            j['k' + s] = pol(hip, self.w(p['t' + s]), L['thigh'])
            j['f' + s] = pol(j['k' + s], self.w(p['s' + s]), L['shin'])
            sa = ((p['s' + s] + 180) % 360) - 180
            ft = p.get('ft' + s)
            if ft is None:
                ft = 0 if j['f' + s][1] < 14 else p['s' + s] + 50
            j['toe' + s] = pol(j['f' + s], self.w(ft), L['foot'])
        self.j = j

    def ground(self):
        low = min(self.j[k][1] - (13 if k in ('head',) else 9 if k in ('hip', 'neck', 'sh') else 5)
                  for k in self.j if k not in ('belly', 'chest'))
        self.p['y'] -= low
        self.solve()


class Canvas:
    def __init__(self, w, h, view, bg=BG):
        self.W, self.H = w * SS, h * SS
        self.x0, self.x1 = view
        self.k = self.W / (self.x1 - self.x0)
        self.base = self.H - 26 * SS
        self.im = Image.new('RGB', (self.W, self.H), bg)
        self.d = ImageDraw.Draw(self.im)

    def P(self, p):
        return ((p[0] - self.x0) * self.k, self.base - p[1] * self.k)

    def floor(self, col=GROUND):
        self.d.rectangle((0, self.base, self.W, self.base + 3 * SS), fill=col)

    def cap(self, p, q, r1, r2, col, grow=0):
        p, q = self.P(p), self.P(q)
        r1, r2 = (r1 + grow) * self.k, (r2 + grow) * self.k
        a = math.atan2(q[1] - p[1], q[0] - p[0]) + math.pi / 2
        c, s = math.cos(a), math.sin(a)
        self.d.polygon([(p[0] + c * r1, p[1] + s * r1), (q[0] + c * r2, q[1] + s * r2),
                        (q[0] - c * r2, q[1] - s * r2), (p[0] - c * r1, p[1] - s * r1)], fill=col)
        for (x, y), r in ((p, r1), (q, r2)):
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=col)

    def parts(self, items, line, mono=None):
        for g in ([1.6, 0] if not mono else [0]):
            for p, q, r1, r2, col in items:
                self.cap(p, q, r1, r2, mono or (line if g else col), g)

    def fig(self, f, mono=None, sway=0, coat=False, hair=False):
        st, j = STYLE[f.who], f.j
        ne, fa = ('b', 'a') if f.face == 1 else ('a', 'b')
        if f.p.get('swap'): ne, fa = fa, ne
        ln = st['line']

        def mix(p, q, k): return (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)

        def leg(s, col):
            an = mix(j['k' + s], j['f' + s], .86)
            self.parts([(j['f' + s], j['toe' + s], 5, 3.6, SKIN), (an, j['f' + s], 5, 5, SKIN),
                        (j['hip'], j['k' + s], 13, 10.5, col), (j['k' + s], an, 10.5, 9.5, col)], ln, mono)

        def arm(s, col):
            cu = mix(j['e' + s], j['h' + s], .35)
            self.parts([(j['e' + s], j['h' + s], 5, 4.2, SKIN), (j['h' + s], j['h' + s], 6.4, 6.4, SKIN),
                        (j['sh'], j['e' + s], 9.5, 8.5, col), (j['e' + s], cu, 8.5, 9.5, col)], ln, mono)

        if coat:
            b = -f.face
            top, back = j['neck'], (j['hip'][0] + b * (34 + abs(sway) * 1.1), j['hip'][1] - 26 + abs(sway) * .7)
            pts = [(top[0] + f.face * 9, top[1] + 2), (top[0] + b * 17, top[1] - 6), back,
                   (j['hip'][0] + b * 6, j['hip'][1] - 42), (j['hip'][0] + b * 2, j['hip'][1])]
            self.d.polygon([self.P(p) for p in pts], fill=mono or CORAL, outline=mono or ln)
            pts[3], pts[4] = (j['hip'][0] + b * 16, j['hip'][1] - 34), (j['chest'][0] + b * 8, j['chest'][1])
            self.d.polygon([self.P(p) for p in pts], fill=mono or st['far'], outline=mono or ln)
        arm(fa, st['far']); leg(fa, st['far'])
        self.parts([(j['hip'], j['sh'], 14, 15.5, st['gi'])], ln, mono)
        self.parts([(j['neck'], j['head'], 6, 6, SKIN)], ln, mono)
        # 머리: 뒤통수는 머리카락, 앞은 얼굴
        hd = j['head']; up = f.w(f.p['h']); fw = up - 90 * f.face
        self.parts([(hd, hd, 14, 14, HAIR)], ln, mono)
        if not mono:
            c = pol(hd, fw, 4.2); c = pol(c, up + 180, 2.5)
            self.cap(c, c, 9.6, 9.6, SKIN)
            e = pol(pol(hd, fw, 9.2), up, -.5)
            self.cap(e, pol(e, fw + 180, 3.4), 1.1, 1.1, INK)
            self.cap(pol(pol(hd, up, 8), fw, 8), pol(pol(hd, up, 9), fw + 180, 6), 4, 4, HAIR)
        if hair:
            hp = pol(pol(hd, fw + 180, 11), up, 2); m1 = (hp[0] - f.face * 6 - sway * .5, hp[1] - 30); m2 = (m1[0] - f.face * 2 - sway * .7, max(6, m1[1] - 30))
            self.parts([(hp, m1, 7, 8, HAIR), (m1, m2, 8, 3, HAIR)], ln, mono)
        leg(ne, st['gi'])
        # 띠와 늦게 따라오는 끝
        bt = pol(j['hip'], f.w(f.p['t']), 9); n = f.w(f.p['t']) + 90
        self.cap(pol(bt, n, 13), pol(bt, n, -13), 3, 3, mono or st['belt'])
        fr = pol(bt, fw if abs(math.sin(math.radians(up))) > .5 else n, 9)
        for k in (0, 16):
            a = -90 - max(-80, min(80, sway * 2.2)) + (k - 8)
            m = pol(fr, a, 13); m = (m[0], max(3, m[1])); self.cap(fr, m, 2, 2, mono or st['belt'])
            e2 = pol(m, a + sway * .4, 12); self.cap(m, (e2[0], max(3, e2[1])), 2, 2.4, mono or st['belt'])
        arm(ne, st['gi'])

    def trail(self, pts, col=CORAL, w=9):
        if len(pts) < 2: return
        lay = Image.new('L', self.im.size, 0); d = ImageDraw.Draw(lay)
        n = len(pts)
        for i in range(n - 1):
            p, q = self.P(pts[i]), self.P(pts[i + 1]); k = (i + 1) / n
            r = w * k * self.k
            d.line((p, q), fill=int(200 * k), width=max(1, int(r * 2)))
            d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=int(200 * k))
        self.im.paste(Image.new('RGB', self.im.size, col), (0, 0), lay)
        self.d = ImageDraw.Draw(self.im)

    def burst(self, p, size=1, col=CORAL, rot=0):
        c = self.P(p)
        for R, cl in ((30 * size, col), (17 * size, '#FFF6E6')):
            pts = []
            for i in range(18):
                r = R * self.k * (1 if i % 2 == 0 else .48) * (1.18 if i % 4 == 0 else .9)
                a = math.radians(i * 20 + rot)
                pts.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a)))
            self.d.polygon(pts, fill=cl)

    def arrow(self, p, q, col=CORAL, w=4.2, bend=0):
        n = 18; pts = []
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        dx, dy = q[0] - p[0], q[1] - p[1]
        cx, cy = mx - dy * bend, my + dx * bend
        for i in range(n + 1):
            t = i / n
            pts.append(((1 - t) ** 2 * p[0] + 2 * t * (1 - t) * cx + t * t * q[0],
                        (1 - t) ** 2 * p[1] + 2 * t * (1 - t) * cy + t * t * q[1]))
        a = ang(pts[-3], pts[-1]); end = pol(q, a, -w * 2.4)
        for col2, g in (('#FFFFFF', 1.6), (col, 0)):
            body = [x for x in pts if math.dist(x, q) > w * 2.2] + [end]
            for i in range(len(body) - 1): self.cap(body[i], body[i + 1], w / 2, w / 2, col2, g)
            tri = [pol(q, a, g * 1.8), pol(end, a + 90, w * 1.9 + g), pol(end, a - 90, w * 1.9 + g)]
            self.d.polygon([self.P(t) for t in tri], fill=col2)

    def text(self, xy, s, size=13, col=INK, bold=False, anchor='la'):
        self.d.text((xy[0] * SS, xy[1] * SS), s, font=font(size * SS, bold), fill=col, anchor=anchor)

    def out(self):
        return self.im.resize((self.W // SS, self.H // SS), Image.LANCZOS)


ANG = ('t', 'h', 'ua', 'fa', 'ub', 'fb', 'ta', 'sa', 'tb', 'sb')


def resolve(keys, faces):
    """키마다 바뀐 값만 적으면 앞 키에서 이어받는다. ik/땅 붙이기를 풀어 완전한 자세로 만든다."""
    cur = {w: dict(STANCE) for w in 'AD'}
    out = []
    for k in keys:
        figs = {}
        for w in 'AD':
            if k.get(w, 0) is None or (w not in cur): cur.pop(w, None); continue
            new = dict(k.get(w, {})); prev = cur[w]
            p = dict(prev); p.pop('ik', None)
            if new.pop('reset', 0): p = {**p, **STANCE}
            for s in 'ab':
                if ('t' + s in new) and ('p' + s not in new): p['p' + s] = None; p.pop('l' + s, None); p.pop('ft' + s, None)
                if 'p' + s in new: p['l' + s] = 0; p.pop('ft' + s, None)
            p.update(new); auto = new.get('y', 1) is None
            if auto: p['y'] = 90
            p.setdefault('x', 0)
            cur[w] = p; figs[w] = Fig(p, faces[w], w)
            if auto: figs[w].ground()
        for w, f in list(figs.items()) * 2:
            for limb, (tgt, side) in f.p.get('ik', {}).items():
                if isinstance(tgt, str): tgt = figs[tgt[0]].j[tgt[2:]]
                if limb[0] == 'h':
                    a1, a2 = ik(f.j['sh'], tgt, L['upper'], L['fore'], side * f.face); n1, n2 = 'u', 'f'
                else:
                    a1, a2 = ik(f.j['hip'], tgt, L['thigh'], L['shin'], side * f.face); n1, n2 = 't', 's'
                    f.p['p' + limb[1]] = None
                s = limb[1]
                f.p[n1 + s], f.p[n2 + s] = near(f.w(a1), f.p.get(n1 + s, 0)), near(f.w(a2), f.p.get(n2 + s, 0))
            f.solve()
        out.append(figs)
    return out


def lerp(f, g, k):
    a, b = f.p, g.p; p = dict(b)
    for n in ANG + ('x', 'y'): p[n] = a[n] + (b[n] - a[n]) * k
    for s in 'ab':
        if a.get('p' + s) is not None and b.get('p' + s) is not None:
            p['p' + s] = a['p' + s] + (b['p' + s] - a['p' + s]) * k
            step = abs(b['p' + s] - a['p' + s])
            p['l' + s] = a.get('l' + s, 0) + (b.get('l' + s, 0) - a.get('l' + s, 0)) * k + min(14, step * .25) * math.sin(math.pi * k)
        else: p['p' + s] = None
        if ('ft' + s) in a and ('ft' + s) in b: p['ft' + s] = a['ft' + s] + (b['ft' + s] - a['ft' + s]) * k
        elif k < .5: p.pop('ft' + s, None); p.update({'ft' + s: a['ft' + s]} if 'ft' + s in a else {})
    p['face'] = f.face if k < .5 else g.face
    r = Fig(p, f.face, f.who)
    low = min(v[1] for n, v in r.j.items() if n not in ('belly', 'chest'))
    if low < 4: r.p['y'] += 4 - low; r.solve()
    return r


EASE = {'in': lambda k: k ** 3, 'out': lambda k: 1 - (1 - k) ** 3, 'lin': lambda k: k,
        'io': lambda k: k * k * (3 - 2 * k)}


class Move:
    def __init__(self, name, title, keys, view=(-95, 185), faces=None, coat=False, h=300):
        self.name, self.title, self.keys, self.view = name, title, keys, view
        self.faces = faces or {'A': 1, 'D': -1}; self.coat = coat; self.h = h
        self.figs = resolve(keys, self.faces)

    def draw(self, cv, figs, mono=False, sway=None, shake=0, hit=None, cloth=None, layer='mid'):
        if cloth: self.cloth(cv, cloth, mono)
        order = [w for w in ('D', 'A') if w in figs]
        if figs.get('A') and figs['A'].p.get('behind'): order = order[::-1]
        if hit and layer == 'under': cv.burst(*hit)
        for w in order:
            if hit and w == order[-1] and layer == 'mid': cv.burst(*hit)
            f = figs[w]
            if shake and w == 'D':
                q = dict(f.p); q['x'] += shake; q = {**q, **{'p' + s: (q['p' + s] if q.get('p' + s) is not None else None) for s in 'ab'}}
                f = Fig(q, f.face, w)
            sw = (sway or {}).get(w, f.p.get('sway', 0))
            cv.fig(f, mono=({'A': '#111111', 'D': '#A9A299'}[w] if mono else None), sway=sw,
                   coat=self.coat and w == 'A' and not f.p.get('nocoat'), hair=self.coat and w == 'A')
        if hit and layer == 'over': cv.burst(*hit)

    @staticmethod
    def cloth(cv, c, mono):
        x, y, s = c
        pts = [(x - 40 * s, y), (x - 26 * s, y + 13), (x - 6 * s, y + max(9, 20 + 30 * (1.2 - s))), (x + 14 * s, y + 13),
               (x + 42 * s, y + 3), (x + 30 * s, y - 3), (x - 30 * s, y - 3)]
        cv.d.polygon([cv.P(p) for p in pts], fill='#111111' if mono else '#1C2542')
        if not mono:
            cv.d.polygon([cv.P(p) for p in [pts[0], pts[1], pts[2], (x + 6 * s, y + 5), (x - 16 * s, y)]], fill=CORAL)

    def pt(self, i, r):
        return self.figs[i][r[0]].j[r[2:]] if isinstance(r, str) else r

    def trailpts(self, i, joint, n=16):
        a, b = self.figs[i - 1][joint[0]], self.figs[i][joint[0]]
        return [lerp(a, b, k / n).j[joint[2:]] for k in range(n + 1)]

    def strip(self, path, pw=300):
        idx = [i for i, k in enumerate(self.keys) if k.get('cap')]
        ph, sh = self.h, 118
        S = Image.new('RGB', (pw * len(idx) + 4 * (len(idx) - 1), 40 + ph + sh + 52), '#FFFFFF')
        d = ImageDraw.Draw(S); d.rectangle((0, 0, S.width, 38), fill='#1C2542')
        d.text((12, 6), self.title, font=font(18, True), fill='#FFFFFF')
        for n, i in enumerate(idx):
            k = self.keys[i]; cv = Canvas(pw, ph, k.get('view', self.view)); cv.floor()
            if k.get('trail'): cv.trail(self.trailpts(i, k['trail']))
            self.draw(cv, self.figs[i], hit=(self.pt(i, k['hit']), k.get('power', 1)) if k.get('hit') else None, cloth=k.get('cloth'), layer=k.get('layer', 'mid'))
            for a in k.get('arrows', []):
                p, q = self.pt(i, a[0]), self.pt(i, a[1])
                if isinstance(a[1], tuple) and isinstance(a[0], str) and len(a) > 3 and a[3] == 'rel': q = (p[0] + a[1][0], p[1] + a[1][1])
                cv.arrow(p, q, bend=a[2] if len(a) > 2 else 0, col=a[4] if len(a) > 4 else CORAL)
            ph_, cap = k['cap']
            x = n * (pw + 4); S.paste(cv.out(), (x, 40))
            d.rounded_rectangle((x + 8, 48, x + 20 + d.textlength(f'{n + 1} {ph_}', font=font(14, True)), 72), 5,
                                fill='#D55766' if k.get('hit') else '#363A67')
            d.text((x + 14, 50), f'{n + 1} {ph_}', font=font(14, True), fill='#FFFFFF')
            m = Canvas(pw, sh, self._wide(k.get('view', self.view), pw, sh, ph), '#FFFFFF')
            m.base = m.H - 6 * SS; m.floor('#DDDDDD'); self.draw(m, self.figs[i], mono=True, cloth=k.get('cloth'))
            S.paste(m.out(), (x, 40 + ph))
            yy = 40 + ph + sh + 6
            for t in cap.split('\n'):
                d.text((x + pw / 2, yy), t, font=font(14), fill=INK, anchor='ma'); yy += 20
        S.save(path, optimize=True)

    @staticmethod
    def _wide(v, pw, sh, ph):
        k = (ph - 20) / (sh - 6) * .8; c = (v[0] + v[1]) / 2; r = (v[1] - v[0]) / 2 * k
        return (c - r, c + r)

    def gif(self, path, w=480, h=None):
        h = h or int(self.h * w / 300 * .82); frames, dur = [], []
        lag = {'A': 0., 'D': 0.}; last = {}

        def shot(figs, trail=None, hit=None, power=1, shake=0, lab='', ms=40, rot=0, cl=None, ly='mid'):
            for c in figs:
                x = figs[c].j['chest'][0]; v = x - last.get(c, x); last[c] = x
                lag[c] = lag[c] * .72 + v * -2.2 * .9
            cv = Canvas(w, h, self.view); cv.floor()
            if trail: cv.trail(trail)
            self.draw(cv, figs, sway=lag, shake=shake, hit=(hit, power, CORAL, rot) if hit else None, cloth=cl, layer=ly)
            if lab: cv.text((12, 8), lab, 17, NAVY, True)
            frames.append(cv.out()); dur.append(ms)
        for i, k in enumerate(self.keys):
            figs = self.figs[i]; lab = k['cap'][0] if k.get('cap') else k.get('lab', '')
            if i:
                n = k.get('d', 6); e = EASE[k.get('e', 'io')]; pts = []
                for m in range(1, n + 1):
                    t = e(m / n); mid = {c: lerp(self.figs[i - 1][c], figs[c], t) for c in figs}
                    if k.get('trail'):
                        t0 = e((m - 1) / n)
                        for q in range(1, 5):
                            pts.append(lerp(self.figs[i - 1][k['trail'][0]], figs[k['trail'][0]], t0 + (t - t0) * q / 4).j[k['trail'][2:]])
                    c0, c1 = self.keys[i - 1].get('cloth'), k.get('cloth')
                    shot(mid if m < n else figs, trail=pts[-16:], lab=lab,
                         cl=tuple(u + (v - u) * t for u, v in zip(c0 or c1, c1)) if c1 else None)
            if k.get('hit'):
                p = self.pt(i, k['hit']); z = k.get('stop', 6)
                for m in range(z):
                    shot(figs, trail=pts[-16:] if i and k.get('trail') else None, hit=p if m < z * .7 else None,
                         power=k.get('power', 1) * (1.15 - .08 * m), shake=(3.5 if m % 2 else -3.5) * (1 - m / z), lab=lab, rot=m * 7, cl=k.get('cloth'), ly=k.get('layer', 'mid'))
            for m in range(k.get('hold', 0)): shot(figs, lab=lab, cl=k.get('cloth'))
        pal = Image.new('RGB', (w, h * 3))
        for q, f in enumerate((frames[0], frames[len(frames) // 2], frames[-1])): pal.paste(f, (0, h * q))
        dd = ImageDraw.Draw(pal); dd.rectangle((0, 0, 60, 60), fill=CORAL); dd.rectangle((60, 0, 90, 30), fill='#FFF6E6')
        for q in range(8):  # 궤적의 옅은 색이 팔레트에서 빠지지 않게 한다
            u = q / 8; c = tuple(int(x + (y - x) * u) for x, y in zip((246, 242, 234), (213, 87, 102)))
            dd.rectangle((90 + q * 45, 0, 134 + q * 45, 45), fill=c)
        pal = pal.quantize(64, dither=0)
        fr = [f.quantize(palette=pal, dither=0) for f in frames]
        fr[0].save(path, save_all=True, append_images=fr[1:], duration=dur, loop=0, optimize=True, disposal=1)
