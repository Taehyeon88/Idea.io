"""토라미 레이의 머리, 의상, 소품. 숫자는 기준 몸(178cm)에서 잰 미터 단위다"""
from dress import *

NAVY, NAVY_D, CORAL, CORAL_D, STRAW, STRAW_D = '#363A67', '#1C2542', '#D55766', '#863B42', '#B49A76', '#726258'
STEP = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((A(x) - a) / (b - a), 0, 1))


def drawing(f, *a):
    """원화 맞춤 단계. match/apply.py에 있다"""
    import importlib.util; from pathlib import Path; q = importlib.util.spec_from_file_location('match_apply', Path(__file__).resolve().parent / 'match/apply.py'); m = importlib.util.module_from_spec(q); q.loader.exec_module(m); getattr(m, f)(*a)


def match(): drawing('match')
def dump(path): drawing('dump', path)


def build():
    m = Model(); m.drop('Belt', 'Belt_Knot')
    m.shade_dummy(dict(skin='#E9AE90', lips='#C9736C', top='#1C1B21', wraps='#C9C8CC', wrap_lines='#77747A', hair='#0E0D11'))
    black, navy, coral, straw = toon('Black', '#1B1A20', '#0E0D11'), toon('Navy', NAVY, NAVY_D, .05), toon('Coral', CORAL, CORAL_D, -.05), toon('Straw', STRAW, STRAW_D)
    hair, lines = toon('Hair', '#1B1A20', '#0E0D11', .1), toon('Lines', COL['lines'])
    clothes(m, black, navy, coral, lines); muscles(m, lines); coat(m, black, coral); hairdo(m, hair, coral); props(m, straw, lines)
    m.cover(pick(.17, 1.05) | (VC[:, 2] < .030)); return m


def clothes(m, black, navy, coral, lines):
    p = trousers(1.090, .100, .012, (.099, .114), (.117, .130)); wp = near(p.P(), AW < .3, 10); pants = m.make('Trousers', p, [navy], wp, 'Clothes', solid=.004); folds(m, pants, p.P(), wp, lines)
    # 목을 감싸는 옷깃
    c = Part(); Z = [1.468, 1.482, 1.496, 1.510, 1.513]; R = []
    for z, o in zip(Z, (.004, .0055, .006, .0055, .001)): g = girdle([m.body], float(headfit([[0, 0, z]])[0, 2]), 0, 36, (0, .005)); d = g - [0, .005, g[0, 2]]; q = np.linalg.norm(d, axis=1)[:, None]; R.append([0, .005, g[0, 2]] + d / q * np.minimum(q, .086) + d / q * o)
    c.add(np.concatenate(R), gridfaces(5, 36, True)); m.make('Top_Collar', c, [black], near(c.P(), AW < .3, 10), 'Clothes')
    p = shoe(); m.make('Shoes', p, [black, m.white, black], near(p.P(), VC[:, 2] < .16), 'Clothes')
    # 띠: 두른 부분, 매듭, 늘어진 두 끝
    p = Part(); Z = [1.040, 1.056, 1.0575, 1.074, 1.0755, 1.092, 1.0935, 1.103, 1.112]; n = 72; up = lambda z: float(fit([[0, 0, z]])[0, 2])
    R = [girdle([m.body, pants], up(z), .008 + .004 * math.sin(math.pi * i / 8), n) for i, z in enumerate(Z)]
    p.add([[*R[i][j][:2], up(Z[i]) - .010 * math.cos(2 * math.pi * j / n)] for i in range(9) for j in range(n)], gridfaces(9, n, True), [k for k in (0, 1, 0, 1, 0, 1, 0, 0) for _ in range(n)])
    fy, kz = R[4][0][1], up(1.062); v, f = tube([(0, fy - .008, kz + .026), (0, fy - .008, kz - .026)], [.020, .020], 10, .5); p.add(v, f)
    v, f, fl = strip(cat([(0, fy + .002, kz + .036), (0, fy - .018, kz + .028), (0, fy - .027, kz + .004), (0, fy - .022, kz - .024), (0, fy + .002, kz - .036)], 13), (0, -1, 0), [.020, .023, .025, .023, .020], 3); p.add(v, f, fl)
    band = near(p.P(), S2['torso'] > .95); tails, pts = {}, {}
    for s, sd, L in ((1, 'L', .295), (-1, 'R', .310)):
        c = cat([(s * .010, fy - .018, kz - .012), (s * .026, fy - .030, kz - .10), (s * .045, fy - .030, kz - .22), (s * .056, fy - .022, kz - L)], 14); v, f, fl = strip(c, (s * .12, -1, .05), [.016, .021, .024, .026], 3)
        a = len(p.v); p.add(v, f, fl); tails[sd] = (a, len(p.v)); pts['sash_' + sd] = ('hips', [c[0], c[5], c[9], c[13]])
    m.bones(pts); w = {k: np.r_[x, np.zeros(len(p.v) - len(x))] for k, x in band.items()}; P = p.P()
    for sd, (a, b) in tails.items():
        q = pts['sash_' + sd][1]; c = chain(P[a:b], [('spine', q[0][2] + .02), (f'sash_{sd}_1', q[0][2] - .05), (f'sash_{sd}_2', (q[1][2] + q[2][2]) / 2), (f'sash_{sd}_3', (q[2][2] + q[3][2]) / 2 - .02)])
        for k, x in c.items(): w.setdefault(k, np.zeros(len(P))); w[k][a:b] = x
    m.make('Sash', p, [coral, lines], w, 'Clothes', sub=0, solid=.004, offset=0.)


