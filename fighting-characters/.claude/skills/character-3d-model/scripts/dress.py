"""Blender: turn a finished dummy into a character model. separate parts for hair, clothes and props, two-tone cel
shading, outlines and swing bones. Costume coordinates are written for the REFERENCE body (178 cm) and `fit` moves them
onto the current one; head parts use `headfit`. +X her left, -Y forward, +Z up"""
import bpy, bmesh, math, os, sys, json
import numpy as np
from mathutils import Vector, kdtree
from mathutils.bvhtree import BVHTree

S1 = np.load('s1.npz', allow_pickle=True); S2 = np.load('s2.npz'); SPEC = json.load(open('spec.json', encoding='utf-8'))
NAMES = [str(n) for n in S1['names']]; W, V, VC = S2['W'], S2['v'], S2['vc']; COL = SPEC['colors']
ix = {n: i for i, n in enumerate(NAMES)}; isarm = lambda n: n[:-2] in ('upper_arm', 'forearm', 'elbow', 'hand') or n.split('_')[0] in ('index', 'middle', 'ring', 'pinky', 'thumb')
AW = sum(W[:, i] for i, n in enumerate(NAMES) if isarm(n)); LIGHT = (-.42, -.62, .66)
A = lambda p: np.asarray(p, float)


# ---------------------------------------------------------------- fitting and weights
def tree(pts, sel=None):
    idx = np.arange(len(pts)) if sel is None else np.where(sel)[0]; t = kdtree.KDTree(len(idx))
    for i in idx: t.insert(pts[i], int(i))
    t.balance(); return t


TC = tree(VC, AW < .3)


def fit(P, k=24):
    """reference-body coordinates -> this body"""
    out = []
    for p in A(P).reshape(-1, 3):
        r = TC.find_n(p, k); w = np.array([1 / (d + .02) for _, _, d in r]); i = [j for _, j, _ in r]; out.append(p + (w[:, None] * (V[i] - VC[i])).sum(0) / w.sum())
    return np.array(out)


def headfit(P): return (A(P) - S2['headc_pivot']) * float(S2['head_k']) + S2['head_pivot']


def near(P, sel=None, k=8):
    """skin weights from the closest body vertices, as {bone: array}"""
    t = tree(V, sel); out = np.zeros((len(P), len(NAMES)))
    for n, p in enumerate(P):
        for _, i, d in t.find_n(p, k): out[n] += W[i] / (d + .01)
    out /= out.sum(1, keepdims=True); return {n: out[:, i] for i, n in enumerate(NAMES) if out[:, i].max() > .01}


def chain(P, bones, axis=2):
    """blend along a bone chain by height: bones = [(name, z where it is centred)] from top to bottom"""
    z = A(P)[:, axis]; c = [b for _, b in bones]; out = {}
    for i, (n, _) in enumerate(bones):
        out[n] = np.interp(z, c[::-1], np.eye(len(c))[i][::-1])
    return out


def mix(a, b, t):
    """a where t = 0, b where t = 1"""
    n = len(t); z = np.zeros(n); return {k: a.get(k, z) * (1 - t) + b.get(k, z) * t for k in {*a, *b}}


# ---------------------------------------------------------------- materials
def lin(h): c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)


def lightgroup():
    g = bpy.data.node_groups.get('Toon_Light')
    if g: return g
    g = bpy.data.node_groups.new('Toon_Light', 'ShaderNodeTree'); g.interface.new_socket('Lit', in_out='OUTPUT', socket_type='NodeSocketFloat')
    s = g.interface.new_socket('Threshold', in_out='INPUT', socket_type='NodeSocketFloat'); s.default_value = 0.
    n, l = g.nodes, g.links; geo = n.new('ShaderNodeNewGeometry'); d = n.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; d.name = 'Light_Direction'
    v = Vector(LIGHT).normalized(); d.inputs[1].default_value = v; m = n.new('ShaderNodeMath'); m.operation = 'GREATER_THAN'; i, o = n.new('NodeGroupInput'), n.new('NodeGroupOutput')
    l.new(geo.outputs['Normal'], d.inputs[0]); l.new(d.outputs['Value'], m.inputs[0]); l.new(i.outputs[0], m.inputs[1]); l.new(m.outputs[0], o.inputs[0]); return g


