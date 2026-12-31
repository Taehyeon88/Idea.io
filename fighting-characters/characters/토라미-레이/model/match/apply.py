"""원화 맞춤. character.py가 부품을 다 만든 뒤에 부른다. 대기 자세로 세워 원화의 윤곽(fit.npz)과 선, 그늘(lines.json)을 모델에 옮긴다.
부품의 'view' 값: side = 싸우는 동작에서만, front = 서 있는 자세에서만, face_side / face_front = 얼굴 그림(카메라 방향으로 고른다)"""
import bpy, json, math, sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[3]; sys.path[:0] = [str(ROOT / 'tools/fight-anim'), str(ROOT / '.claude/skills/character-3d-model/scripts')]
import drape, dress, stance, swing
from rigkit import Clip
T = json.loads((HERE / 'keypose.json').read_text(encoding='utf-8')); O = bpy.data.objects; A = np.array; NV, NU, COLLAR = 36, 43, 119      # 코트 격자의 줄, 칸, 칼라의 점 수
FRONT = A([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float); FRONT_FRAME = (T['front_meter'], *T['front_origin']); FRAME = (T['meter'], *T['origin'])
JAW = [[700, 298], [782, 364], [787, 367.5], [796, 375], [804, 381.7], [812, 387.2], [821, 391], [835, 393]]; SLEEVE_OUT = .006; OFF = dict(Navy_Shade=.0019, Coral_Shade=.0016, Lines=.0026, Edge_Line=.0024, Eye_White=.0010, Iris=.0016); FACE = ['Body', 'Face_Lids', 'Hair_Cap', 'Hair_Sides', 'Hair_Back']


def side_camera():
    e = math.radians(T['elevation']); d = A([-math.cos(e), 0, math.sin(e)]); r = A([0, -1., 0]); return np.stack([r, np.cross(d, r), d], 1)


def co(o): c = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', c); return c.reshape(-1, 3)
def put(o, c): o.data.vertices.foreach_set('co', np.asarray(c, float).ravel()); o.data.update()


def only_rig(o):
    """점의 순서를 지킨 채 뼈만 적용한 위치"""
    keep = [(m, m.show_viewport) for m in o.modifiers]
    for m in o.modifiers: m.show_viewport = m.type == 'ARMATURE'
    bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); v = A([x.co for x in me.vertices]); e.to_mesh_clear()
    for m, s in keep: m.show_viewport = s
    return v


def moves():
    r = O['Rig']; return {b.name: A(r.pose.bones[b.name].matrix @ b.matrix_local.inverted()) for b in r.data.bones}


def skin3(o, B):
    """점마다 뼈가 돌린 양(3x3). 자세에서 잰 이동을 기본 모양으로 되돌릴 때 쓴다"""
    gn = [g.name for g in o.vertex_groups]; X = np.zeros((len(o.data.vertices), 3, 3))
    for q in o.data.vertices:
        w = [(gn[g.group], g.weight) for g in q.groups if gn[g.group] in B]; t = sum(a for _, a in w) or 1
        for b, a in w: X[q.index] += B[b][:3, :3] * a / t
    return X


def pose():
    c = Clip(O['Rig'], 'KP_Idle'); stance.feet(c, 1); stance.idle(c, 1); c.gaze([1], stance.YAW, stance.BOW, stance.NECK); swing.settle(O['Rig'], c.act); bpy.context.scene.frame_set(1); bpy.context.view_layer.update(); return c.act


def dump(path):
    """fit.py가 읽을 자료"""
    pose(); B = moves(); out = dict(cam=side_camera(), frame=A(FRAME), headM=B['head'])
    for n in ('Trousers', 'Coat', 'Coat_Sleeves', 'Body'): o = O[n]; out[n + '/v'] = only_rig(o); out[n + '/r'] = co(o); out[n + '/m'] = skin3(o, B); out[n + '/f'] = A([[*p.vertices] + [-1] * (4 - len(p.vertices)) for p in o.data.polygons if len(p.vertices) <= 4])
    b = O['Body']; gn = [g.name for g in b.vertex_groups]; out['arm'], out['hand'] = np.zeros((2, len(b.data.vertices)))
    for q in b.data.vertices:
        for g in q.groups:
            if dress.isarm(gn[g.group]): out['arm'][q.index] += g.weight; out['hand'][q.index] += g.weight * (gn[g.group][:-2] not in ('upper_arm', 'elbow', 'forearm'))
    p = O['Rig'].pose.bones; out['bones_near'], out['bones_far'] = [A([p[n + s].head for n in ('upper_arm', 'forearm', 'hand')]) for s in ('.R', '.L')]; np.savez(path, **out)


