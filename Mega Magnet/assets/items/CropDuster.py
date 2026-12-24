"""The second helicopter: a tidy 1950s farm sprayer with a bubble cockpit, tanks of green stuff,
long spray arms and a corn cob on the tail. Proportions follow a Bell 47G, squashed to toy length."""
import math
from kit import Item

i = Item("CropDuster")
C = (0, -2.5, 0.75)            # middle of the bubble
R = (3.35, 3.55, 3.1)
SEAM = -0.32                   # where glass meets the belly pan, as a share of the bubble's height
def ring(z, grow=1.0):         # the bubble's outline at height z (share of its radius)
    f = math.sqrt(max(0, 1 - z * z)) * grow
    return (C[2] + z * R[2], R[0] * f, R[1] * f, C[1])

# ---- belly pan, tanks, fins (paint) ---------------------------------------------------
i.begin("paint")
i.loft([ring(-0.93), ring(-0.8), ring(-0.6), ring(-0.45), ring(SEAM, 1.0), ring(SEAM, 0.93), ring(-0.72, 0.85)], sides=28, power=2)
i.cyl(2.45, 0.45, (0, 0.6, 0.62), rot=(90, 0, 0), sides=24, bevel=0.12)                      # bulkhead behind the seat
for s in (-1, 1):                                                                              # saddle fuel tanks
    i.lathe([(0, -1.75), (0.55, -1.68), (0.88, -1.35), (0.95, -0.9), (0.95, 0.9), (0.88, 1.35), (0.55, 1.68), (0, 1.75)],
            (s * 1.45, 2.3, 2.95), rot=(90, 0, 0), sides=16, smooth=50)
i.plate([(-1.0, -1.1), (0.9, -1.7), (1.5, -1.55), (1.75, 1.5), (0.95, 1.85), (0.2, 0.9)], 0.24, (0, 13.0, 2.3), rot=(0, 0, 90), bevel=0.08)   # tail fin
i.box((5.4, 1.25, 0.24), (0, 11.0, 1.95), bevel=0.09)                                              # stabiliser

i.begin("body")
# ---- bubble frame ----------------------------------------------------------------------
i.loft([ring(SEAM - 0.05, 1.03), ring(SEAM, 1.05), ring(SEAM + 0.05, 1.03), ring(SEAM + 0.05, 0.97), ring(SEAM - 0.05, 0.97), ring(SEAM - 0.05, 1.03)],
       "orange", sides=28, power=2, closed=False, smooth=30)
def arch(y, r, color, grow=1.01):  # hoop over the bubble at depth y (share of its radius)
    f = math.sqrt(1 - y * y) * grow; a0 = math.asin(max(SEAM / f, -1))
    pts = [(math.cos(a) * f * R[0], C[1] + y * R[1], C[2] + math.sin(a) * f * R[2]) for a in (a0 + (math.pi - 2 * a0) * k / 8 for k in range(9))]
    i.tube(pts, r, color=color, sides=5, steps=2)
arch(0.86, 0.17, "lightsteel"); arch(0.15, 0.1, "lightsteel")
i.tube([(0, C[1] - math.cos(a) * R[1] * 1.01, C[2] + math.sin(a) * R[2] * 1.01) for a in (-0.3 + 0.267 * k for k in range(8))], 0.08, color="lightsteel", sides=5, steps=1)
for s in (-1, 1): i.box((0.14, 0.7, 0.2), (s * 3.33, -1.6, 0.45), "darkiron", bevel=0.04)             # door handles
# landing light and a stripe round the nose
i.cyl(0.6, 0.4, (0, -5.25, -0.95), "darkiron", (118, 0, 0), sides=14, bevel=0.06)
i.ball((0.92, 0.92, 0.34), (0, -5.42, -1.04), "cream", (118, 0, 0), detail=2, shade=False)

# ---- inside: bench, dashboard, stick, straw hat ------------------------------------------
i.box((4.1, 1.5, 0.75), (0, -0.75, -0.75), "orange", bevel=0.2, segments=2)
i.box((4.1, 0.5, 1.9), (0, 0.08, 0.5), "orange", (-8, 0, 0), bevel=0.2, segments=2)
for x in (-0.7, 0.7): i.box((0.08, 0.52, 1.8), (x, 0.0, 0.52), "cream", (-8, 0, 0), bevel=0)
i.box((0.9, 0.6, 1.5), (0, -4.1, -0.75), "darkiron", (18, 0, 0), bevel=0.08)
i.box((2.0, 0.5, 0.95), (0, -4.1, 0.25), "darkiron", (18, 0, 0), bevel=0.12)
for x, r in ((-0.6, 0.3), (0.05, 0.24), (0.62, 0.3)): i.cyl(r, 0.1, (x, -3.83, 0.36), "cream", (-72, 0, 0), sides=10, bevel=0)
i.tube([(-0.9, -2.4, -1.6), (-0.9, -2.3, -0.6), (-0.9, -1.9, 0.1)], 0.09, color="darkiron", sides=6, steps=2)
i.ball(0.4, (-0.9, -1.88, 0.18), "red", detail=2)
i.lathe([(0, 0.62), (0.42, 0.56), (0.55, 0.05), (1.15, -0.02), (1.15, -0.1), (0, -0.1)], (1.1, 0.0, 1.62), "yellow", (0, 12, 0), sides=14, smooth=50)
i.torus(0.56, 0.08, (1.1, 0, 1.72), "red", (0, 12, 0), sides=10, ring=3)

