"""python viewer.py <model/spec.json> [제목]     after `run.py final`: write <name>-viewer.html in the character folder, above model/
one file, opens with a double click, no internet. poses come from the GLB that `final` leaves in the work folder, motions from ../animation/<name>-*-model.blend"""
import base64, gzip, json, os, re, struct, subprocess, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True; HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parents[1] / 'dummy-3d-model/scripts'))
import numpy as np
from scipy.spatial import cKDTree
import importlib.util
q = importlib.util.spec_from_file_location('dummy_run', HERE.parents[1] / 'dummy-3d-model/scripts/run.py'); D = importlib.util.module_from_spec(q); q.loader.exec_module(D)
if len(sys.argv) < 2: sys.exit(__doc__)
sp = Path(sys.argv[1]).resolve(); C = sp.parent; name = json.loads(sp.read_text(encoding='utf-8'))['file_prefix'].removesuffix('-body'); title = sys.argv[2] if len(sys.argv) > 2 else C.parent.name.replace('-', ' ')


def bl(blend, mode, out):
    r = subprocess.run([str(x) for x in (D.blender(), '-b', '--factory-startup', '--disable-autoexec', blend, '-P', HERE / 'viewer_data.py', '--', mode, out)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', env=dict(os.environ, PYTHONUTF8='1'))
    if r.returncode or 'Traceback (most recent call last)' in r.stdout: sys.exit(r.stdout + f'\n!! {blend} failed')
    print(*[l for l in r.stdout.splitlines() if l.startswith(('clip', 'viewer data'))], sep='\n')


sounds = {}      # ../audio/<name>_<take>.wav: hit_light, hit_heavy, hit_finish, swing, fall
for f in sorted((C.parent / 'audio').glob('*_[0-9].wav')): sounds.setdefault(f.stem[:-2], []).append(base64.b64encode(f.read_bytes()).decode())
marks = C.parent / 'animation/marks.json'; marks = json.loads(marks.read_text(encoding='utf-8')) if marks.exists() else {}      # dust and blocks: when, at which bones, how big
pack = lambda b: base64.b64encode(gzip.compress(b, 9, mtime=0)).decode()
with tempfile.TemporaryDirectory() as t:
    t = Path(t); bl(C / f'{name}.blend', 'model', t); T = json.loads((t / 'toon.json').read_text()); B = dict(np.load(t / 'body.npz')); shade = (t / 'shade.png').read_bytes(); clips, bags, blows, scenes, travel = {}, {}, {}, {}, {}
    for f in sorted((C.parent / 'animation').glob(f'{name}-*-model.blend')): k = f.stem.removeprefix(name + '-').removesuffix('-model'); bl(f, 'clip', t / f'{k}.glb'); clips[k] = pack((t / f'{k}.glb').read_bytes()); b = t / f'{k}.glb.bag.glb'; bags.update({k: pack(b.read_bytes())} if b.exists() else {}); b = t / f'{k}.glb.blows.json'; blows.update({k: json.loads(b.read_text())} if b.exists() else {}); b = t / f'{k}.glb.scene.json'; scenes.update({k: json.loads(b.read_text(encoding='utf-8'))} if b.exists() else {}); b = t / f'{k}.glb.travel.json'; travel.update({k: json.loads(b.read_text())} if b.exists() else {})
w = D.ROOT / 'work' / f'{name}-body' / 'viewer.glb'
if not w.exists(): sys.exit(f'!! {w} is missing: run `run.py final` first')
g = w.read_bytes(); n = struct.unpack('<I', g[12:16])[0]; j = json.loads(g[20:20 + n]); body = next(x for x in j['nodes'] if x.get('name') == 'Body' and 'mesh' in x)
a = j['accessors'][j['meshes'][body['mesh']]['primitives'][0]['attributes']['POSITION']]; v = j['bufferViews'][a['bufferView']]; p = np.frombuffer(g, '<f4', a['count'] * 3, 28 + n + v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3)
d, i = cKDTree(B['co'].reshape(-1, 3)).query(np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1)); print(f'body match: worst {d.max() * 1000:.3f} mm')
if d.max() > 1e-3: sys.exit('!! viewer.glb and the .blend are not the same build: run `run.py final` first')
# the colour texture travels as a data: image. embedded GLB images load through blob: addresses, which Orca's HTML preview blocks
im = j['images'][0]; v = j['bufferViews'][im['bufferView']]; o = 28 + n + v.get('byteOffset', 0); tex = g[o:o + v['byteLength']]
for m in j['materials']: m.get('pbrMetallicRoughness', {}).pop('baseColorTexture', None)
for k in ('images', 'textures', 'samplers'): j.pop(k, None)
bn = g[28 + n:o] + bytes(v['byteLength']) + g[o + v['byteLength']:]; js = json.dumps(j).encode(); js += b' ' * (-len(js) % 4); g = struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(bn)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(bn), b'BIN\0') + bn
data = dict(tex=base64.b64encode(tex).decode(), toon=T, glb=pack(g), clips=clips, bags=bags, blows=blows, scenes=scenes, marks=marks, travel=travel, sounds=sounds, shade=base64.b64encode(shade).decode(), face=pack(B['face'][i].astype('<f4').tobytes()), ink=pack(B['ink'][i].astype('<f4').tobytes()))
A = HERE.parent / 'assets'; html = (A / 'viewer.html').read_text(encoding='utf-8')
for k, s in dict(TITLE=title, THREE=(A / 'three.bundle.js').read_text(encoding='utf-8').replace('</script', '<\\/script'), DATA=json.dumps(data)).items(): html = html.replace(f'%%{k}%%', s)
out = C.parent / f'{name}-viewer.html'; out.write_text(html, encoding='utf-8', newline='\n'); print(out, f'{out.stat().st_size / 1e6:.1f} MB')
