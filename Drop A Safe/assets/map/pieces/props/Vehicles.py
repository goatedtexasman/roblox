"""Cars, taxi and ice cream van: parked in the worst place in the world, and they know it."""
import math
from kit import Piece

R = math.radians
SIDE = (0, 0, 90)      # turns a plate so its outline reads (y, z), a side view with the front at -y


def wheels(p, body, ys, r=1.25, x=2.5, hub="lightgrey", out=2.72, w=.8):
    """Four fat wheels, each with a bump of bodywork behind it."""
    for y in ys:
        for s in (-1, 1):
            p.plate([((r + .38) * math.cos(R(a)), (r + .38) * math.sin(R(a))) for a in range(0, 181, 30)], .8,
                    (s * (out - .4), y, r), body, rot=SIDE, bevel=0, smooth=40)
            p.lathe([(r, -w / 2), (r, w / 2 - .2), (r - .2, w / 2)], (s * x, y, r), "charcoal", rot=(0, 90 * s, 0), sides=12, smooth=35)
            p.cyl(r * .52, .2, (s * (x + w / 2), y, r), hub, rot=(0, 90, 0), sides=8, bevel=0)
    # hidden inner sides, but not those of the wheels: they show under the car
    p.cull(lambda c, n: n.x * c.x < 0 and abs(n.x) > .9 and c.z < 2.6 and abs(c.x) > 1.5 and abs(abs(c.x) - x + w / 2) > .05)


def pillars(p, color, w, d, z0, z1, k, y, mid=True):
    """Window posts that follow a tapered glass box."""
    for s in (-1, 1):
        for f in (-1, 0, 1) if mid else (-1, 1):
            p.tube([(s * w / 2, y + f * d / 2, z0), (s * w / 2 * k, y + f * d / 2 * k, z1)], .24, color=color, sides=4, steps=1, smooth=0)


# ---- three worried cars: headlight eyes on the sky, gritted teeth, home-made safety gear on the roof
for id, body, dark, look, gear in (("CarRed", "red", "darkred", (.1, .95), "pillow"),
                                   ("CarBlue", "blue", "darkblue", (-.8, .7), "pan"),
                                   ("CarPurple", "purple", "darkpurple", (.8, .7), "plaster")):
    p = Piece(id, budget=1400)
    p.plate([(-5.4, .85), (-5.75, 1.6), (-5.5, 2.75), (-4.7, 3.2), (4.9, 3.4), (5.6, 2.9), (5.7, 1.5), (5.4, .85)], 5.4,
            (0, 0, 0), body, rot=SIDE, bevel=.36, segments=1)
    p.box((4.9, 5.6, 1.9), (0, 1, 3.95), "sky", taper=.8, bevel=0)
    pillars(p, body, 4.85, 5.55, 3.1, 4.9, .8, 1)
    p.box((4.4, 4.95, .42), (0, 1, 4.92), body, bevel=.2, segments=1)
    wheels(p, dark, (-3.45, 3.45))
    for y in (-5.6, 5.6):
        p.box((5.7, .75, .75), (0, y, 1.15), "lightgrey", bevel=.25, segments=1)
    # the face
    p.eyes(1.25, -5.35, 3.15, size=1.75, look=look)
    for s in (-1, 1):
        p.box((1.6, .4, .4), (s * 1.35, -5.55, 4.32), dark, rot=(0, s * 24, 0), bevel=0)
    p.box((3.1, .3, .95), (0, -5.7, 2.0), "black", bevel=0, shade=False)
    for k in range(5):
        p.box((.5, .3, .72), (-1.16 + k * .58, -5.79, 2.0 + (.05 if k % 2 else -.03)), "white", bevel=0, shade=False)
    p.lathe([(.3, 0), (.36, .25), (.2, .6), (0, 1.0)], (2.35, -5.35, 3.0), "cyan", sides=6, smooth=80)
    # sides and back
    for s in (-1, 1):
        p.box((.3, .8, .25), (s * 2.72, .9, 2.75), "lightgrey", bevel=0)
        p.box((.5, .5, .5), (s * 2.6, -2.2, 3.55), dark, bevel=0)
        p.box((1.1, .3, .8), (s * 1.95, 5.65, 2.55), "coral" if body == "red" else "red", bevel=0)
    p.box((1.8, .25, .7), (0, 5.72, 2.2), "lemon", bevel=0, shade=False)
    # safety gear
    if gear == "pillow":
        p.box((4.3, 4.2, .85), (0, 1.0, 5.33), "white", rot=(0, 0, 5), bevel=.38, segments=2)
        p.box((.6, 4.5, .85), (0, 1, 5.375), "yellow", bevel=.2, segments=1)
    elif gear == "pan":
        p.lathe([(1.95, 0), (1.95, .12), (1.65, .18), (1.45, .68), (1.2, .8), (0, .8)], (0, 1, 5.0), "steel", sides=14, smooth=30)
        p.tube([(1.5, 1.6, 5.35), (2.9, 2.6, 5.45)], .22, color="black", sides=6, steps=1)
    else:
        for a in (40, -50):
            p.box((4.4, 1.25, .3), (0, 1, 5.28 + (a < 0) * .1), "skin", rot=(0, 0, a), bevel=.1, segments=1)
        p.box((1.15, 1.15, .4), (0, 1, 5.6), "cream", rot=(0, 0, -5), bevel=.08, segments=1)
    p.cull(lambda c, n: (c.y < -4.9 and n.y > .35 and 1.6 < c.z < 2.6) or (c.y < -5.5 and n.y > .4 and 1.6 < c.z < 4.1) or (n.z < -.9 and c.z < 1 and abs(c.y) > 5))
    p.hull("box", (5.9, 11.8, 2.6), (0, 0, 1.9), color=body)
    p.hull("box", (4.4, 5.2, 2.4), (0, 1, 4.4), color="sky")
    p.finish()

