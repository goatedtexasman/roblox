"""Diamond: a safe cut from one giant gem, held in a silver ring setting. Gem-cut door, crystal cluster on top."""
import math
import bpy
from mathutils import Vector, Matrix
from kit import Safe

i = Safe("Diamond")
V = Vector


def facet(points, color, away):
    """One flat facet, facing away from the point `away`."""
    p = [V(q) for q in points]
    n = (p[1] - p[0]).cross(p[2] - p[0])
    if n.dot(sum(p, V()) / len(p) - V(away)) < 0: p.reverse()
    me = bpy.data.meshes.new("facet")
    me.from_pydata(p, [], [range(len(p))])
    return i.add(bpy.data.objects.new("facet", me), color, smooth=0)


def cut(points, out, colors, table, inner=0.55, away=(0, 0, 0)):
    """Brilliant-cut panel: edge triangles, corner triangles, and a raised table turned between them."""
    p = [V(q) for q in points]; n = len(p); c = sum(p, V()) / n
    m = [c + ((p[k] + p[(k + 1) % n]) / 2 - c) * inner + V(out) for k in range(n)]
    for k in range(n):
        j = (k + 1) % n
        facet((p[k], p[j], m[k]), colors[2 * k % len(colors)], away)
        facet((p[j], m[j], m[k]), colors[(2 * k + 1) % len(colors)], away)
    if table: facet(m, table, away)
    return m


def step_gem(at, yaw):
    """Emerald-cut gem in a silver rim, for the sides and back. Oblong, so it is never mistaken for the door."""
    turn = Matrix.Translation(at) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
    def loop(w, h, y):
        c = min(w, h) * 0.42
        return [turn @ V((x, y, z)) for x, z in ((w - c, -h), (w, c - h), (w, h - c), (w - c, h), (c - w, h), (-w, h - c), (-w, c - h), (c - w, -h))]
    rings = [loop(1.28, 1.08, 0.3), loop(1.28, 1.08, -0.08), loop(1.1, 0.9, -0.08), loop(0.84, 0.64, -0.24), loop(0.5, 0.32, -0.32)]
    tones = [["moon"] * 8, ["moon"] * 8,   # starts bottom right, goes round to the bottom
             ["blue", "cyan", "white", "sky", "white", "cyan", "blue", "darkblue"],
             ["cyan", "sky", "cyan", "white", "cyan", "sky", "cyan", "blue"]]
    for a, b, t in zip(rings, rings[1:], tones):
        for k in range(8):
            j = (k + 1) % 8
            facet((a[k], a[j], b[j], b[k]), t[k], turn @ V((0, 1.5, 0)))
    facet(rings[-1], "white", turn @ V((0, 1.5, 0)))


# ---- body: a block with every edge and corner cut off, a little narrower at the bottom
HX, Y0, Y1, Z0, Z1, C = 2.62, -2.22, 2.6, -2.3, 2.0, 0.85
def P(kind, sx, sy, sz):
    x, y, z = HX, (Y1 if sy > 0 else -Y0), (Z1 if sz > 0 else -Z0)
    if kind != "x": x -= C
    if kind != "y": y -= C
    if kind != "z": z -= C
    return V((sx * (x - 0.07 * (Z1 - sz * z)), sy * y, sz * z))

S = (-1, 1)
Q = ((-1, -1), (1, -1), (1, 1), (-1, 1))
# tones run from deep at the bottom to pale at the top, the same left and right: a cut gem, not confetti
RIM = ["blue", "cyan", "sky", "cyan", "white", "cyan", "sky", "cyan"]
for s in S:
    side = [P("x", s, a, b) for a, b in Q]
    cut(side, (s * 0.1, 0, 0), RIM, "sky", 0.7)
    step_gem((s * 2.6, 0.15, -0.12), 90 * s)
cut([P("y", a, -1, b) for a, b in Q], (0, 0, 0), ["cyan", "sky"], "blue")
cut([P("y", a, 1, b) for a, b in Q], (0, 0.1, 0), RIM, "sky", 0.7)
step_gem((0, 2.7, -0.12), 180)
facet([P("z", a, b, 1) for a, b in Q], "sky", (0, 0, 0))
facet([P("z", a, b, -1) for a, b in Q], "blue", (0, 0, 0))
for a in S:
    for b in S:
        # long edge cuts, each split corner to corner into two tones
        for e, t in (([P("x", a, b, -1), P("x", a, b, 1), P("y", a, b, 1), P("y", a, b, -1)], ("blue", "cyan")),
                     ([P("x", a, -1, b), P("x", a, 1, b), P("z", a, 1, b), P("z", a, -1, b)], ("sky", "cyan") if b > 0 else ("blue", "darkblue")),
                     ([P("y", -1, a, b), P("y", 1, a, b), P("z", 1, a, b), P("z", -1, a, b)], ("cyan", "sky") if b > 0 else ("darkblue", "blue"))):
            facet((e[0], e[1], e[2]), t[0], (0, 0, 0)); facet((e[0], e[2], e[3]), t[1], (0, 0, 0))
        for c in S:
            facet([P(k, a, b, c) for k in "xyz"], "white" if c > 0 else "sky", (0, 0, 0))

