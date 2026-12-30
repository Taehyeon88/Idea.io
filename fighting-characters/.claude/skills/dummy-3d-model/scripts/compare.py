"""overlay the model on the drawings at the same scale -> cmp_front.png, cmp_left.png

The drawing is rescaled so that head top -> soles equals the model's. The front view is aligned on the body's centre
column, the left view on the neck, so head, torso and arms can each be judged as "ahead of / behind the neck".
Panels: drawing | model | blend (front only) | blue model outline on the drawing | outline of the turned model (left).
Red = torso without arms (front). Green cross = the neck point used for alignment (left).
cmp_zoom.png is the upper body of the outline panels at full resolution."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import label
R = json.load(open('spec.json', encoding='utf-8'))['references']; root = sys.argv[1]; CX = 450


def mask(im): a = np.asarray(im).astype(int); return np.abs(a - a[2, 2]).sum(2) > 45
def load(f): return Image.open(f).convert('RGB')


def fit(path, cx, shot):
    im = load(path); ys = np.where(mask(im).any(1))[0]; yt = np.where(mask(shot).any(1))[0]; k = (yt[-1] - yt[0]) / (ys[-1] - ys[0])
    w = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); o = Image.new('RGB', shot.size, im.getpixel((2, 2)))
    o.paste(w, (round(CX - cx * k), round(yt[0] - ys[0] * k))); return o


def shift(im, dx): o = Image.new('RGB', im.size, im.getpixel((2, 2))); o.paste(im, (round(dx), 0)); return o


def edge(im, grow=5):
    m = mask(im)
    for t in (True, False):      # drop specks and pin holes (wrap stripes, eyes)
        l, _ = label(m == t); m = np.where((m == t) & (np.bincount(l.ravel())[l] < 500), not t, m)
    m = Image.fromarray((m * 255).astype('uint8'))
    return np.asarray(m.filter(ImageFilter.MaxFilter(grow))).astype(int) - np.asarray(m.filter(ImageFilter.MinFilter(3))) > 0


def outline(base, im, torso=None):
    a = np.asarray(base).astype(float) * .55 + 115; e = edge(im)
    if torso is not None: a[edge(torso, 3)] = [225, 30, 40]
    a[e] = [0, 110, 230]; return Image.fromarray(a.clip(0, 255).astype('uint8'))


def save(ims, f):
    o = Image.new('RGB', (900 * len(ims), 1200))
    for n, i in enumerate(ims): o.paste(i, (900 * n, 0))
    o.save(f)


zoom = []; n = json.load(open('neck.json')); print(f"1 cm = {n['px_per_cm']:.2f} px in cmp_*.png")
if R.get('front'):
    p = os.path.join(root, R['front']); s = load('c_front.png'); a = fit(p, R.get('front_center_px') or load(p).width / 2, s)
    t = load('c_front_torso.png'); m = mask(t); y1 = np.where(mask(s).any(1))[0][-1]; q = n['px_per_cm']; top = (y1 - np.where(mask(s).any(1))[0][0]) / q
    print('model torso width seen from the front, arms hidden (cm above floor: width cm), same heights as measure.py:')
    print('  ' + '  '.join(f'{z}: {np.ptp(np.where(m[round(y1 - z * q)])[0]) / q:.1f}' for z in range(int(top * .8) // 5 * 5, int(top * .5), -5)))
    o = outline(a, s, t); save([a, s, Image.blend(a, s, .5), o], 'cmp_front.png'); zoom += [a, o]
if R.get('left'):
    if not R.get('left_neck_px'): sys.exit('references.left_neck_px is missing: give the pixel column of the neck centre in the left drawing')
    print(f"left_neck_px is the neck centre at {n['z'] * 100:.1f} cm above the floor")
    s = shift(load('c_left.png'), CX - n['left']); a = fit(os.path.join(root, R['left']), R['left_neck_px'], s)
    out = [a, s, outline(a, s)]
    if os.path.exists('c_left_turn.png'): out.append(outline(a, shift(load('c_left_turn.png'), CX - n['turn'])))
    for o in out[2:]: d = ImageDraw.Draw(o); y = n['y']; d.line([(CX - 9, y), (CX + 9, y)], (0, 150, 60), 3); d.line([(CX, y - 9), (CX, y + 9)], (0, 150, 60), 3)
    save(out, 'cmp_left.png'); zoom += out[2:]
if zoom:
    o = Image.new('RGB', (600 * len(zoom), 640))
    for k, i in enumerate(zoom): o.paste(i.crop((150, 160, 750, 800)), (600 * k, 0))
    o.save('cmp_zoom.png')
