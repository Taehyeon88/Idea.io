"""Blender: open the dummy's model.blend, run the character's own character.py, settle cloth, save character.blend, take check shots"""
import bpy, os, sys, importlib.util
sys.dont_write_bytecode = True
src = sys.argv[sys.argv.index('--') + 1]; s = importlib.util.spec_from_file_location('character', src); mod = importlib.util.module_from_spec(s); s.loader.exec_module(mod); mod.build()
import joints; joints.add()      # before the drawing is matched: the fit must see the elbows as they will bend
if os.environ.get('MATCH_DUMP'): mod.dump(os.environ['MATCH_DUMP']); print('DUMPED'); sys.exit()
if hasattr(mod, 'match'): mod.match()      # shapes and pen lines taken from the drawing
joints.hems([o.name for o in bpy.data.objects if o.type == 'MESH' and 'Trouser' in o.name])
import dress, swing, view
view.setup(); rig = bpy.data.objects['Rig']; H = float(dress.V[:, 2].max()); k = H / 1.78
for a in list(bpy.data.actions): swing.settle(rig, a)      # cloth and hair hang naturally in every stock pose
view.pose('00_Rest_APose'); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('character.blend'))
view.pose('06_Stand_Arms_Down')
for i, a in enumerate((0, 45, 90, -90, 180)): view.shot(f'k_body{i}.png', (0, 0, .5 * H), 1.08 * H, a)
for n, a in (('01_Stance_Front', 0), ('03_Test_Punch', -90), ('03_Test_Punch', 50), ('04_Test_Squat_Guard', -60)): view.pose(n); view.shot(f'k_pose{n[:2]}_{a}.png', (0, 0, .48 * H), 1.13 * H, a, 0, (900, 1000))
# for the overlay: same poses as the drawings, 1000 px = 1.1 x body height
view.pose('01_Stance_Front'); view.shot('c3_front.png', (0, 0, .5 * H), 1.1 * H, 0, 0, (800, 1000)); view.pose('06_Stand_Arms_Down'); view.shot('c3_left.png', (0, 0, .5 * H), 1.1 * H, 90, 0, (800, 1000))
view.pose('00_Rest_APose'); hz = 1.63 * k
def heads(tag):
    for i, a in enumerate((0, 25, 45, 90)): view.shot(f'k_{tag}{i}.png', (0, -.01, hz), .40 * k, a, 0, (700, 700))
heads('head')
# the guide's order: bald clay head first, then hair and clothes in clay, then colour
vis = {o: o.hide_render for o in bpy.data.objects if o.type == 'MESH'}; sc = bpy.context.scene
for o in vis:
    if o.get('view') or any(c.name in ('Hair', 'Props', 'Coat') for c in o.users_collection): o.hide_render = True
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'SINGLE'; sh.single_color = (.72, .72, .72); sh.show_cavity = True; sh.show_backface_culling = True; sc.world.color = (.83, .86, .86); sc.display.render_aa = '8'
mk = bpy.data.objects['Body'].modifiers['Covered']; mk.show_render = False; view.PICK = False; heads('clay'); view.PICK = True; mk.show_render = True
for o, h in vis.items(): o.hide_render = h
view.shot('k_dress2.png', (0, -.01, hz), .40 * k, 45, 0, (700, 700))