def folds(m, pants, P, w, lines):
    """바지의 앞주름, 옆선, 주머니, 여밈, 접힌 곳"""
    t = surf(pants); k = Part(); F, B = (0, 1, 0), (0, -1, 0); g = lambda q: fit(A(q)); leg = lambda z: float(np.interp(z, [.09, .495, .895], [.148, .128, .104]))
    for s in (1, -1):
        L = [([(leg(z) + .006, 0, z) for z in (.80, .62, .42, .115)], F), ([(.3, y, z) for y, z in ((.005, .97), (.005, .80), (.012, .55), (.030, .115))], (-1, 0, 0)),
             ([(.085, 0, 1.02), (.115, 0, .975), (.145, 0, .925)], [(-.05, 1, 0), (-.35, 1, 0), (-.9, .8, 0)]), ([(.018, 0, .845), (.050, 0, .835), (.085, 0, .840)], F), ([(.030, 0, .800), (.060, 0, .775), (.092, 0, .765)], F),
             ([(.085, 0, .555), (.115, 0, .530), (.150, 0, .535)], B), ([(.080, 0, .500), (.110, 0, .480), (.140, 0, .470)], B), ([(.100, 0, .175), (.125, 0, .155), (.160, 0, .160)], F), ([(.060, 0, .905), (.095, 0, .885), (.135, 0, .895)], B)]
        W = [([(.040, 0, .870), (.075, 0, .800), (.120, 0, .745)], F), ([(.032, 0, .845), (.050, 0, .770), (.066, 0, .690)], F), ([(.095, 0, .530), (.130, 0, .500), (.175, 0, .510)], F), ([(.090, 0, .470), (.125, 0, .455), (.160, 0, .425)], F),
             ([(.100, 0, .585), (.140, 0, .575), (.185, 0, .600)], B), ([(.095, 0, .445), (.130, 0, .420), (.175, 0, .430)], B), ([(.105, 0, .235), (.140, 0, .205), (.190, 0, .215)], F), ([(.3, -.050, .500), (.3, -.010, .470), (.3, .045, .485)], (-1, 0, 0)),
             ([(.3, -.045, .240), (.3, .000, .205), (.3, .050, .215)], (-1, 0, 0)), ([(.3, -.030, .840), (.3, .015, .790), (.3, .030, .720)], (-1, 0, 0))]      # 굵게 그린 접힌 주름
        for q, d in L: v, f = ink(t, g(A(q) * [s, 1, 1]), A(d) * [s, 1, 1], n=22 if len(q) > 3 else 12); k.add(v, f)
        for q, d in W: v, f = ink(t, g(A(q) * [s, 1, 1]), A(d) * [s, 1, 1], r=.0024, off=.0008, n=14); k.add(v, f)
    v, f = ink(t, g([(.003, 0, 1.03), (.003, 0, .96), (.003, 0, .885)]), F); k.add(v, f)
    m.make('Trouser_Lines', k, [lines], follow(k.P(), P, w), 'Clothes', sub=0, outline=False)