# ---- taxi: tall old bread loaf of a cab, luggage on the roof, the driver shakes a fist
p = Piece("Taxi", budget=1400)
p.plate([(-5.4, .85), (-5.6, 2.6), (-5.0, 3.35), (-2.6, 3.6), (4.6, 3.6), (5.4, 2.9), (5.6, 1.5), (5.3, .85)], 5.0, (0, 0, 0), "yellow", rot=SIDE, bevel=.36, segments=1)
p.box((5.0, 7.2, 2.3), (0, 1.0, 4.5), "navy", taper=.88, bevel=0)
pillars(p, "yellow", 4.95, 7.15, 3.4, 5.6, .88, 1.0)
p.box((4.9, 7.0, .6), (0, 1.0, 5.65), "yellow", bevel=.28, segments=1)
wheels(p, "amber", (-3.5, 3.5), hub="white")
for s in (-1, 1):                                              # chequered belt
    p.box((.2, 7.4, .9), (s * 2.5, .9, 2.95), "white", bevel=0, shade=False)
    for k in range(8):
        p.box((.2, .92, .45), (s * 2.56, -2.32 + k * .92, 3.17 - (k % 2) * .45), "black", bevel=0, shade=False)
    p.cyl(.75, .7, (s * 1.75, -5.45, 2.45), "lightgrey", rot=(90, 0, 0), sides=10, bevel=0)
    p.cyl(.55, .2, (s * 1.75, -5.82, 2.45), "lemon", rot=(90, 0, 0), sides=10, bevel=0, shade=False)
    p.box((.8, .3, .8), (s * 1.9, 5.5, 2.3), "red", bevel=0)
p.box((1.7, .5, 1.5), (0, -5.5, 2.2), "lightgrey", bevel=.2, segments=1)
for x in (-.45, 0, .45): p.box((.2, .2, 1.05), (x, -5.75, 2.2), "charcoal", bevel=0, shade=False)
for y in (-5.62, 5.62): p.box((5.6, .75, .75), (0, y, 1.15), "charcoal", bevel=.25, segments=1)
p.box((3.5, .8, 1.6), (0, -1.15, 6.6), "black", bevel=.2, segments=1)                      # roof sign
p.box((3.0, .3, 1.2), (0, -1.45, 6.6), "white", bevel=0, shade=False)
p.box((3.0, 2.2, 1.3), (-.2, 2.3, 6.55), "crust", rot=(0, 0, 8), bevel=.25, segments=1)    # luggage
p.box((.4, 2.3, 1.4), (-1.0, 2.2, 6.56), "bread", rot=(0, 0, 8), bevel=0)
p.box((.4, 2.3, 1.4), (.6, 2.42, 6.56), "bread", rot=(0, 0, 8), bevel=0)
p.box((2.2, 1.6, .9), (.1, 2.4, 7.55), "teal", rot=(0, 6, -14), bevel=.22, segments=1)
p.tube([(-2.2, -.7, 4.4), (-3.3, -.8, 4.5), (-3.5, -.9, 5.7)], .42, color="blue", sides=7, steps=2)   # the fist
p.cyl(.5, .35, (-3.5, -.9, 5.75), "white", sides=8, bevel=0)
p.box((1.05, 1.05, 1.0), (-3.5, -.95, 6.35), "skin", rot=(0, -8, 0), bevel=.28, segments=1)
p.box((.35, .5, .85), (-3.2, -1.45, 6.35), "skinshade", rot=(0, 60, 0), bevel=.12, segments=1)
p.cull(lambda c, n: (n.z < -.9 and c.z < 1 and abs(c.y) > 5) or (c.y < -5.3 and n.y > .6 and c.z > 1.6))
p.cull(lambda c, n: 2.4 < c.z < 3.45 and abs(c.x) > 2.44 and abs(n.x) < .3 and abs(c.y - .9) < 3.8)   # rims of the checks
p.hull("box", (5.8, 11.8, 2.8), (0, 0, 2), color="yellow")
p.hull("box", (4.9, 7.2, 2.6), (0, 1, 4.65), color="navy")
p.hull("box", (3.2, 4.4, 1.3), (0, 1.1, 6.6), color="crust")
p.finish()

