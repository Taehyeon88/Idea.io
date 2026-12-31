"""Eevee pictures of a character model: python-callable shot(), stands on a plain background with exact colours"""
import bpy, math, os
from mathutils import Vector


PICK = True      # choose front or side parts from the camera angle, for models with 'view' parts


def setup(bg='#D5DCDC', samples=16):
    import dress
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = samples; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0; sc.view_settings.gamma = 1
    w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; b = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); b.inputs[0].default_value = dress.lin(bg); b.inputs[1].default_value = 1
    o = w.node_tree.nodes.get('World Output') or w.node_tree.nodes.new('ShaderNodeOutputWorld'); w.node_tree.links.new(b.outputs[0], o.inputs[0]); sc.render.image_settings.file_format = 'PNG'


def shot(path, center, height, az=0, el=0, res=(700, 1000)):
    sc = bpy.context.scene; cam = bpy.data.objects.get('ShotCam') or bpy.data.objects.new('ShotCam', bpy.data.cameras.new('ShotCam'))
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    a, e = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); cam.data.type = 'ORTHO'; cam.data.ortho_scale = height * max(1, res[0] / res[1])
    cam.location = Vector(center) + d * 6; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sc.camera = cam; sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    if PICK: import drape; drape.look(az)
    sc.render.filepath = os.path.abspath(path); bpy.ops.render.render(write_still=True)


def pose(name, frame=1):
    r = bpy.data.objects['Rig']; a = bpy.data.actions[name]; r.animation_data.action = a; r.animation_data.action_slot = a.slots[0]; bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
