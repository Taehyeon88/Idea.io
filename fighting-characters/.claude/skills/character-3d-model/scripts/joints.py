"""elbow helpers: one extra bone per arm that turns half as far as the forearm and slides outwards as the arm folds.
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
    bpy.ops.object.mode_set(mode='OBJECT'); c = arm.collections.new('Helper'); c.is_visible = False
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


def weigh(o):
    """hand the middle of the upper arm - forearm blend to the helper"""
    G = o.vertex_groups
    for s in ('.L', '.R'):
        a, b = G['upper_arm' + s], G['forearm' + s]; e = G.get('elbow' + s) or G.new(name='elbow' + s)
        for v in o.data.vertices:
            w = {g.group: g.weight for g in v.groups}; x, y = w.get(a.index, 0), w.get(b.index, 0); z = x + y
            if min(x, y) < 1e-4: continue
            t = y / z; h = 1 - abs(2 * t - 1); a.add([v.index], z * max(0, 1 - 2 * t), 'REPLACE'); b.add([v.index], z * max(0, 2 * t - 1), 'REPLACE'); e.add([v.index], z * h, 'REPLACE')
