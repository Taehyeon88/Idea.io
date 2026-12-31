"""reshape the base body to spec.json (numpy only) -> s2.npz

Every body shares the base mesh's vertex order. So the reference character is always rebuilt too, and its vertex
positions ("canonical", vc) decide WHERE things happen: garment borders, hairline, bust and seat weights.
The numbers in the code stay valid for any height or build; the spec only says HOW MUCH.
"""
from common import *
import face
d = load_base(); CO = d['co']; W0 = d['W']; names = [str(n) for n in d['names']]; H = d['head']; T = d['tail']
fs = d['fs']; F = d['faces']; mir = d['mir']
REF = json.load(open('reference-spec.json', encoding='utf-8')); SPEC = json.load(open('spec.json', encoding='utf-8'))
FING = ('index', 'middle', 'ring', 'pinky', 'thumb'); isf = lambda n: n.split('_')[0] in FING
base = {n[:-2] if n.endswith('.L') else n: i for i, n in enumerate(names) if not n.endswith('.R')}
ends = dict(hips='spine', spine='chest', chest='upper_chest', upper_chest='neck', neck='head', clavicle='upper_arm',
            upper_arm='forearm', forearm='hand', thigh='shin', shin='foot', foot='toes')
u = lambda v: v / np.linalg.norm(v)


def frame(y):
    y = u(y); x = np.array([1., 0, 0]); x = u(x - y * (x @ y)); return np.stack([x, y, np.cross(x, y)], 1)


def linear(S):
    """face sculpt, then one affine map per bone (length from joints, width/depth from girth), blended by skin weights"""
    co, dead, rim = face.sculpt(CO, S['face'], fs, F, mir); W = W0.copy(); B = S['body']
    # the jaw must follow the skull: heat weights give it some neck, which tilts the chin whenever the neck changes
    kj = smooth(-co[:, 1], .045, .080) * smooth(co[:, 2], 1.408, 1.432); iH = names.index('head')
    for nm in ('neck', 'upper_chest', 'clavicle.L', 'clavicle.R'):
        q = names.index(nm); mv = W[:, q] * kj; W[:, q] -= mv; W[:, iH] += mv
    P = {k: np.array(v, float) for k, v in B['joints'].items()}; along = lambda n: u(T[base[n]] - H[base[n]])
    P['forearm'] = P['upper_arm'] + along('upper_arm') * B['upper_arm_length']
    P['hand'] = P['forearm'] + along('forearm') * B['forearm_length']
    HS, hs, ft = B['hand_scale'], B['head_scale'], B['finger_thickness']
    for n in base:
        if n not in P: P[n] = P['hand'] + (H[base[n]] - H[base['hand']]) * HS
    A = {}
    for n, i in base.items():
        if isf(n):
            fr = frame(T[i] - H[i]); k = 1. if n == 'thumb_1' else ft
            A[n] = (fr @ np.diag([HS * k, HS, HS * k]) @ fr.T, H[i], P[n])
        elif n in ('hand', 'head', 'toes'):
            A[n] = (np.eye(3) * dict(hand=HS, head=hs, toes=B['foot_scale'])[n], H[i], P[n])
        else:
            g = B['girth'].get(n, [B['foot_scale']] * 2)
            v0 = (T[i] if n == 'foot' else H[base[ends[n]]]) - H[i]; v1 = P[ends[n]] - P[n]
            A[n] = (frame(v1) @ np.diag([g[0], np.linalg.norm(v1) / np.linalg.norm(v0), g[1]]) @ frame(v0).T, H[i], P[n])
    v = np.zeros_like(co); hh = np.zeros_like(H); tt = np.zeros_like(T)
    for i, n in enumerate(names):
        sg = np.array([-1, 1, 1.]) if n.endswith('.R') else np.ones(3); M, a, p = A[n[:-2] if n[-2] == '.' else n]
        f = lambda q: (((q * sg - a) @ M.T) + p) * sg
        v += W[:, i:i + 1] * f(co); hh[i] = f(H[i]); tt[i] = f(T[i])
    dz = v[:, 2].min(); eye = (face.center(S['face']) - A['head'][1]) * hs + A['head'][2]
    print(f"{S['name']}: soles moved {-dz * 1000:.1f} mm to the floor")
    for q in (v, hh, tt): q[:, 2] -= dz
    eye[2] -= dz
    return dict(v=v, W=W, head=hh, tail=tt, eye=eye, dead=np.array(sorted(dead)), rim=rim)


E = edges(F); deg = np.bincount(E.ravel(), minlength=len(CO))[:, None]


def lap(v):
    s = np.zeros_like(v); np.add.at(s, E[:, 0], v[E[:, 1]]); np.add.at(s, E[:, 1], v[E[:, 0]]); return s / deg


def relax(v, w, n):
    """Taubin smoothing. plain Laplacian smoothing eats volume (it silently ate 5 cm of bust once)"""
    for _ in range(n): v = v + (lap(v) - v) * w[:, None] * .5; v = v - (lap(v) - v) * w[:, None] * .52
    return v


