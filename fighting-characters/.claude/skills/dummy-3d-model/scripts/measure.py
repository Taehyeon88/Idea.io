"""read a drawing: python measure.py drawing.png --height 1.78 [--rows 5] [--out grid.png]

Prints the silhouette every few cm of real height and writes a copy with a labelled grid: red lines = cm above the
floor, blue lines = pixel columns. Look at the grid to place joints; the table gives exact widths."""
import argparse, os, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw
sys.stdout.reconfigure(encoding='utf-8')
p = argparse.ArgumentParser(); p.add_argument('image'); p.add_argument('--height', type=float, required=True, help='metres, head top to soles')
p.add_argument('--rows', type=float, default=5, help='cm between table rows'); p.add_argument('--out', default=os.path.join(tempfile.gettempdir(), 'grid.png'))
a = p.parse_args()
im = Image.open(a.image).convert('RGB'); A = np.asarray(im).astype(int); m = np.abs(A - A[2, 2]).sum(2) > 45
ys = np.where(m.any(1))[0]; xs = np.where(m.any(0))[0]; y0, y1 = ys[0], ys[-1]; mpp = a.height / (y1 - y0)
print(f'{im.width}x{im.height} px, figure rows {y0}-{y1}, columns {xs[0]}-{xs[-1]} (middle {(xs[0] + xs[-1]) / 2:.0f}), 1 px = {mpp * 100:.3f} cm')
print('z cm | silhouette columns (width cm) | flat colour runs wider than 1.5 cm: columns (cm) colour')
z = a.height * 100 // a.rows * a.rows
while z >= 0:
    y = min(im.height - 1, int(round(y1 - z / 100 / mpp)))
    if m[y].any():
        x = np.where(m[y])[0]; runs = []; s = x[0]
        for i in range(x[0] + 1, x[-1] + 2):
            if i > x[-1] or np.abs(A[y, i] - A[y, i - 1]).sum() > 40:
                c = A[y, (s + i) // 2]
                if (i - s) * mpp > .015 and m[y, (s + i) // 2]: runs.append(f'{s}-{i - 1} ({(i - s) * mpp * 100:.0f}) #{c[0]:02X}{c[1]:02X}{c[2]:02X}')
                s = i
        print(f'{z:5.0f} | {x[0]}-{x[-1]} ({(x[-1] - x[0]) * mpp * 100:.0f}) | ' + '  '.join(runs))
    z -= a.rows
d = ImageDraw.Draw(im)
for c in range(0, int(a.height * 100) + 1, 5):
    y = y1 - c / 100 / mpp; d.line([(0, y), (im.width, y)], fill=(230, 40, 40) if c % 10 == 0 else (240, 170, 170))
    if c % 10 == 0: d.text((3, y - 11), str(c), fill=(200, 0, 0))
for x in range(0, im.width, 50):
    d.line([(x, 0), (x, im.height)], fill=(120, 150, 230) if x % 100 == 0 else (200, 212, 245))
    if x % 100 == 0: d.text((x + 2, 2), str(x), fill=(0, 0, 200))
im.save(a.out); print('grid image:', a.out)
