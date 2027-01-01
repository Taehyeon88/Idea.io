"""blender -b <dummy.blend> -P build_combo.py -- <out.blend> A B C AC ABAC     Torami Rei's skills one by one, then the same skills chained
each word is a combo of skills.py. they follow each other on one timeline, with a marker per word.
the chain reads every skill frame by frame and never edits it. only the first MIX frames after a take-over are blended with what was still going on"""
import bpy, json, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import scene
from limbs import go
from skills import SKILLS
from mathutils import Quaternion, Vector

out = scene.target(); sc = bpy.context.scene; rig = bpy.data.objects['Rig']; opp = scene.opponent(rig)
words = [w for w in sys.argv[sys.argv.index('--') + 2:] if not w.startswith('--')] or ['A', 'B', 'C', 'AC', 'ABAC']; wrong = [w for w in words if not set(w) <= set(SKILLS)]
if wrong: sys.exit(f'no such skill in {wrong}. skills: {" ".join(SKILLS)}')
MIX, HURT, LEAD_IN, REST = 4, 6, 18, 12        # blended frames of her take-over and of his next reaction, still frames before and after a word
SINK = .02        # how deep the knuckles of skill A go in. the opponent's place follows from it, the same for every combo


def read(o, act, end):
    """every bone of every frame: location and rotation"""
    o.animation_data.action = act; o.animation_data.action_slot = act.slots[0]; rows = []
    for f in range(1, end + 1): go(f); rows.append([(p.location.copy(), p.rotation_quaternion.copy()) for p in o.pose.bones])
    return rows


def chain(o, name, parts, end):
    """parts: [(frames of a clip, start, mix)]. returns the action"""
    fr = []; at = lambda rows, f: rows[min(max(f, 0), len(rows) - 1)]
    for f in range(1, end + 1):
        i = max([k for k, p in enumerate(parts) if p[1] <= f], default=0); rows, s, mix = parts[i]; now = at(rows, f - s); w = (f - s + 1) / (mix + 1)
        if i and w < 1:
            w = w * w * (3 - 2 * w); old = at(parts[i - 1][0], f - parts[i - 1][1]); mixed = []
            for (l0, q0), (l1, q1) in zip(old, now): mixed.append((l0.lerp(l1, w), q0.slerp(q1 if q0.dot(q1) >= 0 else -q1, w)))
            now = mixed
        fr.append(now)
    act = bpy.data.actions.new(name); act.use_fake_user = True; o.animation_data.action = act; x = np.arange(1, end + 1, dtype=np.float32)
    for b, p in enumerate(o.pose.bones):
        loc = np.array([r[b][0] for r in fr], np.float32); q = [Quaternion(r[b][1]) for r in fr]
        for a, z in zip(q, q[1:]):
            if a.dot(z) < 0: z.negate()
        q = np.array(q, np.float32)
        for path, v in (('location', loc), ('rotation_quaternion', q)):
            for i in range(v.shape[1]):
                still = np.ptp(v[:, i]) < 1e-7; n = 1 if still else end; c = act.fcurve_ensure_for_datablock(o, f'pose.bones["{p.name}"].{path}', index=i, group_name=p.name)
                c.keyframe_points.add(n); c.keyframe_points.foreach_set('co', np.stack([x[:n], v[:n, i]], 1).ravel()); c.keyframe_points.foreach_set('interpolation', np.full(n, 1, np.int32)); c.update()
        if 'IK' in p: p['IK'] = 1.0; p.keyframe_insert('["IK"]', frame=1)
    o.animation_data.action_slot = act.slots[0]; return act


def busy(parts, f): return bool(parts) and f - parts[-1][1] < len(parts[-1][0]) - 1      # still in the last clip at frame f. back in the stance there is nothing to blend, and a blend would weaken the first frames


clips = {}
for k in dict.fromkeys('A' + ''.join(words)): make, hurt, t = SKILLS[k]; a = make(rig).act; h = hurt(opp).act; clips[k] = read(rig, a, t['END']), read(opp, h, int(h.frame_range[1])), t
hers, his, marks, plan, f = [], [], [], [], 1
for w in words:
    begin = f; at = f + LEAD_IN; hits = []
    for i, k in enumerate(w):
        rows, hurt, t = clips[k]; hers.append((rows, at, MIX if busy(hers, at) else 0)); hit = at + t['HIT'] - 1; hits.append(hit)
        his.append((hurt, hit, HURT if busy(his, hit) else 0)); at += (t['OUT'] if i < len(w) - 1 else t['END']) - 1
    f = max(at, his[-1][1] + len(his[-1][0])) + REST; marks.append((' > '.join(w), begin)); plan.append(dict(word=w, begin=begin, end=f - 1, hits=hits, starts=[p[1] for p in hers[-len(w):]]))
for p in plan: print('WORD', p['word'], 'frames', p['begin'], p['end'], 'hits', p['hits'], 'gaps', [round((b - a) / scene.FPS, 2) for a, b in zip(p['hits'], p['hits'][1:])])
# distance
def knuckles(sd): v = max((rig.pose.bones[f + '_2' + sd].head for f in ('index', 'middle')), key=lambda v: -v.y).copy(); v.y -= .012; return v
def depth(sd):
    tip = knuckles(sd); b = bpy.data.objects['Opponent_Body'].evaluated_get(bpy.context.evaluated_depsgraph_get()); inv = b.matrix_world.inverted()
    hit, loc, *_ = b.ray_cast(inv @ Vector((tip.x, 3, tip.z)), inv.to_3x3() @ Vector((0, -1, 0))); assert hit, 'the fist misses'; return (b.matrix_world @ loc).y - tip.y
cut = [m for m in bpy.data.objects['Opponent_Body'].modifiers if m.type in ('MASK', 'SOLIDIFY') and m.show_viewport]      # the character model hides the skin under her clothes
for m in cut: m.show_viewport = False
rows, hurt, t = clips['A']; probe = chain(rig, 'probe', [(rows, 1, 0)], t['END']), chain(opp, 'probe', [(hurt, t['HIT'], 0)], t['END']); go(t['HIT']); distance = opp.location.y = -(depth('.L') - SINK); print('opponent', round(distance, 3))
for a in probe: bpy.data.actions.remove(a)
end = f - 1; chain(rig, 'Rei_Combo', hers, end); chain(opp, 'Opponent_Combo', his, end)
for p in plan:
    for k, h in zip(p['word'], p['hits']):
        if k in 'AB': go(h); print('  ', p['word'], k, h, 'depth', round(depth('.L' if k == 'A' else '.R') * 100, 1), 'cm')
for m in cut: m.show_viewport = True
sc['combo_plan'] = json.dumps(plan)
scene.finish(out, rig, opp, end, distance, marks)
