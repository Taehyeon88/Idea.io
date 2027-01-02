"""python make_words.py <Assets/Characters/이름>     FIGHT, 그 밑의 먹 붓질, 대사를 그림으로 만든다. 대사는 scenes/*.json에서 읽는다. Pillow와 윈도우의 글꼴이 필요하다
브라우저 보기(viewer.html)의 word, brush, say와 같은 모양이다"""
import json, math, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
if len(sys.argv) < 2: sys.exit(__doc__)
D = Path(sys.argv[1]); O = D / 'words'; O.mkdir(exist_ok=True); INK, PAPER, CORAL = '#141318', '#FAF6EE', '#D55766'; FONTS = Path('C:/Windows/Fonts')


def dice(s):
    M = 0xFFFFFFFF
    while True: s = (s + 0x6D2B79F5) & M; t = ((s ^ s >> 15) * (1 | s)) & M; t = ((t + (((t ^ t >> 7) * (61 | t)) & M)) & M) ^ t; yield (t ^ t >> 14) / 4294967296


def text(s, font, size, rims, pad=40, slant=0.):
    f = ImageFont.truetype(str(FONTS / font), size); l, t, r, b = f.getbbox(s); w, h = r - l + 2 * pad + int(slant * (b - t)), b - t + 2 * pad; im = Image.new('RGBA', (w, h), (20, 19, 24, 0)); d = ImageDraw.Draw(im)
    for c, k in rims: d.text((pad - l, pad - t), s, font=f, fill=c, stroke_width=k, stroke_fill=c)
    return im.transform(im.size, Image.AFFINE, (1, slant, -slant * (h - pad), 0, 1, 0), Image.BICUBIC) if slant else im


text('FIGHT', 'impact.ttf', 480, ((INK, 22), (PAPER, 10), (CORAL, 0)), 50, .23).save(O / 'fight.png')
r = dice(41); v = lambda a, b: a + (b - a) * next(r); K = 2; im = Image.new('RGBA', (1600 * K, 200 * K), (20, 19, 24, 0)); d = ImageDraw.Draw(im)
for i in range(46):
    y = i / 45 * 2 - 1; e = math.sqrt(1 - y * y * .96); a = 70 - 60 * e * v(.6, 1); b = 900 + 640 * e * v(.55, 1); h = v(2.5, 5); q = 100 + y * 52; w = lambda u: q - 26 * math.sin(u / 1600 * math.pi) + 18 * u / 1600; g = lambda u: h * (1 - .75 * (u - a) / (b - a)); X = [a + 40 * k for k in range(int((b - a) / 40) + 1)] + [b]
    d.polygon([(u * K, (w(u) - g(u)) * K) for u in X] + [(u * K, (w(u) + g(u)) * K) for u in X[::-1]], fill=INK)
im.resize((1600, 200), Image.LANCZOS).save(O / 'brush.png')
for f in sorted((D / 'scenes').glob('*.json')):
    s = json.loads(f.read_text(encoding='utf-8')).get('say')
    if s: text(s, 'malgunbd.ttf', 96, ((INK, 9), (PAPER, 0)), 16).save(O / f'{f.stem}.png')
print(*sorted(p.name for p in O.glob('*.png')))
