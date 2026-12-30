"""blender -b <scene.blend> -P check.py     find pops, floor contact and loop errors over the whole clip"""
import bpy, math
sc = bpy.context.scene; up = bpy.context.view_layer.update
for rn in ('Rig', 'Opponent_Rig'):
    r = bpy.data.objects[rn]; P = r.pose.bones; J = ('hips', 'head', 'forearm.L', 'forearm.R', 'hand.L', 'hand.R', 'shin.L', 'shin.R', 'foot.L', 'foot.R', 'toes.L', 'toes.R'); T = {b: [] for b in J}
    gap = 0
    for f in range(sc.frame_start, sc.frame_end + 1):
        sc.frame_set(f); up()
        for b in J: T[b].append(P[b].head.copy())
        for c, e in (('ik_hand', 'hand'), ('ik_foot', 'foot')):
            for s in ('.L', '.R'):
                g = (P[c + s].head - P[e + s].head).length
                if g > .012: print('  off target', f, e + s, round(g * 100, 1), 'cm')
    print(rn)
    for b, v in T.items():
        d = [(q - p).length * 100 for p, q in zip(v, v[1:])]; a = [abs(y - x) for x, y in zip(d, d[1:])]; i = d.index(max(d))
        sharp = [k + 2 for k in range(1, len(d) - 1) if d[k] > 3 and d[k] > 2.5 * max(d[k - 1], d[k + 1])]
        print(f'  {b:10} peak {max(d):5.1f} cm/frame at {i + 1:3}  low z {min(q.z for q in v) * 100:5.1f}  loop gap {(v[0] - v[-1]).length * 100:.2f}', 'POP ' + str(sharp) if sharp else '')
    print('  hand.R', [round(q.y, 2) for q in T['hand.R'][37:54]]); print('  hips  ', [round(q.y, 2) for q in T['hips'][37:54]])
