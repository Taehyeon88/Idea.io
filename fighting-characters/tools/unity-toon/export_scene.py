"""imported by export_unity.py: the entrance and the victory (action['intro'], action['win'] from fight-anim/build_intro.py, build_win.py) and the smoke of the stance, as scenes/<이름>.json
everything that needs her bones is worked out here: the way of the cigarette, every puff of smoke, the stand-in for her man. Unity only draws it. the numbers are those of viewer.html: change both"""
import json, math
import bpy
from mathutils import Matrix, Quaternion, Vector

ease = lambda x: (lambda x: x * x * (3 - 2 * x))(min(1, max(0, x)))
V = lambda a: Vector((a[0], a[2], -a[1]))      # the axes of viewer.html: +z is where she looks, +y is up
U = lambda p: dict(x=round(-p[0], 4), y=round(p[1], 4), z=round(p[2], 4))      # from there to Unity
UP = Vector((0, 1, 0))


def dice(seed):
    """the same numbers as dice() in viewer.html"""
    M = 0xFFFFFFFF; s = [seed & M]
    def roll():
        s[0] = (s[0] + 0x6D2B79F5) & M; t = s[0]; t = ((t ^ t >> 15) * (1 | t)) & M; t = ((t + (((t ^ t >> 7) * (61 | t)) & M)) & M) ^ t; return (t ^ t >> 14) / 4294967296
    return roll


def walk(E, t, tip):
    """her man until he has a model: ten bones and a head. returns the ends of every rod, then head, hands and lighter, his turn and how far his hands are at the flame"""
    a, b, c, d = E['man']; far = 2.6; L = .66; p = ease((t - a) / (b - a)) - ease((t - c) / (d - c)); way = lambda x: ease((x - a) / (b - a)) + ease((x - c) / (d - c)); y, x = 2.66 - far * p, 1.05 - .45 * p; sp = min(1, abs(way(t + .5) - way(t - .5)) * far * 60 / .9)
    yaw = math.radians(85 * ease((t - b + 14) / 18) + 95 * ease((t - c + 1) / 16)); lit = ease((t - b + 10) / (E['flame'][0] - b + 4)) - ease((t - E['flame'][1]) / 12); bow = math.radians(6 * sp + 41 * (ease((t - b + 10) / 18) - ease((t - c + 12) / 15)))
    f, r = Vector((-math.sin(yaw), 0, math.cos(yaw))), Vector((-math.cos(yaw), 0, -math.sin(yaw))); W = way(t) * far; o = Vector((x, 0, -y)); pel = o + UP * (.94 - .02 * sp * abs(math.sin(W / L * math.pi)) - .11 * lit) - f * .10 * lit; s = UP * math.cos(bow) + f * math.sin(bow); ch = pel + s * .44; nk = ch + s * .13

    def bend(a, b, l0, l1, h):
        d = b - a; l = min(d.length, (l0 + l1) * .999); u = d.normalized(); k = (l0 * l0 - l1 * l1 + l * l) / (2 * l); return a + u * k + (h - u * h.dot(u)).normalized() * math.sqrt(max(0, l0 * l0 - k * k)), a + u * l
    rods = [pel, ch - s * .06, ch + r * .15, ch - r * .15, ch, nk]; hands = []
    for i, g in ((0, 1), (1, -1)):
        hip = pel + r * .095 * g; u = (W / (2 * L) + i * .5) % 1; st = u < .5; off = (.5 - 2 * u if st else -.5 + ease((u - .5) * 2)) * L * sp; lift = 0 if st else .11 * math.sin((u - .5) * 2 * math.pi) * sp
        kn, e = bend(hip, o + r * .11 * g + f * (off + (.04 if i else -.04) * (1 - sp)) + UP * (.09 + lift), .44, .44, f); sd = ch + r * .21 * g - UP * .01; rest = sd - UP * .54 + f * (.07 + .13 * sp * math.sin(W / L * math.pi + (0 if i else math.pi))) + r * .03 * g
        el, he = bend(sd, rest.lerp(tip + Vector((.034, -.062, .050) if i else (.022, -.098, -.004)), lit) + f * .14 * math.sin(math.pi * lit), .30, .29, -UP - r * .25 * g - f * .5 * (1 - lit)); rods += [hip, kn, kn, e, e - UP * .04, e + f * .17 - UP * .045, sd, el, el, he]; hands.append(he)
    return dict(p=[U(v) for v in (*rods, nk + s * .12 + f * .03, *hands, hands[0] + Vector((-.018, .046, .004)))], yaw=round(math.degrees(yaw), 2), lit=round(lit, 4))


