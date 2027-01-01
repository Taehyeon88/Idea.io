"""fighting-game stage around the dummy: side camera, floor, grey opponent, lights, two camera viewports"""
import bpy, math, sys
from pathlib import Path
import numpy as np
from mathutils import Vector

FPS = 60


def target():
    """output path from the command line. an existing file may hold hand edits, so it is only replaced with --force"""
    out = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    if out.exists() and '--force' not in sys.argv: raise SystemExit(f'{out} exists. hand edits would be lost; pass --force to rebuild')
    return out


def guard(c, f, dz=0):
    """the opponent's stance: fists higher, trunk open to the punch"""
    import stance
    stance.idle(c, f, dz); c.hand('.R', f, (-.14, -.20, 1.32 + dz), (.12, -.35, .9), (1, .1, .1)); c.pole('arm.R', f, (-.42, .22, .55))
    c.hand('.L', f, (.12, -.36, 1.36 + dz), (-.08, -.3, .9), (-1, -.1, 0)); c.pole('arm.L', f, (.42, -.30, .50))


def finish(out, rig, opp, end, distance, marks, travel=0., path=None, gap=None):
    """stage, markers, viewports, save. travel: metres per frame of a run on the spot. the floor slides back and she has the stage alone
    path: where the floor is at every frame, when she speeds up or slows down. gap: distance between its lines"""
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, end; opp.location.y = distance
    stage(0 if travel else distance / 2); controls(rig); opp.hide_set(True)
    if travel: slide(travel, end, path, gap); c = bpy.data.collections['Opponent']; c.hide_render = c.hide_viewport = True
    for n, f in marks: sc.timeline_markers.new(n, frame=f)
    for o in bpy.data.objects:
        for m in o.modifiers:
            if m.type == 'SUBSURF': m.levels = 1 if o.parent == rig else 0
    for o in rig.children: o.color = (.01, .01, .01, 1)
    bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE')
    sc.sync_mode = 'FRAME_DROP'; sc.frame_set(1); layout(rig)
    out.parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)


def mat(name, col, rough=.9):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; m.diffuse_color = (*col, 1); return m


def grey(m):
    """monochrome copy of a material, so the opponent reads as a stand-in"""
    g = m.copy(); g.name = 'Opp_' + m.name
    lum = lambda c: .25 + .45 * (.3 * c[0] + .59 * c[1] + .11 * c[2])
    g.diffuse_color = (*[lum(m.diffuse_color)] * 3, 1)
    for n in g.node_tree.nodes if g.node_tree else ():
        if n.type == 'TEX_IMAGE' and n.image:
            im = n.image.copy(); im.name = 'opp_' + n.image.name; a = np.empty(len(im.pixels), np.float32); n.image.pixels.foreach_get(a)
            a = a.reshape(-1, 4); a[:, :3] = (.25 + .45 * (a[:, :3] @ np.float32((.3, .59, .11))))[:, None]
            im.pixels.foreach_set(a.ravel()); im.update(); im.pack(); n.image = im
        for i in n.inputs:
            if i.type == 'RGBA' and not i.is_linked: c = i.default_value; i.default_value = (*[lum(c)] * 3, 1)
    return g


def opponent(rig):
    col = bpy.data.collections.new('Opponent'); bpy.context.scene.collection.children.link(col)
    o = rig.copy(); o.name = 'Opponent_Rig'; col.objects.link(o)
    for p in o.pose.bones:
        for c in p.constraints:
            if hasattr(c, 'target'): c.target = o
            if c.type == 'IK': c.pole_target = o
    for d in o.animation_data.drivers:
        for v in d.driver.variables: v.targets[0].id = o
    mats = {}
    for m in [x for x in rig.children if x.type == 'MESH']:
        c = m.copy(); c.name = 'Opponent_' + m.name; col.objects.link(c); c.parent = o
        for x in c.modifiers:
            if x.type == 'ARMATURE': x.object = o
        for sl in c.material_slots:
            s = sl.material
            if s: mats.setdefault(s.name, None) or mats.__setitem__(s.name, grey(s)); sl.link = 'OBJECT'; sl.material = mats[s.name]
        c.color = (.42, .45, .47, 1)
    o.rotation_euler = (0, 0, math.pi); return o