# ---- engine in the open, tidy this time ----------------------------------------------------
i.box((1.7, 2.6, 1.9), (0, 2.3, 0.3), "iron", bevel=0.16)
for s in (-1, 1):
    for k in range(3):
        y = 1.45 + 0.85 * k
        i.cyl(0.33, 1.0, (s * 1.2, y, 0.65), "steel", (0, 90, 0), sides=10, bevel=0)
        for f in range(2): i.cyl(0.43, 0.11, (s * (1.05 + 0.32 * f), y, 0.65), "lightsteel", (0, 90, 0), sides=10, bevel=0)
    i.tube([(s * 1.2, 3.4, 0.2), (s * 1.35, 4.1, 0.1), (s * 1.2, 4.8, -0.35)], [0.22, 0.24, 0.3], color="copper", sides=8, steps=3)
    i.cyl(0.21, 0.06, (s * 1.19, 4.82, -0.36), "black", (-58, 0, 0), sides=8, bevel=0)
i.cyl(0.95, 0.4, (0, 2.0, 1.45), "darkiron", sides=16, bevel=0.08)                                    # cooling fan
i.cyl(0.3, 3.6, (0, 2.0, 3.0), "lightsteel", sides=10, bevel=0)                                      # mast
i.cyl(0.55, 0.5, (0, 2.0, 3.6), "darkiron", sides=12, bevel=0.08)
for s in (-1, 1):
    i.bar((s * 0.75, 0.9, 2.0), (0, 2.0, 3.6), 0.11, "iron", sides=6); i.bar((s * 0.75, 3.2, 1.2), (0, 2.0, 3.6), 0.11, "iron", sides=6)
    for y in (1.5, 3.1): i.torus(0.97, 0.07, (s * 1.45, y, 2.95), "orange", (90, 0, 0), sides=16, ring=3)       # tank straps
    i.cyl(0.2, 0.25, (s * 1.45, 1.5, 3.95), "darkiron", sides=8, bevel=0)

# ---- spray gear: two tanks, arms, nozzles ----------------------------------------------------
for s in (-1, 1):
    x = s * 2.75
    i.lathe([(0, -1.75), (0.8, -1.7), (1.12, -1.4), (1.12, -0.9), (1.12, 0.35)], (x, 2.6, -0.45), "A6D94A", (90, 0, 0), sides=16, smooth=50)   # full of green stuff
    i.lathe([(1.12, 0.35), (1.12, 1.4), (0.8, 1.7), (0, 1.75)], (x, 2.6, -0.45), "cream", (90, 0, 0), sides=16, smooth=50)
    for y in (1.7, 3.4): i.torus(1.13, 0.09, (x, y, -0.45), "iron", (90, 0, 0), sides=16, ring=3)
    i.cyl(0.36, 0.3, (x, 2.0, 0.72), "orange", sides=10, bevel=0)
    i.tube([(x, 2.9, -1.5), (s * 2.3, 2.9, -2.1), (s * 1.4, 2.9, -2.2)], 0.12, color="A6D94A", sides=6, steps=2)
    i.bar((s * 2.0, 2.9, -1.95), (s * 9.6, 2.9, -1.55), 0.16, "lightsteel", sides=8)
    i.ball(0.45, (s * 9.6, 2.9, -1.55), "orange", detail=2)
    i.bar((s * 3.0, 2.9, 0.3), (s * 6.8, 2.9, -1.65), 0.075, "iron", sides=5)
    for k in range(5):
        nx = 3.6 + 1.35 * k; nz = -1.95 + (nx - 2.0) * 0.4 / 7.6
        i.cyl(0.15, 0.36, (s * nx, 2.9, nz - 0.26), "darkiron", sides=6, bevel=0)
        i.cyl(0.27, 0.24, (s * nx, 2.9, nz - 0.5), "orange", sides=6, top=0.14, bevel=0)

# ---- lattice tail: square, bright, tapering ---------------------------------------------------
A, B = 3.4, 13.6
def corner(k, y):
    t = (y - A) / (B - A); w = 0.85 * (1 - t) + 0.25 * t; h = 0.8 * (1 - t) + 0.24 * t
    sx, sz = ((-1, -1), (1, -1), (1, 1), (-1, 1))[k % 4]
    return (sx * w, y, 0.55 + 0.95 * t + sz * h)
for k in range(4): i.bar(corner(k, A), corner(k, B), 0.14, "orange", sides=6)
N = 6; edge = [A + (B - A) * (1 - (1 - n / N) ** 1.25) for n in range(N + 1)]
for n in range(N):
    for k in range(4):
        i.bar(corner(k + n % 2, edge[n]), corner(k + 1 - n % 2, edge[n + 1]), 0.085, "lightsteel", sides=4)
        i.bar(corner(k, edge[n + 1]), corner(k + 1, edge[n + 1]), 0.085, "lightsteel", sides=4)
