"""서 있는 옆모습(design-left-v8, 뒤집으면 오른쪽을 보는 그림)에 맞춘 모델을 만든다
blender -b --factory-startup ../torami-rei.blend -P build.py -- <저장할 .blend> [확인 그림.png]
옷은 화면에서 잰 윤곽과 깊이로 그 자세에서 바로 만들고, 뼈의 움직임을 거꾸로 풀어 기본 자세로 돌려놓는다. 그래서 다른 동작에도 쓸 수 있다"""
import bpy, json, math, os, sys, types
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
sys.dont_write_bytecode = True; HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(ROOT / '.claude/skills/character-3d-model/scripts'), str(ROOT / '.claude/skills/dummy-3d-model/scripts')]
LIN = lambda h: tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))) + (1,)
sys.modules['dress'] = types.SimpleNamespace(lin=LIN)      # view.py는 색 변환만 쓴다
import art, cam, drape, swing, view
args = sys.argv[sys.argv.index('--') + 1:]; O = bpy.data.objects; rig = O['Rig']; A = lambda p: np.asarray(p, float)

# ---------------------------------------------------------------- 정리와 자세
KEEP = {'Body', 'Hair_Cap', 'Hair_Sides', 'Hair_Back', 'Top_Collar', 'Face_Lids', 'Trousers', 'Shoes', 'Earring', 'Cigarette'}
for o in list(O):
    if o.type == 'MESH' and o.parent == rig and o.name not in KEEP: O.remove(o)
for n in KEEP:
    if 'view' in O[n]: del O[n]['view']
    O[n].hide_render = O[n].hide_viewport = False
    for m in O[n].modifiers:
        if m.type == 'ARMATURE': m.use_deform_preserve_volume = False      # 거꾸로 풀 수 있는 방식으로 통일한다
rig.animation_data.action = None
for b in rig.pose.bones:
    b.rotation_mode = 'QUATERNION'
    for c in b.constraints: c.mute = True
cam.pose(); act = bpy.data.actions.new('07_Stand_Side'); act.use_fake_user = True; rig.animation_data.action = act
for b in rig.pose.bones: b.keyframe_insert('location', frame=1); b.keyframe_insert('rotation_quaternion', frame=1)
swing.settle(rig, act); bpy.context.view_layer.update()
BN = [b.name for b in rig.data.bones]; BM = np.array([rig.pose.bones[n].matrix @ rig.data.bones[n].matrix_local.inverted() for n in BN]); BI = {n: i for i, n in enumerate(BN)}


# ---------------------------------------------------------------- 뼈의 움직임을 적용하고 푸는 도구
def norm4(w): w = dict(sorted(((k, x) for k, x in w.items() if x > .003 and k in BI), key=lambda q: -q[1])[:4]); s = sum(w.values()) or 1; return {k: x / s for k, x in w.items()}
def blend(w): return sum(BM[BI[k]] * x for k, x in w.items())
def unpose(P, W): return A([(np.linalg.inv(blend(w)) @ [*p, 1])[:3] for p, w in zip(P, W)])
def weights(o): gn = [g.name for g in o.vertex_groups]; return [norm4({gn[g.group]: g.weight for g in v.groups}) for v in o.data.vertices]
def co(o): c = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', c); return c.reshape(-1, 3)
def put(o, c): o.data.vertices.foreach_set('co', A(c).ravel()); o.data.update()
def posed(o, w): return A([(blend(x) @ [*p, 1])[:3] for p, x in zip(co(o), w)])
def cat(P, n):
    """점들을 지나는 매끈한 곡선"""
    P = A(P); P = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]]); k = len(P) - 3; out = []
    for u in np.linspace(0, k, n): i = min(int(u), k - 1); t = u - i; a, b, c, d = P[i:i + 4]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return A(out)
def dense(P, step=2.): P = A(P); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s = np.linspace(0, L[-1], max(3, int(L[-1] / step))); return np.stack([np.interp(s, L, P[:, i]) for i in range(P.shape[1])], 1)
def grid(nv, nu, close=False): r = range(nu if close else nu - 1); return [[i * nu + j, i * nu + (j + 1) % nu, (i + 1) * nu + (j + 1) % nu, (i + 1) * nu + j] for i in range(nv - 1) for j in r]
def tree(P): from mathutils import kdtree; t = kdtree.KDTree(len(P)); [t.insert(p, i) for i, p in enumerate(P)]; t.balance(); return t


def toon(name, light, shade=None, threshold=-.12):
    m = bpy.data.materials.get(name)
    if not m: m = bpy.data.materials['Black'].copy(); m.name = name
    n = m.node_tree.nodes; mx = next(x for x in n if x.type == 'MIX'); a, b = [s for s in mx.inputs if s.type == 'RGBA']; a.default_value, b.default_value = LIN(shade or light), LIN(light); next(x for x in n if x.type == 'GROUP').inputs[0].default_value = threshold; m.diffuse_color = LIN(light); return m