def toon(name, light, shade=None, threshold=-.12, tex=None, texshade=None):
    """exact palette colours: `light` above the threshold, `shade` below. independent of scene lamps"""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; m.diffuse_color = lin(light); t = m.node_tree; t.nodes.clear(); n, l = t.nodes, t.links
    out, em = n.new('ShaderNodeOutputMaterial'), n.new('ShaderNodeEmission'); l.new(em.outputs[0], out.inputs[0]); mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    a, b = [s for s in mx.inputs if s.type == 'RGBA']; a.default_value, b.default_value = lin(shade or light), lin(light); g = n.new('ShaderNodeGroup'); g.node_tree = lightgroup(); g.inputs[0].default_value = threshold
    l.new(g.outputs[0], mx.inputs[0]); l.new([s for s in mx.outputs if s.type == 'RGBA'][0], em.inputs[0])
    for im, s in ((texshade, a), (tex, b)):
        if im: q = n.new('ShaderNodeTexImage'); q.image = im; l.new(q.outputs[0], s); n.active = q
    return m


# ---------------------------------------------------------------- mesh building
class Part:
    """collects geometry for one object"""
    def __init__(s): s.v, s.f, s.m = [], [], []

    def add(s, v, f, m=0): o = len(s.v); s.v += [A(p) for p in v]; s.f += [[i + o for i in q] for q in f]; s.m += list(m) if isinstance(m, (list, np.ndarray)) else [m] * len(f); return s

    def mirror(s): n = len(s.v); s.v += [p * [-1, 1, 1] for p in s.v[:n]]; s.f += [[i + n for i in q[::-1]] for q in s.f[:]]; s.m += s.m[:]; return s

    def P(s): return np.array(s.v)


def cat(P, n):
    """Catmull-Rom through control points, n samples, along the first axis"""
    P = A(P); P = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]]); k = len(P) - 3; out = []
    for u in np.linspace(0, k, n):
        i = min(int(u), k - 1); t = u - i; a, b, c, d = P[i:i + 4]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


def surface(ctrl, nu, nv, both=False):
    """smooth sheet through a grid of control points ctrl[v][u]. both: u runs from the body's centre line, mirror it"""
    G = A(ctrl)
    if both: G = np.concatenate([(G * [-1, 1, 1])[:, :0:-1], G], 1); nu = nu * 2 - 1
    G = cat(G, nv); G = cat(G.transpose(1, 0, 2), nu).transpose(1, 0, 2); return G


def gridfaces(nv, nu, close=False):
    r = range(nu if close else nu - 1); return [[i * nu + j, i * nu + (j + 1) % nu, (i + 1) * nu + (j + 1) % nu, (i + 1) * nu + j] for i in range(nv - 1) for j in r]


def strip(path, normal, width, lines=0, line=.0016):
    """flat band along a path. returns verts, faces, material flags (1 = drawn line)"""
    p = A(path); n = A(normal) if A(normal).ndim == 2 else np.tile(A(normal), (len(p), 1)); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; s = np.cross(t, n); s /= np.linalg.norm(s, axis=1)[:, None]
    w = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(np.atleast_1d(width))), np.atleast_1d(width)); e = [-1.]
    fl = []
    for i in range(lines): c = -1 + 2 * (i + 1) / (lines + 1); d = line / w.mean() / 2; e += [c - d, c + d]; fl += [0, 1]
    e.append(1.); fl.append(0); G = p[:, None] + s[:, None] * (w[:, None] * np.array(e))[..., None]; return G.reshape(-1, 3), gridfaces(len(p), len(e)), fl * (len(p) - 1)


