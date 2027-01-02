"""blender -b <dummy.blend> -P build_combo.py -- <out.blend> A B C AC ABAC     Torami Rei's skills one by one, then the same skills chained
each word is a combo of skills.py. they follow each other on one timeline, with a marker per word.
the chain reads every skill frame by frame and never edits it. only the first MIX frames after a take-over are blended with what was still going on"""
import bpy, json, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import scene, timing
from limbs import go
from skills import SKILLS
from mathutils import Quaternion, Vector

out = scene.target(); sc = bpy.context.scene; rig = bpy.data.objects['Rig']; opp = scene.opponent(rig)
words = [w for w in sys.argv[sys.argv.index('--') + 2:] if not w.startswith('--')] or ['A', 'B', 'C', 'AC', 'ABAC']; wrong = [w for w in words if not set(w) <= set(SKILLS)]
if wrong: sys.exit(f'no such skill in {wrong}. skills: {" ".join(SKILLS)}')
MIX, HURT, LEAD_IN, REST = 4, 1, 18, 12        # blended frames of her take-over and of his next reaction, still frames before and after a word
STOP, TREMBLE = '--raw' not in sys.argv, .014   # the hitstop of the game, and how far the one who is hit trembles in it. --raw leaves it out, for an engine that adds its own
SINK = .032       # how deep the knuckles of skill A go in. the opponent's place follows from it, the same for every combo


def read(o, act, beats):
    """every bone on every game frame: location and rotation"""
    o.animation_data.action = act; o.animation_data.action_slot = act.slots[0]; rows = []
    for t in timing.clock(beats): sc.frame_set(int(t), subframe=t % 1); rows.append([(p.location.copy(), p.rotation_quaternion.copy()) for p in o.pose.bones])
    return rows


def blend(a, b, w): return [(l0.lerp(l1, w), q0.slerp(q1 if q0.dot(q1) >= 0 else -q1, w)) for (l0, q0), (l1, q1) in zip(a, b)]
SHAKEN = {i: b.bone.matrix_local.to_3x3().inverted() @ Vector((0, 1, 0)) for i, b in enumerate(opp.pose.bones) if b.name == 'hips' or b.name.startswith(('ik_hand', 'pole_arm'))}      # not the feet
def tremble(row, i, n):
    d = timing.tremble(i, n, TREMBLE); return [(l + SHAKEN[k] * d, q) if k in SHAKEN else (l, q) for k, (l, q) in enumerate(row)]


def chain(o, name, parts, end, stops=(), shake=None):
    """parts: [(frames of a clip, start, mix)]. stops: [(frame, length of the hitstop)]. returns the action"""
    fr = []; at = lambda rows, f: rows[min(max(f, 0), len(rows) - 1)]
    for f in range(1, end + 1):
        i = max([k for k, p in enumerate(parts) if p[1] <= f], default=0); rows, s, mix = parts[i]; now = at(rows, f - s); w = (f - s + 1) / (mix + 1)
        if i and w < 1:
            now = blend(at(parts[i - 1][0], f - parts[i - 1][1]), now, w * w * (3 - 2 * w))
        fr.append(now)
    fr = timing.freeze(fr, stops, blend, shake); end = len(fr)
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
for k in dict.fromkeys('A' + ''.join(words)): make, hurt, t = SKILLS[k]; a = make(rig).act; h = hurt(opp).act; b = timing.BEATS[k]; clips[k] = read(rig, a, b['beats']), read(opp, h, b['hurt']), timing.facts(k, t['HIT'])
for k, (_, _, t) in clips.items(): print('SKILL', k, timing.BEATS[k]['grade'], {n: t[n] for n in ('startup', 'total', 'stop', 'stun')}, *timing.judge(k, t))
hers, his, marks, plan, stops, f = [], [], [], [], [], 1
for w in words:
    begin = f; at = f + LEAD_IN; hits = []
    for i, k in enumerate(w):
        rows, hurt, t = clips[k]; hers.append((rows, at, MIX if busy(hers, at) else 0)); hit = at + t['hit'] - 1; hits.append(hit)
        his.append((hurt, hit, HURT if busy(his, hit) else 0)); stops += timing.eased(hit, t['stop'], t['slow']) if STOP else []
        if i < len(w) - 1 and t['out'] is None: sys.exit(f'{k} is a finisher, nothing can follow it in {w}')
        at += (t['out'] if i < len(w) - 1 else t['end']) - 1
    f = max(at, his[-1][1] + len(his[-1][0])) + REST; marks.append((' > '.join(w), begin)); plan.append(dict(word=w, begin=begin, end=f - 1, hits=hits, starts=[p[1] for p in hers[-len(w):]]))