def muscles(m, lines):
    """팔의 근육선. (팔꿈치까지 0~1, 손목까지 1~2, 앞 0도 바깥 90도 뒤 180도)"""
    t = surf(m.body); k = Part(); J = lambda n: S2['head'][ix[n]]
    for x, s in (('.L', 1), ('.R', -1)):
        a, b, c = J('upper_arm' + x), J('forearm' + x), J('hand' + x)
        def at(u, g):
            o, e = (a, b) if u < 1 else (b, c); d = e - o; p = o + d * (u % 1 if u < 2 else 1); d = d / np.linalg.norm(d); f = A([0, -1, 0]) - d * -d[1]; f /= np.linalg.norm(f); r = np.cross(d, f); r *= np.sign(r[0] * s); g = math.radians(g); return p, f * math.cos(g) + r * math.sin(g)
        for q in ([(.34, 62), (.44, 78), (.52, 100)], [(.50, 38), (.64, 46), (.80, 44)], [(.60, 60), (.70, 66), (.80, 66)], [(.55, 128), (.68, 136), (.82, 134)],
                  [(1.05, 62), (1.14, 58), (1.25, 50)], [(1.09, 84), (1.17, 80), (1.26, 74)], [(1.06, 128), (1.14, 124), (1.23, 116)]):
            h = [at(*i) for i in q]; v, f = ink(t, [p + d * .12 for p, d in h], [-d for _, d in h], r=.0017, off=.0006, n=12); k.add(v, f)
    P = k.P(); m.make('Arm_Lines', k, [lines], near(P, AW > .5, 6), 'Clothes', sub=0, outline=False)


# 걸친 코트. 앞 가장자리는 어깨 위를 지나 팔 뒤로 내려간다. 그래야 팔을 들어도 어깨가 천을 뚫지 않는다. 줄마다 등 가운데에서 앞 가장자리까지 일곱 점, 위에서 아래로 여덟 줄
COAT = [[(0, .085, 1.485), (.045, .078, 1.483), (.075, .050, 1.480), (.090, .015, 1.474), (.103, -.020, 1.468), (.112, -.044, 1.460), (.122, -.064, 1.450)],
        [(0, .138, 1.430), (.080, .132, 1.442), (.150, .100, 1.470), (.205, .060, 1.474), (.222, .020, 1.474), (.202, -.020, 1.468), (.160, -.054, 1.456)],
        [(0, .154, 1.380), (.100, .152, 1.385), (.190, .130, 1.405), (.250, .086, 1.425), (.272, .050, 1.436), (.267, .024, 1.441), (.250, .004, 1.440)],
        [(0, .165, 1.300), (.110, .165, 1.300), (.205, .152, 1.300), (.282, .128, 1.305), (.314, .108, 1.310), (.308, .094, 1.310), (.282, .088, 1.300)],
        [(0, .172, 1.100), (.115, .172, 1.100), (.220, .150, 1.100), (.292, .128, 1.100), (.326, .105, 1.100), (.318, .088, 1.100), (.292, .080, 1.100)],
        [(0, .200, .800), (.135, .197, .800), (.255, .172, .800), (.325, .124, .800), (.347, .092, .800), (.328, .068, .800), (.290, .058, .800)],
        [(0, .230, .500), (.155, .227, .500), (.295, .190, .500), (.370, .120, .500), (.382, .065, .500), (.350, .034, .500), (.288, .024, .500)],
        [(0, .245, .400), (.165, .242, .400), (.312, .202, .400), (.385, .130, .395), (.388, .065, .360), (.355, .028, .315), (.288, .016, .265)]]


def lay(k, P, *trees):
    """선을 완성된 천 겉면에 붙인다. 네 점이 한 고리다. 떠 있거나 파묻힌 토막이 흰 점으로 보이지 않게 한다"""
    P = P.copy()
    for i in range(0, len(P), 4):
        c = Vector(P[i:i + 4].mean(0)); h = min((t.find_nearest(c) for t in trees), key=lambda q: q[3]); n = h[1] if (c - h[0]).dot(h[1]) > 0 or h[3] < 1e-5 else (c - h[0]).normalized(); far = [t.ray_cast(h[0] + n * .02, -n, .02) for t in trees]; far = [q[0] for q in far if q[0]]
        top = max(far, key=lambda q: (q - h[0]).dot(n)) if far else h[0]; P[i:i + 4] += np.array(top + n * .0008 - c)
    return P