def tube(path, radii, n=8, flat=1., normal=(0, -1, 0)):
    """closed round or flattened tube. radii per sample"""
    p = A(path); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; r = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(radii)), radii); vs = []
    for i in range(len(p)):
        a = np.cross(t[i], A(normal)); a /= np.linalg.norm(a); b = np.cross(a, t[i]); vs += [p[i] + r[i] * (a * math.cos(q) + b * math.sin(q) * flat) for q in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    return vs, gridfaces(len(p), n, True) + [list(range(n))[::-1], [len(vs) - n + j for j in range(n)]]


class Model:
    def __init__(s, line=.0030):
        s.rig = bpy.data.objects['Rig']; s.body = bpy.data.objects['Body']; s.line = line; s.parts = []; s.root = bpy.data.collections[SPEC['name']]
        s.ink = toon('Outline', COL['lines']); s.ink.use_backface_culling = True; s.white = toon('Edge_Line', '#D9DBE0')

    def group(s, name):
        c = bpy.data.collections.get(name)
        if not c: c = bpy.data.collections.new(name); s.root.children.link(c)
        return c

    def outline(s, o, t=None, group=None):
        """inverted hull: a slightly larger black copy seen only from behind"""
        o.data.materials.append(s.ink); m = o.modifiers.new('Outline', 'SOLIDIFY'); m.thickness = t or s.line; m.offset = 1; m.use_flip_normals = True; m.use_rim = False; m.material_offset = len(o.data.materials)
        m.use_quality_normals = True
        if group: m.vertex_group = group; m.thickness_vertex_group = 0

    def make(s, name, part, mats, weights, coll, sub=1, solid=0, inner=None, outline=True, smooth=True, line=None, offset=-1.):
        """weights: bone name (rigid) or {bone: array}. solid: cloth thickness, inner: index of the lining material"""
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in part.v], [], part.f); me.polygons.foreach_set('material_index', part.m); me.polygons.foreach_set('use_smooth', [smooth] * len(part.f))
        for m in mats: me.materials.append(m)
        me.validate(); o = bpy.data.objects.new(name, me); s.group(coll).objects.link(o); n = len(part.v)
        if isinstance(weights, str): weights = {weights: np.ones(n)}
        K = list(weights); X = np.array([weights[k] for k in K]).T
        if len(K) > 4: X = np.maximum(X - np.sort(X, 1)[:, -5][:, None], 0)
        X /= X.sum(1, keepdims=True)
        for i, k in enumerate(K):
            if X[:, i].max() < .005: continue
            g = o.vertex_groups.new(name=k)
            for j in np.where(X[:, i] > .004)[0]: g.add([int(j)], float(X[j, i]), 'REPLACE')
        o.parent = s.rig; m = o.modifiers.new('Rig', 'ARMATURE'); m.object = s.rig; m.use_deform_preserve_volume = len(K) > 1
        if sub: m = o.modifiers.new('Subdivision', 'SUBSURF'); m.levels = m.render_levels = sub
        if solid: m = o.modifiers.new('Cloth', 'SOLIDIFY'); m.thickness = solid; m.offset = offset; m.material_offset = inner or 0; m.material_offset_rim = 0
        if outline: s.outline(o, line)
        s.parts.append(o); return o

    def bones(s, chains):
        """swing bones: {prefix: (parent, [points])}. bone i runs from point i to i + 1"""
        bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = s.rig; s.rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); eb = s.rig.data.edit_bones; new = []
        for n, (par, pts) in chains.items():
            p = eb[par]
            for i in range(len(pts) - 1):
                e = eb.new(f'{n}_{i + 1}'); e.head, e.tail = pts[i], pts[i + 1]; e.align_roll(Vector((0, -1, 0))); e.parent = p; e.use_connect = i > 0; p = e; new.append(e.name)
        bpy.ops.object.mode_set(mode='OBJECT'); c = s.rig.data.collections.get('Swing') or s.rig.data.collections.new('Swing')
        for n in new: c.assign(s.rig.data.bones[n]); s.rig.pose.bones[n].rotation_mode = 'QUATERNION'
        return new

    def adopt(s, name, mat, coll, inner=None):
        """keep a part of the dummy, restyled"""
        o = bpy.data.objects[name]; o.data.materials.clear(); o.data.materials.append(mat)
        for c in list(o.users_collection): c.objects.unlink(o)
        s.group(coll).objects.link(o); s.outline(o); s.parts.append(o); return o

    def drop(s, *names):
        for n in names:
            o = bpy.data.objects.get(n)
            if o: bpy.data.objects.remove(o)

    def cover(s, sel):
        """hide body vertices under clothes (Mask modifier, can be switched off). sel is a mask over the base vertices"""
        t = tree(V); g = s.body.vertex_groups.new(name='Covered'); ids = [v.index for v in s.body.data.vertices if sel[t.find(v.co)[1]]]; g.add(ids, 1, 'REPLACE')
        m = s.body.modifiers.new('Covered', 'MASK'); m.vertex_group = g.name; m.invert_vertex_group = True; bpy.context.view_layer.objects.active = s.body; bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)

    def facelight(s, m):
        """keep the front of the face lit (no diagonal shadow over the cheek), and take the outline off nostrils and lips"""
        q = headfit([[0, -.10, 1.62], [0, -.150, 1.592], [0, -.150, 1.556]]); hk = float(S2['head_k']); at = s.body.data.attributes.new('face_light', 'FLOAT', 'POINT'); ln = s.body.vertex_groups.new(name='Outline_Width'); hd = s.body.vertex_groups['head'].index
        for v in s.body.data.vertices:
            p = A(v.co); c = (p - S2['head_pivot']) / hk + S2['headc_pivot']; h = next((g.weight for g in v.groups if g.group == hd), 0); at.data[v.index].value = -3 if 1.485 < c[2] < 1.517 + .36 * max(c[1] + .115, 0) and c[1] < .06 and abs(c[0]) < .075 else h * np.clip((-p[1] / hk - .02) / .06, 0, 1)      # neck under the jaw is always shaded
            a = np.exp(-(((p - q[1]) / hk / [.024, .03, .016]) ** 2).sum()); b = np.exp(-(((p - q[2]) / hk / [.034, .05, .014]) ** 2).sum()); ln.add([v.index], float(np.clip(1 - 1.2 * max(a, b), .45, 1)), 'REPLACE')
        n, l = m.node_tree.nodes, m.node_tree.links; a, k = n.new('ShaderNodeAttribute'), n.new('ShaderNodeMath'); a.attribute_name = 'face_light'; k.operation = 'MULTIPLY_ADD'; k.inputs[1].default_value = -.42; k.inputs[2].default_value = -.22
        l.new(a.outputs['Fac'], k.inputs[0]); l.new(k.outputs[0], next(x for x in n if x.type == 'GROUP').inputs[0])

    def shade_dummy(s, shades):
        """cel-shade the dummy's own parts. shades: {colour key in the spec: shade HEX} for skin, top, wraps ..."""
        img = next(i for i in bpy.data.images if i.name.startswith('body_color')); n = img.size[0]; a = np.empty(n * n * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(-1, 4)
        h = lambda c: np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32); keys = [k for k in ('skin', 'lips', 'top', 'pants', 'wraps', 'wrap_lines', 'shoes', 'hair', 'lines') if k in COL]
        src, dst = np.array([h(COL[k]) for k in keys]), np.array([h(shades.get(k, COL[k])) for k in keys]); b = a.copy()
        for i in range(0, len(a), 1 << 19): b[i:i + (1 << 19), :3] = dst[((a[i:i + (1 << 19), None, :3] - src) ** 2).sum(2).argmin(1)]
        sh = bpy.data.images.new('body_shade', n, n); sh.pixels.foreach_set(b.ravel()); sh.update(); sh.pack()
        s.facelight(toon('Body', COL['skin'], None, -.22, img, sh)); toon('Lines', COL['lines']); toon('Eye_White', '#F6F4F2'); toon('Iris', COL['iris']); toon('Iris_Dark', COL['iris_dark']); s.outline(s.body, group='Outline_Width')


