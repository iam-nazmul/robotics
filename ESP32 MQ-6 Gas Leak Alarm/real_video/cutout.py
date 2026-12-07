"""Remove the white studio background from the part photos (flood fill from the border)."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

SRC = Path(__file__).resolve().parent.parent / "images"
# name -> (source file, lightness threshold, max saturation, min enclosed hole size, upscale)
PARTS = {
    "esp":  ("ESP32-DEVKIT-V1-Feature_20261202_154420.jpg", 222, 20, 400, 1),
    "mq6":  ("Gas-Sensor-Module-(MQ-6).jpg", 238, 16, 10**9, 3),
    "led":  ("LED-Red-5mm-Diffused_20250523_043922.jpg", 225, 25, 400, 1),
    "wire": ("Female-to-femlae-jumper-wire---single_1.jpeg", 215, 25, 400, 1),
}

EXTRA = {"esp": (548, 0, 165)}


def cutout(path, thr, sat, hole, upscale=1, extra=None):
    im = Image.open(path).convert("RGB")
    if upscale > 1:
        im = im.resize((im.width * upscale, im.height * upscale), Image.LANCZOS)
    a = np.asarray(im).astype(int)
    mn, mx = a.min(2), a.max(2)
    bg = (mn > thr) & ((mx - mn) < sat)
    lab, _ = ndimage.label(bg)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    sizes = ndimage.sum(bg, lab, range(lab.max() + 1))
    big = {i for i, n in enumerate(sizes) if i and n >= hole * upscale * upscale}
    mask = np.isin(lab, list(border | big))
    if extra:  # (x_min, y_min, lightness) region where the photo's soft shadow is removed too
        x0, y0, thr2 = extra
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        cand = (mn > thr2) & ((mx - mn) < sat + 6) & (xx >= x0 * upscale) & (yy >= y0 * upscale)
        cl, _ = ndimage.label(cand | mask)
        touch = set(np.unique(cl[mask])) - {0}
        mask = np.isin(cl, list(touch))
    # keep only the main object(s): drops watermarks and specks
    fl, n = ndimage.label(~mask)
    if n:
        fs = ndimage.sum(~mask, fl, range(1, n + 1))
        keep = [i + 1 for i, v in enumerate(fs) if v >= 0.03 * fs.max()]
        mask = ~np.isin(fl, keep)
    alpha = Image.fromarray(((~mask) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
    out = im.convert("RGBA"); out.putalpha(alpha)
    bbox = alpha.getbbox()
    return out, bbox

if __name__ == "__main__":
    dst = Path(sys.argv[1]); dst.mkdir(parents=True, exist_ok=True)
    for k, (f, thr, sat, hole, up) in PARTS.items():
        img, bbox = cutout(SRC / f, thr, sat, hole, up, EXTRA.get(k))
        img.save(dst / f"{k}.png")
        print(k, img.size, bbox)