def coat(m, black, coral):
    nv, hu = 36, 22; G = surface(COAT, hu, nv, True); nu = G.shape[1]; t = np.linspace(0, 1, nv)[:, None]; u = np.linspace(-1, 1, nu)[None]
    c = G.mean(1, keepdims=True) * [1, 0, 0] + [0, 0, 0]; d = G - c; d[..., 2] = 0; d /= np.linalg.norm(d, axis=2, keepdims=True) + 1e-9; G = G + d * (.013 * STEP(t, .35, 1) * np.sin(u * 17 + .6) * (1 - np.abs(u) ** 8))[..., None]
    p = Part().add(G.reshape(-1, 3), gridfaces(nv, nu)); part = [G.reshape(-1, 3)]
    col = surface([[(0, .080, 1.488), (.048, .072, 1.486), (.078, .040, 1.480), (.100, -.012, 1.472), (.116, -.050, 1.458)], [(0, .086, 1.522), (.054, .076, 1.518), (.087, .038, 1.510), (.106, -.010, 1.494), (.122, -.052, 1.468)],
                   [(0, .132, 1.462), (.074, .125, 1.460), (.132, .070, 1.476), (.160, .012, 1.484), (.166, -.046, 1.470)]], 9, 7, True); p.add(col.reshape(-1, 3), gridfaces(*col.shape[:2]))
    # 접힌 깃: 앞 가장자리를 따라 겉감 위에 얹는다
    no = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)); no /= np.linalg.norm(no, axis=2, keepdims=True) + 1e-9; no *= np.sign((no * (G - [0, 0, 1.2]) * [1, 1, .5]).sum(2, keepdims=True)); e0, e1 = 2, int(np.argmin(np.abs(G[:, -1, 2] - 1.16))); lap = []
    for i in range(e0, e1 + 1): f = (i - e0) / (e1 - e0); wd = .058 * (1 - f) ** .7 * min(1, .55 + f * 6) + .001; q = G[i, -1]; back = G[i, -5] - q; back /= np.linalg.norm(back); lap.append([q + back * wd * h + no[i, -2] * (.004 + .007 * min(1, h * 3)) for h in np.linspace(0, 1, 5)])
    lap = A(lap); lf = gridfaces(len(lap), 5); p.add(lap.reshape(-1, 3), [q[::-1] for q in lf]); p.add(lap.reshape(-1, 3) * [-1, 1, 1], lf)
    # 흔들림 뼈: 등 가운데와 양옆, 소매
    mid = lambda i, j: tuple(A(COAT[i][j]) * [1, .97, 1]); f1 = lambda q: tuple(fit([q])[0]); ch = {}
    for n, j, s in (('coat_B', 0, 1), ('coat_L', 3, 1), ('coat_R', 3, -1)): ch[n] = ('upper_chest', [f1((s * a[0], a[1], z)) for a, z in ((mid(3, j), 1.34), (mid(4, j), 1.08), (mid(5, j), .80), (mid(6, j), .56), (mid(7, j), .36))])
    SL = [(.244, .072, 1.405), (.292, .104, 1.250), (.336, .108, 1.050), (.368, .102, .790)]
    for n, s in (('sleeve_L', 1), ('sleeve_R', -1)): ch[n] = ('upper_chest', [f1((s * x, y, z)) for x, y, z in SL])
    m.bones(ch); vert = lambda P, n: chain(P, [('upper_chest', 1.38), (n + '_1', 1.20), (n + '_2', .92), (n + '_3', .68), (n + '_4', .44)])

    def weights(P):
        x = P[:, 0]; side = STEP(np.abs(x), .06, .26); w = mix(vert(P, 'coat_B'), mix(vert(P, 'coat_R'), vert(P, 'coat_L'), (x > 0) * 1.), side); return mix(w, near(fit(P), (AW < .3) & (VC[:, 2] > 1.30), 10), STEP(P[:, 2], 1.36, 1.43))
    P = p.P(); w = weights(P); p.v = list(fit(P)); m.make('Coat', p, [black, coral], w, 'Coat', solid=.006, inner=1)
    q = Part()
    for s in (1, -1): v, f = tube(cat(A(SL) * [s, 1, 1], 14), [.040, .050, .054, .060], 12, 1.25, (0, -1, 0)); q.add(v, f if s > 0 else f, 0)
    P = q.P(); z = lambda n: chain(P, [('upper_chest', 1.41), (n + '_1', 1.30), (n + '_2', 1.12), (n + '_3', .90)]); w = mix(z('sleeve_R'), z('sleeve_L'), (P[:, 0] > 0) * 1.); q.v = list(fit(P)); m.make('Coat_Sleeves', q, [black], w, 'Coat')
    # 검은 천 위의 흰 선
    k = Part(); r = .0013
    def draw(path, off=(0, 0, 0), both=True):
        for s in ((1, -1) if both else (1,)): v, f = tube((A(path) + off) * [s, 1, 1], [r, r], 4); k.add(v, f)
    out = lambda L, e: L + np.c_[L[:, :2] / (np.linalg.norm(L[:, :2], axis=1)[:, None] + 1e-9), 0 * L[:, 0]] * e
    lift = lambda g, e: g + e
    draw(lift(G[e1 - 2:-1, -2], no[e1 - 2:-1, -2] * .0055)); draw(lap[:, -1] + no[e0:e1 + 1, -4] * .0045); draw(out(col[-1, 8:], .007), (0, -.002, .001))      # 앞 가장자리, 깃, 칼라
    c = hu - 1; draw(lift(G[12:-1, c + 9], no[12:-1, c + 9] * .0055)); draw(lift(G[14:-1, c], no[14:-1, c] * .0055), both=False); draw(lift(G[-3, c:-1], no[-3, c:-1] * .0060)); draw(lift(G[11, c + 5:c + 13], no[11, c + 5:c + 13] * .0055))      # 등판, 가운데 트임, 밑단, 어깨 덧댐
    e = cat(A(SL), 14); q = e[-2]; draw([q + [.062 * math.cos(a), -.077 * math.sin(a), 0] for a in np.linspace(-.4, math.pi + .4, 13)]); draw(e[3:-1] + [.0, -.072, 0])
    P = k.P(); w = weights(P); k.v = list(lay(k, fit(P), surf(bpy.data.objects['Coat']), surf(bpy.data.objects['Coat_Sleeves']))); m.make('Coat_Lines', k, [m.white], w, 'Coat', sub=0, outline=False)


