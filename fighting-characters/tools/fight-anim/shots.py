"""blender -b <scene.blend> -P shots.py -- <folder> color|silhouette [frame ...]     render frames through the game camera"""
import bpy, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene
a = sys.argv[sys.argv.index('--') + 1:]; out = Path(a[0]).resolve(); sc = bpy.context.scene
out.mkdir(parents=True, exist_ok=True)
if a[1] == 'silhouette':
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.view_settings.exposure = 0; scene.silhouette(sc.display.shading); sc.display.render_aa = '8'
    sc.world.color = (.80, .84, .83)
sc.render.image_settings.file_format = 'PNG'
for f in [int(x) for x in a[2:]] or range(sc.frame_start, sc.frame_end + 1):
    sc.frame_set(f); sc.render.filepath = str(out / f'{f:04d}.png'); bpy.ops.render.render(write_still=True)
