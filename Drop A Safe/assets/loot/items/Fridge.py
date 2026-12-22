import math
from mathutils import Matrix, Euler
import bpy
from kit import Item

i = Item("Fridge", size=4)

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


# Shell with the fridge compartment cut out of it
body = i.box((2.4, 1.9, 3.4), (0, 0, .1), "white", bevel=0.36, segments=3)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.55, -.42)); cut = bpy.context.object
cut.scale = (1.84, 1.5, 1.72)
m = body.modifiers.new("Cut", "BOOLEAN"); m.object = cut; m.operation = "DIFFERENCE"
i.box((1.9, .1, 1.78), (0, .17, -.42), "cyan", glow=True, bevel=0)

# Inside: dinner from the year 3000
for z in (-.42,):
    i.box((1.88, .84, .1), (0, -.32, z), "steel", bevel=0)
i.box((.42, .42, .62), (-.55, -.4, -.05), "white", bevel=0.05, segments=1)
i.box((.44, .44, .2), (-.55, -.4, -.02), "blue", bevel=0)
i.box((.42, .36, .2), (-.55, -.4, .27), "blue", taper=.3, bevel=0)
i.box((.56, .5, .46), (.3, -.42, -.15), "magenta", bevel=0.1, segments=1)
i.ball(.2, (.3, -.42, .13), "red", detail=1)
i.ball((.62, .56, .56), (-.42, -.4, -.96), "slime", detail=2)
i.cyl(.05, .2, (-.4, -.4, -.64), "darkbrown", sides=6, bevel=0)
i.cyl(.2, .56, (.36, -.42, -.98), "amber", sides=10, bevel=0)
i.cyl(.12, .2, (.36, -.42, -.64), "purple", sides=8, bevel=0)

# Open door, hinged on the right
H = Matrix.Translation((1.08, -.98, -.42)) @ Matrix.Rotation(math.radians(112), 4, "Z")   # local -x runs away from the hinge


def door(o, x, y, z):
    o.matrix_basis = H @ Matrix.Translation((x, y, z))


door(i.box((2.0, .26, 1.94), color="white", bevel=0.1), -1.0, 0, 0)
door(i.box((1.6, .12, 1.54), color="lightgrey", bevel=0.04, segments=1), -1.0, .12, 0)
door(i.box((1.5, .44, .3), color="steel", bevel=0.06, segments=1), -1.0, .24, -.5)
door(i.cyl(.15, .5, color="red", sides=9, bevel=0), -1.35, .23, -.2)
door(i.cyl(.15, .4, color="lime", sides=9, bevel=0), -.8, .23, -.24)
door(i.box((.18, .26, 1.1), color="darkpurple", bevel=0.06, segments=1), -1.75, -.22, .1)

# Freezer door is a screen with a face
i.box((2.12, .3, .98), (0, -.94, 1.12), "white", bevel=0.12)
i.box((1.74, .16, .66), (0, -1.08, 1.12), "navy", bevel=0.05, segments=1, shade=False)
for s in (-1, 1):
    i.tube([(s * .5 - .17, -1.16, 1.12), (s * .5, -1.16, 1.32), (s * .5 + .17, -1.16, 1.12)], .055, color="cyan", glow=True, sides=5, steps=2)
i.tube([(-.2, -1.16, 1.06), (0, -1.16, .94), (.2, -1.16, 1.06)], .055, color="cyan", glow=True, sides=5, steps=2)

# Purple energy band, rocket fins, thruster
rim = [(sx * (1.27 - .38 + .38 * math.cos(t)), sy * (1.02 - .38 + .38 * math.sin(t))) for sx, sy, ts in
       ((1, 1, (0, .52, 1.05, 1.57)), (-1, 1, (1.57, 1.05, .52, 0)), (-1, -1, (0, .52, 1.05, 1.57)), (1, -1, (1.57, 1.05, .52, 0))) for t in ts]
i.plate(rim, .17, (0, 0, .53), "purple", rot=(90, 0, 0), glow=True, bevel=0)
fin = [(-.1, .85), (.1, .85), (.62, .1), (.88, -1.15), (.5, -1.15), (.28, -.55), (-.1, -.35)]
for rot, at in ((0, (1.15, .2, -1.05)), (180, (-1.15, .2, -1.05)), (90, (0, .9, -1.05))):
    i.plate(fin, .26, at, "darkpurple", rot=(0, 0, rot), bevel=0.08, segments=1)
i.lathe([(.45, -1.5), (.48, -1.66), (.7, -1.86), (0, -1.8)], color="charcoal", sides=14, smooth=30)
i.lathe([(0, -1.8), (.56, -1.82), (.46, -2.02), (.2, -2.2), (0, -2.24)], color="purple", glow=True, sides=14)

# Antenna and coils behind
i.tube([(.6, .2, 1.75), (.65, .2, 2.05), (.85, .2, 2.3)], .07, color="grey", sides=7, steps=3)
orb(.38, (.88, .2, 2.38), "purple", glow=True)
i.lathe([(0, .0), (.3, .06), (.48, .26), (.4, .24), (0, .1)], (-.5, .1, 1.92), "lavender", rot=(35, -20, 0), sides=14, smooth=40)
i.cyl(.09, .3, (-.5, .15, 1.84), "grey", sides=8, bevel=0)
i.ball(.18, (-.58, -.1, 2.16), "amber", detail=1)
for z in (1.1, .1, -.3):
    i.box((1.5, .14, .16), (0, .97, z), "steel", bevel=0.04, segments=1)
i.finish()
