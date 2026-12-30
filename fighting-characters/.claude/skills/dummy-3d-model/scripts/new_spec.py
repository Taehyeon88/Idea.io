"""write a starter spec: python new_spec.py out/spec.json --name Hana_Aoi --height 1.62 --heads 6.3 [--front path --left path]

Joints and girths of the reference body are scaled to the height, the head is sized for the head count, and the trunk is
squeezed so the neck still fits under the chin. It is only a sane starting point: measure the drawings and correct it."""
import argparse, json, os
from pathlib import Path
p = argparse.ArgumentParser(); p.add_argument('out'); p.add_argument('--name', required=True, help='ASCII, used for the Blender collection'); p.add_argument('--height', type=float, required=True)
p.add_argument('--heads', type=float, required=True); p.add_argument('--front'); p.add_argument('--left'); a = p.parse_args()
if not a.name.isascii(): p.error('--name must be ASCII')
R = json.loads((Path(__file__).resolve().parent.parent / 'assets' / 'reference-spec.json').read_text(encoding='utf-8')); B = R['body']
H0, HEADS0 = 1.780, 6.78; k = a.height / H0; q = (a.height / a.heads) / (H0 / HEADS0); J = {n: [round(c * k, 4) for c in v] for n, v in B['joints'].items()}
hz = a.height - (H0 - B['joints']['head'][2]) * q; J['head'][2] = round(hz, 4)
n0 = B['joints']['neck'][2] * k; n1 = hz - .093 * k; h0 = J['hips'][2]      # new neck base; everything between hips and neck follows
for n in ('spine', 'chest', 'upper_chest', 'clavicle', 'upper_arm', 'neck'): J[n][2] = round(h0 + (J[n][2] - h0) * (n1 - h0) / (n0 - h0), 4)
body = dict(joints=J, upper_arm_length=round(B['upper_arm_length'] * k, 4), forearm_length=round(B['forearm_length'] * k, 4), head_scale=round(B['head_scale'] * q, 4),
            hand_scale=round(B['hand_scale'] * k, 4), foot_scale=round(B['foot_scale'] * k, 4), finger_thickness=B['finger_thickness'], girth={n: [round(c * k, 3) for c in v] for n, v in B['girth'].items()})
out = Path(a.out).resolve(); rel = lambda f: os.path.relpath(f, out.parent).replace('\\', '/') if f else None
spec = dict(name=a.name, file_prefix=a.name.lower().replace('_', '-') + '-body', references=dict(front=rel(a.front), left=rel(a.left), front_center_px=None, left_neck_px=None, left_turn_deg=0), body=body,
            bust=dict(scale=[1.2, 1.2, 1.1], offset=[0, 0, 0], bridge=.75), seat_offset=0, face=R['face'], outfit=R['outfit'], hair=R['hair'], colors=R['colors'])
if out.exists(): p.error(f'{out} already exists')
out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding='utf-8'); print('wrote', out)
print(f'''next:
- left_neck_px: pixel column of the neck centre in the left drawing, read {(n1 * .7 + hz * .3) * 100:.0f} cm above the floor
- joints and girths are the reference character's proportions scaled to this height, NOT measured: correct them from the drawings
- face, outfit, hair and colors are COPIED from the reference character (sleeveless top, wraps, belt, barefoot, right-side fringe): review every key''')