BACK = [[(0, .040, 1.790), (.030, .036, 1.786), (.052, .022, 1.776), (.066, .000, 1.762)], [(0, .100, 1.735), (.044, .088, 1.733), (.074, .052, 1.728), (.084, .010, 1.718)], [(0, .134, 1.600), (.064, .118, 1.600), (.106, .072, 1.600), (.118, .022, 1.600)],
        [(0, .158, 1.480), (.075, .148, 1.480), (.128, .105, 1.480), (.144, .056, 1.480)], [(0, .192, 1.360), (.076, .190, 1.360), (.135, .178, 1.360), (.160, .164, 1.360)],
        [(0, .200, 1.200), (.070, .198, 1.200), (.122, .190, 1.200), (.146, .180, 1.200)], [(0, .206, 1.060), (.056, .204, 1.060), (.098, .197, 1.060), (.120, .188, 1.060)], [(0, .210, .940), (.032, .208, .965), (.062, .203, 1.000), (.086, .196, 1.040)]]


def over(m, P, nu):
    """뒷머리의 윗부분을 정수리 머리 바로 위에 얹는다. 첫 줄은 살짝 묻어 경계가 보이지 않게 한다"""
    t = surf(bpy.data.objects['Hair_Cap']); c = Vector(headfit([[0, .01, 1.62]])[0]); out = P.copy()
    for i, p in enumerate(P):
        d = Vector(p) - c; r = d.length; d.normalize(); h = t.ray_cast(c + d * .4, -d)
        if h[0] is None: continue
        q = (h[0] - c).length; row = i // nu; out[i] = np.array(c + d * (q - .004 if row == 0 else q + .003 if row == 1 else max(r, q + .007)))
    return out


# 가르마에서 그녀의 오른쪽(보는 쪽 왼쪽)으로 덮는 옆머리. 줄마다 얼굴 쪽 끝에서 뒤로 네 점, 위에서 아래로
SIDE_R = [[(.026, -.080, 1.768), (.016, -.050, 1.785), (.006, -.012, 1.793), (0, .034, 1.790)], [(-.020, -.098, 1.742), (-.030, -.066, 1.765), (-.040, -.018, 1.776), (-.046, .040, 1.770)],
          [(-.058, -.090, 1.698), (-.076, -.054, 1.712), (-.088, -.006, 1.718), (-.086, .056, 1.708)], [(-.082, -.066, 1.645), (-.100, -.034, 1.645), (-.110, .014, 1.645), (-.106, .076, 1.640)],
          [(-0.088, -0.062, 1.585), (-.106, -.024, 1.585), (-.116, .024, 1.585), (-.112, .082, 1.580)], [(-0.086, -0.072, 1.525), (-.106, -.020, 1.522), (-.118, .030, 1.520), (-.116, .092, 1.515)],
          [(-0.084, -0.080, 1.492), (-.102, -.022, 1.490), (-.112, .030, 1.488), (-.112, .098, 1.480)], [(-.080, -.066, 1.462), (-.095, -.026, 1.455), (-.104, .030, 1.450), (-.106, .108, 1.440)]]
