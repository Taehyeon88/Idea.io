"""더미나 완성 모델을 게임 시점(캐릭터의 오른쪽 옆, 화면 오른쪽을 본다)에서 찍는다
blender -b --factory-startup 모델.blend -P shoot.py -- turn 저장폴더
    네 방향을 원화와 같은 832x1216 크기로 찍는다. 네 장의 높이와 폭이 저절로 맞으므로 좌우와 후면 원화의 밑그림으로 쓴다
blender -b --factory-startup 모델.blend -P shoot.py -- angles 저장폴더 [동작 이름]
    옆(90도)부터 정면을 지나 반대쪽과 뒤까지 한 장에 늘어놓는다
blender -b --factory-startup 모델.blend -P shoot.py -- stance 후보.py 저장폴더 [--only 이름이나 번호] [--save 결과.blend [--force]]
    대기 자세 후보마다 색 그림과 검은 실루엣을 찍고, 3배 넘게 늘어난 면을 찾는다. --save는 그 자세를 넣은 파일을 남긴다
후보 파일의 형식은 examples/stances.py에 있다"""
import bpy, math, sys
from pathlib import Path
import numpy as np
from mathutils import Vector
sys.dont_write_bytecode = True; HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT / 'tools/fight-anim'), str(ROOT / '.claude/skills/character-3d-model/scripts'), str(ROOT / '.claude/skills/dummy-3d-model/scripts')]
a = sys.argv[sys.argv.index('--') + 1:]; mode = a[0]; sc = bpy.context.scene; rig = bpy.data.objects['Rig']; P = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]
TOON = 'Toon_Light' in bpy.data.node_groups; VIEWS = any(o.get('view') for o in P); W, H = 832, 1216; BG = (.665, .723, .716)      # the drawings' #D5DDDB, linear
tall = max((o.matrix_world @ v.co).z for o in P if o.name in ('Body', 'Hair_Cap') for v in o.data.vertices); PX = tall / (H * .965)      # metres per pixel: head to sole fills the canvas like the drawings


def render(path, az, size=(W, H), black=False, el=0., mid=0., flat=False):
    c = bpy.data.objects.get('ShootCam') or bpy.data.objects.new('ShootCam', bpy.data.cameras.new('ShootCam'))
    if c.name not in sc.collection.objects: sc.collection.objects.link(c)
    t, e = math.radians(az), math.radians(el); d = Vector((math.sin(t) * math.cos(e), -math.cos(t) * math.cos(e), math.sin(e))); at = Vector((0, 0, (size[1] / 2 - H * .015) * PX)) + Vector((0, mid, 0))
    c.data.type = 'ORTHO'; c.data.sensor_fit = 'VERTICAL'; c.data.ortho_scale = size[1] * PX; c.location = at + d * 6; c.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = size; sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'PNG'; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0; sc.render.film_transparent = False
    if VIEWS: import drape; drape.look(az)
    sc.world = sc.world or bpy.data.worlds.new('w')
    if TOON and not black:
        sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 16; sc.world.use_nodes = True; T = sc.world.node_tree; b = T.nodes.get('Background') or T.nodes.new('ShaderNodeBackground'); o = T.nodes.get('World Output') or T.nodes.new('ShaderNodeOutputWorld'); T.links.new(b.outputs[0], o.inputs[0]); b.inputs[0].default_value = (*BG, 1); b.inputs[1].default_value = 1
    else:
        sc.render.engine = 'BLENDER_WORKBENCH'; s = sc.display.shading; s.show_cavity = s.show_shadows = False; s.light = 'FLAT' if black or flat else 'STUDIO'; s.show_object_outline = flat; s.object_outline_color = (0, 0, 0); s.color_type = 'SINGLE' if black else 'TEXTURE'; s.single_color = (0, 0, 0); sc.display.render_aa = '8'; sc.world.color = BG
        s.background_type = 'WORLD'
    sc.render.filepath = str(path); bpy.ops.render.render(write_still=True)


def act(name):
    if name not in bpy.data.actions: sys.exit(f'!! {name} is not in {[x.name for x in bpy.data.actions]}')
    x = bpy.data.actions[name]; rig.animation_data.action = x; rig.animation_data.action_slot = x.slots[0]; sc.frame_set(1); bpy.context.view_layer.update()


def join(files, out, rows=1):
    """Blender has numpy but no pillow"""
    A = []
    for f in files: im = bpy.data.images.load(str(f)); w, h = im.size; v = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(v); A.append(v.reshape(h, w, 4)); bpy.data.images.remove(im)
    n = len(A) // rows; S = np.concatenate([np.concatenate(A[i * n:(i + 1) * n], 1) for i in range(rows)][::-1], 0); h, w = S.shape[:2]; im = bpy.data.images.new('sheet', w, h); im.pixels.foreach_set(S.ravel()); im.filepath_raw = str(out); im.file_format = 'PNG'; im.save(); print('SHEET', out)


def points(o):
    """after the bones only, vertex order kept"""
    keep = [(m, m.show_viewport) for m in o.modifiers]
    for m in o.modifiers: m.show_viewport = m.type == 'ARMATURE'
    bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); v = np.array([x.co for x in me.vertices]).reshape(-1, 3); e.to_mesh_clear()
    for m, s in keep: m.show_viewport = s
    return v


