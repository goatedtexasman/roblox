"""Draws assets/fisch.ico (the FischMacro.exe icon): a white fish on a blue circle.

Only needed if you want to change the icon: python assets/make_icon.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent / "fisch.ico"
S = 256  # drawn once at 256 px, then scaled down for the smaller icon sizes


def draw() -> Image.Image:
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((8, 8, S - 8, S - 8), fill=(22, 110, 190, 255), outline=(255, 255, 255, 255),
              width=10)
    # body, tail, eye
    d.ellipse((52, 88, 182, 168), fill=(255, 255, 255, 255))
    d.polygon([(170, 128), (220, 84), (220, 172)], fill=(255, 255, 255, 255))
    d.ellipse((76, 112, 96, 132), fill=(22, 110, 190, 255))
    # a little hook line from the top
    d.line((128, 20, 128, 70), fill=(255, 210, 60, 255), width=8)
    d.arc((108, 54, 148, 94), start=0, end=180, fill=(255, 210, 60, 255), width=8)
    return im


if __name__ == "__main__":
    draw().save(OUT, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128),
                            (256, 256)])
    print("wrote", OUT, OUT.stat().st_size, "bytes")