# 반대쪽: 귀 위로 쓸어 넘겨 귀 뒤로 보낸다. 이마선이 가르마에서 비스듬히 내려온다
SIDE_L = [[(.026, -.080, 1.768), (.014, -.045, 1.788), (0, .010, 1.793)], [(.040, -.096, 1.724), (.036, -.050, 1.770), (.030, .010, 1.785)], [(.057, -.088, 1.690), (.064, -.040, 1.742), (.062, .015, 1.764)], [(.070, -.068, 1.662), (.084, -.020, 1.708), (.086, .030, 1.728)],
          [(.083, -.028, 1.657), (.092, .010, 1.676), (.098, .050, 1.690)], [(.088, .008, 1.640), (.096, .036, 1.645), (.102, .070, 1.650)], [(.087, .042, 1.600), (.096, .062, 1.600), (.100, .088, 1.600)], [(.080, .060, 1.530), (.090, .078, 1.530), (.096, .100, 1.530)]]
# 앞머리 가닥: (지나는 점, 반폭)
BANGS = [([(.030, -.084, 1.764), (.006, -.106, 1.728), (-.018, -.110, 1.694), (-.034, -.106, 1.662)], [.009, .016, .008, .0003]), ([(.024, -.082, 1.766), (-.012, -.106, 1.730), (-.040, -.103, 1.686), (-.054, -.096, 1.646)], [.009, .018, .009, .0003]),
         ([(.018, -.078, 1.770), (-.034, -.100, 1.728), (-.062, -.090, 1.672), (-.074, -.078, 1.618)], [.009, .018, .012, .0003]), ([(-.050, -.090, 1.700), (-.074, -.076, 1.640), (-.082, -.066, 1.585), (-.077, -.070, 1.535)], [.012, .012, .007, .0003]),
         ([(.034, -.088, 1.752), (.052, -.092, 1.706), (.063, -.080, 1.676), (.068, -.074, 1.650)], [.005, .006, .003, .0003])]


def crown(P, gap, low=1.50):
    """머리 가운데에서 밖으로 밀어 두피와 머리 바탕 위에 얹는다"""
    clear(A([[0, 0, 1.6]]), 0); import dress; T = [surf(bpy.data.objects['Hair_Cap']), dress.BODY]; c = Vector(headfit([[0, .01, 1.64]])[0]); out = headfit(P); z = float(headfit([[0, 0, low]])[0, 2])
    for i, p in enumerate(out):
        d = Vector(p) - c; r = d.length; d.normalize(); q = [(h[0] - c).length for t in T for h in [t.ray_cast(c + d * .20, -d)] if h[0] and h[0].z > z]      # 어깨에 닿은 것은 두피가 아니다
        if q and p[2] > z: out[i] = np.array(c + d * max(r, max(q) + (gap[i] if np.ndim(gap) else gap)))
    return out


