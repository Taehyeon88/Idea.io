"""blender -b <clip.blend> -P retime.py -- <out.blend> <name in timing.CLIPS> [--raw]     put a finished clip on the clock of the game
no pose is changed. every curve of both fighters is read at the moment timing.py asks for and written back frame by frame, then the hitstop is laid in.
what goes with the clip goes along: act['travel'] of a run, the lines on the floor, the markers. --raw leaves the hitstop out, for an engine that adds its own.
run it on the clip as it was built, before dress_clip.py: cloth has to be shaken on the final clock"""
import bpy, json, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene, timing
from mathutils import Vector

FAR = {'his': .020, 'hers': .008}      # metres. a blocked hit shakes her only a little, she is one lump
out = scene.target(); name = sys.argv[sys.argv.index('--') + 2]; sc = bpy.context.scene; t = timing.CLIPS.get(name) or sys.exit(f'no beats for {name} in timing.CLIPS: {" ".join(timing.CLIPS)}'); rig, opp = bpy.data.objects['Rig'], bpy.data.objects['Opponent_Rig']
act, his = rig.animation_data.action, opp.animation_data.action
if 'clock' in act: sys.exit(f'{act.name} is on the clock already. build it again first')
beats = {'hers': t['hers'], 'his': t.get('his')}; hit = None
if 'hit' in t:
    hit, other = t['hers'].get(t['hit']), t['his'].get(t['hit'])
    if hit is None or hit != other: sys.exit(f'the contact, frame {t["hit"]} of the pose, has to be a beat of both and fall on the same game frame. hers: {hit}, his: {other}')
end = max(max(b.values()) for b in beats.values() if b); grade = timing.GRADE.get(t.get('grade')); stop = grade['stop'] if hit and '--raw' not in sys.argv else 0; slow = timing.SLOW.get(t.get('grade'), 0) if stop else 0; more = dict(timing.eased(hit, stop, slow)) if stop else {}      # more: pictures added after a frame
# the finished timeline: (game frame, how far into the hitstop)
seen = [x for g in range(1, end + 1) for x in [(g, 0)] + [(g, i) for i in range(1, more.get(g, 0) + 1)]]; shown = lambda g: seen.index((g, 0)) + 1


def times(b):
    """the posed frame behind every frame of the finished timeline"""
    c = timing.clock(b); c += [c[-1]] * (end - len(c) + 1); return [c[g - 1] + (c[g] - c[g - 1]) * i / (more.get(g, 0) + 1) for g, i in seen]


def curves(a): return [fc for l in a.layers for s in l.strips for b in s.channelbags for fc in b.fcurves]
def write(a, T, rig=None, far=0):
    """far: the body and the hands tremble, the feet stay"""
    for fc in curves(a):
        v = [fc.evaluate(x) for x in T]; b = fc.data_path.split('"')[1] if rig and '"' in fc.data_path else ''
        if far and fc.data_path.endswith('location') and (b == 'hips' or b.startswith(('ik_hand', 'pole_arm'))):
            d = (rig.data.bones[b].matrix_local.to_3x3().inverted() @ Vector((0, 1, 0)))[fc.array_index]; v = [x + d * timing.tremble(i, stop, far) if i and g == hit + 1 else x for x, (g, i) in zip(v, seen)]
        still = max(v) - min(v) < 1e-7; n = 1 if still else len(v); fc.keyframe_points.clear(); fc.keyframe_points.add(n)
        fc.keyframe_points.foreach_set('co', [c for k in range(n) for c in (k + 1, v[k])]); fc.keyframe_points.foreach_set('interpolation', [1] * n); fc.update()


hers = times(beats['hers']); who = t.get('who', 'his')
write(act, hers, rig, FAR['hers'] if who == 'hers' else 0)
if beats['his']: write(his, times(beats['his']), opp, FAR['his'] if who == 'his' else 0)
lines = bpy.data.objects.get('Floor_Lines')
if lines and lines.animation_data: write(lines.animation_data.action, hers)
if 'travel' in act: p = list(act['travel']); act['travel'] = [p[int(x - 1)] + (p[min(int(x - 1) + 1, len(p) - 1)] - p[int(x - 1)]) * ((x - 1) % 1) for x in hers]
for m in sc.timeline_markers: m.frame = shown(timing.at(beats['hers'], m.frame))
if 'free' in t: sc.timeline_markers.new('조작 가능', frame=shown(t['free']))
sc.frame_end = len(seen); facts = dict(name=name, grade=t.get('grade'), by=t.get('by', 'hers'), total=end - 1, free=t.get('free'), stop=stop, slow=slow, hit=shown(hit) if hit else None)
if hit:
    b = beats[t.get('by', 'hers')]; first = b[t.get('start', 1)]; now = dict(startup=hit - first, total=max(b.values()) - first); facts |= now
    for n, v in now.items(): lo, hi = grade[n]; print('CHECK', name, n, v, f'{t["grade"]} {lo}-{hi}', 'OK' if lo <= v <= hi else 'OUT OF RANGE')
    other = (t.get('free') or max(beats['hers'].values())) if t.get('by') == 'his' else max(beats['his'].values()); held = other - hit; mine = max(b.values()) + 1 - hit; facts['stun'] = held      # how long each of the two is busy after the contact
    print('CHECK', name, 'the one who is hit can not act for', held, 'frames, the attacker for', mine, '. advantage of the attacker', f'{held - mine:+d}')
facts['last'] = shown(max(beats['hers'].values())); act['clock'] = json.dumps(facts); still = [f for f, (g, i) in enumerate(seen, 1) if i and g == hit + 1]
if still: act['hold'] = still      # dress_clip.py stops the cloth here
print('CLOCK', name, facts, 'frames', sc.frame_end); sc.frame_set(1)
def strikes(g, i): b = beats[t.get('by', 'hers')]; return 'H' if i and g == hit + 1 else '-' if g <= b[t.get('start', 1)] or g > max(b.values()) else 'S' if g < hit else 'A' if g < hit + 3 else 'R'
def suffers(g, i): return 'H' if i and g == hit + 1 else '-' if g < hit else 'T' if g < hit + facts['stun'] else 'F' if 'free' in t and g < end else '-'
def moves(g, i): return '-' if g == 1 else 'R' if g < t['free'] else 'F'


out.parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True); 
if hit: a, b = [strikes(*x) for x in seen], [suffers(*x) for x in seen]; timing.note(out, *((b, a) if t.get('by') == 'his' else (a, b)), last=facts['last'])
else: timing.note(out, [moves(*x) for x in seen], last=facts['last'], **({'travel': [round(x, 4) for x in act['travel']]} if 'travel' in act else {}))
