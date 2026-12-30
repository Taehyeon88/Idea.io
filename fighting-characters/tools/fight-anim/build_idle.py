"""blender -b <dummy.blend> -P build_idle.py -- <out.blend>     stage + Torami Rei's breathing idle"""
import bpy, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene, stance
from rigkit import Clip, euler

out = scene.target(); rig = bpy.data.objects['Rig']; opp = scene.opponent(rig)
# slow breath in, a held moment, a slightly quicker breath out, then rest. frame LOOP + 1 equals frame 1
IN, TOP, OUT, LOW, LOOP = 14, 112, 136, 192, 214
SINE = ('SINE', 'EASE_IN_OUT')
c = Clip(rig, 'Rei_Idle')
# feet never move
stance.feet(c, 1); stance.feet(c, LOOP + 1)
Z = .848


def body(f, k, drop=0.): c.hips(f, (-.01, -.02, Z + .012 * k - drop), -34, 2, ease=SINE)
def trunk(bone, f, w, k, lean): c.turn(bone, f, euler(-8 * w, 2 * w - lean * k), SINE)
def shoulders(f, k): c.turn('clavicle.R', f, euler(0, 0, 5.5 * k), SINE); c.turn('clavicle.L', f, euler(0, 0, -5.5 * k), SINE)


# (part, delay): belly, chest, shoulders, then the fists arrive last. the top is a real stop, so every part has landed before OUT
for f, k in ((1, 0), (IN, 0), (TOP - 14, 1), (OUT, 1), (LOW, 0), (LOOP + 1, 0)): trunk('spine', f, .3, k, 1.6)
for f, k in ((1, 0), (IN + 8, 0), (TOP - 6, 1), (OUT, 1), (LOW, 0), (LOOP + 1, 0)): trunk('chest', f, .35, k, 2.2)
for f, k in ((1, 0), (IN + 12, 0), (TOP - 4, 1), (OUT, 1), (LOW + 2, 0), (LOOP + 1, 0)): trunk('upper_chest', f, .35, k, 1.6)
for f, k in ((1, 0), (IN + 18, 0), (TOP, 1), (OUT, 1), (LOW - 6, 0), (LOOP + 1, 0)): shoulders(f, k)
for f, k, d in ((1, 0, 0), (IN + 4, 0, 0), (TOP - 8, 1, 0), (OUT + 2, 1, 0), (LOW + 2, 0, .005), (LOOP + 1, 0, 0)): body(f, k, d)
for f, k in ((1, 0), (IN + 24, 0), (TOP + 6, 1), (OUT + 8, 1), (LOW + 10, 0), (LOOP + 1, 0)): stance.hands(c, f, .024 * k, -.006 * k)
c.gaze(list(range(1, LOOP + 1, 12)) + [LOOP + 1], -6, stance.BOW)

# the opponent stands still, so only her breath moves on screen
o = Clip(opp, 'Opponent_Guard', mirror=True)
for f in (1, LOOP + 1): scene.guard(o, f); stance.feet(o, f)
o.gaze([1, LOOP + 1], 0, 6)
scene.finish(out, rig, opp, LOOP, stance.RANGE, (('들숨', IN), ('멈춤', TOP), ('날숨', OUT), ('내쉰 상태', LOW)))
