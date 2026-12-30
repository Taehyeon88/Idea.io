"""Blender: `-- shots` = quick Workbench shots for checking, `-- final` = lit Eevee sheets"""
import bpy, os, sys, math, json
from mathutils import Vector
import rlib
sc = bpy.context.scene; arm = bpy.data.objects['Rig']; P = arm.pose.bones; mode = sys.argv[-1]


def act(n):
    # poses must be switched through the action: fk edits on top of an active action are lost at render time
    a = bpy.data.actions[n]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    sc.frame_set(1); bpy.context.view_layer.update()


act('00_Rest_APose')
bv = [v.co for v in bpy.data.objects['Body'].data.vertices]; H = max(c.z for c in bv); k = H / 1.78
hd = P['head'].head.z; HZ = (hd + H) / 2; hs = (H - hd) / .232

if mode == 'shots':
    def S(f, c, h, a, e=0, r=(700, 900)): rlib.shot(os.path.abspath(f), c, h, a, e, r, color='TEXTURE')
    for i, a in enumerate((0, 90, 180)): S(f'q_body{i}.png', (0, 0, H * .5), H * 1.05, a)
    for i, (a, e) in enumerate(((0, 0), (40, 0), (90, 0))): S(f'q_head{i}.png', (0, .01, HZ - .02), .40 * hs, a, e)
    for i, (a, e) in enumerate(((40, 0), (90, 0), (150, 5))): S(f'q_torso{i}.png', (0, 0, .775 * H), .75 * k, a, e)
    for i, (n, c, a) in enumerate((('03_Test_Punch', (.1 * k, -.1 * k, .62 * H), 62), ('04_Test_Squat_Guard', (0, -.15 * k, .52 * H), 25), ('05_Test_Arms_Up', (0, 0, .74 * H), 20))):
        act(n); S(f'q_pose{i}.png', c, .95 * k, a, 4)
    act('03_Test_Punch'); c = P['middle_1.R'].head.copy(); S('q_fist0.png', c, .26 * k, 48, 12); S('q_fist1.png', c, .26 * k, 160, 10)
    act('00_Rest_APose'); S('q_fist2.png', P['middle_1.L'].head.copy(), .30 * k, 75)
    # shots on one fixed canvas for compare.py: 900x1200, centre column 450 = x 0
    r = (900, 1200); h = H * 1.2; c = (0, 0, h / 2 - .02 * H)
    turn = json.load(open('spec.json', encoding='utf-8'))['references'].get('left_turn_deg') or 0
    act('01_Stance_Front'); S('c_front.png', c, h, 0, 0, r)
    act('06_Stand_Arms_Down'); S('c_front_stand.png', c, h, 0, 0, r); S('c_left.png', c, h, 90, 0, r)
    if turn: S('c_left_turn.png', c, h, 90 - turn, 0, r)
    nz = P['neck'].head.z * .7 + hd * .3; ny = [q.y for q in bv if abs(q.z - nz) < .012 and abs(q.x) < .06]; mid = (min(ny) + max(ny)) / 2
    # once more without arms: they hide the sides of the chest and waist in the front outline
    B = bpy.data.objects['Body']; ar = {g.index for g in B.vertex_groups if g.name[:-2] in ('upper_arm', 'forearm', 'hand') or g.name.split('_')[0] in ('thumb', 'index', 'middle', 'ring', 'pinky')}
    g = B.vertex_groups.new(name='ArmMask'); g.add([v.index for v in B.data.vertices if sum(e.weight for e in v.groups if e.group in ar) > .5], 1, 'REPLACE')
    m = B.modifiers.new('ArmMask', 'MASK'); m.vertex_group = g.name; m.invert_vertex_group = True
    act('01_Stance_Front'); S('c_front_torso.png', c, h, 0, 0, r)
    json.dump({'z': nz, 'y': 1200 - (nz + .02 * H) / h * 1200, 'px_per_cm': 12 / h, 'left': 450 + mid / h * 1200, 'turn': 450 + mid * math.cos(math.radians(turn)) / h * 1200}, open('neck.json', 'w'))
    sys.exit()

sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 48
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -.42; sc.render.image_settings.file_format = 'PNG'
w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
bg.inputs[0].default_value = (.62, .70, .70, 1); bg.inputs[1].default_value = .75
piv = bpy.data.objects.new('LightPivot', None); sc.collection.objects.link(piv)
for n, l, e, s in (('Key', (-2.2, -3, 3.4), 150, 1.6), ('Fill', (3, -2.4, 1.6), 45, 2.5), ('Rim', (1.6, 3, 2.8), 190, 1.2), ('Rim2', (-2.4, 2.6, 1.5), 90, 1.2)):
    d = bpy.data.lights.new(n, 'AREA'); d.energy = e; d.size = s; o = bpy.data.objects.new(n, d); sc.collection.objects.link(o)
    o.location = l; o.parent = piv; o.rotation_euler = (Vector((0, 0, 1)) - Vector(l)).to_track_quat('-Z', 'Y').to_euler()
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); cam.data.type = 'ORTHO'; sc.camera = cam


def shot(f, c, h, az, el=0, res=(1000, 1000)):
    a, e = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    piv.rotation_euler = (0, 0, a); cam.location = Vector(c) + d * 6; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = h; sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.abspath(f); bpy.ops.render.render(write_still=True)


C = (0, 0, .505 * H)
act('06_Stand_Arms_Down')
for i, a in enumerate((0, 90, -90, 180)): shot(f'z_turn{i}.png', C, 1.045 * H, a, 0, (700, 1000))
act('01_Stance_Front'); shot('z_pose0.png', C, 1.07 * H, 0); shot('z_pose1.png', C, 1.07 * H, 35, 6)
act('02_Idle_Ready'); shot('z_pose2.png', C, 1.07 * H, 8, 3)
act('03_Test_Punch'); shot('z_pose3.png', (0, -.1 * k, .48 * H), 1.04 * H, 62, 4)
act('04_Test_Squat_Guard'); shot('z_pose4.png', (0, -.1 * k, .42 * H), .96 * H, 25, 5)
act('05_Test_Arms_Up'); shot('z_pose5.png', (0, 0, .61 * H), 1.3 * H, 20, 4)
act('00_Rest_APose'); D = (800, 800)
for i, (a, e) in enumerate(((0, 0), (42, 3), (90, 0))): shot(f'z_detail{i}.png', (0, .01, HZ - .02), .36 * hs, a, e, D)
shot('z_detail3.png', P['middle_1.L'].head, .30 * k, 75, 0, D)
f = P['foot.L'].head; shot('z_detail5.png', (f.x, -.02, .07 * k), .36 * k, 55, 22, D)
act('03_Test_Punch'); shot('z_detail4.png', P['middle_1.R'].head, .30 * k, 48, 12, D)