for p in plan:
    for a, b, k in zip(p['hits'], p['hits'][1:], p['word']): print('LINK', p['word'], k, 'next hit after', b - a, 'of', clips[k][2]['stun'], 'frames of stun', 'OK' if b - a < clips[k][2]['stun'] else 'NO COMBO: he can act when it lands')
shown = lambda f: f + sum(n for g, n in stops if g < f)      # a frame of the game on the finished timeline
marks = [(n, shown(f)) for n, f in marks]
# distance
def knuckles(sd): v = max((rig.pose.bones[f + '_2' + sd].head for f in ('index', 'middle')), key=lambda v: -v.y).copy(); v.y -= .012; return v
def depth(sd):
    tip = knuckles(sd); b = bpy.data.objects['Opponent_Body'].evaluated_get(bpy.context.evaluated_depsgraph_get()); inv = b.matrix_world.inverted()
    hit, loc, *_ = b.ray_cast(inv @ Vector((tip.x, 3, tip.z)), inv.to_3x3() @ Vector((0, -1, 0))); assert hit, 'the fist misses'; return (b.matrix_world @ loc).y - tip.y
cut = [m for m in bpy.data.objects['Opponent_Body'].modifiers if m.type in ('MASK', 'SOLIDIFY') and m.show_viewport]      # the character model hides the skin under her clothes
for m in cut: m.show_viewport = False
rows, hurt, t = clips['A']; probe = chain(rig, 'probe', [(rows, 1, 0)], t['end']), chain(opp, 'probe', [(hurt, t['hit'], 0)], t['end']); go(t['hit']); distance = opp.location.y = -(depth('.L') - SINK); print('opponent', round(distance, 3))
for a in probe: bpy.data.actions.remove(a)
end = f - 1; body = chain(rig, 'Rei_Combo', hers, end, stops); chain(opp, 'Opponent_Combo', his, end, stops, tremble); end = shown(end)
for p in plan: p.update({n: [shown(f) for f in p[n]] for n in ('hits', 'starts')}, begin=shown(p['begin']), end=shown(p['end'])); print('WORD', p['word'], 'frames', p['begin'], p['end'], 'hits', p['hits'], 'gaps', [round((b - a) / scene.FPS, 2) for a, b in zip(p['hits'], p['hits'][1:])])
for p in plan:
    for k, h in zip(p['word'], p['hits']):
        if k in 'AB': go(h); print('  ', p['word'], k, h, 'depth', round(depth('.L' if k == 'A' else '.R') * 100, 1), 'cm')
for m in cut: m.show_viewport = True
sc['combo_plan'] = json.dumps(plan)
state, held = ['-'] * end, ['-'] * end
for p in plan:
    for i, (k, a, h) in enumerate(zip(p['word'], p['starts'], p['hits'])):
        t = clips[k][2]; stop, slow = (t['stop'], t['slow']) if STOP else (0, 0); last = p['starts'][i + 1] if i + 1 < len(p['word']) else h + stop + slow + t['end'] - t['hit']
        for f in range(h, h + stop + slow + t['stun']): held[f - 1] = 'H' if h + 1 < f <= h + 1 + stop else 'T'
        for f in range(a + 1, last + 1): state[f - 1] = 'S' if f < h else 'H' if h + 1 < f <= h + 1 + stop else 'A' if f <= h + 2 + stop else 'R'
still = [f for f, s in enumerate(state, 1) if s == 'H']
if still: body['hold'] = still      # dress_clip.py stops the cloth here
scene.finish(out, rig, opp, end, distance, marks); timing.note(out, state, held)
