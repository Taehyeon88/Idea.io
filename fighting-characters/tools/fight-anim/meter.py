"""python meter.py <out folder> <frames folder> <label> <clock.json or -> [<frames folder> <label> <clock.json or ->]  [--crop x0,x1,y0,y1]
one or two clips side by side with a frame bar below, like the frame meter of Street Fighter 6. needs Pillow, not Blender.
writes numbered pictures for video.py and preview.webp, which plays at real speed in a browser"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
COLOR = {'S': (37, 125, 224), 'A': (244, 114, 48), 'H': (255, 214, 64), 'R': (0, 184, 148), 'T': (150, 120, 200), 'F': (160, 222, 205), '-': (190, 197, 196)}
a = sys.argv[1:]; box = (250, 1030, 40, 700)
if '--crop' in a: i = a.index('--crop'); box = tuple(int(x) for x in a[i + 1].split(',')); del a[i:i + 2]
out = Path(a[0]); out.mkdir(parents=True, exist_ok=True); clips = []
for d, label, clock in zip(a[1::3], a[2::3], a[3::3]): clips.append((sorted(Path(d).glob('[0-9][0-9][0-9][0-9].png')), label, [] if clock == '-' else [x for x in (json.loads(Path(clock).read_text(encoding='utf8')).get(n) for n in ('state', 'his')) if x]))
for f in out.glob('[0-9][0-9][0-9][0-9].png'): f.unlink()
long = max(len(c[0]) for c in clips); x0, x1, y0, y1 = box; W = 624; H = round(W * (y1 - y0) / (x1 - x0))
if H > 670: W = round(W * 670 / H); H = 670
font = next((ImageFont.truetype(f, 24) for f in ('C:/Windows/Fonts/malgunbd.ttf', '/System/Library/Fonts/AppleSDGothicNeo.ttc') if Path(f).exists()), ImageFont.load_default()); small = []
for i in range(long):
    page = Image.new('RGB', (1280, 720), (255, 255, 255)); left = (1280 - W * len(clips) - 12 * (len(clips) - 1)) // 2
    for k, (fs, label, state) in enumerate(clips):
        n = min(i, len(fs) - 1); x = left + k * (W + 12); y = (720 - H - 42) // 2; page.paste(Image.open(fs[n]).convert('RGB').crop((x0, y0, x1, y1)).resize((W, H), Image.LANCZOS), (x, y)); d = ImageDraw.Draw(page); d.text((x + 12, y + 8), label, fill=(25, 25, 25), font=font)
        for r, line in enumerate(state):      # hers, and his below it
            for j, s in enumerate(line): d.rectangle((x + j * W / long, y + H + 5 + 16 * r, x + (j + 1) * W / long, y + H + 18 + 16 * r), fill=COLOR[s])
        p = x + (n + .5) * W / long; d.rectangle((p - 2, y + H + 1, p + 1, y + H + 40), fill=(20, 20, 20))
    page.save(out / f'{i + 1:04d}.png'); small.append(page.crop((left, 0, 1280 - left, 720)).resize(((1280 - 2 * left) * 3 // 4, 540), Image.LANCZOS))
ms = [round((i + 1) * 1000 / 60) - round(i * 1000 / 60) for i in range(long)]; ms[0] += 300; ms[-1] += 500
small[0].save(out / 'preview.webp', save_all=True, append_images=small[1:], duration=ms, loop=0, quality=78, method=4); print('frames', long, 'preview', (out / 'preview.webp').stat().st_size // 1024, 'KB')