def make(name, P, F, W, mats, coll, M=None, sub=0, solid=0, inner=0, line=.0030, offset=-1., smooth=True):
    """이 자세에서 만든 점들을 기본 자세로 돌려 부품으로 만든다"""
    W = [norm4(w) for w in W]; me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in unpose(P, W)], [], F)
    if M is not None: me.polygons.foreach_set('material_index', M)
    me.polygons.foreach_set('use_smooth', [smooth] * len(F))
    for m in mats: me.materials.append(bpy.data.materials[m])
    o = bpy.data.objects.new(name, me); (bpy.data.collections.get(coll) or O['Body'].users_collection[0]).objects.link(o); o.parent = rig
    for i, w in enumerate(W):
        for k, x in w.items(): (o.vertex_groups.get(k) or o.vertex_groups.new(name=k)).add([i], x, 'REPLACE')
    m = o.modifiers.new('Rig', 'ARMATURE'); m.object = rig
    if sub: m = o.modifiers.new('Subdivision', 'SUBSURF'); m.levels = m.render_levels = sub
    if solid: m = o.modifiers.new('Cloth', 'SOLIDIFY'); m.thickness = solid; m.offset = offset; m.material_offset = inner; m.material_offset_rim = 0
    if line: hull(o, line)
    return o


def hull(o, t):
    o.data.materials.append(bpy.data.materials['Outline']); m = o.modifiers.new('Outline', 'SOLIDIFY'); m.thickness = t; m.offset = 1; m.use_flip_normals = True; m.use_rim = False; m.material_offset = len(o.data.materials); m.use_quality_normals = True


# ---------------------------------------------------------------- 윤곽 맞추기
def fit(P, F, targets, fix=(), extra=(), lam=6., steps=8, reach=60, sel=None):
    """화면에서 본 윤곽의 점을 원화의 윤곽으로 끌고, 나머지는 메시를 따라 매끈하게 따라온다. targets: [(선, 바깥 방향)]"""
    P = P.copy(); F = [list(f) for f in F]; used = np.unique([i for f in F for i in f]) if sel is None else np.array(sorted(sel)); re = -np.ones(len(P), int); re[used] = range(len(used)); F = [f for f in F if all(re[i] >= 0 for i in f)]
    E = np.array(sorted({tuple(sorted(e)) for f in F for e in zip(f, f[1:] + f[:1])})); e = re[E]; n = len(used); w = 1 / np.maximum(np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1), .004); Ad = np.zeros((n, n)); np.add.at(Ad, (e[:, 0], e[:, 1]), w); np.add.at(Ad, (e[:, 1], e[:, 0]), w); L = np.eye(n) - Ad / (Ad.sum(1)[:, None] + 1e-9); LL = lam * L.T @ L + 1e-3 * np.eye(n)
    T = [(dense(c), A(d) / np.linalg.norm(d)) for c, d in targets]; tri = [(f[0], f[i], f[i + 1]) for f in F for i in range(1, len(f) - 1)]; tri = np.array(tri); fx = [re[i] for i in fix if re[i] >= 0]
    for _ in range(steps):
        q = cam.project(P); a, b, c = q[tri[:, 0]], q[tri[:, 1]], q[tri[:, 2]]; s = np.sign(np.cross(b - a, c - a)); side = {}
        for t, k in zip(tri, s):
            for i, j in ((0, 1), (1, 2), (2, 0)): side.setdefault(tuple(sorted((t[i], t[j]))), []).append(k)
        rim = {v for ed, k in side.items() if len(k) == 1 or k[0] != k[-1] for v in ed}; N = np.zeros((len(P), 3)); fn = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]])
        for i in range(3): np.add.at(N, tri[:, i], fn)
        n2 = np.stack([N @ cam.RIGHT, -(N @ cam.UP)], 1); n2 /= np.linalg.norm(n2, axis=1)[:, None] + 1e-12; D = np.zeros(n); Bv = np.zeros((n, 2))
        for c, out in T:
            for i in rim:
                if n2[i] @ out < .25: continue
                d = np.linalg.norm(c - q[i], axis=1); j = d.argmin()
                if d[j] < reach and 0 < j < len(c) - 1: D[re[i]] += 1; Bv[re[i]] += c[j] - q[i]
        for i, t, k in extra(q) if callable(extra) else extra: D[re[i]] += k; Bv[re[i]] += k * (A(t) - q[i])
        D[fx] += 60; d = np.linalg.solve(LL + np.diag(D), Bv); P[used] += cam.shift(P[used], d) * .75
    return P


class Warp:
    """대응점 여러 개로 화면을 부드럽게 휜다"""
    def __init__(s, pairs, stiff=1.):
        s.a = A([p for p, _ in pairs]) / 100; b = A([q for _, q in pairs]) / 100; n = len(s.a); Q = np.c_[np.ones(n), s.a]; s.w = np.linalg.solve(np.block([[s.f(s.a) + np.eye(n) * 1e-3 * stiff, Q], [Q.T, np.zeros((3, 3))]]), np.r_[b - s.a, np.zeros((3, 2))])
    def f(s, p): e = ((p[:, None] - s.a[None]) ** 2).sum(2); return np.where(e > 1e-14, e * np.log(np.maximum(e, 1e-14)) * .5, 0)
    def __call__(s, q): q = A(q) / 100; return (s.f(q) @ s.w[:-3] + np.c_[np.ones(len(q)), q] @ s.w[-3:]) * 100


exec(compile((HERE / 'parts.py').read_text(encoding='utf-8'), str(HERE / 'parts.py'), 'exec'))