def stretched(rest):
    """parts torn into sticks: a point that follows the wrong bone. the drawn lines are hit first"""
    bad = 0
    for o in P:
        E = np.array([e.vertices for e in o.data.edges]).reshape(-1, 2)
        if not len(E): continue
        v, r = points(o), rest[o.name]; l0, l1 = (np.linalg.norm(q[E[:, 0]] - q[E[:, 1]], axis=1) for q in (r, v)); k = np.where((l1 > .06) & (l1 > 3 * np.maximum(l0, .004)))[0]
        if len(k): j = k[l1[k].argmax()]; gn = [g.name for g in o.vertex_groups]; ends = [max(((g.weight, gn[g.group]) for g in o.data.vertices[int(i)].groups), default=(0, '?'))[1] for i in E[j]]; bad += len(k); print(f'STRETCHED {o.name}: {len(k)} edges, worst {l0[j] * 100:.1f} -> {l1[j] * 100:.1f} cm, ends follow {ends[0]} and {ends[1]}')
    return bad


if mode == 'turn':
    out = Path(a[1]).resolve(); out.mkdir(parents=True, exist_ok=True); act('06_Stand_Arms_Down'); F = []
    for n, az in (('front', 0), ('left', 90), ('right', -90), ('back', 180)): f = out / f'under-{n}.png'; render(f, az, flat=True); F.append(f); print(f)
    join(F, out / 'under-sheet.png')
elif mode == 'angles':
    out = Path(a[1]).resolve(); out.mkdir(parents=True, exist_ok=True); F = []
    if len(a) > 2: act(a[2])
    for i, az in enumerate((-90, -75, -60, -45, -20, 0, 45, 90, 135, 180)): f = out / f'angle-{i}.png'; render(f, az, (760, H)); F.append(f)
    join(F, out / 'angles.png', 2)
elif mode == 'stance':
    import importlib.util
    from rigkit import Clip, euler
    q = importlib.util.spec_from_file_location('candidates', Path(a[1]).resolve()); M = importlib.util.module_from_spec(q); q.loader.exec_module(M); opt = lambda k: a[a.index(k) + 1] if k in a else None
    out = Path(a[2]).resolve(); out.mkdir(parents=True, exist_ok=True); pick = opt('--only'); S = {k: v for i, (k, v) in enumerate(M.STANCES.items(), 1) if pick in (None, k, str(i), f'{i}. {k}')}; NO = {k: i for i, k in enumerate(M.STANCES, 1)}; save = opt('--save')
    if not S: sys.exit(f'!! {pick} is not in {list(M.STANCES)}')
    if save and len(S) != 1: sys.exit('!! --save needs --only')
    if save and Path(save).exists() and '--force' not in a: sys.exit(f'!! {Path(save).resolve()} exists. pass --force to replace it')
    k = rig.data.bones['hips'].head_local.z / .925; at = lambda v: tuple(c * k for c in v); rig.data.pose_position = 'REST'; rest = {o.name: points(o) for o in P}; rig.data.pose_position = 'POSE'; F, G = [], []
    for b in rig.pose.bones:
        for c in b.constraints: c.mute = False
    for name, s in S.items():
        c = Clip(rig, 'KP_Idle')
        for f in ((1, 2) if save else (1,)):      # two equal keys: a clip needs a length to be exported
            (x, y), yaw, *heel = s['lead']; c.foot('.L', f, at((x, y)), yaw, *heel); (x, y), yaw, *heel = s['rear']; c.foot('.R', f, at((x, y)), yaw, *heel); c.pole('leg.L', f, at(s['knee_lead'])); c.pole('leg.R', f, at(s['knee_rear']))
            p, yaw, lean = s['hips']; c.hips(f, at(p), yaw, lean); c.torso(f, *s['torso']); c.turn('clavicle.L', f, euler(*s.get('shoulder_lead', (0, 0, 0)))); c.turn('clavicle.R', f, euler(*s.get('shoulder_rear', (0, 0, 0))))
            for sd, w in (('.L', 'lead'), ('.R', 'rear')): p, point, palm = s['hand_' + w]; c.hand(sd, f, at(p), point, palm); c.pole('arm' + sd, f, at(s['elbow_' + w]))
        yaw, bow, neck = s['head']; c.gaze((1, 2) if save else (1,), yaw, bow, neck)
        if 'Swing' in rig.data.collections: import swing; swing.settle(rig, c.act)
        sc.frame_set(1); bpy.context.view_layer.update(); mid = (rig.pose.bones['foot.L'].head.y + rig.pose.bones['foot.R'].head.y) / 2; n = stretched(rest); print(f'STANCE {NO[name]}. {name}: {s.get("memo", "")}' + (f' !! {n} stretched edges' if n else ''))
        far = [b for b, t in (('hand.L', s['hand_lead'][0]), ('hand.R', s['hand_rear'][0])) if (rig.pose.bones[b].head - Vector(at(t))).length > .02]
        if far: print(f'   !! {far} cannot reach the given position: the arm is too short, move it closer')
        if save:      # before the pictures: they change the scene's render settings
            to = Path(save).resolve(); to.parent.mkdir(parents=True, exist_ok=True); sc.frame_start, sc.frame_end = 1, 1; bpy.ops.wm.save_as_mainfile(filepath=str(to), compress=True); print('SAVED', to)
        f = out / f'stance-{NO[name]}.png'; render(f, -90, (1000, H), mid=mid); F.append(f); f = out / f'stance-{NO[name]}-black.png'; render(f, -90, (1000, H), True, mid=mid); G.append(f)
    join(F + G, out / 'stances.png', 2)
else: sys.exit(__doc__)