def surf(o):
    """BVH of a finished part as it looks at rest, without its outline"""
    k = o.modifiers.get('Outline')
    if k: k.show_viewport = False
    bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); t = BVHTree.FromPolygons([tuple(v.co) for v in m.vertices], [tuple(p.vertices) for p in m.polygons]); e.to_mesh_clear()
    if k: k.show_viewport = True
    return t


def ink(t, points, dirs, r=.0012, off=.0012, n=14):
    """pen stroke on a surface: every point is moved along its direction onto `surf(o)`. strokes taper at both ends"""
    P = cat(points, n); D = cat(np.tile(A(dirs), (len(points), 1)) if A(dirs).ndim == 1 else dirs, n); out = []
    for p, d in zip(P, D):
        d = Vector(d).normalized(); h = t.ray_cast(Vector(p) - d * .5, d)
        if h[0] is not None: out.append(np.array(h[0] - d * off))
    if len(out) < 4: raise ValueError('ink stroke misses the surface')
    return tube(out, [r * .2, r, r, r * .2], 4)


def follow(P, src, w, k=4):
    """copy the skin weights of an existing part: src its points, w its {bone: array}"""
    t = tree(src); out = {b: np.zeros(len(P)) for b in w}
    for n, p in enumerate(P):
        h = t.find_n(p, k); q = [1 / (d + .002) for _, _, d in h]; z = sum(q)
        for (_, i, _), a in zip(h, q):
            for b in w: out[b][n] += w[b][i] * a / z
    return {b: x for b, x in out.items() if x.max() > .01}


