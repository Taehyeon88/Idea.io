"""원화를 이 PC의 ComfyUI + Anima로 뽑는다. 그림은 밖으로 나가지 않는다. 먼저 ComfyUI를 켠다(references/image-generation.md)
python draw.py 프롬프트.txt 저장할/앞부분 [--seeds 1 2 3 4] [--size 832 1216]          글만으로 새로 뽑기
python draw.py 프롬프트.txt 저장할/앞부분 --init 밑그림.png [--denoise .5]              밑그림을 다시 그리기. 낮을수록 밑그림이 남는다
python draw.py 프롬프트.txt 저장할/앞부분 --init 그림.png --mask 마스크.png --denoise .7  흰 곳만 다시 그리기. 나머지는 픽셀 그대로 둔다
끝나면 후보를 한 장에 모은 <앞부분>-sheet-<시드들>.jpg도 만든다. 같은 이름의 그림이 있으면 멈춘다. 덮어쓰려면 --force"""
import argparse, sys, urllib.request
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter
sys.dont_write_bytecode = True; sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'character-3d-model/scripts'))
import anima

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('prompt'); p.add_argument('out')
p.add_argument('--seeds', type=int, nargs='+', default=[1, 2, 3, 4]); p.add_argument('--size', type=int, nargs=2, default=[832, 1216]); p.add_argument('--init'); p.add_argument('--mask'); p.add_argument('--denoise', type=float); p.add_argument('--force', action='store_true')
a = p.parse_args()
if a.mask and not a.init: p.error('--mask는 --init과 함께 쓴다')
out = Path(a.out); old = [f for f in (Path(f'{out}-{s}.png') for s in a.seeds) if f.exists()]
if old and not a.force: sys.exit(f'이미 있는 그림이다: {", ".join(f.name for f in old)}. 새 이름을 쓰거나 --force를 붙인다')
text = Path(a.prompt).read_text(encoding='utf-8').strip(); init = Image.open(a.init).convert('RGB') if a.init else None; mask = Image.open(a.mask).convert('L') if a.mask else None
if mask and mask.size != init.size: sys.exit(f'마스크 {mask.size}와 그림 {init.size}의 크기가 다르다')
try: urllib.request.urlopen(anima.U + '/system_stats', timeout=5).read()
except OSError: sys.exit(f'ComfyUI가 {anima.U}에서 응답하지 않는다. references/image-generation.md의 "서버 실행"대로 먼저 켠다')
out.parent.mkdir(parents=True, exist_ok=True); soft = None
if mask:      # fades inside the mask only. lines too thin to fade keep a hard edge, or they would vanish
    core = mask.filter(ImageFilter.MinFilter(7)); soft = ImageChops.lighter(ImageChops.darker(mask, core.filter(ImageFilter.GaussianBlur(3))), ImageChops.subtract(mask, core.filter(ImageFilter.MaxFilter(9))))
res = []
for s in a.seeds:
    im = anima.gen(text, [s], None, init, mask.convert('RGB') if mask else None, a.denoise if a.denoise is not None else (.5 if init else 1.), tuple(a.size))[0]
    # the VAE shifts every pixel a little, so the part outside the mask is put back from the original
    if mask: im = Image.composite(im.resize(init.size), init, soft)
    f = Path(f'{out}-{s}.png'); im.save(f); res.append((s, im)); print(f, flush=True)
h = 760; ims = [im.resize((im.width * h // im.height, h)) for _, im in res]; sheet = Image.new('RGB', (sum(i.width for i in ims), h + 26), 'white'); x = 0; d = ImageDraw.Draw(sheet)
for (s, _), i in zip(res, ims): sheet.paste(i, (x, 26)); d.text((x + 8, 7), f'seed {s}', fill='black'); x += i.width
f = f'{out}-sheet-{"_".join(map(str, a.seeds))}.jpg'; sheet.save(f, quality=88); print(f)
