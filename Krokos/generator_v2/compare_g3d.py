"""Side-by-side: Google 3-D reference screenshot (left, UI cropped away) | matched model render (right).
usage: python compare_g3d.py renders_dir out.png [key ...]"""
import sys, glob, os
from PIL import Image, ImageDraw
rd, out = sys.argv[1:3]; keys = sys.argv[3:] or ["a_h095_t40", "c_h298_t49", "d_h021_t33_closeup", "e_h100_t48"]
ref = os.path.join(os.path.dirname(os.path.abspath(__file__)), "references")
rows = []
for k in keys:
    s = [p for p in glob.glob(f"{ref}/g3d_{k}.png")][0]
    m = [p for p in glob.glob(f"{rd}/*G3D_{k}*.png")][0]
    a = Image.open(s).convert("RGB").crop((500, 90, 1920, 1080)); a = a.resize((640, int(a.height * 640 / a.width)))
    b = Image.open(m).convert("RGB"); b = b.resize((640, int(b.height * 640 / b.width)))
    h = max(a.height, b.height); r = Image.new("RGB", (1290, h + 20), "white"); r.paste(a, (0, 20)); r.paste(b, (650, 20))
    d = ImageDraw.Draw(r); d.text((6, 4), f"Google 3-D  {k}", fill="black"); d.text((656, 4), "model", fill="black"); rows.append(r)
sheet = Image.new("RGB", (1290, sum(r.height for r in rows)), "white"); y = 0
for r in rows: sheet.paste(r, (0, y)); y += r.height
sheet.save(out)
