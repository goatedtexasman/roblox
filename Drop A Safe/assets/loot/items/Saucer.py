import math
from mathutils import Matrix, Euler
from kit import Item

i = Item("Saucer", size=4)

def dome(size, at, color, rot=(0, 0, 0), sides=10, **kw):
    """Low, light half ball bulging towards the front. size: width, bulge, height."""
    o = i.lathe([(.5, 0), (.4, .6), (.2, .92), (0, 1)] if sides > 11 else [(.5, 0), (.36, .7), (0, 1)], color=color, sides=sides, smooth=80, **kw)
    o.matrix_basis = Matrix.Translation(at) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Diagonal((size[0], size[2], size[1], 1))
    return o


def orb(size, at, color, sides=8, rings=4, **kw):
    """Ball with few triangles."""
    s = (size,) * 3 if isinstance(size, (int, float)) else size
    p = [(.5 * math.sin(math.pi * k / rings), -.5 * math.cos(math.pi * k / rings)) for k in range(rings + 1)]
    o = i.lathe(p, color=color, sides=sides, smooth=80, **kw)
    o.matrix_basis = Matrix.Translation(at) @ Matrix.Diagonal((*s, 1))
    return o


# Hull
i.lathe([(0, -.5), (.95, -.5), (1.9, -.14), (2.05, .02), (1.9, .18), (1.12, .52), (0, .56)], color="steel", sides=22, smooth=30)
i.lathe([(1.8, .08), (1.95, .21), (2.13, .09), (2.09, -.08), (1.8, .08)], color="purple", sides=22, smooth=50)
i.lathe([(1.24, .42), (1.18, .64), (.96, .68)], color="purple", sides=16, smooth=30)
for a in (22.5, 60, 120, 170, 215, 257):
    a = math.radians(a)
    o = i.lathe([(.24, -.06), (.15, .1)], color="slime", glow=True, sides=8, smooth=0)
    o.matrix_basis = Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((1.52, 0, .35)) @ Matrix.Rotation(math.radians(23), 4, "Y")
i.lathe([(0, -.68), (.6, -.66), (.85, -.45), (0, -.45)], color="slime", sides=12, glow=True)

# Dome with a very annoyed driver
i.lathe([(1.02, .55), (1.04, .95), (.86, 1.4), (.5, 1.7), (0, 1.82)], color="sky", glass=True, sides=18, smooth=80)
orb((1.3, 1.05, .95), (0, 0, 1.22), "lime", sides=12, rings=6)
orb((.75, .6, .6), (0, 0, .68), "darkgreen")
for s in (-1, 1):
    dome((.42, .1, .5), (s * .27, -.42, 1.18), "black", rot=(0, s * 18, s * 18), sides=12, shade=False)
    i.ball(.1, (.02 + s * .25, -.54, 1.27), "white", detail=1, shade=False)
    i.box((.44, .16, .13), (s * .25, -.46, 1.43), "forest", rot=(0, s * -20, s * 14), bevel=0)

# The parking ticket, oversized, under a wiper
K = Matrix.Translation((.8, -1.54, .68)) @ Matrix.Rotation(math.radians(-4), 4, "Z") @ Matrix.Rotation(math.radians(-42), 4, "X") @ Matrix.Rotation(math.radians(8), 4, "Y")


def on(o, x, y, z, r=0):
    o.matrix_basis = K @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(r), 4, "Y")


on(i.box((1.2, .12, 1.45), color="cream", bevel=0.04, segments=1), 0, 0, 0)
on(i.box((1.08, .1, .3), color="red", bevel=0, shade=False), 0, -.05, .5)
on(i.box((.5, .1, .62), color="blue", bevel=0, shade=False), -.26, -.05, -.02)
on(i.box((.1, .1, .44), color="white", bevel=0, shade=False), -.36, -.09, -.02)
on(i.box((.22, .1, .09), color="white", bevel=0, shade=False), -.22, -.09, .155)
on(i.box((.22, .1, .09), color="white", bevel=0, shade=False), -.22, -.09, -.02)
on(i.box((.09, .1, .12), color="white", bevel=0, shade=False), -.155, -.088, .068)
for z, w in ((.16, .42), (-.14, .42)):
    on(i.box((w, .1, .1), color="charcoal", bevel=0, shade=False), .3, -.05, z)
on(i.box((1.0, .1, .12), color="charcoal", bevel=0, shade=False), 0, -.05, -.5)

on(i.box((1.0, .14, .12), color="black", bevel=0), 0, -.09, .62, 4)
i.tube([(.87, -1.18, 1.17), (.84, -.98, 1.24), (.68, -.84, .58)], .075, color="black", sides=5, steps=1)

# Legs with little wheels
for a in (-48, -132, 90):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    i.tube([(1.0 * c, 1.0 * s, -.35), (1.35 * c, 1.35 * s, -.75), (1.42 * c, 1.42 * s, -1.2)], .13, color="grey", sides=7, steps=1)
    i.cyl(.4, .34, (1.42 * c, 1.42 * s, -1.25), "charcoal", rot=(90, 0, 0), sides=11, bevel=0.08, segments=1)
    i.cyl(.2, .4, (1.42 * c, 1.42 * s, -1.25), "lightgrey", rot=(90, 0, 0), sides=7, bevel=0)

# Wheel clamp on the front right one
bx, by = 1.42 * math.cos(math.radians(-48)), 1.42 * math.sin(math.radians(-48))
i.plate([(-.52, -.3), (-.3, -.42), (.3, -.42), (.52, -.3), (.22, .42), (-.22, .42)], .16, (bx, by - .3, -1.18), "yellow", bevel=0.05, segments=1)
i.box((.3, .8, .2), (bx + .1, by, -.78), "yellow", bevel=0.05, segments=1)
i.cyl(.2, .2, (bx, by - .4, -1.22), "red", rot=(90, 0, 0), sides=12, bevel=0)
i.finish()
