"""python run.py <model/spec.json> [check|final]     spec.json: the dummy's settings, character.py beside it: hair, clothes, props
check  rebuild the dummy, dress it, take pictures
final  also write <name>.blend/.glb/.fbx and preview images beside the spec, and re-import the GLB"""
import json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; DUMMY = HERE.parents[1] / 'dummy-3d-model' / 'scripts'; sys.path[:0] = [str(HERE), str(DUMMY)]; sys.dont_write_bytecode = True
import importlib.util
q = importlib.util.spec_from_file_location('dummy_run', DUMMY / 'run.py'); D = importlib.util.module_from_spec(q); q.loader.exec_module(D)
if len(sys.argv) < 2: sys.exit(__doc__)
sp = Path(sys.argv[1]).resolve(); mode = sys.argv[2] if len(sys.argv) > 2 else 'check'; src = sp.parent / 'character.py'
if not src.exists(): sys.exit(f'{src} is missing: copy the example from the skill and rewrite it for this character')
r = subprocess.run([sys.executable, '-B', str(DUMMY / 'run.py'), str(sp), mode])
if r.returncode: sys.exit(r.returncode)
pre = json.loads(sp.read_text(encoding='utf-8'))['file_prefix']; w = D.ROOT / 'work' / pre; name = pre.removesuffix('-body')
for f in [*w.glob('k_*.png'), *w.glob('c3_*.png'), *w.glob('check_*3d.png'), w / 'character.blend']: f.unlink(missing_ok=True)


def bl(script, label, blend, *a):
    # both script folders on the path, whatever PYTHONPATH the dummy runner sets
    import os
    cmd = [D.blender(), '-b', '--factory-startup', '--disable-autoexec', '--python-use-system-env', blend, '-P', HERE / f'{script}.py', '--', *a]; env = dict(os.environ, PYTHONPATH=os.pathsep.join((str(HERE), str(DUMMY))), PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1'); print('==', label, flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=w, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace'); print('\n'.join('   ' + l for l in r.stdout.splitlines() if not D.NOISE.search(l)), flush=True)
    if r.returncode or 'Traceback (most recent call last)' in r.stdout or 'VERIFY FAIL' in r.stdout: sys.exit(f'!! {label} failed')


bl('build_model', 'dress the dummy', 'model.blend', src); D.sh([sys.executable, HERE / 'sheets.py', sp.parent], w, 'sheets')
S = dict(check_compare='compare', check_turn='turnaround', check_head='head', check_poses='poses', check_stages='stages'); print('\nlook at these before changing anything:', *[w / f'{k}.png' for k in (*S, 'check_clay') if (w / f'{k}.png').exists()], sep='\n   ')
if mode == 'final':
    bl('finish', 'check and export', 'character.blend', sp.parent, name)
    for f in sp.parent.glob('*.blend1'): f.unlink()
    for k, v in S.items():
        if (w / f'{k}.png').exists(): shutil.copy(w / f'{k}.png', sp.parent / f'model-{v}.png')
    print('\nwritten to', sp.parent, '\ncheck the re-imported model too:', w / 'v3_glb.png')
