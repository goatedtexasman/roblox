import math
from mathutils import Matrix, Euler
from kit import Item

i = Item("Toaster", size=3.8)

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



def bread(w, h):
    """A slice of toast seen from the front, centred, w x h."""
    p = [(-.41, -.5), (.41, -.5), (.42, .06), (.5, .16), (.5, .34), (.4, .46), (.2, .5),
         (-.2, .5), (-.4, .46), (-.5, .34), (-.5, .16), (-.42, .06)]
    return [(x * w, z * h) for x, z in p]


# Body: fat chrome loaf on a dark base
i.box((3.0, 1.9, 1.9), (0, 0, 0), "steel", bevel=0.42, segments=3)
i.box((3.12, 2.02, 0.34), (0, 0, -0.9), "charcoal", bevel=0.12, segments=1)
for y in (-0.33, 0.33):
    i.box((2.3, 0.36, 0.12), (0, y, 0.93), "black", bevel=0)

# Possessed face: glowing slanted eyes in black sockets, jagged grin
eye = [(-.40, -.06), (-.30, -.24), (0, -.32), (.27, -.22), (.38, .06), (.36, .34)]
for s in (-1, 1):
    i.plate([(s * x * 1.32, z * 1.32) for x, z in eye], 0.2, (s * .62, -.93, .28), "black", bevel=0)
    i.plate([(s * x, z) for x, z in eye], 0.2, (s * .62, -1.0, .27), "red", glow=True, bevel=0.04, segments=1)
i.plate([(-1.05, -.12), (-.5, -.3), (0, -.34), (.5, -.3), (1.05, -.12), (.72, -.52), (.35, -.7), (-.35, -.7), (-.72, -.52)],
        0.2, (0, -.94, 0), "black", bevel=0.03, segments=1)
for x, z, h in ((-.62, -.24, .26), (-.22, -.3, .22), (.22, -.3, .22), (.62, -.24, .26)):
    i.plate([(-.17, .03), (.17, .03), (0, -h)], 0.16, (x, -1.0, z), "white", shade=False, bevel=0)
for x, z in ((-.4, -.63), (0, -.67), (.4, -.63)):
    i.plate([(-.15, 0), (.15, 0), (0, .24)], 0.16, (x, -1.0, z), "white", shade=False, bevel=0)

# Lever
i.box((0.12, 0.26, 1.0), (-1.48, 0, 0.1), "black", bevel=0.03, segments=1)
i.box((0.42, 0.62, 0.28), (-1.66, 0, 0.42), "red", bevel=0.1, segments=1)

# Terrified real slice in the front slot
R = (0, 9, 0)
i.plate(bread(1.35, 1.45), 0.27, (.68, -.33, 1.3), "crust", rot=R, bevel=0.07, segments=1)
i.plate(bread(1.08, 1.18), 0.36, (.68, -.33, 1.32), "bread", rot=R, bevel=0.04, segments=1)
for x, z in ((.5, 1.55), (.92, 1.49)):
    dome((.2, .07, .28), (x, -.5, z), "darkbrown", rot=R, shade=False)
dome((.28, .07, .38), (.7, -.5, 1.18), "darkbrown", rot=R, shade=False)

# The ghost of the previous slice, rising out of the back slot
ghost = [(-.2, -1.35), (.12, -1.35), (.2, -1.0), (.5, -.72), (.6, -.3), (.62, .1), (.76, .24), (.76, .5), (.6, .68), (.3, .75),
         (-.3, .75), (-.6, .68), (-.76, .5), (-.76, .24), (-.62, .1), (-.64, -.3), (-.55, -.75), (-.3, -1.0)]
G = (0, -10, 0)
i.plate(ghost, 0.36, (-.72, .36, 2.2), "lavender", rot=G, bevel=0.1, segments=1)
i.plate([(x * .8, z * .8 + .02) for x, z in ghost], 0.46, (-.72, .36, 2.2), "white", rot=G, bevel=0.05, segments=1)
for x, z in ((-1.02, 2.42), (-.52, 2.51)):
    dome((.27, .08, .42), (x, .14, z), "black", rot=G, sides=12, shade=False)
dome((.34, .08, .44), (-.71, .14, 2.0), "black", rot=G, sides=12, shade=False)
i.tube([(-1.25, .36, 1.95), (-1.6, .2, 1.95), (-1.78, .1, 2.3)], [.2, .17, .08], color="lavender", sides=8, steps=2)
i.tube([(-.1, .36, 2.1), (.28, .2, 2.2), (.42, .1, 2.6)], [.2, .17, .08], color="lavender", sides=8, steps=2)

# Cord like a devil's tail
i.tube([(.9, .85, -.6), (1.3, 1.35, -.72), (1.95, 1.3, -.35), (1.85, 1.15, .35), (2.1, 1.1, .8)], .11, color="charcoal", sides=6, steps=3)
i.box((.5, .36, .42), (2.18, 1.1, .98), "charcoal", rot=(0, 20, 0), bevel=0.1, segments=1)
for d in (-.12, .12):
    i.box((.12, .14, .36), (2.28 + d, 1.1, 1.3 - d * .36), "gold", rot=(0, 20, 0), bevel=0)
i.finish()
