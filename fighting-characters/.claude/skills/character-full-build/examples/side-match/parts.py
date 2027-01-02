# build.py가 이어서 실행한다. 부품을 위에서 만든 도구로 원화에 맞춘다
ED = lambda o: [list(p.vertices) for p in o.data.polygons]
idle = np.load(HERE.parent / 'match/fit.npz')      # 대기 자세 그림에 맞춘 변형은 걷어 낸다
for n in ('Body', 'Trousers'): put(O[n], co(O[n]) - idle[n])
body = O['Body']; bw = weights(body); BP0 = posed(body, bw); BP = BP0.copy(); BF = ED(body); g = lambda *k: A([sum(w.get(b, 0) for b in k) for w in bw])
armL = g(*[n for n in BN if n.endswith('.L') and n.split('_')[0] in ('upper', 'forearm.L', 'hand.L', 'index', 'middle', 'ring', 'pinky', 'thumb')]); armR = g(*[n for n in BN if n.endswith('.R') and n.split('_')[0] in ('upper', 'forearm.R', 'hand.R', 'index', 'middle', 'ring', 'pinky', 'thumb')]); head = g('head', 'eye.L', 'eye.R')

# ---------------------------------------------------------------- 머리와 얼굴
OLD = types.SimpleNamespace(**{k: getattr(cam, k) for k in ('K', 'EYE', 'D', 'UP')})
import cam as _c
e0 = math.radians(2); D0 = A([math.cos(e0), 0, math.sin(e0)]); U0 = np.cross(D0, cam.RIGHT); E0 = A([0, .018, .892]) + D0 * 6.6      # HEAD, HAIR의 모델 좌표를 잰 카메라
def proj0(P): q = A(P) - E0; z = -(q @ D0); return np.stack([416 + q @ cam.RIGHT / z * 6.6 / .0015, 608 - q @ U0 / z * 6.6 / .0015], -1)
def bend(P, pairs, k, lim=60):
    q0, q = proj0(P), cam.project(P); d = Warp(pairs, 3)(q0) + q0 - q; m = np.linalg.norm(d, axis=1)[:, None] + 1e-9; return P + cam.shift(P, d * np.minimum(1, lim / m) * np.asarray(k)[:, None])
z = BP0[:, 2]; k = np.clip((head + g('neck')) * np.clip((z - 1.42) / .08, 0, 1), 0, 1); BP = bend(BP, art.HEAD, k)
for n, pairs in (('Hair_Cap', art.HAIR), ('Hair_Sides', art.HAIR), ('Hair_Back', art.HAIR), ('Face_Lids', art.HEAD), ('Top_Collar', art.HEAD)):
    o = O[n]; w = weights(o); P = posed(o, w); P = bend(P, pairs, np.clip((P[:, 2] - 1.40) / .08, 0, 1) if n != 'Top_Collar' else np.ones(len(P))); put(o, unpose(P, w))

o = O['Hair_Back']; w = weights(o); P = posed(o, w); put(o, unpose(fit(P, ED(o), art.HAIR_BACK, fix=[i for i in range(len(P)) if P[i, 2] < 1.30], lam=6, reach=40), w))

# ---------------------------------------------------------------- 몸: 앞쪽 팔과 가슴
hs = {i for i in range(len(BP)) if head[i] > .5 and z[i] < 1.76}; mx_ = A(rig.pose.bones['head'].head)[1]
BP = fit(BP, BF, art.PROFILE, fix=[i for i in hs if BP[i, 1] > mx_ - .03], lam=1.2, reach=14, steps=8, sel=hs)
near = {i for i in range(len(BP)) if armL[i] > .35}
BP = fit(BP, BF, art.ARM, fix=[i for i in near if armL[i] < .5], lam=3, reach=45, sel=near, steps=16)
tor = {i for i in range(len(BP)) if armL[i] < .3 and armR[i] < .3 and 1.0 < z[i] < 1.46}
BP = fit(BP, BF, art.CHEST, fix=[i for i in tor if z[i] < 1.02 or z[i] > 1.44 or BP0[i] @ A([math.sin(.45), -math.cos(.45), 0]) < 0], lam=5, reach=70, steps=10, sel=tor)
put(body, unpose(BP, bw))

