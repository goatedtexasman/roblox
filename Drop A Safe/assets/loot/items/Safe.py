import math
from mathutils import Matrix, Euler
import bpy, bmesh
from mathutils import Matrix
from kit import Item

i = Item("Safe", size=3.9)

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


# Velvet cushion
bm = bmesh.new(); N = 8; S = 1.78; g = {}
for top in (1, -1):
    for a in range(N + 1):
        for b in range(N + 1):
            u, v = 2 * a / N - 1, 2 * b / N - 1
            edge = a in (0, N) or b in (0, N)
            if edge and top < 0: g[top, a, b] = g[1, a, b]; continue
            pinch = 1 - .1 * (1 - v * v) * abs(u) ** 3, 1 - .1 * (1 - u * u) * abs(v) ** 3
            h = .48 * ((1 - u ** 4) * (1 - v ** 4)) ** .5
            g[top, a, b] = bm.verts.new((u * S * pinch[0], v * S * pinch[1], h * top * (1 if top > 0 else .75)))
    for a in range(N):
        for b in range(N):
            q = [g[top, a, b], g[top, a + 1, b], g[top, a + 1, b + 1], g[top, a, b + 1]]
            if a in (0, N - 1) and b in (0, N - 1):      # split corners through the tip, so top and bottom never lie flat on each other
                k = {(0, 0): 0, (N - 1, 0): 1, (N - 1, N - 1): 2, (0, N - 1): 3}[a, b]
                q = q[k:] + q[:k]
                bm.faces.new(q[:3]); bm.faces.new((q[0], q[2], q[3]))
            else:
                bm.faces.new(q)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new("cushion"); bm.to_mesh(me); bm.free()
o = bpy.data.objects.new("cushion", me); o.location.z = -1.5
i.add(o, "darkpurple", smooth=100)
for x in (-1, 1):
    for y in (-1, 1):
        i.ball(.44, (x * 1.74, y * 1.74, -1.5), "gold", detail=1)
        i.cyl(.24, .42, (x * 1.8, y * 1.8, -1.74), "amber", top=.08, sides=6, bevel=0)

# Ruby body cut like a gem, in a gold frame
i.box((2.3, 2.0, 1.9), (0, 0, 0), "red", bevel=0, smooth=0)
for rot, at in (((0, 90, 0), (1.16, 0, 0)), ((0, -90, 0), (-1.16, 0, 0)), ((-90, 0, 0), (0, 1.01, 0))):
    J = Matrix.Translation(at) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Rotation(math.pi / 8, 4, "Z")
    i.lathe([(.86, -.05), (.82, .09), (.6, .09)], color="gold", sides=8, smooth=0).matrix_basis = J
    i.lathe([(.68, .05), (.64, .16), (.4, .32)], color="red", sides=8, smooth=0).matrix_basis = J
    i.lathe([(.4, .25), (.32, .37)], color="hotpink", glow=True, sides=8, smooth=0).matrix_basis = J
for z in (-1.0, 1.0):
    i.box((2.62, 2.32, .26), (0, 0, z), "gold", bevel=0.09, segments=1)
for x in (-1, 1):
    for y in (-1, 1):
        i.cyl(.17, 2.0, (x * 1.13, y * .98, 0), "gold", sides=8, bevel=0)

# Vault door with a ship's wheel
Y = -1.0
i.lathe([(.72, 0), (.72, .24), (.93, .2), (.93, 0), (.72, 0)], (0, Y, 0), "gold", rot=(90, 0, 0), sides=20, smooth=30)
i.cyl(.76, .2, (0, Y - .04, 0), "darkred", rot=(90, 0, 0), sides=16, bevel=0)
i.torus(.44, .075, (0, Y - .42, 0), "gold", rot=(90, 0, 0), sides=14, ring=4)
for k in range(5):
    a = math.radians(90 + 72 * k + 10)
    i.cyl(.065, .7, (.35 * math.cos(a), Y - .42, .35 * math.sin(a)), "gold", rot=(0, 90 - math.degrees(a), 0), sides=6, bevel=0)
    i.ball(.21, (.72 * math.cos(a), Y - .42, .72 * math.sin(a)), "palegold", detail=1, smooth=80)
i.cyl(.14, .5, (0, Y - .2, 0), "gold", rot=(90, 0, 0), sides=8, bevel=0)
i.ball((.42, .36, .42), (0, Y - .5, 0), "hotpink", glow=True, detail=1, smooth=0)

# Crown, worn at an angle
W = Matrix.Translation((-.12, 0, 1.1)) @ Matrix.Rotation(math.radians(-10), 4, "Y")
bm = bmesh.new(); n = 20; rows = []
for r0, r1, side in ((.72, .92, 1), (.62, .82, 0)):
    lo, hi = [], []
    for k in range(n):
        a = 2 * math.pi * k / n
        up = (.82, .5, .34, .5)[k % 4]
        r = r0 + (r1 - r0) * up / .82
        lo.append(bm.verts.new((r0 * math.cos(a), r0 * math.sin(a), 0)))
        hi.append(bm.verts.new((r * math.cos(a), r * math.sin(a), up)))
    rows.append((lo, hi))
(ol, oh), (il, ih) = rows
for k in range(n):
    j = (k + 1) % n
    for q in ((ol[k], ol[j], oh[j], oh[k]), (il[j], il[k], ih[k], ih[j]), (oh[k], oh[j], ih[j], ih[k]), (ol[j], ol[k], il[k], il[j])):
        bm.faces.new(q)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new("crown"); bm.to_mesh(me); bm.free()
o = bpy.data.objects.new("crown", me); i.add(o, "gold", smooth=30); o.matrix_basis = W
i.lathe([(.68, .0), (.86, .02), (.82, .2), (.68, 0)], color="palegold", sides=20, smooth=30).matrix_basis = W
i.lathe([(.66, .1), (.6, .4), (.34, .56), (0, .6)], color="darkpurple", sides=10, smooth=80).matrix_basis = W
for k in range(5):
    a = 2 * math.pi * k / 5
    i.ball(.24, color="palegold", detail=1).matrix_basis = W @ Matrix.Translation((.9 * math.cos(a), .9 * math.sin(a), .88))
i.finish()