class HeadWarp:
    """옆면에서 머리와 얼굴 윤곽을 원화로 휜다. keypose.json의 head(전체 비율), profile(코, 입, 턱의 각): [모델 픽셀, 원화 픽셀]"""
    def __init__(s, cam, M, key='head', soft=2e-4):
        r, u, d = cam.T; iM = np.linalg.inv(M); c = M[:3, :3] @ A([0, -.05, 1.62]) + M[:3, 3]
        def rest(q): p = r * ((q[0] - FRAME[1]) * FRAME[0]) + u * ((FRAME[2] - q[1]) * FRAME[0]); return (iM[:3, :3] @ (p + d * (c @ d)) + iM[:3, 3])[1:]
        s.a = A([rest(a) for a, _ in T[key]]); b = A([rest(b) for _, b in T[key]]); n = len(s.a); Q = np.c_[np.ones(n), s.a]
        s.w = np.linalg.solve(np.block([[s.phi(s.a) + np.eye(n) * soft, Q], [Q.T, np.zeros((3, 3))]]), np.r_[b - s.a, np.zeros((3, 2))])

    def phi(s, p): e = ((p[:, None] - s.a[None]) ** 2).sum(2); return np.where(e > 1e-14, e * np.log(np.maximum(e, 1e-14)) * .5, 0)

    def __call__(s, v, k):
        q = v[:, 1:]; d = s.phi(q) @ s.w[:-3] + np.c_[np.ones(len(q)), q] @ s.w[-3:]; f = np.clip((q[:, 1] - 1.36) / .12, 0, 1); o = v.copy(); o[:, 1:] += np.clip(d, -.035, .035) * np.asarray(k)[:, None] * (f * f * (3 - 2 * f))[:, None]; return o


def lids():
    """눈구멍을 매끈하게 덮는다. 눈은 그 위에 그림으로 얹는다"""
    bv, bt, _ = drape.ev(O['Body'], False); t = BVHTree.FromPolygons([tuple(x) for x in bv], [tuple(x) for x in bt]); s = drape.Sheet('Face_Lids'); f = lambda x, z: np.stack([1 + 0 * x, x, z, x * x, x * z, z * z, x ** 3, x * x * z, x * z * z, z ** 3], -1); R = A([.0290, .0185]); m, nq = 9, 40; ang = np.linspace(0, 2 * np.pi, nq, endpoint=False)
    def depth(x, z): h = t.ray_cast(Vector((x, -.6, z)), Vector((0, 1, 0))); return h[0].y if h[0] else None
    for sx in (1, -1):
        c = A([.0345 * sx, 1.6245]); P = A([(*(R * k * [np.cos(q), np.sin(q)]), y) for k in (1.08, 1.2, 1.35) for q in ang for y in [depth(*(c + R * k * [np.cos(q), np.sin(q)]))] if y is not None]); w = np.linalg.lstsq(f(P[:, 0], P[:, 1]), P[:, 2], rcond=None)[0]; V = [A([c[0], w[0], c[1]])]
        for k in range(1, m + 1):
            for q in ang: d = R * 1.22 * k / m * [np.cos(q), np.sin(q)]; y = float((f(d[:1], d[1:]) @ w)[0]); b = depth(*(c + d)); b = y if b is None else b; g = np.clip((k / m * 1.22 - .98) / .2, 0, 1); V.append(A([c[0] + d[0], y * (1 - g) + b * g - .0007 * (1 - g) + .0006 * g, c[1] + d[1]]))
        s.add((V, [[0, 1 + (j + 1) % nq, 1 + j] for j in range(nq)] + [g for k in range(m - 1) for j in range(nq) for g in ([1 + k * nq + j, 1 + k * nq + (j + 1) % nq, 1 + (k + 1) * nq + j], [1 + k * nq + (j + 1) % nq, 1 + (k + 1) * nq + (j + 1) % nq, 1 + (k + 1) * nq + j])], [{'head': 1.}] * len(V)), 'Skin')
    s.build('Clothes'); g = O['Body'].vertex_groups['Outline_Width']
    for v in O['Body'].data.vertices:      # 눈구멍과 콧구멍에는 외곽선을 넣지 않는다
        if v.co.y < -.05 and (((abs(v.co.x) - .0345) / .040) ** 2 + ((v.co.z - 1.6245) / .026) ** 2 < 1 or (abs(v.co.x) < .022 and 1.580 < v.co.z < 1.606)): g.add([v.index], 0., 'REPLACE')