# ---------------------------------------------------------------- 바지
o = O['Trousers']; w = weights(o); P = posed(o, w); F = ED(o); rest = co(o); cnt = {}; [cnt.__setitem__(e, cnt.get(e, 0) + 1) for f in F for a, b in zip(f, f[1:] + f[:1]) for e in [tuple(sorted((a, b)))]]; rimv = {v for e, c in cnt.items() if c == 1 for v in e if rest[v, 2] < .4}; hi = rest[:, 2].max() - .02
for s, k in ((1, 'L'), (-1, 'R')):
    sel = {i for i in range(len(P)) if rest[i, 0] * s > -.002}; hem = [i for i in sel if i in rimv]; line = dense(art.TROUSERS['hem' + k])
    def pull(q, hem=hem, line=line):      # 밑단은 앞쪽 반이 그림의 선, 뒤쪽 반이 조금 위에 놓인다
        x = q[hem, 0]; f = (x - x.min()) / (np.ptp(x) + 1e-9); dep = P[hem] @ cam.D; m = np.median(dep); return [(i, A([np.interp(a, np.linspace(0, 1, len(line)), line[:, 0]), np.interp(a, np.linspace(0, 1, len(line)), line[:, 1]) - (0 if dd > m else 9 * math.sin(math.pi * a))]), 1.5) for i, a, dd in zip(hem, f, dep)]
    P = fit(P, F, art.TROUSERS[k], fix=[i for i in sel if rest[i, 2] > hi or abs(rest[i, 0]) < .003 and rest[i, 2] > .80], extra=pull, lam=5, reach=90, steps=10, sel=sel)
put(o, unpose(P, w)); TP, TW = P, w
S01 = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((A(x) - a) / (b - a), 0, 1))

