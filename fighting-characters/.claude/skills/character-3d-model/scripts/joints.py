"""elbow and hem helpers.
elbow: one extra bone per arm that turns half as far as the forearm and slides outwards as the arm folds.
linear skinning (Unity, browsers) rounds a folded elbow off and leaves a lump on a straight one. the helper gives a pointed tip only while it is folded.
driven by simple expressions, so it also works with auto-run off and is sampled into every export"""
import bpy, math
import numpy as np
from mathutils import Vector


def add(tip=.030, names=('Body',)):
    """tip: how far the elbow point slides out when fully folded, in metres"""
    rig = bpy.data.objects['Rig']; arm = rig.data
    if 'elbow.R' in arm.bones: return
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT'); eb = arm.edit_bones
    for s in ('.L', '.R'):
        f = eb['forearm' + s]; b = eb.new('elbow' + s); b.matrix = f.matrix.copy(); b.length = .05; b.parent = eb['upper_arm' + s]; b.use_connect = False; b.use_deform = True
    bpy.ops.object.mode_set(mode='OBJECT'); c = helpers(arm)
    for s in ('.L', '.R'):
        c.assign(arm.bones['elbow' + s]); up, fo, ha = (arm.bones[n + s].head_local for n in ('upper_arm', 'forearm', 'hand')); u, f = (fo - up).normalized(), (ha - fo).normalized()
        M = arm.bones['forearm' + s].matrix_local.to_3x3(); o = M.inverted() @ (u - f); o.x = 0; o.normalize(); bend = math.acos(u.dot(f)); a0 = math.atan2(o.z, o.y); sg = 1 if (M.inverted() @ u.cross(f)).x > 0 else -1      # the hinge is the forearm's own x
        p = rig.pose.bones['elbow' + s]; p.rotation_mode = 'QUATERNION'; p.lock_location = p.lock_rotation = (True,) * 3
        for path, i, ex in (('rotation_quaternion', 0, 'cos(a/4)'), ('rotation_quaternion', 1, 'sin(a/4)'), ('location', 1, f'{tip:.4f}*pow(sin(({bend:.4f}+{sg}*a)/2),2)*cos({a0:.4f}+a/2)'), ('location', 2, f'{tip:.4f}*pow(sin(({bend:.4f}+{sg}*a)/2),2)*sin({a0:.4f}+a/2)')):
            d = p.driver_add(path, i).driver; d.type = 'SCRIPTED'; v = d.variables.new(); v.name = 'a'; v.type = 'TRANSFORMS'; t = v.targets[0]; t.id = rig; t.bone_target = 'forearm' + s; t.transform_type = 'ROT_X'; t.transform_space = 'LOCAL_SPACE'; t.rotation_mode = 'SWING_TWIST_X'; d.expression = ex
    for n in names:
        weigh(bpy.data.objects[n])
        for m in bpy.data.objects[n].modifiers:
            if m.type == 'ARMATURE': m.use_deform_preserve_volume = False      # the same skinning as the engine


def helpers(arm):
    c = arm.collections.get('Helper') or arm.collections.new('Helper'); c.is_visible = False; return c


def hems(names):
    """hem.L/R: the part of long trousers that rests on the foot. it turns exactly with the foot until let_go() gives it a limit"""
    rig = bpy.data.objects['Rig']; arm = rig.data; parts = [bpy.data.objects[n] for n in names]
    if not parts: return
    if 'hem.R' not in arm.bones:
        bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT'); eb = arm.edit_bones
        for s in ('.L', '.R'): f = eb['foot' + s]; b = eb.new('hem' + s); b.head = f.head; b.tail = f.head + f.vector.normalized() * .05; b.roll = f.roll; b.parent = f.parent; b.use_connect = False; b.use_deform = True      # the same axes as the foot, or it turns differently
        bpy.ops.object.mode_set(mode='OBJECT'); c = helpers(arm)
        for s in ('.L', '.R'):
            c.assign(arm.bones['hem' + s]); p = rig.pose.bones['hem' + s]; p.rotation_mode = 'QUATERNION'; p.lock_location = p.lock_rotation = (True,) * 3
            k = p.constraints.new('COPY_ROTATION'); k.target = rig; k.subtarget = 'foot' + s; k.target_space = k.owner_space = 'LOCAL'
            k = p.constraints.new('LIMIT_ROTATION'); k.owner_space = 'LOCAL'; k.euler_order = 'YZX'; k.max_x = math.pi      # x is the ankle's hinge, minus points the toes
    for o in parts:
        for s in ('.L', '.R'):
            if 'foot' + s in o.vertex_groups and 'hem' + s not in o.vertex_groups: o.vertex_groups['foot' + s].name = 'hem' + s


def let_go(rig, limits=None):
    """limits: {'.L': degrees, '.R': degrees}, the lowest ankle angle each hem still follows. pointed toes would drag it down into a tongue, so past that it hangs from the shin. None: follow the foot all the way"""
    for s in ('.L', '.R'):
        p = rig.pose.bones.get('hem' + s)
        for k in p.constraints if p else ():
            if k.type == 'LIMIT_ROTATION':
                k.use_limit_x = bool(limits)
                if limits: k.min_x = math.radians(limits[s])


def weigh(o):
    """hand the middle of the upper arm - forearm blend to the helper"""
    G = o.vertex_groups
    for s in ('.L', '.R'):
        a, b = G['upper_arm' + s], G['forearm' + s]; e = G.get('elbow' + s) or G.new(name='elbow' + s)
        for v in o.data.vertices:
            w = {g.group: g.weight for g in v.groups}; x, y = w.get(a.index, 0), w.get(b.index, 0); z = x + y
            if min(x, y) < 1e-4: continue
            t = y / z; h = 1 - abs(2 * t - 1); a.add([v.index], z * max(0, 1 - 2 * t), 'REPLACE'); b.add([v.index], z * max(0, 2 * t - 1), 'REPLACE'); e.add([v.index], z * h, 'REPLACE')
