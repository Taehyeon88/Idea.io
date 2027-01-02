"""blender -b <scene.blend> -P check.py     find pops, broken wrists, floor contact, loop errors and blows that do not touch over the whole clip"""
import bpy, json, math
from mathutils.bvhtree import BVHTree
sc = bpy.context.scene; up = bpy.context.view_layer.update
for rn in ('Rig', 'Opponent_Rig'):
    r = bpy.data.objects[rn]; P = r.pose.bones; J = ('hips', 'head', 'forearm.L', 'forearm.R', 'hand.L', 'hand.R', 'shin.L', 'shin.R', 'foot.L', 'foot.R', 'toes.L', 'toes.R'); T = {b: [] for b in J}
    bent = {'.L': {}, '.R': {}}      # a wrist bends 20 to 35 degrees sideways at most
    for f in range(sc.frame_start, sc.frame_end + 1):
        sc.frame_set(f); up()
        for b in J: T[b].append(P[b].head.copy())
        for s, B in bent.items():
            M = P['hand' + s].matrix; d = math.degrees(math.asin(max(-1, min(1, abs((P['hand' + s].head - P['forearm' + s].head).normalized().dot(M.col[0].to_3d().normalized()))))))
            if d > 36: B[f] = round(d)
        for c, e in (('ik_hand', 'hand'), ('ik_foot', 'foot')):
            for s in ('.L', '.R'):
                g = (P[c + s].head - P[e + s].head).length
                if g > .012: print('  off target', f, e + s, round(g * 100, 1), 'cm')
    print(rn)
    for s, B in bent.items():
        if B: print('  WRIST' + s, 'bent sideways', B)
    for b, v in T.items():
        d = [(q - p).length * 100 for p, q in zip(v, v[1:])]; a = [abs(y - x) for x, y in zip(d, d[1:])]; i = d.index(max(d))
        sharp = [k + 2 for k in range(1, len(d) - 1) if d[k] > 3 and d[k] > 2.5 * max(d[k - 1], d[k + 1])]
        print(f'  {b:10} peak {max(d):5.1f} cm/frame at {i + 1:3}  low z {min(q.z for q in v) * 100:5.1f}  loop gap {(v[0] - v[-1]).length * 100:.2f}', 'POP ' + str(sharp) if sharp else '')
    print('  hand.R', [round(q.y, 2) for q in T['hand.R'][37:54]]); print('  hips  ', [round(q.y, 2) for q in T['hips'][37:54]])


# the blows of a clip that is on the clock of the game: does the fist or the foot touch, on the contact and in the hitstop
def skin(name, bones=None):
    o = bpy.data.objects[name]; cut = [m for m in o.modifiers if m.type in ('MASK', 'SOLIDIFY') and m.show_viewport]      # the character model hides the skin under her clothes
    for m in cut: m.show_viewport = False
    up(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); v = [e.matrix_world @ x.co for x in me.vertices]; ids = {g.index for g in o.vertex_groups if bones and g.name.startswith(bones)}
    keep = [i for i, x in enumerate(me.vertices) if sum(g.weight for g in x.groups if g.group in ids) > .5] if bones else []; names = {i: o.vertex_groups[max(me.vertices[i].groups, key=lambda g: g.weight).group].name for i in keep}; faces = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear()
    for m in cut: m.show_viewport = True
    return v, names, faces


act = bpy.data.objects['Rig'].animation_data.action; clock = json.loads(act['clock']) if 'clock' in act else {}
blows = [(h, 'hers') for p in json.loads(sc['combo_plan']) for h in p['hits']] if 'combo_plan' in sc else [(clock['hit'], clock.get('by', 'hers'))] if clock.get('hit') else []
for h, by in blows:
    for f, what in ((h, 'contact'), (h + 1, 'held'), (h + 2, 'next')):
        sc.frame_set(f); a, b = ('Body', 'Opponent_Body') if by == 'hers' else ('Opponent_Body', 'Body'); v, _, faces = skin(b); tree = BVHTree.FromPolygons(v, faces); w, keep, _ = skin(a, ('hand', 'foot', 'toes', 'shin', 'index', 'middle', 'ring', 'pinky')); near = []
        for i in keep:
            at, n, _, d = tree.find_nearest(w[i], .3)
            if at: near.append((-d if (w[i] - at).dot(n) < 0 else d, keep[i]))
        g, part = min(near, default=(1, '')); print(f'  BLOW {f} {what} {part}', f'{-g * 100:.1f} cm deep' if g <= 0 else f'DOES NOT TOUCH, {g * 100:.1f} cm away' if g > .01 else 'touches')
