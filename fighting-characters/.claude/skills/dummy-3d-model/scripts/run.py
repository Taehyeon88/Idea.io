"""one entry point: python run.py <spec.json> [check|final]      python run.py setup

check  (default) shape -> paint -> build -> quick shots -> overlays -> rig checks. repeat this while tuning the spec
final  check, then write .blend/.glb/.fbx and preview sheets next to the spec, and re-import both exports
setup  only download and prepare the base mesh

Working files live in the system temp folder (or $DUMMY3D_WORK), never in the repo."""
import sys, os, json, glob, re, shutil, subprocess, hashlib, tempfile, urllib.request, zipfile
from pathlib import Path
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding='utf-8', errors='replace')
HERE = Path(__file__).resolve().parent; REFSPEC = HERE.parent / 'assets' / 'reference-spec.json'; sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
URL = 'https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip'
SHA = '811f43accbb31a88266d932f8f5563b2d13586fca0ba2693aad1f5fe582b3515'
ROOT = Path(os.environ.get('DUMMY3D_WORK') or Path(tempfile.gettempdir()) / 'dummy-3d-model')
NOISE = re.compile(r"^(Blender |Read |Saved|Info: (Saved|Deleted)|Fra:|Time:)|\| (Read blend|Saved:|WARNING Invalid driver)|Deprecat|use_nodes|\| INFO|^\s*INFO|^FBX export|^export finished|bpy\.data\.armatures|FBX version|vertex weights limited|pole -?[\d.]+ err 0\.0$|^hinge |^\s*$")


def blender():
    ver = lambda p: [int(x) for x in re.findall(r'\d+', Path(p).parent.name)]
    c = [os.environ.get('BLENDER')] + sorted(glob.glob('C:/Program Files/Blender Foundation/Blender */blender.exe'), key=ver, reverse=True) + [shutil.which('blender')]
    c = [x for x in c if x and os.path.exists(x)]
    return c[0] if c else sys.exit('Blender not found. Install 5.x, or set the BLENDER environment variable to blender.exe')