def stage(mid):
    sc = bpy.context.scene; col = bpy.data.collections.new('Stage'); sc.collection.children.link(col)
    def add(n, d, loc=(0, 0, 0)): o = bpy.data.objects.new(n, d); col.objects.link(o); o.location = loc; return o
    me = bpy.data.meshes.new('Floor'); me.from_pydata([(-3, -9, 0), (4, -9, 0), (4, 9, 0), (-3, 9, 0)], [], [(0, 1, 2, 3)]); me.materials.append(mat('Floor', (.36, .40, .40)))
    fl = add('Floor', me); fl.color = (.62, .66, .65, 1); fl.hide_select = True
    cam = add('Game_Camera', bpy.data.cameras.new('Game_Camera'), (-7.2, mid, 1.25)); cam.data.lens = 62; cam.data.sensor_width = 36
    cam.rotation_euler = (Vector((0, mid, .95)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.lock_location = cam.lock_rotation = (True,) * 3; cam.data.passepartout_alpha = 1; sc.camera = cam
    for n, l, e, s in (('Key', (-3.4, mid - 2.0, 4.2), 330, 2.2), ('Fill', (-3.6, mid + 3, 1.6), 90, 3), ('Rim', (3.0, mid + 1.6, 3.4), 330, 1.6)):
        d = bpy.data.lights.new(n, 'AREA'); d.energy = e; d.size = s; o = add(n, d, l); o.rotation_euler = (Vector((0, mid, 1)) - Vector(l)).to_track_quat('-Z', 'Y').to_euler(); o.hide_select = True
    w = bpy.data.worlds.new('Stage'); sc.world = w; w.use_nodes = True; w.color = (.62, .70, .70)
    bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value = (.62, .70, .70, 1); bg.inputs[1].default_value = .8
    sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 16; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -.35
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.render.fps = 1280, 720, 100, FPS


def slide(travel, end, path=None, gap=None):
    """lines on the floor that move back exactly as fast as she runs. the last frame leads into the first"""
    gap = gap or travel * end / 4; v, f = [], []
    for i in range(-14, 15): y = i * gap; n = len(v); v += [(-3, y - .012, .002), (4, y - .012, .002), (4, y + .012, .002), (-3, y + .012, .002)]; f.append((n, n + 1, n + 2, n + 3))
    me = bpy.data.meshes.new('Floor_Lines'); me.from_pydata(v, [], f); me.materials.append(mat('Floor_Line', (.20, .24, .24))); o = bpy.data.objects.new('Floor_Lines', me); bpy.data.collections['Stage'].objects.link(o); o.hide_select = True; o.color = (.45, .50, .50, 1)
    bpy.data.objects['Floor'].scale.y = 3
    for k, y in enumerate(path, 1) if path else ((1, 0), (end + 1, gap * 4)): o.location.y = y; o.keyframe_insert('location', index=1, frame=k)
    for l in o.animation_data.action.layers:
        for s in l.strips:
            for b in s.channelbags:
                for c in b.fcurves:
                    for k in c.keyframe_points: k.interpolation = 'LINEAR'


def controls(rig):
    """show only what is needed for posing"""
    a = rig.data; body = a.collections.new('Body_FK')
    for n in ('spine', 'chest', 'upper_chest', 'neck', 'head', 'clavicle.L', 'clavicle.R'): body.assign(a.bones[n])
    for c in a.collections: c.is_visible = c.name in ('Controls', 'Body_FK')
    a.display_type = 'STICK'; rig.show_in_front = True


def silhouette(sh):
    sh.type = 'SOLID'; sh.light = 'FLAT'; sh.color_type = 'OBJECT'; sh.show_cavity = sh.show_shadows = sh.show_object_outline = False
    sh.background_type = 'VIEWPORT'; sh.background_color = (.80, .84, .83)


def layout(rig):
    """Animation workspace: left = silhouette, right = game view with controls. no add-on or script needed"""
    ws = bpy.data.workspaces['Animation']; views = sorted((a for a in ws.screens[0].areas if a.type == 'VIEW_3D'), key=lambda a: a.x)
    for i, a in enumerate(views):
        s = a.spaces[0]; s.region_3d.view_perspective = 'CAMERA'; s.lock_camera = False
        if i == 0: silhouette(s.shading); s.overlay.show_overlays = False; s.show_gizmo = False
        else: s.shading.type = 'SOLID'; s.shading.light = 'STUDIO'; s.shading.color_type = 'TEXTURE'; s.overlay.show_floor = s.overlay.show_axis_x = s.overlay.show_axis_y = s.overlay.show_extras = s.overlay.show_cursor = False
    bpy.context.window_manager.windows[0].workspace = ws
