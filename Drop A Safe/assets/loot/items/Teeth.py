import math
from mathutils import Matrix, Vector
from kit import Item

i = Item("Teeth", size=3.8)
HINGE = Vector((0, 1.05, 0.0))
OPEN = math.radians(-27)


def arch(t, w=1.4, d=1.95):
    """t -1..1 round the horseshoe, front in the middle. Returns x, y, facing degrees."""
    a = t * math.radians(90)
    x, y = w * math.sin(a), 0.6 - d * math.cos(a)
    return x, y, math.degrees(math.atan2(d * math.sin(a), w * math.cos(a)))


def jaw(up):
    """up = 1 upper, -1 lower. Built closed; the upper one is then swung open on the hinge."""
    gum = [(*arch(t)[:2], up * 0.95) for t in (-1, -0.72, -0.4, 0, 0.4, 0.72, 1)]
    gum = [(gum[0][0], 1.1, up * 0.92)] + gum + [(gum[-1][0], 1.1, up * 0.92)]
    out = [i.tube(gum, [0.2, 0.4, 0.44, 0.45, 0.46, 0.45, 0.44, 0.4, 0.2], color="gum", sides=7, steps=2, smooth=70)]
    out.append(i.ball((2.7, 3.0, 0.95 if up > 0 else 0.6), (0, 0.05, up * (1.02 if up > 0 else 0.95)), "gum" if up > 0 else "rose", detail=2))
    n = 8
    for k in range(n):
        t = (k - (n - 1) / 2) / ((n - 1) / 2) * 0.8
        x, y, a = arch(t, 1.5, 2.05)
        f = 1 - abs(t)
        wide, h = (0.64, 1.0) if f > 0.8 else (0.6, 0.92) if f > 0.6 else (0.56, 0.84)
        if up < 0: h -= 0.1
        gold = up > 0 and k == 2
        o = i.box((wide, 0.46, h), (x, y, up * (1.0 - h / 2)), "gold" if gold else "white", rot=(0, 0, a),
                  bevel=0.12, segments=1, shade=gold, smooth=50)
        for v in o.data.vertices:      # narrow roots, so the gum line is a clean scallop
            if v.co.z * up > 0: v.co.x *= 0.72; v.co.y *= 0.6
        out.append(o)
        if gold:      # a diamond set in the gold one
            n2 = Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0))
            g = i.lathe([(0.0, -0.1), (0.19, 0.0), (0.12, 0.1), (0, 0.12)], color="cyan", sides=8, glow=True, smooth=0)
            g.data.transform(Matrix.Translation(Vector((x, y, 0.27)) + n2 * 0.23) @ n2.to_track_quat("Z", "Y").to_matrix().to_4x4())
            out.append(g)
    for s in (-1, 1):   # gold hinge arms gripping the gum ends
        out.append(i.box((0.24, 0.5, 1.0), (s * 1.52, 1.02, up * 0.5), "gold", rot=(up * -4, 0, 0), bevel=0.08, segments=1))
    return out


jaw(-1)
swing = Matrix.Translation(HINGE) @ Matrix.Rotation(OPEN, 4, "X") @ Matrix.Translation(-HINGE)
for o in jaw(1):
    o.data.transform(swing @ Matrix.LocRotScale(o.location, o.rotation_euler, None))
    o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0)

for s in (-1, 1):
    i.cyl(0.34, 0.46, (s * 1.56, 1.05, 0), "darkgold", rot=(0, 90, 0), sides=11, bevel=0)
# Wind-up key
i.tube([(-1.6, 1.05, 0), (-2.35, 1.05, 0)], 0.12, color="darkgold", sides=6, steps=1)
for s in (-1, 1):
    i.torus(0.33, 0.13, (-2.42, 1.05, s * 0.36), "gold", rot=(90, 0, 0), sides=10, ring=5)
# Big gold clockwork feet
for s in (-1, 1):
    i.ball((0.95, 1.5, 0.7), (s * 0.66, -0.6, -1.5), "gold", rot=(0, 0, s * 10), detail=2)
i.finish()
