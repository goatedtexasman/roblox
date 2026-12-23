"""Lamp post and bench at the edge of the plaza."""
import math
from kit import Piece

R = math.radians

# ---- lamp: a safe has hit it once, so it wears a plaster; the globe has a little hat
p = Piece("Lamp", budget=400)
p.lathe([(1.3, 0), (1.3, .6), (.95, .95), (.55, 2.3)], color="navy", sides=9, smooth=30)
p.tube([(0, 0, 2), (0, 0, 7.6), (.22, 0, 8.4), (0, 0, 9.2), (0, 0, 13.2)], [.5, .48, .46, .48, .5], color="indigo", sides=7, steps=1)
p.lathe([(.85, 0), (.62, .5)], (0, 0, 2.15), "gold", sides=8, smooth=20)
p.lathe([(.5, 0), (1.3, .9), (1.4, 1.25)], (0, 0, 12.5), "gold", sides=9, smooth=30)
p.ball((3.5, 3.5, 3), (0, 0, 14.5), "lemon", detail=2, glow=True)
p.lathe([(1.75, 0), (1.7, .28), (1.05, .36), (.9, 1.05)], (.1, 0, 15.35), "navy", rot=(4, 8, 0), sides=9, smooth=30)
for turn in (50, -50): p.box((1.7, .3, .5), (.2, -.42, 8.4), "blush", rot=(0, turn, 0), bevel=0, shade=False)
p.cull(lambda c, n: c.z < .02 and n.z < -.9)
p.cull(lambda c, n: math.hypot(c.x, c.y) < .8 and (15.6 < c.z < 16.05 or 12.4 < c.z < 13.5 and abs(n.z) > .8))
p.hull("cyl", (1, 16.4), (0, 0, 8.2), color="indigo")
p.finish()

# ---- bench with a bird on it, and behind it a flower bed with one very cool sunflower
p = Piece("Bench", budget=900)
for x in (-3.3, 3.3):
    p.box((.8, 2.6, 2), (x, 0, 1), "indigo", bevel=0, taper=.8)
    p.box((.8, .6, 3.4), (x, 1.35, 3.1), "indigo", rot=(-10, 0, 0), bevel=0)
for y, c in ((-.95, "orange"), (.05, "amber"), (1.02, "orange")): p.box((9, .88, .5), (0, y, 2.15), c, bevel=.14, segments=1)
p.box((9, .45, 1.05), (0, 1.12, 3.35), "amber", rot=(-10, 0, 0), bevel=.14, segments=1)
p.box((9, .45, 1.05), (0, 1.36, 4.55), "orange", rot=(-10, 1.5, 0), bevel=.14, segments=1)
p.hull("box", (9, 2.9, 2.4), (0, 0, 1.2), color="orange"); p.hull("box", (9, .9, 2.8), (0, 1.25, 3.7), color="amber")

Y = 11
p.lathe([(1, -.1), (.97, .85), (.8, .9), (.8, .6)], (0, 0, 0), "steel", sides=12, smooth=30)
bed = p.pieces[-1]; bed.data.transform(__import__("mathutils").Matrix.Diagonal((5.5, 2.4, 1, 1))); bed.location.y = Y
p.lathe([(.84, .65), (.45, .95), (0, 1)], color="brown", sides=12, smooth=60)
soil = p.pieces[-1]; soil.data.transform(__import__("mathutils").Matrix.Diagonal((5.5, 2.4, 1, 1))); soil.location.y = Y
p.hull("box", (10, 4, .9), (0, Y, .45), color="steel", ghost=True)

def flower(x, y, h, r, color, heart, n=7, lean=0):
    """Fat daisy that looks to the front and a bit up."""
    p.tube([(x * .95, y + .25, .8), (x, y + .1, h)], .17, color="darkgreen", sides=4, steps=1)
    ring = [(r * (1 if k % 2 else .7) * math.cos(math.pi * k / n), r * (1 if k % 2 else .7) * math.sin(math.pi * k / n)) for k in range(2 * n)]
    p.plate(ring, .3, (x, y, h), color, rot=(-25, lean, 0), bevel=0, smooth=30)
    p.ball((r * .95, .5, r * .95), (x, y - .15, h + .06), heart, rot=(-25, 0, 0), detail=1, smooth=80)
flower(-3.6, Y - .5, 2.5, 1.0, "hotpink", "yellow", 6, 10); flower(3.7, Y - .4, 2.3, 1.0, "white", "amber", 6, -8)
flower(-1.9, Y + .5, 3.4, 1.05, "purple", "yellow", 6, 5); flower(2, Y + .5, 3.2, 1.05, "coral", "lemon", 6)
flower(0, Y - .2, 5.3, 1.95, "yellow", "crust", 8)
p.pieces[-1].scale = (1.15, 1.1, 1.15)
def face(x, u, out=.36):
    """Point on the sunflower's face, u up along it."""
    c, k = math.cos(R(25)), math.sin(R(25)); return (x, Y - .35 - out * c + u * k, 5.36 + out * k + u * c)
p.box((.95, .3, .62), face(-.55, .3), "black", rot=(-25, 0, 0), bevel=0, shade=False); p.mirror(p.pieces[-1])
p.box((2.3, .26, .22), face(0, .56), "black", rot=(-25, 0, 0), bevel=0, shade=False)
p.tube([face(-.5, -.38, .2), face(0, -.62, .22), face(.55, -.28, .2)], .11, color="white", sides=4, steps=2, shade=False)
for x, y, s in ((-2.7, -1.0, 1.6), (.9, -1.2, 1.5), (3.0, .9, 1.5)): p.ball((s * 1.2, s, s), (x, Y + y, .9), "green", detail=1, smooth=80)
p.cull(lambda c, n: c.z < .02 and n.z < -.9)
p.cull(lambda c, n: c.y > 5 and c.z < .8 and n.z < -.3)
p.finish()