def sides(m, hair, coral):
    p = Part(); Z = float(headfit([[0, 0, 1.55]])[0, 2]); low = lambda z: float(headfit([[0, 0, z]])[0, 2])
    for n, (C, nu, nv, jag) in enumerate(((SIDE_R, 15, 34, .030), (SIDE_L, 11, 26, .0))):
        G = surface((A(C) * [-1, 1, 1]).tolist(), nu, nv); t = np.linspace(0, 1, nv)[:, None]; j = np.arange(nu)[None]; G[..., 2] -= jag * np.abs((j / 3.7) % 1 - .5) * 2 * STEP(t, .75, 1)
        g = .010 * np.minimum(1, .35 + 4 * t) * np.ones((1, nu)); g = np.where(j == nu - 1, .002, g); p.add(crown(G.reshape(-1, 3), g.ravel()), [f if n else f[::-1] for f in gridfaces(nv, nu)])
    P = p.P(); w = chain(P, [('head', low(1.52)), ('hair_B_1', low(1.40))]); f = chain(P, [('head', low(1.52)), ('hair_F_1', low(1.40))]); w = mix(f, w, STEP(P[:, 1], low(0) * 0 - .06, .04))
    m.make('Hair_Sides', p, [hair, coral], w, 'Hair', solid=.005, inner=1)
    q = Part(); c = headfit([[0, .01, 1.64]])[0]
    for C, r in BANGS:
        n = 20; L = cat(A(C) * [-1, 1, 1], n); L = crown(L, .012 + .006 * np.sin(np.linspace(0, math.pi, n))); no = L - c; no /= np.linalg.norm(no, axis=1)[:, None]; v, f, _ = strip(L, no, r)
        th = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r) * .30; V2 = A(v).reshape(n, 2, 3); mid = L + no * th[:, None]; bot = L - no * (th * .6)[:, None]; vs = np.stack([V2[:, 0], mid, V2[:, 1], bot], 1).reshape(-1, 3); q.add(vs, gridfaces(n, 4, True) + [[3, 2, 1, 0], [n * 4 - 4 + i for i in range(4)]])
    m.make('Hair_Bangs', q, [hair], 'head', 'Hair')
    k = Part()
    for C in ([(.010, -.040, 1.786), (-.040, -.030, 1.772), (-.074, -.020, 1.735)], [(.050, -.060, 1.738), (.078, -.030, 1.706), (.092, .010, 1.675)], [(-.070, -.060, 1.705), (-.092, -.030, 1.665), (-.102, -.018, 1.600)]): v, f = tube(crown(cat(A(C) * [-1, 1, 1], 14), .013), [.0002, .0012, .0012, .0002], 4); k.add(v, f)
    m.make('Hair_Shine', k, [m.white], 'head', 'Hair', sub=0, outline=False)


def hairdo(m, hair, coral):
    m.adopt('Hair_Cap', hair, 'Hair'); m.drop('Hair_Locks')
    G = surface(BACK, 17, 30, True); nv, nu = G.shape[:2]; j = np.arange(nu); t = np.linspace(0, 1, nv)[:, None]; G[..., 2] -= .030 * np.abs((j[None] / 5.5) % 1 - .5) * 2 * STEP(t, .45, 1); G[..., 1] += .012 * STEP(t, .5, 1); G[..., 1] += .003 * np.sin(j[None] * 1.9) * STEP(t, .1, .5)
    p = Part().add(G.reshape(-1, 3), gridfaces(nv, nu), [2 if i > nv * .66 else 0 for i in range(nv - 1) for _ in range(nu - 1)]); H = lambda q: tuple(headfit([q])[0]); Z = [1.52, 1.38, 1.24, 1.10, .96]
    lk = cat([(-.094, -.074, 1.640), (-.101, -.070, 1.540), (-.096, -.110, 1.440), (-.080, -.160, 1.370), (-.060, -.185, 1.300)], 18); lk = clear(headfit(lk), .020); lk[:7] = np.minimum(lk[:7], headfit(cat([(-.094, -.074, 1.640), (-.102, -.078, 1.550), (-.099, -.105, 1.470)], 7)))
    for _ in range(8): lk[1:-1] = (lk[:-2] + 2 * lk[1:-1] + lk[2:]) / 4
    lk = lk * [-1, 1, 1]      # 가르마와 긴 앞머리는 왼쪽으로, 귀는 게임에서 보이는 오른쪽으로
    m.bones({'hair_B': ('head', [H((0, .15 + .05 * min(1, i / 1.5), z)) for i, z in enumerate(Z)]), 'hair_F': ('head', [tuple(lk[i]) for i in (3, 8, 13, 17)])})
    w = chain(p.P(), [('head', 1.55), ('hair_B_1', 1.45), ('hair_B_2', 1.31), ('hair_B_3', 1.17), ('hair_B_4', 1.02)]); p.v = list(over(m, headfit(p.P()), nu)); m.make('Hair_Back', p, [hair, coral, hair, hair], w, 'Hair', solid=.006, inner=1)
    q = Part(); v, f = tube(lk, [.004, .024, .027, .024, .016, .001], 10, .38); q.add(v, f); v, f = tube(clear(lk[4:15] + [.022, .004, 0], .016), [.010, .016, .010, .001], 8, .4); q.add(v, f)
    P = q.P(); w = chain(P, [('head', lk[2][2]), ('hair_F_1', lk[6][2]), ('hair_F_2', lk[11][2]), ('hair_F_3', lk[15][2])]); m.make('Hair_Front', q, [hair], w, 'Hair')
    k = Part(); v, f = tube(lk[6:] + [-.012, -.010, 0], [.0003, .0012, .0012, .0003], 4); k.add(v, f); w = chain(k.P(), [('head', lk[2][2]), ('hair_F_1', lk[6][2]), ('hair_F_2', lk[11][2]), ('hair_F_3', lk[15][2])]); m.make('Hair_Front_Line', k, [m.white], w, 'Hair', sub=0, outline=False); k = Part()
    for c in (9, 13, 19, 23): v, f = tube(G[2:-2 - c % 3, c] + [0, .005, 0], [.0004, .0013, .0013, .0004], 4); k.add(v, f)
    w = chain(k.P(), [('head', 1.55), ('hair_B_1', 1.45), ('hair_B_2', 1.31), ('hair_B_3', 1.17), ('hair_B_4', 1.02)]); k.v = list(headfit(k.P())); m.make('Hair_Lines', k, [m.white], w, 'Hair', sub=0, outline=False)
    sides(m, hair, coral)


