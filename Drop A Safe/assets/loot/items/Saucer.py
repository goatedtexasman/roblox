import math
from mathutils import Matrix
from kit import Item

i = Item("Saucer", size=4)

# Hull
i.lathe([(0, -.5), (.95, -.5), (1.9, -.14), (2.05, .02), (1.9, .18), (1.12, .52), (0, .56)], color="steel", sides=28, smooth=30)
i.torus(2.0, .13, (0, 0, .02), "purple", sides=28, ring=6)
i.lathe([(1.2, .42), (1.2, .6), (1.02, .68), (.9, .6)], color="purple", sides=24, smooth=30)
for k in range(8):
    a = math.radians(45 * k + 22.5)
    i.ball((.36, .36, .26), (1.55 * math.cos(a), 1.55 * math.sin(a), .36), "slime", glow=True, detail=1)
i.lathe([(0, -.68), (.6, -.66), (.85, -.45), (0, -.45)], color="slime", sides=20, glow=True)

# Dome with a very annoyed driver
i.lathe([(1.0, .55), (1.0, .8), (.9, 1.15), (.68, 1.42), (.36, 1.6), (0, 1.66)], color="sky", glass=True, sides=20, smooth=80)
i.ball((1.0, .85, .82), (.12, 0, 1.12), "green", detail=3)
i.ball((.6, .5, .5), (.12, 0, .7), "darkgreen", detail=2)
for s in (-1, 1):
    i.ball((.36, .2, .42), (.12 + s * .23, -.36, 1.12), "black", rot=(0, s * 20, 0), detail=2, shade=False)
    i.ball(.1, (.05 + s * .23, -.46, 1.2), "white", detail=1, shade=False)
    i.box((.4, .16, .12), (.12 + s * .23, -.42, 1.36), "darkgreen", rot=(0, s * -20, 0), bevel=0.03, segments=1)

# The parking ticket, oversized, under a wiper
K = Matrix.Translation((-.62, -1.5, .72)) @ Matrix.Rotation(math.radians(-16), 4, "Z") @ Matrix.Rotation(math.radians(-32), 4, "X") @ Matrix.Rotation(math.radians(-7), 4, "Y")


def on(o, x, y, z, r=0):
    o.matrix_basis = K @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(r), 4, "Y")


on(i.box((1.2, .12, 1.45), color="cream", bevel=0.04, segments=1), 0, 0, 0)
on(i.box((1.08, .1, .3), color="red", bevel=0, shade=False), 0, -.05, .5)
on(i.box((.5, .1, .62), color="blue", bevel=0, shade=False), -.26, -.05, -.02)
on(i.box((.1, .1, .44), color="white", bevel=0, shade=False), -.36, -.09, -.02)
on(i.box((.22, .1, .09), color="white", bevel=0, shade=False), -.22, -.09, .155)
on(i.box((.22, .1, .09), color="white", bevel=0, shade=False), -.22, -.09, -.02)
on(i.box((.09, .1, .12), color="white", bevel=0, shade=False), -.155, -.088, .068)
for z, w in ((.2, .42), (0, .42), (-.2, .42)):
    on(i.box((w, .1, .1), color="charcoal", bevel=0, shade=False), .3, -.05, z)
on(i.box((1.0, .1, .12), color="charcoal", bevel=0, shade=False), 0, -.05, -.5)

# Legs with little wheels
i_leg = []
for a in (-48, -132, 90):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    i.tube([(1.0 * c, 1.0 * s, -.35), (1.35 * c, 1.35 * s, -.75), (1.42 * c, 1.42 * s, -1.2)], .13, color="grey", sides=8, steps=2)
    i.cyl(.4, .34, (1.42 * c, 1.42 * s, -1.25), "charcoal", rot=(90, 0, 0), sides=16, bevel=0.08, segments=1)
    i.cyl(.2, .4, (1.42 * c, 1.42 * s, -1.25), "lightgrey", rot=(90, 0, 0), sides=10, bevel=0)

# Wheel clamp on the front right one
bx, by = 1.42 * math.cos(math.radians(-48)), 1.42 * math.sin(math.radians(-48))
i.plate([(-.52, -.3), (-.3, -.42), (.3, -.42), (.52, -.3), (.22, .42), (-.22, .42)], .16, (bx, by - .3, -1.18), "yellow", bevel=0.05, segments=1)
i.box((.3, .8, .2), (bx + .1, by, -.78), "yellow", bevel=0.05, segments=1)
i.cyl(.2, .2, (bx, by - .4, -1.22), "red", rot=(90, 0, 0), sides=12, bevel=0.04, segments=1)
i.finish()