# ---- ice cream van: the cone on the roof melts over the windscreen, and a gull has found it
p = Piece("IceCreamVan", budget=1600)
p.plate([(-5.4, .85), (-5.7, 1.5), (-5.6, 2.9), (-4.9, 3.5), (-3.7, 6.3), (5.2, 6.5), (5.6, 6.0), (5.6, .85)], 5.9, (0, 0, 0), "cream", rot=SIDE, bevel=.36, segments=1)
p.plate([(-5.3, 1.0), (-5.85, 1.5), (-5.75, 2.45), (5.75, 2.45), (5.75, 1.0)], 6.15, (0, 0, 0), "pink", rot=SIDE, bevel=0)
wheels(p, "hotpink", (-3.5, 3.5), hub="white", x=2.85, out=3.15)
p.box((4.9, .3, 2.2), (0, -4.36, 4.82), "navy", rot=(-23, 0, 0), bevel=0)
p.box((.2, 2.2, 1.5), (2.95, -2.4, 4.6), "navy", bevel=0); p.box((.2, 1.5, 1.5), (-2.95, -2.7, 4.6), "navy", bevel=0)
for s in (-1, 1):
    p.ball((1.2, .7, 1.2), (s * 1.9, -5.6, 3.0), "lemon", detail=2, shade=False)
    p.box((.8, .3, .8), (s * 2.1, 5.6, 3.3), "red", bevel=0)
p.box((6.1, .7, .7), (0, -5.65, 1.1), "white", bevel=.22, segments=1); p.box((6.1, .7, .7), (0, 5.65, 1.1), "white", bevel=0)
p.box((.3, 4.8, 2.3), (-2.92, 1.7, 4.4), "darkpurple", bevel=0)                         # serving hatch
p.box((1.0, 5.2, .35), (-3.0, 1.7, 3.2), "white", bevel=0)
for k in range(5):
    p.box((1.5, 1.04, .25), (-3.2, -.38 + k * 1.04, 5.62), "white" if k % 2 else "hotpink", rot=(0, -28, 0), bevel=0)
p.cyl(1.0, .3, (2.98, 2.3, 4.6), "mint", rot=(0, 90, 0), sides=8, bevel=0)             # a lolly on the other side
p.box((.3, .4, 1.6), (2.95, 2.3, 3.3), "tan", bevel=0)
p.lathe([(.7, 0), (1.75, 3.5), (1.6, 3.7), (0, 3.7)], (0, .6, 6.2), "bread", rot=(9, 0, 0), sides=10, smooth=30)
for z, r in ((1.2, 1.1), (2.4, 1.44)): p.torus(r, .14, (0, .6 - z * .156, 6.2 + z), "crust", rot=(9, 0, 0), sides=9, ring=3)
p.lathe([(0, -1.4), (1.7, -1.1), (2.12, -.2), (1.95, .7), (1.3, 1.45), (0, 1.8)], (0, -.1, 10.8), "pink", sides=12, smooth=80)
for a, L in ((-95, 2.4), (-25, 1.3), (45, 2.0), (120, 1.2), (195, 1.8)):
    x, y = 1.75 * math.cos(R(a)), 1.75 * math.sin(R(a)) - .1
    p.lathe([(0, -L), (.42, -L + .35), (.38, -L * .5), (.6, .1)], (x, y, 10.3), "pink", sides=6, smooth=80)
p.lathe([(0, .3), (1.7, .24), (2.0, 0)], (0, -2.6, 6.33), "pink", sides=8, smooth=60)       # puddle running down the glass
for x, L in ((-1.2, 1.6), (0, 2.6), (1.1, 1.1)):
    p.tube([(x, -3.55, 6.4), (x, -3.85, 6.0), (x, -3.95 - L * .4, 6.1 - L * .92)], [.4, .4, .45], color="pink", sides=5, steps=1)
gx, gz = .2, 12.9                                                                         # the gull
p.ball((1.6, 2.4, 1.4), (gx, 0, gz), "white", rot=(-14, 0, 0), detail=2)
p.ball(1.15, (gx, -1.0, gz + .95), "white", detail=2)
p.cyl(.3, .9, (gx, -1.85, gz + .8), "orange", rot=(100, 0, 0), top=.05, sides=5, bevel=0)
for s in (-1, 1):
    p.plate([(-1.0, .5), (.9, .35), (1.9, -.3), (.2, -.5)], .25, (gx + s * .82, .1, gz + .15), "grey", rot=SIDE, bevel=0)
    p.box((.2, .28, .3), (gx + s * .45, -1.32, gz + 1.15), "black", bevel=0, shade=False)
p.cull(lambda c, n: (n.z < -.9 and c.z < 1 and abs(c.y) > 5) or (c.y < -5.2 and n.y > .5) or (9.5 < c.z < 10.6 and n.z > .9) or (6.3 < c.z < 6.4 and n.z < -.9))
p.hull("box", (6.3, 11.6, 3), (0, 0, 2.0), color="pink"); p.hull("box", (6, 9.2, 3), (0, .8, 5), color="cream")
p.hull("cyl", (3, 3.6), (0, .4, 8.2), color="bread"); p.hull("ball", 4, (0, -.1, 10.9), color="pink")
p.finish()
