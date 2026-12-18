"""Pixel shift between two plan sheets of the same project (FFT cross-correlation of the ink).
usage: python sheet_shift.py reference.jpg other.jpg     -> prints (dx, dy): other-pixel p maps to reference-pixel p + (dx, dy)
Always confirm the sign by overlaying (sheets are often cropped differently: SX4 was +7,+32 and SX2 -2,-13 on Krokos)."""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi, signal
def ink(fn): return np.array(Image.open(fn).convert("L")) < 120
a, b = ink(sys.argv[1]), ink(sys.argv[2])
H, W = max(a.shape[0], b.shape[0]) + 50, max(a.shape[1], b.shape[1]) + 50
def pad(m): o = np.zeros((H, W), bool); o[:m.shape[0], :m.shape[1]] = m; return ndi.gaussian_filter(o.astype(float), 2)
ra, rb = pad(a), pad(b)
c = signal.fftconvolve(ra, rb[::-1, ::-1], mode="full")
iy, ix = np.unravel_index(np.argmax(c), c.shape)
dx, dy = ix - (W - 1), iy - (H - 1)
print("dx dy =", dx, dy, " correlation =", round(c.max() / np.sqrt((ra ** 2).sum() * (rb ** 2).sum()), 3))
