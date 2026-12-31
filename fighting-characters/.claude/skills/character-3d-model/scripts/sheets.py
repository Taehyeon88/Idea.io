"""numpy/PIL: contact sheets and the overlay on the drawings"""
import glob, json, os, sys
import numpy as np
from PIL import Image, ImageFilter
root = sys.argv[1]; R = json.load(open('spec.json', encoding='utf-8'))['references']; L = lambda f: Image.open(f).convert('RGB')


def row(files, out, h, cols=9):
    i = [L(f) for f in files]; i = [x.resize((x.width * h // x.height, h), Image.LANCZOS) for x in i]; w = max(x.width for x in i); o = Image.new('RGB', (w * min(cols, len(i)), h * -(-len(i) // cols)), (213, 220, 220))
    for n, x in enumerate(i): o.paste(x, (n % cols * w, n // cols * h))
    o.save(out, optimize=True)


row(sorted(glob.glob('k_body?.png')), 'check_turn.png', 900); row(sorted(glob.glob('k_pose*.png')), 'check_poses.png', 800, 4); row(sorted(glob.glob('k_head?.png')), 'check_head.png', 700); row(['k_clay2.png', 'k_dress2.png', 'k_head2.png'], 'check_stages.png', 700); row(sorted(glob.glob('k_clay?.png')), 'check_clay.png', 600)
mask = lambda im: (lambda a: np.abs(a - a[2, 2]).sum(2) > 45)(np.asarray(im).astype(int)); out = []
for key, shot, cx in (('design_front', 'c3_front.png', R.get('front_center_px')), ('left', 'c3_left.png', None)):
    f = R.get(key) or (R.get('front') if key == 'design_front' else None)
    if not f: continue
    m, d = L(shot), L(os.path.join(root, f)); ym, yd = np.where(mask(m).any(1))[0], np.where(mask(d).any(1))[0]; k = (ym[-1] - ym[0]) / (yd[-1] - yd[0]); d2 = d.resize((round(d.width * k), round(d.height * k)), Image.LANCZOS)
    if cx is None and key == 'left': cx = R['left_neck_px']; at = 400 + json.load(open('neck.json'))['left'] - 450
    else: cx = cx or d.width / 2; at = 400
    o = Image.new('RGB', m.size, d.getpixel((2, 2))); o.paste(d2, (round(at - cx * k), round(ym[0] - yd[0] * k))); g = Image.fromarray((mask(m) * 255).astype('uint8')); e = np.asarray(g.filter(ImageFilter.MaxFilter(5))).astype(int) - np.asarray(g.filter(ImageFilter.MinFilter(3))) > 0
    a = np.asarray(o).astype(float) * .6 + 100; a[e] = [0, 110, 230]; out += [o, m, Image.fromarray(a.clip(0, 255).astype('uint8'))]
if out:
    s = Image.new('RGB', (800 * 3, 1000 * (len(out) // 3)))
    for n, i in enumerate(out): s.paste(i, (n % 3 * 800, n // 3 * 1000))
    s.save('check_compare.png', optimize=True)