def side_copy(n, shape, drop=()):
    """옆에서 볼 때만 쓰는 모양. 원래 부품은 정면용으로 남는다"""
    o = O[n]; q = o.copy(); q.data = o.data.copy(); q.name = q.data.name = n + '_Side'; put(q, shape); [c.objects.link(q) for c in o.users_collection]; o['view'], q['view'] = 'front', 'side'
    if len(drop):
        import bmesh; b = bmesh.new(); b.from_mesh(q.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.verts[i] for i in drop], context='VERTS'); b.to_mesh(q.data); b.free()
    return q


def sash_side():
    """대기 그림의 띠에는 줄무늬가 없고 접힌 그늘만 있다"""
    o = O['Sash']; q = side_copy('Sash', co(o)); me = q.data; me.materials.append(bpy.data.materials['Coral_Shade']); k = A([p.material_index for p in me.polygons]); k[:] = 0; n = 2 * 13 * 7
    k[len(k) - n:] = np.tile(np.isin(np.arange(7), T['sash_tail_shade']) * (len(me.materials) - 1), 26); me.polygons.foreach_set('material_index', k)


def locks(o, nv=30, nu=33):
    """옆모습용 긴 머리를 끝이 뾰족한 일곱 가닥으로 가른다. 안쪽도 검게 둔다. 산호색은 코트 안감과 같은 색이라 옆에서 비치면 코트가 뚫린 것처럼 보인다.
    split: 가닥 사이가 벌어지기 시작하는 줄, long: 그 아래의 길이, lift: 끝이 등에서 떨어지는 거리(m), late: 굽는 높이를 가닥마다 다르게(m)"""
    cut, split = [5, 9, 13, 18, 22, 27], [17, 19, 16, 20, 17, 19]; long, lift, late = [1., 1.24, 1.08, 1.28, 1.12, 1.22, 1.], [.030, -.004, .045, .012, .036, .0, .026], [.03, -.03, .05, -.02, .04, -.04, .02]
    me = o.data; G = co(o).reshape(nv, nu, 3); H = G.copy(); ends = list(zip([0] + cut, cut + [nu])); row = np.arange(nv); bones = ['head'] + [f'hair_B_{i}' for i in range(1, 5)]; W = np.zeros((nv, nu, 5))
    if len(me.polygons) != (nv - 1) * (nu - 1): raise SystemExit('Hair_Back의 격자가 달라졌다. locks()의 줄과 칸 수를 고친다')
    for k, (a, b) in enumerate(ends):
        s = min(split[i] for i in (k - 1, k) if 0 <= i < len(split)); u = np.clip((row - s) / (nv - 1 - s), 0, 1); mid = G[:, a:b].mean(1, keepdims=True); g = mid + (G[:, a:b] - mid) * (1 - u ** 2.4)[:, None, None]; z = G[s, a:b, 2].mean()
        g[u > 0, :, 2] = z + (g[u > 0, :, 2] - z) * long[k]; g[..., 1] += (lift[k] * u ** 1.5)[:, None]; g[..., 0] += (.012 * np.sin(k * 2.1) * u ** 1.4)[:, None]; H[:, a:b] = g
        t = np.interp(-(G[:, a:b, 2] + late[k] * np.clip((row - 15) / 8, 0, 1)[:, None]), [-1.55, -1.45, -1.31, -1.17, -1.02], range(5)); i = np.minimum(t, 3.999).astype(int)
        for j in range(5): W[:, a:b, j] = np.where(i == j, 1 - (t - i), np.where(i + 1 == j, t - i, 0))
    turn = me.polygons[0].vertices[1] != 1; F = [(i * nu + j, i * nu + j + 1, (i + 1) * nu + j + 1, (i + 1) * nu + j) for i in range(nv - 1) for j in range(nu - 1) if not (j + 1 in cut and i >= split[cut.index(j + 1)])]
    q = bpy.data.meshes.new(me.name); q.from_pydata([tuple(p) for p in H.reshape(-1, 3)], [], [f[::-1] for f in F] if turn else F); [q.materials.append(m) for m in me.materials]
    q.polygons.foreach_set('material_index', [2] * len(F)); q.polygons.foreach_set('use_smooth', [True] * len(F)); o.data = q; bpy.data.meshes.remove(me); q.name = o.name; o.vertex_groups.clear()
    for n, w in zip(bones, W.reshape(-1, 5).T):
        g = o.vertex_groups.new(name=n)
        for i in np.flatnonzero(w > 1e-4): g.add([int(i)], float(w[i]), 'REPLACE')


