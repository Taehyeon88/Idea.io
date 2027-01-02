"""the clock of the game, kept apart from the poses. Street Fighter 6 is the standard (references/격투게임-프레임-기준.md)
a skill is posed once, at any speed. BEATS says on which game frame each of its poses is reached, so timing can be changed without touching a pose.
counting as in Street Fighter 6, 60 a second: startup 6 = the sixth frame after the button hits. frame 1 of a clip is the stance, so contact stands on frame startup + 1 and the stance again on frame total + 1, the last one on which she can not act yet.
the one who is hit acts again stun frames after the contact"""
import json
from pathlib import Path

# all 32 characters: startup and total from the 10th to the 90th percentile, for specials the middle half. hitstop is added by the game and is not part of a move.
# stun: how long the one who is hit can not act, without the stop
GRADE = {'light': dict(startup=(4, 6), total=(13, 18), stop=9, stun=16), 'medium': dict(startup=(6, 10), total=(23, 31), stop=11, stun=23),
         'heavy': dict(startup=(8, 14), total=(31, 41), stop=13, stun=26), 'special': dict(startup=(10, 20), total=(44, 60), stop=22, stun=26)}      # 61 in the game, and a hitstop of 15: ours holds longer because the user chose it so for the last blow (2027-01-02). no attack of ours is longer than a second
SLOW = {'special': 10}      # after the hitstop this many frames are shown at half speed. only where nothing can follow
LEVEL = {'light': 1, 'medium': 1, 'heavy': 2, 'special': 3}      # how big a blow is staged: the tremble and the recoil in bag.py, ink and camera in the viewer
DOWN = 60        # the longest a finisher may keep him from acting

# beats: {frame of the pose in skills.py: frame in the game}. hurt: the same for the one who is hit, whose first strong pose stands there at once.
# out: frames after contact until the next skill may take over, 2 at least: the frame after the contact is the one the hitstop holds. None: a finisher
BEATS = {
    'A': dict(grade='medium', beats={1: 1, 7: 7, 25: 25}, out=2, hurt={1: 1, 5: 2, 7: 5, 18: 15, 30: 24}),
    'B': dict(grade='heavy', beats={1: 1, 5: 7, 9: 11, 13: 15, 20: 23, 27: 33}, out=10, hurt={1: 1, 6: 2, 8: 6, 16: 11, 28: 19, 44: 27}),
    'C': dict(grade='special', beats={1: 1, 8: 5, 14: 9, 18: 12, 22: 16, 27: 21, 35: 28, 43: 35, 53: 45}, out=None, hurt={1: 1, 6: 2, 9: 5, 14: 10, 30: 24, 56: 46, 74: 61}),
    'D': dict(grade='special', beats={1: 1, 9: 7, 13: 10, 16: 13, 20: 16, 25: 20, 33: 27, 43: 36, 56: 49}, out=None, hurt={1: 1, 5: 2, 8: 5, 15: 11, 30: 24, 46: 38, 62: 51, 74: 61}),
    'E': dict(grade='special', beats={1: 1, 8: 6, 13: 10, 17: 13, 20: 15, 24: 19, 29: 23, 37: 30, 44: 37, 52: 46, 60: 55}, out=None, hurt={1: 1, 6: 2, 8: 6, 16: 11, 28: 19, 44: 27}),
    'F': dict(grade='heavy', beats={1: 1, 7: 6, 13: 11, 18: 15, 22: 18, 30: 25, 40: 34, 48: 42}, out=None, hurt={1: 1, 3: 2, 8: 5, 14: 10, 22: 17, 34: 28, 60: 50})}


# clips that stand alone. made by their own build script and put on the clock by retime.py
# hers, his: beats of the two, both counted from the first frame of the clip. hit: contact, as a frame of the posed clip. it has to fall on the same game frame in both.
# by: 'his' when he attacks, start: the posed frame on which that attack begins.
# who: the one who trembles in the hitstop. free: the game frame from which any other move may cut in, what follows is only to be seen
JUMP = dict(off=4, air=38, land=3)      # frames on the floor, in the air, landing. the same for nearly every character
CLIPS = {
    'punch': dict(grade='special', hit=19, hers={1: 1, 13: 13, 19: 19, 22: 21, 27: 23, 44: 40, 50: 46}, his={1: 1, 19: 19, 23: 20, 25: 23, 29: 31, 39: 42, 44: 47, 50: 53}),
    # blocking: shut 4 frames after the guard is called for, 20 frames of blockstun after a heavy attack, then free
    'guard': dict(grade='heavy', hit=30, by='his', start=7, who='hers', free=44, hers={1: 1, 21: 19, 29: 23, 30: 24, 33: 25, 39: 30, 49: 38, 54: 44, 67: 56, 74: 62}, his={1: 1, 7: 10, 16: 15, 26: 20, 30: 24, 36: 29, 44: 36, 54: 45, 63: 51}),
    # Ken's run can be followed up on frame 11, and his stop takes 16. both keep the speed of the run where they are joined to it
    'run-start': dict(free=12, hers={1: 1, 11: 5, 19: 9, 29: 16, 39: 25, 50: 36}),
    'run-stop': dict(free=18, hers={1: 1, 3: 3, 10: 9, 18: 15, 34: 26, 46: 34, 49: 37})}


