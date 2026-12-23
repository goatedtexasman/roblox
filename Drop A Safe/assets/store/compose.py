"""Finish a render:  python compose.py icon_b [--draft] [--outline 7] [--edge FFFFFF] [--sat 1.15] [--contrast 1.06]
renders/<name>.png -> final/<name>.png (icons, 1024 px) or .jpg (thumbnails, under 3 MB), and
renders/<name>_small.png: how it looks on the Roblox home page. --draft writes only into renders/.
--outline draws a line around the hero groups (needs <name>_mask.png)."""
import argparse, os
from PIL import Image, ImageEnhance, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
p = argparse.ArgumentParser()
p.add_argument("name"); p.add_argument("--draft", action="store_true")
p.add_argument("--outline", type=float, default=0); p.add_argument("--edge", default="FFFFFF")
p.add_argument("--sat", type=float, default=1.12); p.add_argument("--contrast", type=float, default=1.05)
a = p.parse_args()
base = os.path.join(HERE, "renders", a.name + ("_draft" if a.draft else ""))
im = Image.open(base + ".png").convert("RGB")
if a.outline:
    alpha = Image.open(base + "_mask.png").getchannel("A").point(lambda v: 255 if v > 100 else 0)
    r = max(1, round(a.outline * max(im.size) / 1024))
    fat = alpha
    for _ in range(r): fat = fat.filter(ImageFilter.MaxFilter(3)) if _ % 2 else fat.filter(ImageFilter.GaussianBlur(1)).point(lambda v: 255 if v > 30 else 0)
    ring = Image.composite(Image.new("L", im.size, 0), fat, alpha).filter(ImageFilter.GaussianBlur(0.8))
    im = Image.composite(Image.new("RGB", im.size, "#" + a.edge), im, ring)
im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(a.sat)).enhance(a.contrast)
icon = im.width == im.height
if a.draft: im.save(base + "_done.png")
elif icon: im.resize((1024, 1024), Image.LANCZOS).save(os.path.join(HERE, "final", a.name + ".png"), optimize=True)
else: im.save(os.path.join(HERE, "final", a.name + ".jpg"), quality=93, subsampling=0)
im.resize((150, 150) if icon else (384, 216), Image.LANCZOS).save(os.path.join(HERE, "renders", a.name + "_small.png"))