def volumes(L, S, rec=None):
    """bust, cloth bridge, seat, smoothing. weights are recorded on the reference pass and reused, amounts from the spec"""
    v = L['v'].copy(); W = L['W']; first = rec is None; rec = {} if first else rec
    def once(k, f):
        if first: rec[k] = f()
        return rec[k]
    folded = lambda: np.stack([np.abs(v[:, 0]), v[:, 1], v[:, 2]], 1)
    armw = sum(W[:, i] for i, n in enumerate(names) if n[:-2] in ('upper_arm', 'forearm', 'hand') or isf(n))
    torso = 1 - np.clip(armw * 1.3, 0, 1); C0 = np.array([.086, -.105, 1.262])
    def wb():
        q = folded() - C0; rz = np.where(q[:, 2] > 0, .112, .090)
        return np.exp(-((q[:, 0] / .082) ** 2 + (q[:, 2] / rz) ** 2) ** 1.3) * smooth(-v[:, 1], .055, .12) * torso
    w = once('bust', wb); cen = lambda: (folded() * w[:, None]).sum(0) / w.sum(); c = C0 + cen() - once('cen', cen)
    q = folded() - c; r = q + (q * S['bust']['scale'] + np.array(S['bust']['offset']) - q) * w[:, None] + c
    v = np.stack([np.where(np.abs(v[:, 0]) < 1e-5, 0, r[:, 0]) * np.where(v[:, 0] < 0, -1, 1), r[:, 1], r[:, 2]], 1)
    # cloth spans between the two apexes instead of following the cleavage
    X = np.abs(v[:, 0]); z = v[:, 2]; y = v[:, 1].copy()
    sel = once('sel', lambda: (z > 1.12) & (z < 1.40) & (X < .12) & (v[:, 1] < -.03))
    fz = once('fz', lambda: smooth(z, 1.12, 1.2) * (1 - smooth(z, 1.30, 1.40))) * S['bust']['bridge']
    for i in np.where(sel)[0]:
        k = sel & (np.abs(z - z[i]) < .012); yy = v[k, 1]; xx = X[k]; j = yy.argmin()
        if X[i] < xx[j]: t = X[i] / xx[j]; y[i] = min(y[i], y[i] * (1 - fz[i]) + (yy[j] + .022 * (1 - t * t)) * fz[i])
    v[:, 1] = y
    v[:, 1] += S['seat_offset'] * once('seat', lambda: np.exp(-((v[:, 2] - .935) / .105) ** 2) * smooth(v[:, 1], .02, .12) * (armw < .3))
    v = relax(v, once('chest', lambda: smooth(v[:, 2], 1.10, 1.16) * (1 - smooth(v[:, 2], 1.38, 1.43)) * torso * smooth(-v[:, 1], .03, .08)), 14)
    ball = lambda c, r: np.exp(-(((folded() - np.array(c)) / r) ** 2).sum(1))
    v = relax(v, once('armpit', lambda: ball([.165, .01, 1.36], .07)), 6)
    v = relax(v, once('crotch', lambda: ball([.03, .01, .835], .06)), 8)
    return (v + v[mir] * [-1, 1, 1]) / 2, rec, armw, torso


LR = linear(REF); LT = linear(SPEC); vc, rec, armw, torso = volumes(LR, REF); v = volumes(LT, SPEC, rec)[0]
i = names.index('head')
# canonical height -> real height along the body, for the belt
zs = [(0, 0)] + sorted((LR['head'][base[n]][2], LT['head'][base[n]][2]) for n in
                       ('foot', 'shin', 'thigh', 'hips', 'spine', 'chest', 'upper_chest', 'neck', 'head')) + [(vc[:, 2].max(), v[:, 2].max())]
np.savez('s2.npz', v=v, vc=vc, W=LT['W'], E=E, torso=torso, head=LT['head'], tail=LT['tail'], headc=LR['head'], tailc=LR['tail'],
         eyeC=LT['eye'], eyeR=face.ER * SPEC['body']['head_scale'], rim=LT['rim'], dead=LT['dead'],
         head_k=SPEC['body']['head_scale'] / REF['body']['head_scale'], head_pivot=LT['head'][i], headc_pivot=LR['head'][i],
         zc=[a for a, _ in zs], zn=[b for _, b in zs],
         depth_k=SPEC['body']['girth']['hips'][1] / REF['body']['girth']['hips'][1],
         hand_ratio=SPEC['body']['hand_scale'] / REF['body']['hand_scale'])

# ---- report. bust and ribs read up to 2.5 cm wider than the smoothed surface; compare.py prints the visible widths
cm = lambda a: round(float(a) * 100, 1); top = v[:, 2].max()
chin = v[(np.abs(v[:, 0]) < .004) & (vc[:, 1] < -.085) & (vc[:, 2] > 1.47), 2].min()
print(f'height {cm(top)} cm, chin {cm(chin)} cm, {top / (top - chin):.2f} heads')


def dims(z, sel):
    r = v[sel & (np.abs(vc[:, 2] - z) < .012)]
    return f'real z {cm(r[:, 2].mean()):6}  = outfit height {z:.3f}  width {cm(np.ptp(r[:, 0])):5}  depth {cm(np.ptp(r[:, 1])):5}'


for n, z in (('bust', 1.265), ('ribs', 1.18), ('waist', 1.12), ('belt', 1.07)): print(f'  {n:6}', dims(z, armw < .5))      # a tighter arm limit drops the sides of the chest
print('  hip   ', dims(.94, torso > .9))      # the A-pose hands are at this height
for n, z in (('thigh', .70), ('knee', .495), ('calf', .36), ('ankle', .11)): print(f'  {n:6}', dims(z, (v[:, 0] > 0) & (armw < .05)))