def clock(beats):
    """the pose that is shown on every game frame, as a broken frame number of the posed clip. a smooth line through the beats that never runs back.
    it keeps the speed of its first and last stretch to the very end, so a clip that is joined to another one keeps its speed there"""
    p, g = zip(*sorted(beats.items()))
    if p[0] != 1 or g[0] != 1: raise SystemExit(f'the beats have to begin with 1: 1, or everything after them is shifted: {beats}')
    if any(y <= x for x, y in zip(g, g[1:])): raise SystemExit(f'a later pose stands on an earlier or the same game frame: {beats}')
    d = [(b - a) / (y - x) for a, b, x, y in zip(p, p[1:], g, g[1:])]; 
    m = [d[0]] + [2 * a * b / (a + b) for a, b in zip(d, d[1:])] + [d[-1]]; out = []
    for f in range(g[0], g[-1] + 1):
        i = max(k for k in range(len(d)) if g[k] <= f); h = g[i + 1] - g[i]; u = (f - g[i]) / h
        out.append(p[i] * (1 + 2 * u) * (1 - u) ** 2 + m[i] * h * u * (1 - u) ** 2 + p[i + 1] * u * u * (3 - 2 * u) + m[i + 1] * h * u * u * (u - 1))
    return out


def at(beats, f):
    """the game frame on which a pose of the posed clip is reached"""
    c = clock(beats); return min(range(len(c)), key=lambda i: abs(c[i] - f)) + 1


def facts(k, hit):
    """startup, total, hitstop, stun and take-over of a skill. hit: contact on the posed clip"""
    b = BEATS[k]; g = GRADE[b['grade']]; c = b['beats'].get(hit)
    if c is None: raise SystemExit(f'skill {k} touches on frame {hit} of its pose. that frame has to be one of its beats')
    if b['out'] is not None and b['out'] < 2: raise SystemExit(f'skill {k}: out is {b["out"]}, the next skill would begin inside the hitstop')
    return dict(hit=c, end=max(b['beats'].values()), startup=c - 1, total=max(b['beats'].values()) - 1, stop=g['stop'], slow=SLOW.get(b['grade'], 0) if b['out'] is None else 0, stun=max(b['hurt'].values()) - 1, out=None if b['out'] is None else c + b['out'])


def judge(k, t):
    """does a skill keep to its grade"""
    g = GRADE[BEATS[k]['grade']]; lo, hi = (g['stun'], DOWN) if t['out'] is None else (g['stun'], g['stun']); wrong = [] if lo <= t['stun'] <= hi else [f'he is held for {t["stun"]} frames, {lo}-{hi} is usual']
    return wrong + [f'{n} {t[n]} is {"under" if t[n] < g[n][0] else "over"} the usual {g[n][0]}-{g[n][1]}' for n in ('startup', 'total') if not g[n][0] <= t[n] <= g[n][1]]


def note(out, hers, his=None, **more):
    """what each of them is doing on every frame of the finished clip, next to the file, for meter.py and for the engine.
    S startup (a jump: on the floor), A contact (a jump: in the air), H hitstop, R can not act, T hit or blocking and can not act, F free: any other move may cut in, - stance. more: what else the engine has to know, such as the metres a run has covered"""
    p = Path(out).with_suffix('.clock.json'); p.write_text(json.dumps(dict(state=''.join(hers), **({'his': ''.join(his)} if his else {}), **more)), encoding='utf8'); print('STATE', p.name, ''.join(hers), ''.join(his or ''))


def tremble(i, n, far):
    """how far the one who is hit stands off his place in frame i of a hitstop, + is away from the blow: back and forth every two frames, calming down.
    mostly into the blow, or the fist would hang in the air before him"""
    return far * (1 - (i - 1) / n) * (-1 if (i - 1) // 2 % 2 == 0 else .2)


def eased(hit, stop, slow):
    """the frames that are shown longer: (frame, pictures added after it). the hitstop first, then half speed"""
    return [(hit + 1, stop)] + [(hit + 1 + i, 1) for i in range(1, slow + 1)] if stop else []


def late(k, slow):
    """k frames after the hitstop, on the finished timeline"""
    return k + max(0, min(k, slow))


def freeze(rows, stops, blend, shake=None):
    """the same frames as they are seen with the hitstop of the game: at each (frame, length) the picture almost stands still while the one who is hit trembles.
    almost: it creeps one frame further, a picture that stands completely still looks cheap"""
    seen, stop, n = [], dict(stops), len(rows)
    for f in range(1, n + 1):
        seen.append(rows[f - 1])
        for i in range(1, stop.get(f, 0) + 1):
            r = blend(rows[f - 1], rows[min(f, n - 1)], i / (stop[f] + 1)); seen.append(shake(r, i, stop[f]) if shake and stop[f] > 1 else r)      # a single picture more is only slow motion
    return seen
