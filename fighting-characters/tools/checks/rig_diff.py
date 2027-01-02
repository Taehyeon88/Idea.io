"""blender -b --factory-startup -P rig_diff.py -- <a.blend> <b.blend>     do two models have the same skeleton? a clip made on the dummy only fits the character when every bone rests in the same place"""
import bpy, sys
a, b = sys.argv[sys.argv.index('--') + 1:][:2]


def read(path):
    bpy.ops.wm.open_mainfile(filepath=path); r = bpy.data.objects['Rig']
    if r.animation_data: r.animation_data.action = None
    return {k.name: dict(parent=k.parent.name if k.parent else None, deform=k.use_deform, mat=[x for row in k.matrix_local for x in row], length=k.length, rotation=r.pose.bones[k.name].rotation_mode,
        constraints=[(c.type, getattr(c, 'subtarget', ''), getattr(c, 'pole_subtarget', ''), round(getattr(c, 'pole_angle', 0), 4), getattr(c, 'chain_count', 0)) for c in r.pose.bones[k.name].constraints]) for k in r.data.bones}


A, B = read(a), read(b); both = [n for n in A if n in B]; far = {n: max(abs(x - y) for x, y in zip(A[n]['mat'], B[n]['mat'])) for n in both}; off = {n: round(d * 1000, 3) for n, d in far.items() if d > 1e-5}
print('ONLY IN THE FIRST', [n for n in A if n not in B]); print('ONLY IN THE SECOND', len([n for n in B if n not in A]), sorted({n.rsplit('_', 1)[0] for n in B if n not in A}), '(coat, hair and helper bones belong here)')
for k in ('parent', 'deform', 'rotation', 'constraints'):
    d = [(n, A[n][k], B[n][k]) for n in both if A[n][k] != B[n][k]]
    if d: print('DIFFERENT', k, len(d), d[:5])
print('RIG', 'same' if not off and all(n in B for n in A) else 'NOT the same', len(both), 'bones in both, largest difference', round(max(far.values()) * 1000, 4), 'mm', dict(list(off.items())[:8]))
