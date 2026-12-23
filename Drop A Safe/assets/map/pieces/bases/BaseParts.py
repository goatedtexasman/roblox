"""Things that stand inside every base: loot pedestal, lock pad rim, spawn pad rim."""
import math
from kit import Piece

R = math.radians

# ---- loot stand: white, pale grey and gold, with a little safe dial on every side
p = Piece("Pedestal", budget=300)
p.box((5, 5, .7), (0, 0, .35), "lightgrey", bevel=.15, segments=1)
p.box((4.4, 4.4, 1.5), (0, 0, 1.2), "white", bevel=0)
p.box((4.8, 4.8, .35), (0, 0, 1.82), "gold", bevel=0)
p.box((5, 5, .6), (0, 0, 2.2), "white", bevel=.15, segments=1)
p.spin(4, p.cyl(.66, .5, (0, -2.21, 1.3), "darkgrey", rot=(90, 0, 0), sides=8, bevel=0),
       p.box((.24, .1, .62), (.08, -2.445, 1.4), "white", rot=(0, 25, 0), bevel=0, shade=False))
p.cull(lambda c, n: abs(n.z) > .95 and (c.z < .05 or .4 < c.z < .5 or 1.9 < c.z < 1.96))
p.finish()


def rim(p, inner, outer, top, color):
    w = (outer - inner) / 2; m = (outer + inner) / 4
    for s in (-1, 1):
        p.box((outer, w + .1, top + .1), (0, s * (m - .05), top / 2 - .05), color, bevel=.14, segments=1)
        p.box((w + .1, inner + .2, top + .08), (s * (m - .05), 0, top / 2 - .06), color, bevel=.14, segments=1)


# ---- lock pad: dark steel rim with a fat gold padlock lying on every corner
p = Piece("LockPad", budget=400)
rim(p, 7, 8.4, .56, "charcoal")
for sx in (-1, 1):
    for sy in (-1, 1):
        x, y = sx * 3.3, sy * 3.3 - (.3 if sy > 0 else 0)
        p.box((1.75, 1.05, .74), (x, y - .1, .37), "gold", bevel=.14, segments=1)
        p.tube([(x - .52, y + .3, .52), (x - .47, y + .93, .52), (x + .47, y + .93, .52), (x + .52, y + .3, .52)], .24, color="lightgrey", sides=4, steps=1)
        p.box((.34, .62, .12), (x, y - .1, .75), "black", bevel=0, shade=False)
p.cull(lambda c, n: n.z < -.5 and c.z < .15)
p.finish()

# ---- spawn pad: white rim, gold stars
p = Piece("SpawnPad", budget=300)
rim(p, 8, 9.4, .46, "white")
star = [((1.05 if i % 2 == 0 else .52) * math.sin(R(36 * i)), (1.05 if i % 2 == 0 else .52) * math.cos(R(36 * i))) for i in range(10)]
for sx in (-1, 1):
    for sy in (-1, 1):
        p.plate(star, .5, (sx * 3.65, sy * 3.65, .33), "gold", rot=(-90, 0, 0), bevel=0)
p.cull(lambda c, n: n.z < -.5 and c.z < .15)
p.finish()