def hair_over_coat():
    """긴 머리를 옆모습용 코트의 등 위에 얹는다"""
    o = O['Hair_Back']; v, t, _ = drape.ev(O['Coat_Side'], True); tr = BVHTree.FromPolygons([tuple(x) for x in v], [tuple(x) for x in t]); P = only_rig(o); ax = A(O['Rig'].pose.bones['upper_chest'].head); m = np.zeros_like(P)
    for i, p in enumerate(P):
        if p[2] > 1.42: continue
        d = (p - ax) * [1, 1, 0]; L = np.linalg.norm(d); d /= L; h = tr.ray_cast(Vector(A([ax[0], ax[1], p[2]]) + d * .8), Vector(-d))
        if h[0] is not None: m[i] = d * max(0, np.linalg.norm((A(h[0]) - ax)[:2]) + .016 - L) * np.clip((1.42 - p[2]) / .06, 0, 1)
    E = A([(a, b) for f in o.data.polygons for a, b in zip(f.vertices[:], f.vertices[1:] + f.vertices[:1])]); d = m.copy(); k = np.maximum(np.bincount(E.ravel(), minlength=len(d)), 1)[:, None]
    for _ in range(6): s = np.zeros_like(d); np.add.at(s, E[:, 0], d[E[:, 1]]); np.add.at(s, E[:, 1], d[E[:, 0]]); s /= k; d = np.where((np.linalg.norm(s, axis=1) > np.linalg.norm(m, axis=1))[:, None], s, m)
    locks(side_copy('Hair_Back', co(o) + np.linalg.solve(skin3(o, moves()), d[..., None])[..., 0]))


def fill(P, step=14, more=()):
    B = [Vector((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)) for a, b in zip(P, P[1:] + P[:1]) for n in [max(1, int(math.dist(a, b) / step))] for i in range(n)]; x, y = zip(*P)
    V, _, F, *_ = delaunay_2d_cdt(B + [Vector(p) for p in more] + [Vector((i, j)) for i in range(int(min(x)), int(max(x)), step) for j in range(int(min(y)), int(max(y)), step)], [], [list(range(len(B)))], 1, 1e-3); return [tuple(v) for v in V], [list(f) for f in F]


def lit_jaw(cam, M):
    """턱을 깎은 뒤에도 목 그늘(face_light -3)로 남은 턱 끝을 얼굴 쪽 밝기로 되돌린다"""
    b = O['Body']; X = co(b); p = (X @ M[:3, :3].T + M[:3, 3]); x, y = FRAME[1] + p @ cam[:, 0] / FRAME[0], FRAME[2] - p @ cam[:, 1] / FRAME[0]; at = b.data.attributes['face_light'].data
    m = (X[:, 0] < 0) & (X[:, 2] > 1.45) & (x > 700) & (x < 845) & (y < np.interp(x, *A(JAW).T) + 1); t = BVHTree.FromPolygons([tuple(v) for v in X], [tuple(f.vertices) for f in b.data.polygons]); f = [f.vertices for f in b.data.polygons]
    for i in np.flatnonzero(m):
        q = Vector(X[i] * [-1, 1, 1]); near = [j for j in f[t.find_nearest(q)[2]] if (b.data.vertices[j].co - q).length < .006]
        for j in [i, *near]:
            if at[j].value < 0: at[j].value = .6