# ---- silver setting: a base ring, and claws that stand on the floor and grip the corners
i.box((4.2, 4.1, 0.4), (0, 0.15, -2.28), "lightgrey", bevel=0.15, segments=1)
for a in S:
    for b in S:
        x, y = a * 2.12, (2.24 if b > 0 else -1.86)
        i.tube([(x * 1.03, y * 1.03, -2.6), (x * 1.03, y * 1.03, -1.7), (x * 1.05, y * 1.05, 0), (x * 1.07, y * 1.07, 1.1), (x * 0.86, y * 0.86, 1.95)],
               [0.5, 0.36, 0.3, 0.33, 0.27], color="moon", sides=6, steps=2, smooth=0)
        i.ball(0.66, (x * 0.86, y * 0.86, 1.95), "white", detail=1, smooth=0)
        i.cyl(0.72, 0.5, (x * 1.03, y * 1.03, -2.55), "steel", top=0.52, sides=8, bevel=0.08, segments=1)

# ---- door: an octagon brilliant in a silver bezel
def ring(r, y, turn=0.0, n=8):
    return [V((r * math.cos(math.radians(360 / n * (k + turn))), y, r * math.sin(math.radians(360 / n * (k + turn))))) for k in range(n)]

F = Y0
i.lathe([(0, -0.3), (2.12, -0.3), (2.12, 0.2), (1.98, 0.34), (1.7, 0.34), (1.7, 0.1), (0, 0.1)], (0, F, 0), "steel", rot=(90, 22.5, 0), sides=8, smooth=0)
A, B, T = ring(1.72, F - 0.26, 0.5), ring(1.38, F - 0.6, 1), ring(0.92, F - 0.78, 1.5)
for k in range(8):
    j, h = (k + 1) % 8, (0, 5, 0)
    facet((A[k], A[j], B[k]), "blue", h)
    facet((A[j], B[j], B[k]), "cyan", h)
    facet((B[k], B[j], T[k]), "white", h)
    facet((B[j], T[j], T[k]), "sky", h)
facet(T, "blue", (0, 5, 0))
for z in (-0.8, 0.8):                          # hinges
    i.cyl(0.27, 0.85, (-2.12, F - 0.3, z), "grey", sides=8, bevel=0.06, segments=1)
    i.box((0.75, 0.25, 0.45), (-1.75, F - 0.42, z), "grey", bevel=0.07, segments=1)

# ---- crystals: six-sided, pointed, every side its own tone
def crystal(at, to, r, tones, tip=0.38, waist=1.12):
    a, b = V(at), V(to); d = (b - a).normalized()
    u = d.orthogonal().normalized(); w = d.cross(u); L = (b - a).length
    def loop(rad, t): return [a + d * t + (u * math.cos(k * math.pi / 3) + w * math.sin(k * math.pi / 3)) * rad for k in range(6)]
    lo, hi = loop(r, 0), loop(r * waist, L * (1 - tip)); mid = a + d * L * 0.4
    for k in range(6):
        j = (k + 1) % 6
        facet((lo[k], lo[j], hi[j], hi[k]), tones[k % len(tones)], mid)
        facet((hi[k], hi[j], b), tones[(k + 2) % len(tones)], mid)
    facet(lo, tones[0], mid)

# handle: three crystal spokes round a glowing gem
H = F - 0.93
i.cyl(0.5, 0.5, (0, F - 0.85, 0), "steel", rot=(90, 0, 0), sides=8, bevel=0.07, segments=1)
for k in range(3):
    a = math.radians(90 + 120 * k + 14)
    crystal((0.2 * math.cos(a), H, 0.2 * math.sin(a)), (1.35 * math.cos(a), H, 1.35 * math.sin(a)), 0.17, ["white", "moon", "lightgrey"], 0.3, 1.25)
i.ball((0.62, 0.42, 0.62), (0, F - 1.03, 0), "cyan", detail=1, smooth=0, glow=True)

# ---- crown: a crystal cluster growing out of the top
i.cyl(1.25, 0.4, (0, 0.15, 1.98), "steel", sides=8, bevel=0.1, segments=1)
for at, to, r, tones in (
        ((0, 0.2, 1.8), (0.12, 0.25, 3.58), 0.5, ["cyan", "white", "sky", "blue"]),
        ((-0.5, 0.1, 1.9), (-1.3, -0.1, 3.3), 0.38, ["sky", "white", "blue"]),
        ((0.55, 0.0, 1.9), (1.2, -0.25, 3.1), 0.36, ["white", "cyan", "sky"]),
        ((-0.05, -0.4, 1.9), (-0.25, -0.95, 2.95), 0.3, ["cyan", "sky", "white"]),
        ((0.3, 0.7, 1.9), (0.65, 1.3, 3.05), 0.33, ["blue", "sky", "white"]),
        ((-0.4, 0.7, 1.9), (-0.8, 1.2, 2.85), 0.28, ["cyan", "white", "sky"])):
    crystal(at, to, r, tones)
i.finish()
