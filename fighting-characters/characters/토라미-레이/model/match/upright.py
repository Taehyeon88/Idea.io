"""똑바로 선 옆그림(design-side-ear.png)에 얼굴과 가슴을 맞춘다. 팔, 옷, 몸의 나머지는 건드리지 않는다. match/apply.py가 부른다.
좌표는 그 그림을 좌우로 뒤집은 픽셀(캐릭터가 오른쪽을 본다). 178cm = 1200px, 발바닥 y = 1210"""
import bpy, bmesh
import numpy as np
A = np.array; PX = 1.78 / 1200; X0, Y0 = 429.5, 1210      # X0: 몸 중심선(y = 0)이 놓이는 픽셀. 얼굴 기준
CAM = A([[0, 0, -1], [-1, 0, 0], [0, 1, 0]], float); FRAME = (PX, X0, Y0)      # 오른쪽 옆: 화면 오른쪽 = 앞(-Y)
# 옆얼굴: 지금 모델의 점 -> 그림의 점
FACE = [((509, 40), (512, 36)), ((512.5, 50), (514.5, 46)), ((518, 60), (519, 57)), ((521, 70), (522, 66)), ((523.5, 80), (523.5, 75)), ((523.7, 90), (524, 86)), ((523, 95), (523, 91)), ((521.5, 100), (520.8, 96)), ((519.5, 105), (518.6, 100.5)), ((518.5, 110), (518, 104.5)),
        ((519, 115), (519.4, 109)), ((522, 120), (523.4, 114)), ((527, 125), (528.3, 119)), ((534.5, 131.5), (534.2, 123.5)), ((531, 139), (530.5, 130.5)), ((526.5, 144.5), (526, 136)), ((526.8, 151), (527.3, 141.5)), ((525, 156), (524, 145.6)), ((518.5, 162), (518.5, 148.8)), ((521.5, 166), (522.5, 153.5)),
        ((519, 170), (520.5, 157.5)), ((514, 173), (515, 161.5)), ((511, 179), (512, 168)), ((509, 187), (509.5, 175)), ((505, 190.3), (505, 178)), ((497, 189), (497, 176)), ((487, 184.5), (487, 172)), ((480, 181), (478, 168)), ((478, 195), (479, 186)), ((477, 212), (477, 210)),
        ((437, 98), (438, 91.5)), ((428.5, 108), (425.5, 106)), ((437, 126), (432, 120)), ((458, 139), (444, 128)), ((451, 122), (447, 116)), ((447, 106), (446, 104)), ((502, 118), (501, 103.5)), ((480, 118), (480, 104)), ((480, 150), (479, 138)), ((462, 160), (462, 149)),
        ((409, 180), (411, 176)), ((408, 210), (408, 210)), ((395, 150), (395, 148)), ((380, 100), (380, 100)), ((395, 40), (395, 40)), ((437, 20), (437, 20)), ((470, 27), (470, 25)), ((500, 34), (503, 30))]
# 가슴의 옆선. 허리 앞선(띠 위)에서 잰 거리와 높이, 반 픽셀 단위(2400 = 178cm)
WAIST = (0, 936); BUST = [((-86, 520), (-88, 519)), ((-57, 545), (-58, 543)), ((-39, 560), (-22, 557)), ((-19, 580), (14, 575)), ((2, 600), (42, 594)), ((22, 620), (68, 614)), ((39, 640), (88, 636)), ((52, 660), (102, 658)), ((62, 680), (111, 682)), ((66, 700), (114, 704)), ((66, 720), (112, 728)), ((61, 740), (104, 752)),
        ((55, 760), (89, 776)), ((50, 776), (68, 797)), ((45, 794), (44, 813)), ((41, 812), (24, 825)), ((36, 830), (19, 838)), ((28, 850), (16, 856)), ((15, 880), (9, 884)), ((0, 920), (0, 922))]
LINE = [(-105, 552), (-66, 577), (-22, 612), (14, 642), (34, 676), (42, 712), (38, 748), (22, 782), (-4, 808), (-22, 820)]      # 가슴을 나누는 흰 선. 몸통을 25도 돌려 그린 그림의 위치