def export(rig, out, stem, tip=None):
    """tip: where the cigarette burns on the head at rest. without it the action has to carry a scene"""
    sc = bpy.context.scene; act = rig.animation_data.action; key = next((k for k in ('intro', 'win') if k in act), None); E = json.loads(act[key]) if key else None; end = E['end'] if E else sc.frame_end; roll = dice(7); r2 = lambda: roll() * 2 - 1; smoke = []; TIP = Vector(E['tip'] if E else tip)
    bone = lambda n: rig.matrix_world @ rig.pose.bones[n].matrix @ rig.data.bones[n].matrix_local.inverted(); H, G = [], []
    for f in range(1, end + 1): sc.frame_set(f); H.append(bone('head')); G.append(bone(E.get('hand', 'hand.L')) if E else None)

    def on(L, f, v): x = min(len(L), max(1, f)) - 1; i = int(x); p = L[i] @ v; return V(p if i == x else p.lerp(L[i + 1] @ v, x - i))
    def puff(f, p, v, life, s0, s1): w = roll() * 6; smoke.append(dict(f=round(f, 2), life=round(life, 2), s0=round(s0, 5), s1=round(s1, 5), w=round(w, 3), k=round(.5 + roll(), 3), p=U(p), v=U(v)))
    def steps(a, b, d):
        while a < b: yield a; a += d(a)
    if not E:      # the stance: now and then a thin line of smoke. it begins and ends within one round, so the loop has no seam
        n = end - 1 - 66
        for f in steps(24, n, lambda f: 1.5): k = math.sin(math.pi * (f - 24) / (n - 24)); puff(f + 1, on(H, f + 1, TIP), Vector((0, .15, .055)), 62, .004 * k, .0085 * k)
        data = dict(end=end, smoke=smoke)
    else:
        CIG = Vector(E['cig']); hand = Matrix(E['to_hand']); fl = E.get('flight'); a, b = E['show']['Cigarette_Hand']; flick = E.get('flick', 10 ** 6); rest = Matrix(E['rest']).inverted() if fl else None
        fly = [Matrix.Translation(k[:3]) @ Quaternion(k[3:7]).to_matrix().to_4x4() @ rest for k in fl] if fl else []
        def tip_at(f):
            if f >= flick: return on(fly, f - flick + 1, TIP)
            return on(G, f, hand @ TIP) if a <= f < b else on(H, f, TIP)
        lands = E.get('lands', []); loose = [(G[f - 1] @ hand) if f < min(b, flick) else fly[min(len(fly) - 1, f - flick)] for f in range(a, (end if fl else b - 1) + 1)]
        for f in steps(E['flame'][0] + 12 if 'flame' in E else -60, end + 48, lambda f: .6 if fl and lands[0] <= f < lands[0] + 40 else 1.5):
            if not (fl and flick <= f < lands[0]): puff(f, tip_at(f), Vector((0, .17, 0)), 62, .005, .013)
        for u in E.get('puffs', []):
            for i in range(7): x, y, z = r2() * .05, .15 + roll() * .1, .05 + r2() * .06; puff(u + i, on(H, u, TIP), Vector((x, y, z)), 40, .012, .034)
        B = E['blow']
        for f in steps(B[0], B[1], lambda f: .6):
            m = on(H, f, CIG); d = (on(H, f, CIG + Vector((0, -1, -.06))) - m).normalized(); s = 1.25 * math.sin(math.pi * min(1, (f - B[0] + 3) / (B[1] - B[0] + 3))) + .45; x, y, z = r2() * .10, r2() * .10 + .02, r2() * .10; puff(f, m + d * .055, d * s + Vector((x, y, z)), 54 + roll() * 26, .012, .105)
        chips = []
        for i, l in enumerate(lands[:2]):
            for _ in range(12 - 7 * i): p = tip_at(l); p.y = .012; x, y, z = r2() * .55, .35 + roll() * .75, r2() * .55 + .15; chips.append(dict(f=l, life=round(12 + roll() * 16, 2), p=U(p), v=U((x, y, z))))
        turn = lambda M: (lambda q: dict(p=U(V(M.translation)), q=dict(x=round(q.x, 5), y=round(-q.z, 5), z=round(q.y, 5), w=round(q.w, 5))))(M.to_quaternion())
        data = dict(end=end, hold=.8, lips=E['show']['Cigarette'], loose_from=a, loose=[turn(M) for M in loose], tip=[U(tip_at(f)) for f in range(1, end + 1)], smoke=smoke, chips=chips, flame=E.get('flame', []), puffs=E.get('puffs', []), spark=E.get('flicks', [0])[0], flick=E.get('flick', 0), land=lands[0] if lands else 0,
                    say=E['say'], line=E['line'], fight=E.get('fight', 0), turn=E.get('turn', 0), leave=E.get('leave', 0), calm=[dict(p=U(V(c[:3])), d=U((c[3], c[5], -c[4]))) for c in E.get('calm', [])], man_from=E['man'][0] if 'man' in E else 0, man=[walk(E, t, tip_at(t)) for t in range(E['man'][0], E['man'][3])] if 'man' in E else [])
        for c, s in zip(data['calm'], E.get('calm', [])): c['d'] = dict(x=round(-s[3], 6), y=round(s[5], 6), z=round(-s[4], 6))      # fractions of a millimetre
    (out / 'scenes').mkdir(exist_ok=True); (out / 'scenes' / f'{stem}.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8'); print('SCENE', stem, len(smoke), 'puffs', len(data.get('man', [])), 'frames of her man')
