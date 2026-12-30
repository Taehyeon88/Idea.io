"""fast Workbench shots"""
import bpy, math
from mathutils import Vector
def shot(path, center, height, az=0, el=0, res=(600,1000), wire=False, color='MATERIAL'):
    sc=bpy.context.scene
    cam=bpy.data.objects.get('ShotCam')
    if not cam:
        cam=bpy.data.objects.new('ShotCam',bpy.data.cameras.new('ShotCam')); sc.collection.objects.link(cam)
    cam.data.type='ORTHO'; cam.data.ortho_scale=height*max(1,res[0]/res[1]) if res[0]>res[1] else height
    a=math.radians(az); e=math.radians(el)
    d=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
    cam.location=Vector(center)+d*5; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    cam.data.clip_end=20
    sc.camera=cam; sc.render.resolution_x,sc.render.resolution_y=res; sc.render.resolution_percentage=100
    sc.render.engine='BLENDER_WORKBENCH'; s=sc.display.shading
    s.light='STUDIO'; s.color_type=color; s.show_cavity=True; s.cavity_type='BOTH'; s.show_shadows=False
    sc.display.render_aa='8'; sc.view_settings.view_transform='Standard'
    sc.render.image_settings.file_format='PNG'; sc.render.film_transparent=False
    sc.world=sc.world or bpy.data.worlds.new('w'); sc.world.color=(.6,.68,.67)
    sc.render.filepath=path; bpy.ops.render.render(write_still=True)