def co(o): c = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', c); return c.reshape(-1, 3)
def put(o, c): o.data.vertices.foreach_set('co', np.asarray(c, float).ravel()); o.data.update()
def step(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


class Warp:
    """점의 짝을 지나는 매끈한 평면 휨 (y, z)"""
    def __init__(s, a, b, soft=1e-6):
        s.a = A(a, float); n = len(s.a); Q = np.c_[np.ones(n), s.a]; s.w = np.linalg.solve(np.block([[s.phi(s.a) + np.eye(n) * soft, Q], [Q.T, np.zeros((3, 3))]]), np.r_[A(b, float) - s.a, np.zeros((3, 2))])

    def phi(s, p): e = ((p[:, None] - s.a[None]) ** 2).sum(2); return np.where(e > 1e-14, e * np.log(np.maximum(e, 1e-14)) * .5, 0)
    def __call__(s, q): return s.phi(q) @ s.w[:-3] + np.c_[np.ones(len(q)), q] @ s.w[-3:]


def yz(p): p = A(p, float); return np.stack([-(p[:, 0] - X0) * PX, (Y0 - p[:, 1]) * PX], 1)


def face():
    w = Warp(yz([a for a, _ in FACE]), yz([b for _, b in FACE])); rig = bpy.data.objects['Rig']
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.parent != rig: continue
        if o.name == 'Earring': c = co(o); ring = c[:32 * 8]; mid = (ring.max(0) + ring.min(0)) / 2; put(o, c + A([-.0960, *yz([(441, 138.5)])[0]]) - mid); outward(o); continue
        hs = {g.index for g in o.vertex_groups if g.name in ('head', 'neck') or g.name.startswith('hair_')}
        if not hs: continue
        k = A([sum(g.weight for g in v.groups if g.group in hs) for v in o.data.vertices]); c = co(o); f = step(c[:, 2], 1.40, 1.50) * k * (1 - step(c[:, 1], .05, .12)); c[:, 1:] += np.clip(w(c[:, 1:]), -.03, .03) * f[:, None]; put(o, c)
    outward(bpy.data.objects['Cigarette']); o = bpy.data.objects['Body']; at = o.data.attributes['face_light'].data; nk = {g.index for g in o.vertex_groups if g.name == 'neck'}      # 그림의 목에는 턱 밑의 검은 면만 있다
    for v in o.data.vertices:
        if 1.44 < v.co.z < 1.60 and abs(v.co.x) > .004 and at[v.index].value < 2 and v.co.y > -.12 and sum(g.weight for g in v.groups if g.group in nk or o.vertex_groups[g.group].name == 'head') > .3: at[v.index].value = 2.


def outward(o):
    """면이 바깥을 보게 한다. 뒤집혀 있으면 외곽선이 안쪽에 그려진다"""
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free()


def chest():
    """가슴을 둥글게 내밀고 아래를 꺾는다. 면이 성겨서 그 부분만 먼저 잘게 나눈다"""
    o = bpy.data.objects['Body']; b = bmesh.new(); b.from_mesh(o.data); old = len(b.verts); gn = [g.name for g in o.vertex_groups]; dl = b.verts.layers.deform.active; arm = {i for i, n in enumerate(gn) if n.startswith(('upper_arm', 'elbow', 'forearm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb'))}
    inside = lambda v, m=0.: v.co.y < -.02 + m and 1.06 - m < v.co.z < 1.44 + m and abs(v.co.x) < .20 and sum(x for g, x in v[dl].items() if g in arm) < .5
    e = [e for e in b.edges if all(inside(v) for v in e.verts)]; bmesh.ops.subdivide_edges(b, edges=e, cuts=1, use_grid_fill=True, smooth=.0); bone = {i for i, n in enumerate(gn) if n in o.parent.data.bones}
    for v in list(b.verts)[old:]:      # 새로 생긴 점은 이웃의 뼈를 모두 물려받는다. 가장 센 네 개만 남긴다
        w = sorted(((g, x) for g, x in v[dl].items() if g in bone), key=lambda q: -q[1]); t = sum(x for _, x in w[:4])
        for k, (g, x) in enumerate(w):
            if k < 4: v[dl][g] = x / t
            else: del v[dl][g]
    b.to_mesh(o.data); b.free()
    c = co(o); K = PX / 2; aw = np.zeros(len(c))
    for v in o.data.vertices: aw[v.index] = sum(g.weight for g in v.groups if g.group in arm)
    z0 = lambda y: (2 * Y0 - y) * K; m = (aw < .3) & (np.abs(c[:, 0]) < .11); wy = c[m & (np.abs(c[:, 2] - z0(925)) < .012), 1].min()      # 허리 앞선
    P = lambda q: np.stack([wy - A(q, float)[:, 0] * K, z0(A(q, float)[:, 1])], 1); a, t = P([p for p, _ in BUST]), P([q for _, q in BUST])
    back = [(wy + d, z) for d in (.10, .16) for z in np.linspace(1.05, 1.45, 7)]; w = Warp([*a, *back], [*t, *back]); d = w(c[:, 1:]); x = np.abs(c[:, 0])
    f = (1 - step(x, .095, .175)) * (.80 + .20 * step(x, .0, .05)) * (1 - step(c[:, 1], wy + .03, wy + .11)) * step(c[:, 2], 1.04, 1.08) * (1 - step(c[:, 2], 1.41, 1.45)) * (1 - step(aw, .15, .5)); c[:, 1:] += d * f[:, None]; f = step(c[:, 2], 1.03, 1.05) * (1 - step(c[:, 2], 1.085, 1.105)) * (1 - step(aw, .15, .5)); c[:, :2] *= (1 - .10 * f)[:, None]; put(o, c); return wy      # 띠 위로 몸이 비집고 나오지 않게 한다


def chest_line(wy, drape):
    """가슴을 나누는 흰 선. 얼굴 옆 그림처럼 옆에서 볼 때만 보인다"""
    e = np.radians(25); d = A([-np.cos(e), -np.sin(e), 0]); r = A([np.sin(e), -np.cos(e), 0]); cam = np.stack([r, A([0, 0, 1.]), d], 1); s = drape.Skin(['Body'], cam, (PX / 2, 0, 2 * Y0), posed=False)
    m = (np.abs(s.v[:, 2] - (2 * Y0 - 925) * PX / 2) < .012) & (np.abs(s.v[:, 0]) < .11); s.x0 = -(s.v[m] @ r).max() / (PX / 2)
    q = A(LINE, float); u = np.linspace(0, 1, 40); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; q = np.stack([np.interp(u * L[-1], L, q[:, i]) for i in (0, 1)], 1)
    for _ in range(6): q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.stack([-t[:, 1], t[:, 0]], 1); w = 1.5 * np.interp(u, [0, .2, .8, 1], [.2, 1, 1, .2])[:, None]; V = np.concatenate([q + n * w, q - n * w]); k = len(q); F = [f for i in range(k - 1) for f in ([i, i + 1, k + i], [i + 1, k + i + 1, k + i])]
    sh = drape.Sheet('Ink_Chest'); g = s.drape([tuple(v) for v in V], F, .0016); sh.add(g, 'Edge_Line'); sh.build('Clothes', 'face_side').modifiers['Rig'].use_deform_preserve_volume = False      # 몸과 같은 방식으로 굽힌다


def curtain(L, drape):
    """얼굴 너머로 떨어지는 반대편 머리. 납작한 그림이라 정확히 옆에서 볼 때만 보인다"""
    s = drape.Sheet('Hair_Curtain'); area = lambda V, f: (V[f[1]][0] - V[f[0]][0]) * (V[f[2]][1] - V[f[0]][1]) - (V[f[1]][1] - V[f[0]][1]) * (V[f[2]][0] - V[f[0]][0])
    for mat, _, (V, F) in L['Curtain_Up']:
        x = {'Under': .049, 'Coral': .046, 'Hair': .043}[mat]; mat = mat.replace('Under', 'Hair'); q = yz(V); P = np.c_[np.full(len(q), x), q]; k = np.ones(len(q)); s.add(([*P], [f if area(V, f) < 0 else f[::-1] for f in F], [{'head': float(a), 'upper_chest': float(1 - a)} for a in k]), mat)
    me = s.build('Hair', 'profile').data; sun = next(n for n in bpy.data.node_groups['Toon_Light'].nodes if n.name == 'Light_Direction').inputs[1].default_value
    from mathutils import Vector; me.normals_split_custom_set_from_vertices([Vector(sun[:3]).normalized()] * len(me.vertices))


def face_side(L, drape, names, OFF):
    s = drape.Skin(names, CAM, FRAME, posed=False); sh = drape.Sheet('Face_Side')
    for mat, _, (V, F) in L['Face_Side']: sh.add(s.drape(V, F, dict(Skin=.0026, Coral=.0036, Eye_White=.0030, Iris=.0034, Lines=.0040, Edge_Line=.0060)[mat], .12), mat)
    V_ = A([v for v in s.v if v[0] < 0 and 1.60 < v[2] < 1.66 and -.03 < v[1] < .02]); x = V_[:, 0].min() - .002      # 귀는 굴곡이 심해 그림이 찢어진다. 바로 바깥의 납작한 면에 통째로 그린다
    for mat, _, (V, F) in L['Ear_Up']:
        q = yz(V); P = np.c_[x - .10 * (q[:, 1] - 1.63) + .12 * (-.02 - q[:, 0]) - {'Skin': 0, 'Lines': .0008, 'Coral': .012, 'Hair': .010}[mat], q]; sh.add(([*P], [f[::-1] for f in F], [{'head': 1.}] * len(q)), mat)
    sh.W = [{'head': 1.}] * len(sh.A); sh.build('Clothes', 'face_side')


def throat():
    """깃에 덮인 목 앞 피부를 안으로 넣고 깃을 좌우로만 조금 넓힌다. 고개를 숙이면 피부가 깃을 뚫고 나온다"""
    o = bpy.data.objects['Body']; c = co(o); k = step(-c[:, 2], -1.546, -1.532) * step(c[:, 2], 1.465, 1.485) * step(-c[:, 1], .035, .055) * step(-abs(c[:, 0]), -.060, -.035)
    c[:, 1] += .014 * k; c[:, 0] *= 1 - .25 * k; put(o, c); o = bpy.data.objects['Top_Collar']; c = co(o); c[:, 0] += .004 * np.clip(c[:, 0] / .02, -1, 1); put(o, c)
