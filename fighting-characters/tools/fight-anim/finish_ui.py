"""blender <scene.blend> -P finish_ui.py     opens a window for a moment: the start tab can only be saved from a real window"""
import bpy
step = [0]


def go():
    wm = bpy.context.window_manager; w = wm.windows[0]; step[0] += 1
    if step[0] == 1: w.workspace = bpy.data.workspaces['Animation']; return .5
    for p in bpy.data.objects['Rig'].pose.bones: p.select = p.name == 'hips' or p.name.startswith('ik_')
    for a in w.screen.areas:
        if a.type == 'VIEW_3D':
            r = next(r for r in a.regions if r.type == 'WINDOW')
            with bpy.context.temp_override(window=w, area=a, region=r): bpy.ops.view3d.view_center_camera()
        if a.type == 'DOPESHEET_EDITOR':
            r = next(r for r in a.regions if r.type == 'WINDOW')
            with bpy.context.temp_override(window=w, area=a, region=r): bpy.ops.action.view_all()
    if step[0] == 2: return .5
    bpy.context.scene.frame_set(1); bpy.ops.wm.save_mainfile(compress=True); print('UI saved', w.workspace.name); bpy.ops.wm.quit_blender()


bpy.app.timers.register(go, first_interval=1)