BODY = None


def clear(P, gap):
    """push points in front of the body along -Y so strands and straps never sink into it"""
    global BODY
    if BODY is None: BODY = BVHTree.FromPolygons([tuple(v) for v in V], [[int(k) for k in f if k >= 0] for f in S1['faces']])
    out = A(P).copy()
    for p in out:
        h = BODY.ray_cast(Vector((p[0], -.6, p[2])), Vector((0, 1, 0)))
        if h[0]: p[1] = min(p[1], h[0].y - gap)
    return out


def pick(field_lo, field_hi, arms=False): z = VC[:, 2]; return (z > field_lo) & (z < field_hi) & ((AW > .5) if arms else (AW < .5))


# ---------------------------------------------------------------- garments
def trousers(top, hem, ease, knee, ankle, knee_z=.50, smooth=10):
    """loose legs grown out of the body surface, so hips and crotch keep the body's topology and weights.
    knee, ankle: (half width x, half depth y) of the leg opening at those heights, reference metres"""
    F = [[int(k) for k in f if k >= 0] for f in S1['faces']]; ok = (AW < .5) & (VC[:, 2] < top + .03); F = [f for f in F if all(ok[i] for i in f)]; P = VC.copy(); H = S2['headc']
    hip, kn, an = (H[ix[n + '.L']] for n in ('thigh', 'shin', 'foot')); x = np.abs(P[:, 0]); z = P[:, 2]; sg = np.where(P[:, 0] < 0, -1, 1)
    ax = np.interp(z, [an[2], kn[2], hip[2]], [an[0], kn[0], hip[0]]); ay = np.interp(z, [an[2], kn[2], hip[2]], [an[1] - .012, kn[1], hip[1]])
    dx, dy = x - ax, P[:, 1] - ay; r = np.hypot(dx, dy) + 1e-9; hx = np.interp(z, [hem, knee_z, .72, .86], [ankle[0], knee[0], knee[0] * 1.02, .05]); hy = np.interp(z, [hem, knee_z, .72, .86], [ankle[1], knee[1], knee[1], .05])
    el = 1 / np.sqrt((dx / r / hx) ** 2 + (dy / r / hy) ** 2); t = np.clip((.86 - z) / .16, 0, 1); t = t * t * (3 - 2 * t); R = np.maximum(r + ease, el * t); f = (z < .88)
    q = P.copy(); q[f, 0] = (sg * (ax + dx / r * R))[f]; q[f, 1] = (ay + dy / r * R)[f]; used = np.unique([i for g in F for i in g])
    no = np.zeros_like(P)
    for g in F: a, b, c = P[g[0]], P[g[1]], P[g[2]]; m = np.cross(b - a, c - a); no[g] += m
    no /= np.linalg.norm(no, axis=1)[:, None] + 1e-9; q[~f] += no[~f] * ease; q[f, 0] = np.where(np.abs(q[f, 0]) < .002, 0, q[f, 0])
    E = {tuple(sorted(e)) for g in F for e in zip(g, g[1:] + g[:1])}; E = np.array(list(E)); dg = np.bincount(E.ravel(), minlength=len(P))[:, None].clip(1)
    for _ in range(smooth): s = np.zeros_like(q); np.add.at(s, E[:, 0], q[E[:, 1]]); np.add.at(s, E[:, 1], q[E[:, 0]]); q = np.where((z > hem - .03)[:, None], q + (s / dg - q) * .5, q)
    re = {int(i): n for n, i in enumerate(used)}; bm = bmesh.new(); vs = [bm.verts.new(q[i]) for i in used]; [bm.faces.new([vs[re[i]] for i in g]) for g in F]
    for h, s in ((top, 1), (hem, -1)): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, h), plane_no=(0, 0, s), clear_outer=True)
    bm.verts.index_update(); o = Part().add(fit([v.co for v in bm.verts]), [[v.index for v in f.verts] for f in bm.faces]); bm.free(); return o


