"""blender -b <scene.blend> -P shots.py -- <folder> color|silhouette|diag [frame ...]     render frames through the game camera. diag: seen from her front right
add + (color+, silhouette+, diag+) to step back far enough for a jump"""
import bpy, sys
from pathlib import Path
from mathutils import Vector
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene
a = sys.argv[sys.argv.index('--') + 1:]; out = Path(a[0]).resolve(); sc = bpy.context.scene; kind, far = a[1].rstrip('+'), a[1].endswith('+')
out.mkdir(parents=True, exist_ok=True)
if kind == 'silhouette':
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.view_settings.exposure = 0; scene.silhouette(sc.display.shading); sc.display.render_aa = '8'
    sc.world.color = (.80, .84, .83)
if kind == 'diag' or far:
    cam = sc.camera; m = cam.location.y; at = Vector((0, m, .95))
    if kind == 'diag': cam.location = (-5.0, m - 5.2, 1.55); at.z = .86
    if far:
        cam.data.lens = 39; cam.location.z = 1.50; at.z = 1.38
        if kind == 'diag': cam.data.lens = 42; cam.location = (-5.2, -5.0, 1.85); at.y = -.05
        if kind == 'diag' and 'Opponent' in bpy.data.collections: bpy.data.collections['Opponent'].hide_render = True
    cam.rotation_euler = (at - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.image_settings.file_format = 'PNG'
if len(a) == 2:      # the whole clip: pictures left over from a longer one would be played after it
    for f in out.glob('[0-9][0-9][0-9][0-9].png'): f.unlink()
for f in [int(x) for x in a[2:]] or range(sc.frame_start, sc.frame_end + 1):
    sc.frame_set(f); sc.render.filepath = str(out / f'{f:04d}.png'); bpy.ops.render.render(write_still=True)
