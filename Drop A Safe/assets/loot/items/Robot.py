import math
from mathutils import Matrix, Euler
from kit import Item

i = Item("Robot", size=3.9)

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


# Tuxedo: an egg with a big starched shirt
i.lathe([(0, -1.2), (.62, -1.16), (.92, -.85), (1.0, -.4), (.9, .08), (.58, .46), (0, .56)], color="charcoal", sides=14, smooth=60)
dome((1.16, .46, 1.56), (0, -.6, -.12), "white", sides=12)
for s in (-1, 1):                                   # lapels
    i.plate([(s * .12, -.62), (s * .3, -.7), (s * .78, .02), (s * .7, .3), (s * .5, .22), (s * .52, .48), (s * .34, .5)],
            .2, (0, -.94, 0), "black", rot=(-14, 0, 0), bevel=0)
    # coat tails
    i.plate([(s * .04, .3), (s * .72, .3), (s * .66, -.6), (s * .3, -1.05), (s * .1, -.7)], .2, (0, .86, -.75), "charcoal",
            rot=(16, 0, 0), bevel=0)
    i.ball(.19, (s * .24, .98, -.42), "gold", detail=1)
    # legs, spats, shoes
    i.cyl(.2, .6, (s * .42, 0, -1.35), "grey", sides=6, bevel=0)
    i.cyl(.33, .3, (s * .44, .02, -1.62), "white", top=.24, sides=9, bevel=0)
    i.lathe([(.5, 0), (.48, .4), (.3, .85), (0, 1)], color="black", sides=10, smooth=60).matrix_basis = Matrix.Translation((s * .46, -.18, -2.0)) @ Matrix.Diagonal((.7, 1.04, .46, 1))

# Bow tie
for s in (-1, 1):
    i.plate([(0, .1), (s * .5, .3), (s * .58, 0), (s * .5, -.3), (0, -.1)], .3, (0, -.98, .46), "red", bevel=0.08, segments=1)
orb((.32, .4, .34), (0, -1.02, .46), "darkred", sides=7, rings=3)
for z in (0, -.36):
    i.ball(.15, (0, -1.04, z), "gold", detail=1)

# Head: a little television with impeccable manners
i.cyl(.3, .3, (0, 0, .62), "grey", sides=6, bevel=0)
i.box((2.0, 1.45, 1.4), (0, -.05, 1.38), "lightgrey", bevel=0.28)
i.box((1.62, .24, .98), (0, -.72, 1.44), "navy", bevel=0.1, segments=1, shade=False)
dome((.32, .1, .46), (-.4, -.82, 1.52), "cyan", glow=True, sides=9)
dome((.32, .1, .46), (.4, -.82, 1.52), "cyan", glow=True, sides=9)
i.torus(.33, .065, (.4, -.9, 1.52), "gold", rot=(90, 0, 0), sides=14, ring=4)       # monocle
i.tube([(.72, -.9, 1.45), (.9, -.86, 1.1), (.72, -.92, .7), (.42, -1.02, .3)], .035, color="gold", sides=4, steps=2)
i.plate([(-.24, -.07), (.24, .07), (.22, .17), (-.26, .03)], .14, (-.42, -.86, 1.86), "black", rot=(0, -8, 0), bevel=0)
for s in (-1, 1):                                   # moustache, ear bolts
    i.tube([(0, -.93, 1.13), (s * .3, -.98, 1.08), (s * .56, -.95, 1.08), (s * .72, -.92, 1.26)], [.13, .15, .1, .03], color="black", sides=5, steps=2)
    i.lathe([(.34, 0), (.34, .14), (.2, .24)], (s * .95, -.05, 1.38), "red", rot=(0, s * 90, 0), sides=10, smooth=30)
i.cyl(.07, .42, (.25, 0, 2.22), "grey", rot=(0, 10, 0), sides=8, bevel=0)
orb(.36, (.3, 0, 2.5), "cyan", glow=True)

# Raised arm with the silver service
i.tube([(-.78, 0, .12), (-1.4, -.1, -.22), (-1.9, -.28, .1), (-2.0, -.35, .62)], [.25, .24, .21, .18], color="charcoal", sides=7, steps=2)
i.cyl(.24, .16, (-2.0, -.35, .62), "white", sides=10, bevel=0)
orb((.5, .5, .36), (-2.0, -.35, .8), "white")
T = (-2.02, -.4)
i.lathe([(0, .92), (.72, .92), (1.0, 1.1), (.72, 1.02), (0, 1.02)], (*T, 0), "gold", sides=14, smooth=50)
i.lathe([(.7, 1.0), (.69, 1.2), (.52, 1.53), (.26, 1.69), (0, 1.73)], (*T, 0), "steel", sides=14, smooth=60)
orb(.26, (*T, 1.8), "gold", sides=7, rings=3)

# Other arm folded politely across the waist
i.tube([(.78, 0, .12), (1.36, -.3, -.28), (1.08, -.85, -.5), (.5, -1.12, -.44)], [.25, .24, .21, .18], color="charcoal", sides=7, steps=2)
orb((.46, .4, .42), (.36, -1.17, -.42), "white")
i.finish()