def curtain(cam, L):
    """얼굴 너머로 떨어지는 반대편 머리. 원화처럼 얼굴 뒤에서 시작해 가슴 앞으로 나온다. 정확히 옆에서 볼 때만 맞다"""
    r, u, d = cam.T; B = moves(); hd = float((B['head'][:3, :3] @ A([0, 0, 1.62]) + B['head'][:3, 3]) @ d); s = drape.Sheet('Hair_Curtain')
    def lay(V, F, mat, o):
        P, W = [], []
        for x, y in V:
            t = -.045 + .11 * ease((y - np.interp(x, *A(JAW).T) - 3) / (4 + 56 * np.clip((x - 838) / 14, 0, 1))) + .04 * ease((y - 390) / 32); p = r * ((x - FRAME[1]) * FRAME[0]) + u * ((FRAME[2] - y) * FRAME[0]) + d * (hd + t + o); q = 1 - np.clip((y - 330) / 110, 0, 1); M = B['head'] * q + B['upper_chest'] * (1 - q); P.append(np.linalg.inv(M[:3, :3]) @ (p - M[:3, 3])); W.append({'head': q, 'upper_chest': 1 - q})
        s.add((P, [f if turn(V, f) else f[::-1] for f in F], W), mat)
    ease = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1)); turn = lambda V, f: (V[f[1]][0] - V[f[0]][0]) * (V[f[2]][1] - V[f[0]][1]) < (V[f[1]][1] - V[f[0]][1]) * (V[f[2]][0] - V[f[0]][0])      # 앞면이 보는 쪽을 향하게
    edge = [(x, float(np.interp(x, *A(JAW).T)) + k) for x in range(776, 842, 3) for k in (3, 7)]      # 턱선 바로 아래에서 앞으로 나온다
    lay(*fill(T['curtain']['lining'], 5, edge), 'Coral', 0); lay(*fill(T['curtain']['hair'], 5), 'Hair', .004)
    for mat, _, (V, F) in L['Curtain']: lay(V, F, mat, .008)
    q = s.build('Hair', 'profile').data; sun = next(n for n in bpy.data.node_groups['Toon_Light'].nodes if n.name == 'Light_Direction').inputs[1].default_value; q.normals_split_custom_set_from_vertices([Vector(sun[:3]).normalized()] * len(q.vertices))      # 납작한 그림이라 그늘을 받지 않는다


def trousers_front(L):
    """정면 그림의 바지 선과 그늘. 다리 폭이 다르므로 줄마다 다리의 양 끝에 맞춘다"""
    import view; view.pose('01_Stance_Front'); FT = T['trousers_front']; s = drape.Skin(['Trousers'], FRONT, FRONT_FRAME); m_, x0, y0 = FRONT_FRAME; q = np.stack([x0 + s.v[:, 0] / m_, y0 - s.v[:, 2] / m_], 1); sh = drape.Sheet('Ink_Trousers_Front'); at = lambda c, y: float(np.interp(y, [p[1] for p in c], [p[0] for p in c]))
    def warp(p):
        x, y = p; R = x < x0; k = FT['R' if R else 'L']; m = (np.abs(q[:, 1] - y) < 9) & ((q[:, 0] < x0) == R); a, b = at(k['outer'], y), at(k['inner'], y)
        if not m.any(): return p
        lo, hi = q[m, 0].min(), q[m, 0].max(); a1, b1 = (lo, hi) if R else (hi, lo); return a1 + (b1 - a1) * np.clip((x - a) / (b - a + 1e-6), .035, .965), y      # 옆선에 닿으면 그늘 끝이 톱니처럼 갈라진다
    for mat, _, (V, F) in L['Trousers_Front']: sh.add(s.drape([warp(p) for p in V], F, OFF[mat]), mat)
    sh.build('Clothes', 'front')


