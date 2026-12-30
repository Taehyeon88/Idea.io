"""blender -b --factory-startup -P video.py -- <out.mp4> <folder>:<times>:<hold>:<step> ...
each part plays a folder of frames. hold 4 = quarter speed, step 10 = keep every 10th drawing (snappy, limited animation)"""
import bpy, sys
from pathlib import Path
out, *parts = sys.argv[sys.argv.index('--') + 1:]; sc = bpy.context.scene; ed = sc.sequence_editor_create(); at = 1
for p in parts:
    d, times, hold, step = p.rsplit(':', 3); d = Path(d).resolve(); times, hold, step = int(times), int(hold), int(step)
    names = [f.name for f in sorted(d.glob('[0-9]*.png'))]; names = [names[i // step * step] for i in range(len(names))]
    seq = [n for _ in range(times) for n in names for _ in range(hold)]
    st = ed.strips.new_image(f's{at}', str(d / seq[0]), 1, at)
    for n in seq[1:]: st.elements.append(n)
    st.frame_final_duration = len(seq); at += len(seq)
r = sc.render; sc.frame_start, sc.frame_end = 1, at - 1; r.fps = 60; r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
sc.view_settings.view_transform = 'Standard'; r.image_settings.media_type = 'VIDEO'; r.image_settings.file_format = 'FFMPEG'
r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'; r.ffmpeg.constant_rate_factor = 'HIGH'; r.use_file_extension = False; r.filepath = str(Path(out).resolve())
bpy.ops.render.render(animation=True); print('frames', at - 1)