def props(m, straw, lines):
    # 귀걸이: 아래가 두꺼운 둥근 고리, 그 안에 매달린 원판, 귓불에 거는 작은 고리. 자리는 match/upright.py가 정한다
    t = Part(); n = 32; a = np.linspace(0, 2 * math.pi, n, endpoint=False); O_ = A([-.090, -.017, 1.590])
    for R, r0, r1, up, dx, mt in ((.0150, .0015, .0042, 0, 0, 0), (.0042, .0011, .0011, .0125, -.0015, 0)):
        rr = r0 + (r1 - r0) * (1 - np.cos(a)) / 2; b0 = len(t.v)
        for i in range(n): b = A([0, math.sin(a[i]), math.cos(a[i])]); c = O_ + b * (R + r0 - rr[i]) + [dx, 0, up]; t.v += [c + rr[i] * (A([1, 0, 0]) * math.cos(q) * .6 + b * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 8, endpoint=False)]
        t.f += [[b0 + i * 8 + j, b0 + i * 8 + (j + 1) % 8, b0 + (i + 1) % n * 8 + (j + 1) % 8, b0 + (i + 1) % n * 8 + j] for i in range(n) for j in range(8)]; t.m += [mt] * (n * 8)
    b0 = len(t.v); lat = np.linspace(.05, math.pi - .05, 7)
    for h in lat: t.v += [O_ + [-.0028 * math.cos(h), .0074 * math.sin(h) * math.sin(q), .0074 * math.sin(h) * math.cos(q) - .0015] for q in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
    t.f += [[b0 + i * 16 + j, b0 + i * 16 + (j + 1) % 16, b0 + (i + 1) * 16 + (j + 1) % 16, b0 + (i + 1) * 16 + j] for i in range(6) for j in range(16)] + [[b0 + j for j in range(16)], [b0 + 96 + j for j in range(16)]]; t.m += [1] * 98
    m.make('Earring', t, [toon('Gold', '#E3CD98', STRAW), straw], 'head', 'Props', line=.0017)
    l = (V[8004] + V[7985]) / 2; x = np.linspace(-1, 1, 15); q = clear(np.stack([x * .019, 0 * x + l[1], l[2] + .0012 - .0016 * x * x], 1), .0012); v, f = tube(q, [.0002, .0010, .0011, .0010, .0002], 4); m.make('Mouth_Line', Part().add(v, f), [lines], 'head', 'Props', sub=0, outline=False)
    s = l + [-.012, .004, .0005]; d = A([-.24, -.90, -.37]); d /= np.linalg.norm(d); c = Part()
    for a, b, k in ((0, .014, 1), (.014, .043, 0), (.043, .048, 2)): v, f = tube([s + d * a, s + d * b], [.0042, .0042], 8, 1., (0, 0, 1)); c.add(v, f, k)
    m.make('Cigarette', c, [toon('Paper', '#F1EFEC', '#C9C8CC'), toon('Filter', '#EBD58C', '#B49A76'), toon('Ash', '#6B6468')], 'head', 'Props', sub=0, line=.0022)