def match():
    fit = np.load(HERE / 'fit.npz'); L = json.loads((HERE / 'lines.json').read_text(encoding='utf-8')); cam = side_camera(); rig = O['Rig']
    for n in ('Trousers', 'Body', 'Coat', 'Coat_Sleeves'):
        if int(fit['n_' + n]) != len(O[n].data.vertices): raise SystemExit(f'{n}의 점 수가 달라졌다. match/run.py로 다시 맞춘다')
    act = pose(); head = moves()['head']; rig.animation_data.action = None
    for p in rig.pose.bones: p.matrix_basis.identity()
    for n in ('Trousers', 'Body'): put(O[n], co(O[n]) + fit[n])
    side_copy('Coat', co(O['Coat']) + fit['Coat'], range(NV * NU + COLLAR, len(O['Coat'].data.vertices))); q = co(O['Coat_Sleeves']) + fit['Coat_Sleeves']; q[:, 0] += np.sign(co(O['Coat_Sleeves'])[:, 0]) * SLEEVE_OUT * np.clip((q[:, 2] - 1.0) / .2, 0, 1); side_copy('Coat_Sleeves', q)      # 코트와 같은 깊이면 움직일 때 코트가 소매의 흰 선을 덮는다
    for n in ('Trouser_Lines', 'Arm_Lines', 'Eye.L', 'Eye.R', 'Face_Lines', 'Hair_Bangs'): bpy.data.objects.remove(O[n])
    dress.toon('Skin', dress.COL['skin']); dress.toon('Navy_Shade', '#1C2542'); dress.toon('Coral_Shade', '#863B42'); sash_side()
    W = [HeadWarp(cam, head)] + [HeadWarp(cam, head, 'profile', 2e-6)] * ('profile' in T)
    for o in O:
        if o.type != 'MESH' or o.parent != rig: continue
        hs = {g.index for g in o.vertex_groups if g.name in ('head', 'neck') or g.name.startswith('hair_')}
        if hs:
            k = [sum(g.weight for g in v.groups if g.group in hs) for v in o.data.vertices]
            for w in W: put(o, w(co(o), k))
    lit_jaw(cam, head); lids()
    for n in ('Hair_Front', 'Hair_Front_Line', 'Hair_Lines', 'Hair_Shine', 'Coat_Lines'): O[n]['view'] = 'face_front' if n in ('Hair_Front', 'Hair_Front_Line', 'Hair_Shine') else 'front'
    s = drape.Skin(FACE, FRONT, FRONT_FRAME, posed=False); sh = drape.Sheet('Face_Front')
    for mat, _, (V, F) in L['Face_Front']: sh.add(s.drape([(x, y - 13 if y > 150 and 395 < x < 440 else y) for x, y in V], F, OFF[mat]), mat)      # 정면 그림은 고개를 숙여 코가 낮다
    sh.W = [{'head': 1.}] * len(sh.A); sh.build('Clothes', 'face_front'); trousers_front(L)
    swing.use(rig, act); bpy.context.scene.frame_set(1); bpy.context.view_layer.update(); hair_over_coat()
    s = drape.Skin(FACE, cam, FRAME); sh = drape.Sheet('Face_Side')
    for mat, _, (V, F) in L['Face_Side']: sh.add(s.drape(V, F, OFF[mat]), mat)
    sh.W = [{'head': 1.}] * len(sh.A); sh.build('Clothes', 'face_side')
    for name, names, keys, coll, vw in (('Ink_Trousers', ['Trousers'], ['Trousers'], 'Clothes', 'side'), ('Ink_Sash', ['Sash_Side'], ['Sash'], 'Clothes', 'side'), ('Ink_Coat', ['Coat_Side', 'Coat_Sleeves_Side'], ['Coat'], 'Coat', 'side'), ('Ink_Arms', ['Body'], ['Body', 'Fists'], 'Clothes', None)):
        s = drape.Skin(names, cam, FRAME); sh = drape.Sheet(name)
        for key in keys:
            for mat, kind, (V, F) in L[key]:
                off = .0034 if key == 'Fists' else OFF[mat]; g = s.drape(V, F, off); sh.add(g, mat)
                if key not in ('Coat', 'Sash') and g[0] and not kind.endswith('1'): sh.add(s.mirror(*g, off), mat)      # 반대쪽 팔다리에도 같은 그림을 둔다
        q = sh.build(coll, vw)
        if name == 'Ink_Arms': q.modifiers['Rig'].use_deform_preserve_volume = False      # 몸과 같은 방식으로 굽힌다
    curtain(cam, L); bpy.data.materials['Navy'].node_tree.nodes['Group'].inputs[0].default_value = -.75      # 바지의 그늘은 이제 그려 넣은 것만 쓴다
    rig.animation_data.action = None; bpy.data.actions.remove(act)
    for p in rig.pose.bones: p.matrix_basis.identity()
    drape.show('front'); print('matched', len(bpy.data.objects))