def sh(cmd, cwd, label):
    print(f'== {label}', flush=True); env = dict(os.environ, PYTHONPATH=str(HERE), PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    print('\n'.join('   ' + l for l in r.stdout.splitlines() if not NOISE.search(l)), flush=True)
    # Blender exits 0 even when a script raises, so the traceback has to be looked for
    if r.returncode or 'Traceback (most recent call last)' in r.stdout or 'VERIFY FAIL' in r.stdout: sys.exit(f'!! {label} failed')


def bl(script, cwd, label, blend=None, *args):
    sh([blender(), '-b', '--factory-startup', '--disable-autoexec', '--python-use-system-env', *([blend] if blend else []), '-P', HERE / f'{script}.py', *(['--', *args] if args else [])], cwd, label)


def setup():
    b = ROOT / 'base'; b.mkdir(parents=True, exist_ok=True)
    if (b / 's1.npz').exists(): return b
    z = b / 'bundle.zip'
    if not z.exists():
        print('downloading the base mesh bundle (50 MB)', flush=True); urllib.request.urlretrieve(URL, f'{z}.part'); os.replace(f'{z}.part', z)
    if hashlib.sha256(z.read_bytes()).hexdigest() != SHA: z.unlink(); sys.exit('bundle hash mismatch: run again; if it repeats, the file changed upstream')
    with zipfile.ZipFile(z) as f: (b / 'bundle.blend').write_bytes(f.read(next(x for x in f.namelist() if x.endswith('human_base_meshes_bundle.blend'))))
    bl('extract_base', b, 'extract base mesh and skin weights', 'bundle.blend'); return b


def sheet(files, out, cols):
    from PIL import Image
    ims = [Image.open(f).convert('RGB') for f in files]; w = max(i.width for i in ims); h = max(i.height for i in ims)
    s = Image.new('RGB', (w * cols, h * -(-len(ims) // cols)))
    for n, i in enumerate(ims): s.paste(i, (n % cols * w, n // cols * h))
    s.save(out, optimize=True)


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    for m in ('numpy', 'scipy', 'PIL'):
        try: __import__(m)
        except ImportError: sys.exit(f'missing python package: {m} (pip install numpy scipy pillow)')
    b = setup()
    if sys.argv[1] == 'setup': return print('base ready:', b)
    mode = sys.argv[2] if len(sys.argv) > 2 else 'check'
    from common import merge
    sp = Path(sys.argv[1]).resolve(); own = json.loads(sp.read_text(encoding='utf-8')); ref = json.loads(REFSPEC.read_text(encoding='utf-8'))
    def unknown(o, r, path=''):
        for k, v in o.items():
            if k == 'notes' or path == 'references.': continue
            if k not in r: yield path + k
            elif isinstance(v, dict) and isinstance(r[k], dict): yield from unknown(v, r[k], f'{path}{k}.')
    if bad := list(unknown(own, ref)): sys.exit(f'unknown spec keys (typo?): {bad}')
    if missing := [k for k in ('name', 'file_prefix', 'references', 'body') if k not in own]: sys.exit(f'spec needs its own: {missing}')
    spec = merge(ref, own); spec['references'] = own['references']      # never inherit the reference character's drawings
    w = ROOT / 'work' / spec['file_prefix']; w.mkdir(parents=True, exist_ok=True)
    for f in [*w.glob('*.png'), *w.glob('model.blend*'), w / 's2.npz']: f.unlink(missing_ok=True)      # or a failed step leaves last run's result looking fresh
    for f in ('s1.npz', 'uv.npz'): shutil.copy(b / f, w / f)
    (w / 'spec.json').write_text(json.dumps(spec, ensure_ascii=False), encoding='utf-8'); shutil.copy(REFSPEC, w / 'reference-spec.json')
    sh([sys.executable, HERE / 'shape.py'], w, 'shape'); sh([sys.executable, HERE / 'paint.py'], w, 'paint')
    bl('build', w, 'build, rig, IK, poses'); bl('render', w, 'quick shots', 'model.blend', 'shots')
    sh([sys.executable, HERE / 'compare.py', sp.parent], w, 'compare with drawings')
    files = lambda k: sorted(str(p) for p in w.glob(k))
    sheet(files('q_body?.png') + files('q_torso?.png'), w / 'check_body.png', 6)
    sheet(files('q_head?.png') + files('q_pose?.png') + files('q_fist?.png'), w / 'check_detail.png', 3)
    bl('verify', w, 'verify rig', 'model.blend', 'blend')
    print('\nlook at these before changing anything:', *[w / f for f in ('cmp_zoom.png', 'cmp_front.png', 'cmp_left.png', 'check_body.png', 'check_detail.png') if (w / f).exists()], sep='\n   ')
    if mode != 'final': return
    out = sp.parent; bl('export', w, 'export', 'model.blend', out, spec['file_prefix'])
    for f in out.glob('*.blend1'): f.unlink()
    for e in ('glb', 'fbx'): bl('verify', w, f're-import {e}', None, out / f"{spec['file_prefix']}.{e}")
    bl('render', w, 'final renders', 'model.blend', 'final')
    for k, c in (('turn', 4), ('pose', 3), ('detail', 3)): sheet(files(f'z_{k}?.png'), out / f"preview-{dict(turn='turnaround', pose='poses', detail='detail')[k]}.png", c)
    for a, c in (('cmp_front', 'compare'), ('cmp_left', 'compare-side')):
        if (w / f'{a}.png').exists(): shutil.copy(w / f'{a}.png', out / f'preview-{c}.png')
    print('\nwritten to', out, '\ncheck the re-imported shoulder too:', w / 'v_glb_shoulder.png')


if __name__ == '__main__': main()
