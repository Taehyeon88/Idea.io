"""옷까지 입힌 모델을 기준 옆모습에 맞춘다. C/model/stand/build.py가 있어야 한다(examples/side-match를 복사해 고친 것)
python match.py C/model/spec.json          맞추고 확인 그림만 만든다
python match.py C/model/spec.json final    맞춘 모델을 검사하고 C/model/<이름>.blend, .glb, .fbx로 내보낸다. 뷰어와 유니티, 대기 자세는 이 파일을 읽는다
character-3d-model의 run.py를 다시 돌리면 맞추기 전 모델로 돌아가므로, 그 뒤에는 이것도 다시 돌린다"""
import importlib.util, json, os, shutil, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.stdout.reconfigure(encoding='utf-8'); SK = Path(__file__).resolve().parents[2]; C3, D3 = SK / 'character-3d-model/scripts', SK / 'dummy-3d-model/scripts'
sys.path.insert(0, str(D3)); q = importlib.util.spec_from_file_location('dummy_run', D3 / 'run.py'); D = importlib.util.module_from_spec(q); q.loader.exec_module(D)
if len(sys.argv) < 2 or sys.argv[2:] not in ([], ['final']): sys.exit(__doc__)
sp = Path(sys.argv[1]).resolve(); C = sp.parent; pre = json.loads(sp.read_text(encoding='utf-8'))['file_prefix']
if pre != Path(pre).name or pre in ('', '.', '..'): sys.exit(f'!! file_prefix는 폴더 없이 이름만 적는다: {pre}')
w = D.ROOT / 'work' / pre; src, build, out, pic = w / 'character.blend', C / 'stand/build.py', w / 'stand.blend', w / 'stand.png'
if not build.exists(): sys.exit(f'!! {build}가 없다. examples/side-match를 복사해 이 캐릭터에 맞게 고친다')
if not src.exists(): sys.exit(f'!! {src}가 없다. character-3d-model의 run.py를 먼저 돌린다')


def bl(label, cwd, blend, *a):
    print('==', label, flush=True); env = dict(os.environ, PYTHONPATH=os.pathsep.join((str(C3), str(D3))), PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
    r = subprocess.run([str(x) for x in (D.blender(), '-b', '--factory-startup', '--disable-autoexec', '--python-use-system-env', '--python-exit-code', 1, blend, *a)], cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    if r.returncode or 'Traceback (most recent call last)' in r.stdout or 'VERIFY FAIL' in r.stdout: sys.exit(r.stdout[-3500:] + f'\n!! {label} failed')
    return r.stdout


for f in (out, pic): f.unlink(missing_ok=True)      # an old result must not pass for a new one
bl('fit to the side drawing', w, src, '-P', build, '--', out, pic)
if not out.exists() or not pic.exists(): sys.exit('!! build.py가 stand.blend나 stand.png를 남기지 않았다')
print('원화와 나란히 놓고 본다:', pic)
if len(sys.argv) > 2:
    # the fitting mutes the IK so it can undo the pose. the finished file needs it back
    # everything is made and checked in a folder of its own. the real files change only after that, so a failure leaves them as they were
    name = pre.removesuffix('-body'); st = w / 'stand-final'; shutil.rmtree(st, ignore_errors=True); (st / 'tmp').mkdir(parents=True)
    o = bl('check and export', st / 'tmp', out, '--python-expr', "import bpy\nfor b in bpy.data.objects['Rig'].pose.bones:\n    for c in b.constraints: c.mute = False", '-P', C3 / 'finish.py', '--', st, name)
    if 'VERIFY PASS' not in o: sys.exit(o[-3500:] + '\n!! the check did not finish')
    new = [(st / f'{name}.{e}', C / f'{name}.{e}') for e in ('blend', 'glb', 'fbx')] + [(st / 'tmp/viewer.glb', w / 'viewer.glb')]
    for a, b in new: shutil.copy(a, f'{b}.new')
    for _, b in new: os.replace(f'{b}.new', b)
    shutil.rmtree(st, ignore_errors=True); print('VERIFY PASS'); print('내보낸 곳:', C)