# ---------------------------------------------------------------- 재질. 원화의 색 그대로, 빛은 얼굴 쪽에서 온다
sun = Vector((.30, -.80, .36)).normalized(); bpy.data.node_groups['Toon_Light'].nodes['Light_Direction'].inputs[1].default_value = sun
for n in ('Black', 'Hair', 'Outline', 'Lines'): toon(n, '#000000')
for n in ('Edge_Line', 'Eye_White'): toon(n, '#FFFFFF')
toon('Navy', '#363A67', '#1C2542', -.05); toon('Coral', '#D55766', '#863B42', -.9); toon('Lining', '#863B42'); toon('Iris_Dark', '#863B42'); toon('Skin', '#FCCDB0'); toon('Straw', '#B49A76'); toon('Paper', '#FFFFFF')
PAINT = {'#FDCFB0': '#FCCDB0', '#E08F86': '#FCCDB0', '#1C1B21': '#000000', '#F1EFEC': '#FFFFFF', '#8E8A8C': '#FFFFFF'}; rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32); im = next(i for i in bpy.data.images if i.name.startswith('body_color')); px = np.empty(im.size[0] ** 2 * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(-1, 4); src = np.array([rgb(k) for k in PAINT])
im.pixels.foreach_set(np.concatenate([np.c_[np.array([rgb(v) for v in PAINT.values()])[((px[i:i + 500000, None, :3] - src) ** 2).sum(2).argmin(1)], px[i:i + 500000, 3:]] for i in range(0, len(px), 500000)]).astype(np.float32).ravel()); im.update(); im.pack()
t = bpy.data.materials['Body'].node_tree; q = next(x for x in t.nodes if x.type == 'MATH' and x.operation == 'MULTIPLY_ADD'); q.inputs[1].default_value = 0; q.inputs[2].default_value = -.75      # 원화의 살에는 그늘이 거의 없다
for n, v in dict(Body=.0046, Trousers=.0044, Shoes=.0030, Hair_Back=.0030, Hair_Sides=.0030, Hair_Cap=.0030).items(): O[n].modifiers['Outline'].thickness = v
body.data.attributes['face_light'].data.foreach_set('value', np.zeros(len(BP))); gb = body.vertex_groups['Outline_Width']; [gb.add([i], .62 * next((x.weight for x in body.data.vertices[i].groups if x.group == gb.index), 1), 'REPLACE') for i in range(len(BP)) if head[i] > .5]; q = cam.project(BP); gb.add([i for i in range(len(BP)) if 338 < q[i, 0] < 380 and 150 < q[i, 1] < 195 and BP[i, 2] > 1.4 or 376 < q[i, 0] < 412 and 85 < q[i, 1] < 138], 0., 'REPLACE')      # 턱 밑의 겹친 선은 그림으로 대신한다
gw = O['Trousers'].vertex_groups.new(name='Outline_Width'); [gw.add([i], 0. if v[2] > .845 and abs(v[0]) < .10 and v[1] < .02 else 1., 'REPLACE') for i, v in enumerate(rest)]; k_ = O['Trousers'].modifiers['Outline']; k_.vertex_group = 'Outline_Width'; k_.thickness_vertex_group = 0      # 배 앞에는 선이 생기지 않게 한다
b = O['Trousers'].data.attributes.new('shade_bias', 'FLOAT', 'POINT'); 
Fq = ED(O['Trousers']); N = np.zeros_like(TP); [N.__setitem__(f, N[f] + np.cross(TP[f[1]] - TP[f[0]], TP[f[2]] - TP[f[0]])) for f in Fq]; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9; q = cam.project(TP); d = N @ A(sun) + .05; want = np.clip((np.interp(q[:, 1], *A(art.SHADE)[:, ::-1].T) - q[:, 0]) / 75, -.7, .7); want[rest[:, 0] < 0] = .4      # 그늘 경계를 원화의 곧은 선에 맞추는 보정. 빛의 방향에는 여전히 반응한다
see = N @ cam.D > .12; v = np.where(see, want - d, 0); v[~see & (rest[:, 0] < 0)] = .4; E = A([e for f in Fq for e in zip(f, f[1:] + f[:1])]).astype(int); hold = see | (rest[:, 0] < 0)
for _ in range(60): s_ = np.zeros(len(v)); np.add.at(s_, E[:, 0], v[E[:, 1]]); np.add.at(s_, E[:, 1], v[E[:, 0]]); a_ = s_ / np.maximum(np.bincount(E.ravel(), minlength=len(v)), 1); v = np.where(hold, v, a_)
b.data.foreach_set('value', v)
t = bpy.data.materials['Navy'].node_tree; g_ = next(x for x in t.nodes if x.type == 'GROUP'); q, u = t.nodes.new('ShaderNodeAttribute'), t.nodes.new('ShaderNodeMath'); q.attribute_name = 'shade_bias'; u.operation = 'SUBTRACT'; u.inputs[0].default_value = g_.inputs[0].default_value; t.links.new(q.outputs['Fac'], u.inputs[1]); t.links.new(u.outputs[0], g_.inputs[0])

# ---------------------------------------------------------------- 코트와 소매
def sheet(rows, nv, nu): G = A([[*cam.at([(x, y)], d)[0]] for r in rows for x, y, d in r]).reshape(len(rows), len(rows[0]), 3); G = cat(G.reshape(len(rows), -1), nv).reshape(nv, -1, 3); return cat(G.transpose(1, 0, 2).reshape(G.shape[1], -1), nu).reshape(nu, nv, 3).transpose(1, 0, 2)
def chain(z, names, zs):
    """높이에 따라 뼈 사슬을 섞는다"""
    zs = A(zs); return [{n: float(np.interp(v, zs[::-1], np.eye(len(zs))[i][::-1])) for i, n in enumerate(names)} for v in z]
def mix(a, b, t): return [{k: x.get(k, 0) * (1 - f) + y.get(k, 0) * f for k in {*x, *y}} for x, y, f in zip(a, b, t)]
nv, nu = 40, 49; G = sheet(art.COAT, nv, nu); P = G.reshape(-1, 3); CZ = (1.36, 1.20, .92, .66, .42); names = lambda k: ['upper_chest'] + [f'{k}_{i}' for i in (1, 2, 3, 4)]
yaw = A([math.cos(math.radians(26)), math.sin(math.radians(26)), 0]); lat = P @ yaw; W = mix(chain(P[:, 2], names('coat_B'), CZ), chain(P[:, 2], names('coat_L'), CZ), S01(lat, .05, .24)); W = mix(W, chain(P[:, 2], names('coat_R'), CZ), S01(-lat, .05, .24))
F = grid(nv, nu); fac = lambda i, j: j < 1 or j > nu - 3 or i > nv - 3 or i < 9 and j > nu - 14
CW = W; make('Coat', P, [f[::-1] for f in F], W, ['Black', 'Lining', 'Black', 'Black'], 'Coat', [2 if fac(i, j) else 0 for i in range(nv - 1) for j in range(nu - 1)], sub=1, solid=.005, inner=1)
n = 22; a, b = cat(art.SLEEVE['front'], n), cat(art.SLEEVE['back'], n); m = 14; P = []
for i in range(n):
    c, h = (a[i] + b[i]) / 2, (b[i] - a[i]) / 2; X = np.interp(i / (n - 1), [0, .15, .5, 1], [.215, .335, .385, .385]); r = np.interp(i / (n - 1), [0, .2, 1], [.035, .055, .060])
    for q in np.linspace(0, 2 * math.pi, m, endpoint=False): P.append(cam.at([c + h * math.cos(q)], X + r * math.sin(q))[0])
P = A(P)
for q in range(m): t = (1 - math.cos(2 * math.pi * q / m)) / 2; P[(n - 1) * m + q, 2] -= .017 * math.sin(math.pi * t)
SW = chain(P[:, 2], ['upper_chest', 'sleeve_L_1', 'sleeve_L_2', 'sleeve_L_3'], (1.40, 1.28, 1.08, .86)); make('Coat_Sleeve_L', P, grid(n, m, True) + [list(range(m))[::-1]], SW, ['Black'], 'Coat', sub=1)
Q = P - 2 * (P @ yaw)[:, None] * yaw + yaw * .075; SR = [{k.replace('_L_', '_R_'): x for k, x in w.items()} for w in SW]; make('Coat_Sleeve_R', Q, [f[::-1] for f in grid(n, m, True)] + [list(range(m))], SR, ['Black'], 'Coat', sub=1)

# ---------------------------------------------------------------- 띠
bpy.context.view_layer.update(); H = lambda i: armL[i] < .3 and armR[i] < .3
def solid_tree(): v = [tuple(p) for p in BP] + [tuple(p) for p in TP]; f = [q for q in BF if all(H(i) for i in q)] + [[i + len(BP) for i in q] for q in ED(O['Trousers'])]; return BVHTree.FromPolygons(v, f)
T = solid_tree(); cen = A(rig.pose.bones['spine'].head) * [1, 1, 0]; n = 64; ang = np.linspace(0, 2 * math.pi, n, endpoint=False); dirs = np.stack([np.sin(ang), -np.cos(ang), 0 * ang], 1)
def radius(z):
    r = []
    for d in dirs: h = T.ray_cast(Vector(cen + d * .6 + [0, 0, z]), Vector(-d)); r.append((A(h[0]) - cen)[:2] @ d[:2] if h[0] is not None else 0)
    r = A(r)
    for _ in range(3): r = (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4
    return r
mid = 1.03; r = np.maximum.reduce([radius(x) for x in (1.0, 1.03, 1.06)]) + .010; ring = cen + dirs * r[:, None] + [0, 0, mid]; px = cam.project(ring)[:, 0]; zt, zb = [A([cam.at([(x, np.interp(x, *A(c).T))], p[0])[0][2] for x, p in zip(px, ring)]) for c in (art.SASH_TOP, art.SASH_LOW)]
P = A([[*(ring[j] + dirs[j] * .004 * math.sin(math.pi * t))[:2], zt[j] * (1 - t) + zb[j] * t] for t in np.linspace(0, 1, 5) for j in range(n)]); bt = tree([p for i, p in enumerate(TP)]); band = lambda P: [TW[bt.find(p)[1]] for p in P]
hips = [{'hips': .55, 'spine': .45}] * len(P); make('Sash', P, [f[::-1] for f in grid(5, n, True)], hips, ['Coral'], 'Clothes', sub=1, solid=.004)
front = cen + A([math.sin(math.radians(-14)), -math.cos(math.radians(-14)), 0]); fx = lambda p, e=0.: float(np.interp(p[0], [205, 270, 300], [-.05, .055, .10]) + e)      # 매듭과 끝이 놓이는 깊이
def slab(L, R, nv, nu, e=0., puff=.0): a, b = cat(L, nv), cat(R, nv); P, q = [], []; [(q.append(a[i] + (b[i] - a[i]) * t), P.append(math.sin(math.pi * t) * puff)) for i in range(nv) for t in np.linspace(0, 1, nu)]; return A([cam.at([p], fx(p, e) + h)[0] for p, h in zip(q, P)])
P = slab([k[0] for k in art.KNOT], [k[1] for k in art.KNOT], 9, 7, .028, .022); make('Sash_Knot', P, grid(9, 7), [{'hips': .55, 'spine': .45}] * len(P), ['Coral'], 'Clothes', sub=1, solid=.012)
for s, d, e in (('L', art.TAIL_L, .022), ('R', art.TAIL_R, .004)): P = slab(d['a'], d['b'], 16, 5, e, .006); make('Sash_Tail_' + s, P, grid(16, 5), chain(P[:, 2], ['hips', f'sash_{s}_1', f'sash_{s}_2', f'sash_{s}_3'], (1.05, .98, .88, .78)), ['Coral'], 'Clothes', sub=0, solid=.004)

# ---------------------------------------------------------------- 얼굴 너머로 떨어지는 머리. 안쪽은 산호색
nv, nu = 26, 11; a, b = cat(art.CURTAIN['a'], nv), cat(art.CURTAIN['b'], nv); P = []; low = A(art.CURTAIN['low'])
for i in range(nv):
    for j in range(nu): t = j / (nu - 1); q = a[i] + (b[i] - a[i]) * t; q = [q[0], a[i][1] * (1 - t) + b[i][1] * t]; P.append(cam.at([q], -.085 - .010 * math.sin(math.pi * t))[0])
make('Hair_Curtain', A(P), grid(nv, nu), chain(A(P)[:, 2], ['head', 'hair_F_1', 'hair_F_2'], (1.56, 1.46, 1.36)), ['Hair', 'Coral', 'Hair', 'Hair'], 'Hair', [2 if j < 2 or i < 3 else 0 for i in range(nv - 1) for j in range(nu - 1)], sub=1, solid=.004, inner=1)

# ---------------------------------------------------------------- 귀걸이와 담배
for n in ('Earring', 'Cigarette'): O.remove(O[n])
def tube(path, r, m=8, close=False):
    P = A(path); t = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if close else np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; a = np.cross(t, cam.D); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(a, t); q = np.linspace(0, 2 * math.pi, m, endpoint=False); V = (P[:, None] + (a[:, None] * np.cos(q)[None, :, None] + b[:, None] * np.sin(q)[None, :, None]) * np.broadcast_to(r, len(P))[:, None, None]).reshape(-1, 3); n = len(P)
    return V, grid(n, m, True) + ([[(n - 1) * m + j, (n - 1) * m + (j + 1) % m, (j + 1) % m, j] for j in range(m)] if close else [list(range(m))[::-1], [(n - 1) * m + j for j in range(m)]])
e = cat(art.EARRING + art.EARRING[:1], 33)[:-1]; P, F = tube(cam.at(e, .108), .0030, close=True); make('Earring', P, [f[::-1] for f in F], [{'head': 1.}] * len(P), ['Straw'], 'Props', line=.0030)
c = cam.at(art.CIGARETTE, [.012, .013, .016, .0165]); P, F, M = [], [], []
for i in range(3): v, f = tube(c[i:i + 2], .0040, 10); F += [[j + len(P) for j in q[::-1]] for q in f]; P += list(v); M += [i] * len(f)
make('Cigarette', A(P), F, [{'head': 1.}] * len(P), ['Filter', 'Paper', 'Ash'], 'Props', M, line=.0028)

# ---------------------------------------------------------------- 구두의 굽
o = O['Shoes']; w = weights(o); c = co(o); bot = c[:, 2].min()
for s in (1, -1):
    I = [i for i in range(len(c)) if c[i, 0] * s > 0]; y = c[I, 1]; back, toe = y.max(), y.min(); J = [i for i, v in zip(I, y) if c[i, 2] < bot + .001 and (back - v) / (back - toe) < .22]; m_ = c[J].mean(0); J.sort(key=lambda i: math.atan2(*(c[i] - m_)[:2])); q = c[J]      # 굽: 발꿈치 밑창의 테두리를 바닥까지 내린다
    M = posed(o, w); a = M[J] + [0, 0, .006]; b = a.mean(0) + (a - a.mean(0)) * .82; b[:, 2] = .001; k_ = len(J); make('Heel_' + ('L' if s > 0 else 'R'), np.r_[a, b], [[i, (i + 1) % k_, k_ + (i + 1) % k_, k_ + i] for i in range(k_)] + [list(range(k_))[::-1], [k_ + i for i in range(k_)]], [w[i] for i in J] * 2, ['Black'], 'Clothes', smooth=False)
cnt = {}; [cnt.__setitem__(e, cnt.get(e, 0) + 1) for f in ED(o) for a, b in zip(f, f[1:] + f[:1]) for e in [tuple(sorted((a, b)))]]; ring = [e for e, k in cnt.items() if k == 1 and min(c[e[0], 2], c[e[1], 2]) > bot + .013]; nb = {}
for a, b in ring: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
for _ in range(45): c2 = c.copy(); [c2.__setitem__(i, .5 * c[i] + .5 * c[v].mean(0)) for i, v in nb.items() if len(v) == 2]; c = c2      # 발등 둘레를 매끈하게
put(o, c)

# ---------------------------------------------------------------- 선: 표면 위를 따라가는 일정한 굵기의 획
class Surf:
    def __init__(s, *names):
        P, F, s.W = [], [], []; k = 0
        for n in names: v, t, ww = drape.ev(O[n]); P.append(v); F.append(t + k); s.W += ww; k += len(v)
        s.v, s.t = np.concatenate(P), np.concatenate(F); s.tree = BVHTree.FromPolygons([tuple(x) for x in s.v], [tuple(x) for x in s.t])
    def hit(s, q):
        o, d = cam.ray(q); h = s.tree.ray_cast(o, d)
        if h[0] is None:
            h = min((s.tree.find_nearest(o + d * f) for f in np.linspace(6.0, 7.1, 45)), key=lambda x: x[3])
            if h[3] > .010: return None
        p, n, f = A(h[0]), A(h[1]), h[2]; n = n * (1 if n @ A(d) < 0 else -1); t = s.t[f]; b = drape.bary(p, *s.v[t]).clip(0, 1); b /= b.sum(); W = {}
        for i, x in zip(t, b):
            for k, y in s.W[i].items(): W[k] = W.get(k, 0) + x * y
        return p, n, W


class Pen:
    def __init__(s, name, mats): s.name, s.mats = name, mats; s.P, s.F, s.M, s.W = [], [], [], []
    def stroke(s, S, path, width, taper, mat=0, off=.0022, gain=1., face=.35):
        q = dense(cat(path, 12 * len(path)), 4.); H = [S.hit(p) for p in q]; run = []
        for i, h in enumerate(H + [None]):
            if h is not None and (not run or np.linalg.norm(h[0] - run[-1][1][0]) < .045): run.append((i / (len(H) - 1), h)); continue
            if len(run) > 2: s.ribbon(run, width * gain, taper, mat, off, face)
            run = [(i / (len(H) - 1), h)] if h is not None else []
    def ribbon(s, run, width, taper, mat, off, face):
        X = A([h[0] for _, h in run]); N = A([h[1] for _, h in run]) + cam.D * face; N = np.stack([np.convolve(np.pad(N[:, i], 2, 'edge'), np.ones(5) / 5, 'valid') for i in range(3)], 1); N /= np.linalg.norm(N, axis=1)[:, None]; t = np.gradient(X, axis=0); c = np.cross(N, t); c /= np.linalg.norm(c, axis=1)[:, None] + 1e-12; k = len(s.P); m = len(run)
        w = A([np.interp(u, [0, .2, .8, 1], [taper, 1, 1, taper]) for u, _ in run]) * width * cam.K / 2; s.P += list(X + N * off + c * w[:, None]) + list(X + N * off - c * w[:, None]); s.W += [h[2] for _, h in run] * 2; s.F += [[k + i, k + m + i, k + m + i + 1, k + i + 1] for i in range(m - 1)]; s.M += [mat] * (m - 1)
    def fill(s, S, poly, mat=0, off=.0014, step=2.):
        B = [Vector(p) for p in dense(poly + poly[:1], step)[:-1]]; x, y = A(poly).T; V, _, F, *_ = delaunay_2d_cdt(B + [Vector((i, j)) for i in np.arange(x.min(), x.max(), step) for j in np.arange(y.min(), y.max(), step)], [], [list(range(len(B)))], 1, 1e-4); H = [S.hit(p) for p in V]; F = [f for f in F if all(H[i] for i in f)]; k = len(s.P)
        s.P += [h[0] + h[1] * off if h else A([0, 0, 0]) for h in H]; s.W += [h[2] if h else {'head': 1.} for h in H]; s.F += [[i + k for i in f] for f in F]; s.M += [mat] * len(F)
    def build(s, coll):
        used = sorted({i for f in s.F for i in f}); re = {i: k for k, i in enumerate(used)}; return make(s.name, [s.P[i] for i in used], [[re[i] for i in f] for f in s.F], [s.W[i] for i in used], s.mats, coll, s.M, line=0)


bpy.context.view_layer.update(); Lw, Lb = art.W, art.B
def pen(name, mat, coll, *jobs):
    p = Pen(name, [mat])
    for S, L, face in jobs: [p.stroke(S, q, a, t, face=face, off=.0022 + .002 * (face > .5)) for q, a, t in L]
    return p.build(coll)
sc, sl, sb, st, sh = Surf('Coat'), Surf('Coat_Sleeve_L'), Surf('Body', 'Top_Collar'), Surf('Trousers'), Surf('Hair_Cap', 'Hair_Sides', 'Hair_Back')
pen('Ink_Coat', 'Edge_Line', 'Coat', (sc, Lw['coat'], .35), (sl, Lw['sleeve'], 2.5), (sc, Lw['back'], .8), (sc, Lw['lapel_far'], .8)); pen('Ink_Top', 'Edge_Line', 'Clothes', (sb, Lw['top'], .35)); pen('Ink_Hair', 'Edge_Line', 'Hair', (sh, Lw['hair'], .35), (sh, Lw['hair_back'], 1.5))
pen('Ink_Trousers', 'Lines', 'Clothes', (st, Lb['trouL'], .35), (st, Lb['trouR'], .8)); pen('Ink_Sash', 'Lines', 'Clothes', (Surf('Sash'), Lb['sash'], .35), (Surf('Sash_Knot'), Lb['knot'], .35), (Surf('Sash_Tail_L'), Lb['tailL'], .35), (Surf('Sash_Tail_R'), Lb['tailR'], .35)); pen('Ink_Curtain', 'Lines', 'Hair', (Surf('Hair_Curtain'), Lb['curtain'], .35))
sB = Surf('Body'); p = Pen('Ink_Arm', ['Lines', 'Skin']); [p.fill(sB, q, 1, .0022) for q in art.TIPS]; [p.stroke(sB, q, a, t, 0, .0030) for k in ('arm', 'wrap', 'finger') for q, a, t in Lb[k]]; [p.stroke(sB, q, a, t, 0, .0030, face=2.5) for q, a, t in art.FIST]; p.build('Clothes')
fs = Surf('Body', 'Face_Lids'); p = Pen('Collar_Fill', ['Black']); p.fill(sB, art.COLLAR, 0, .006, 4); p.build('Clothes'); p = Pen('Ink_Hair_Lining', ['Coral']); [p.stroke(Surf('Body', 'Hair_Cap', 'Hair_Sides', 'Hair_Back'), q, a, t, 0) for q, a, t in art.BEHIND_EAR]; p.build('Hair')
p = Pen('Face', ['Eye_White', 'Iris', 'Iris_Dark', 'Lines', 'Skin']); es = Surf('Body', 'Hair_Cap', 'Hair_Sides'); p.fill(es, art.EAR, 4, .0100, 2); p.fill(fs, art.CHIN, 4, .0012, 2)
for i, (m, q) in enumerate(art.FACE): p.fill(fs, q, p.mats.index(m), .0010 + .0003 * i, 1.2)
p.fill(fs, art.NECK_SHADE, 3, .0014); [p.stroke(fs, q, a, t, 3, .0034) for q, a, t in Lb['strand']]; [p.stroke(es, q, a, t, 3, .0120) for q, a, t in Lb['ear']]; [p.stroke(fs, q, a, t, 3, .0030, face=1.5) for q, a, t in art.JAW]; p.build('Clothes')

# ---------------------------------------------------------------- 저장과 확인 그림
rig.animation_data.action = act; rig.animation_data.action_slot = act.slots[0]; bpy.context.view_layer.update(); view.setup('#D5DDDB'); cam.camera(2)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args[0]), compress=True)
if len(args) > 1: bpy.context.scene.render.filepath = os.path.abspath(args[1]); bpy.ops.render.render(write_still=True)
print('STAND', len(O))