def shoe(open_from=.10, open_to=.60, wall=.040, toe=.010, heel=.012):
    """low pump around her left foot, mirrored. material 0 upper, 1 sole line, 2 sole"""
    fv = V[(W[:, ix['foot.L']] + W[:, ix['toes.L']] > .5) & (V[:, 2] < .13)]; a, b = S2['head'][ix['foot.L']], S2['tail'][ix['toes.L']]; d = (b - a) * [1, 1, 0]; d /= np.linalg.norm(d); s = np.array([-d[1], d[0], 0]); s *= np.sign(s[0])
    u, w = (fv - a) @ d, (fv - a) @ s; lo, hi = u.min() - .006, u.max() + toe; N = 34; M = 21; U = lo + (hi - lo) * (.5 - .5 * np.cos(np.linspace(.0, np.pi, N))); p = Part(); L, Rr, T = [], [], []
    for c in U:
        k = np.abs(u - np.clip(c, lo + .018, hi - toe - .012)) < .012; q = k & (fv[:, 2] < .05); L.append(w[q].min()); Rr.append(w[q].max()); T.append(fv[k, 2].max())
    sm = lambda x: np.convolve(np.pad(x, 4, 'edge'), np.ones(9) / 9, 'valid'); L, Rr, T = sm(np.array(L)), sm(np.array(Rr)), sm(np.array(T)); f = (U - lo) / (hi - lo)
    e = np.minimum(1, np.minimum(np.sqrt(np.clip(1 - np.clip((.13 - f) / .13, 0, 1) ** 2, 0, 1)), np.sqrt(np.clip(1 - np.clip((f - .72) / .28, 0, 1) ** 2.2, 0, 1)))); cen = (L + Rr) / 2 * (1 - .15 * f); hw = ((Rr - L) / 2 + .005) * np.maximum(e, .04)
    top = np.where(f > open_to, np.minimum(T + .006, .058) * np.maximum(e, .35), wall + .012 * np.clip((.25 - f) / .25, 0, 1)); G = []
    for i in range(N):
        g = [(1.05, 0.), (1.05, .009), (1.05, .0095), (1.05, .0125)] + [(math.cos(q) if abs(math.cos(q)) > 1e-6 else 0, .0125 + (top[i] - .0125) * abs(math.sin(q)) ** .75) for q in np.linspace(0, math.pi, M)] + [(-1.05, .0125), (-1.05, .0095), (-1.05, .009), (-1.05, 0.)]
        if f[i] < open_to: g = [(x if abs(x) > .80 or not 4 <= j < 4 + M else math.copysign(.80 + .2 * abs(x), x if x else 1), z) for j, (x, z) in enumerate(g)]
        G += [a * [1, 1, 0] + d * U[i] + s * (cen[i] + hw[i] * x) + [0, 0, z] for x, z in g]
    n = M + 8
    for i in range(N - 1):
        for j in range(n):
            k = (j + 1) % n; op = open_from * .5 < f[i] < open_to and 4 + 6 <= j <= 4 + M - 8
            if op: continue
            m = 2 if j in (0, n - 2, n - 1) else 1 if j in (1, 2, n - 3, n - 4) and j != n - 3 else 0
            p.f.append([i * n + j, (i + 1) * n + j, (i + 1) * n + k, i * n + k]); p.m.append(m)
    p.f += [list(range(n)), [(N - 1) * n + j for j in range(n)][::-1]]; p.m += [0, 0]; p.v = [A(v) for v in G]; return p.mirror()


def girdle(objs, z, off, n=72, c=(0, -.02)):
    """ring around the evaluated objects at height z: used for sashes and belts. casts from the inside, so arms never count"""
    dg = bpy.context.evaluated_depsgraph_get(); an = np.linspace(0, 2 * math.pi, n, endpoint=False); D = np.stack([np.sin(an), -np.cos(an), 0 * an], 1); r = np.zeros(n)
    for o in objs:
        m = o.evaluated_get(dg).to_mesh(); t = BVHTree.FromPolygons([tuple(v.co) for v in m.vertices], [tuple(p.vertices) for p in m.polygons])
        for i, d in enumerate(D):
            p = Vector((*c, z)); far = 0
            for _ in range(4):      # walk through lining and outline shells, stop at the first real gap
                h = t.ray_cast(p, Vector(d), .04 if far else .30)
                if h[0] is None: break
                far = (h[0] - Vector((*c, z))).length; p = h[0] + Vector(d) * .0005
            r[i] = max(r[i], far)
    for _ in range(4): r = (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4
    return np.array([*c, z]) + D * (r + off)[:, None]
