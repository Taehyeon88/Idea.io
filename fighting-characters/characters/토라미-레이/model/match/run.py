"""원화 맞춤을 다시 계산한다: 원화에서 선 뽑기 → 대기 자세로 세우기 → 윤곽 맞추기. 결과는 lines.json과 fit.npz
python run.py <작업 폴더>     작업 폴더에는 character-3d-model의 build_model.py가 여는 model.blend가 있어야 한다.
이 스크립트를 돌리는 파이썬에 OpenCV, SciPy, scikit-image가 필요하다. 모델을 만들 때는 필요 없다"""
import os, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[3]; W = Path(sys.argv[1]).resolve(); C3, D3 = ROOT / '.claude/skills/character-3d-model/scripts', ROOT / '.claude/skills/dummy-3d-model/scripts'; sys.dont_write_bytecode = True
import importlib.util
q = importlib.util.spec_from_file_location('dummy_run', D3 / 'run.py'); D = importlib.util.module_from_spec(q); sys.path.insert(0, str(D3)); q.loader.exec_module(D)
subprocess.run([sys.executable, '-B', HERE / 'trace.py', W], check=True)
env = dict(os.environ, PYTHONPATH=os.pathsep.join(map(str, (C3, D3))), PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1', MATCH_DUMP=str(W / 'pose.npz'))
r = subprocess.run([str(D.blender()), '-b', '--factory-startup', '--disable-autoexec', '--python-use-system-env', 'model.blend', '-P', str(C3 / 'build_model.py'), '--', str(HERE.parent / 'character.py')], cwd=W, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
if 'DUMPED' not in r.stdout: sys.exit(r.stdout[-3000:])
subprocess.run([sys.executable, '-B', HERE / 'fit.py', W], check=True); print('확인 그림:', *[W / f for f in ('trace.png', 'trace_face.png', 'trace_front.png', 'fit.png')], sep='\n   ')