i.tube([(0, 12.6, 0.9), (0, 13.6, -0.2), (0, 15.0, 0.1), (0, 15.6, 1.6), (0, 15.2, 2.9)], 0.11, color="lightsteel", sides=6, steps=3)   # tail guard
for s in (-1, 1): i.box((0.5, 1.29, 0.28), (s * 2.35, 11.0, 1.95), "orange", bevel=0.09)
i.cyl(0.24, 0.9, (-0.35, 13.7, 1.5), "darkiron", (0, 90, 0), sides=8, bevel=0)
# corn cob on both sides of the fin
for s in (-1, 1):
    x = s * 0.14
    i.ball((0.2, 0.72, 1.5), (x, 13.35, 2.75), "yellow", detail=2)
    for z in (2.35, 2.75, 3.15):
        for dy in (-0.16, 0.16): i.ball((0.1, 0.2, 0.2), (s * 0.235, 13.35 + dy, z), "FFE68A", detail=1, shade=False)
    for t in (-1, 1): i.ball((0.2, 0.4, 1.0), (x * 1.25, 13.35 + t * 0.28, 2.2), "4E9A3B", (t * 22, 0, 0), detail=1)

# ---- skids ----------------------------------------------------------------------------------
for s in (-1, 1):
    x = s * 3.3
    i.tube([(x, -6.0, -1.75), (x, -5.4, -2.35), (x, -4.2, -2.66), (x, 1, -2.68), (x, 4.6, -2.68)], 0.22, color="lightsteel", sides=7, steps=3)
    i.cyl(0.27, 0.8, (x, 4.45, -2.63), "orange", (90, 0, 0), sides=10, bevel=0)
    for y in (-3.4, 1.6): i.tube([(s * 1.2, y, -1.75), (s * 2.4, y, -1.75), (s * 3.05, y, -2.1), (x, y, -2.65)], 0.17, color="iron", sides=7, steps=2)
# a corn stalk it dragged home
i.tube([(-3.4, -4.6, -2.4), (-3.75, -4.9, -1.6), (-3.65, -5.3, -0.7)], 0.09, color="4E9A3B", sides=5, steps=2)
i.ball((0.34, 0.34, 0.8), (-3.95, -4.95, -1.25), "yellow", (0, -25, 0), detail=2)
for a, z in ((40, -1.9), (200, -1.3), (120, -0.85)): i.ball((1.3, 0.3, 0.12), (-3.72 + 0.5 * math.cos(math.radians(a)), -4.95 + 0.5 * math.sin(math.radians(a)), z), "4E9A3B", (0, -28, a), detail=1)
# winch
i.box((1.4, 1.2, 0.5), (0, 0, -2.0), "darkiron", bevel=0.1)
i.cyl(0.42, 1.0, (0, 0, -2.3), "orange", (0, 90, 0), sides=12, bevel=0.05)

i.begin("glass")
i.dome(R, C, low=SEAM, back=0.86, across=16, up=7)

# ---- rotor: two matching blades and the weighted bar ---------------------------------------------
P = (0, 2.0, 4.95)
i.begin("rotor", P)
def at(x, y=0, z=0): return (P[0] + x, P[1] + y, P[2] + z)
i.cyl(0.7, 0.45, at(0), "darkiron", sides=12, bevel=0.1)
i.cyl(0.32, 0.5, at(0, 0, 0.4), "orange", sides=10, bevel=0.08)
i.box((3.6, 0.7, 0.26), at(0), "iron", bevel=0.06)
for s in (-1, 1):
    i.box((9.4, 1.3, 0.18), at(s * 6.3), "cream", (s * 5, 0, 0), bevel=0.06)
    i.box((0.9, 1.35, 0.2), at(s * 10.5), "orange", (s * 5, 0, 0), bevel=0.06)
    i.box((0.5, 1.35, 0.2), at(s * 9.1), "orange", (s * 5, 0, 0), bevel=0.06)
    i.bar(at(0, s * 0.3, -0.3), at(0, s * 2.7, -0.3), 0.1, "lightsteel", sides=6)
    i.ball((0.42, 0.75, 0.42), at(0, s * 2.8, -0.3), "orange", detail=2)
    for y in (-0.18, 0.18): i.ball(0.22, at(s * 1.55, y, 0.15), "lightsteel", detail=1)

P = (-0.85, 13.7, 1.5)
i.begin("tailrotor", P)
i.ball((0.4, 0.55, 0.55), P, "darkiron", detail=2)
for s in (-1, 1):
    i.box((0.12, 0.5, 1.45), (P[0], P[1], P[2] + s * 0.85), "cream", bevel=0.05)
    i.box((0.14, 0.53, 0.32), (P[0], P[1], P[2] + s * 1.45), "orange", bevel=0.05)

i.finish(factory="F6E7C1")
