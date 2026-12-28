"""Post-process raw arena renders into final 1024x1024 game fields.

Guarantees per spec:
- exactly 1024x1024, square 1:1
- playable arena covers ~85-90% of the frame with a ragged (torn) boundary
- everything outside the arena is a flat, opaque, even dark background
"""
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

S = 1024
BG = (15, 11, 8)          # flat dark void color (opaque, even)
TARGET_AREA = 0.87        # arena should fill ~85-90% of the frame

RAW = {
    "lab":       "public/arenas/raw-lab.png",
    "swamp":     "public/arenas/raw-swamp.png",
    "cemetery":  "public/arenas/raw-cemetery.png",
    "hogg":      "public/arenas/raw-hogg.png",
}
OUT = {
    "lab":       "public/arenas/arena-lab.png",
    "swamp":     "public/arenas/arena-swamp.png",
    "cemetery":  "public/arenas/arena-cemetery.png",
    "hogg":      "public/arenas/arena-hogg.png",
}


def load_square(path):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    m = min(w, h)
    im = im.crop(((w - m) // 2, (h - m) // 2, (w - m) // 2 + m, (h - m) // 2 + m))
    return im.resize((S, S), Image.LANCZOS)


def outer_void_mask(lum, t):
    """Void = dark pixels connected to the image border. Interior dark
    pools (e.g. swamp water) stay part of the arena."""
    void = lum < t
    lab, n = ndimage.label(void)
    border = set(lab[0, :]) | set(lab[-1, :]) | set(lab[:, 0]) | set(lab[:, -1])
    border.discard(0)
    outer = np.isin(lab, list(border))
    return ~outer  # arena mask


def process(key):
    im = load_square(RAW[key])
    lum = np.asarray(im.convert("L"))

    # pick threshold whose arena fraction is closest to the target
    best_t, best_mask, best_diff = None, None, 1e9
    for t in range(4, 72, 2):
        mask = outer_void_mask(lum, t)
        frac = mask.mean()
        diff = abs(frac - TARGET_AREA)
        if diff < best_diff:
            best_diff, best_t, best_mask = diff, t, mask
    arena = best_mask
    # nudge the ragged contour so the arena area lands inside 85-90%
    structure = np.ones((7, 7), bool)
    frac = arena.mean()
    it = 0
    while frac < 0.878 and it < 40:
        arena = ndimage.binary_dilation(arena, structure=structure)
        frac = arena.mean()
        it += 1
    while frac > 0.90 and it < 80:
        arena = ndimage.binary_erosion(arena, structure=structure)
        frac = arena.mean()
        it += 1

    # clean up: remove tiny specks, then feather the edge slightly
    m_img = Image.fromarray((arena * 255).astype(np.uint8))
    m_img = m_img.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    m_img = m_img.filter(ImageFilter.GaussianBlur(1.2))
    mask = np.asarray(m_img) > 127

    # drop tiny arena islands floating in the void
    lab, n = ndimage.label(mask)
    sizes = ndimage.sum(mask, lab, range(1, n + 1))
    remove = [i + 1 for i, s in enumerate(sizes) if s < 300]
    if remove:
        mask = mask & ~np.isin(lab, remove)

    frac = mask.mean()
    m_img = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))

    out = Image.new("RGB", (S, S), BG)
    out.paste(im, (0, 0), m_img)
    out.save(OUT[key], optimize=True)
    print(f"{key:9s} T={best_t:3d}  arena={frac*100:5.1f}%  -> {OUT[key]}  {out.size}")


if __name__ == "__main__":
    for key in RAW:
        process(key)
