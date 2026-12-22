import math
from mathutils import Matrix, Vector
from kit import Item

i = Item("Arcade", size=3.9)

# Cabinet side profile (y, z), front is -y
side = [(-.85, -1.7), (.95, -1.7), (.95, 1.75), (.75, 1.95), (-.95, 1.95), (-1.0, 1.32), (-.35, 1.2), (-.72, -.05),
        (-1.35, -.2), (-1.35, -.5), (-.85, -.72)]
cy, cz = 0, .1


def grow(k):
    n = len(side); out = []
    for a in range(n):
        p, q, r = (Vector(side[j % n]) for j in (a - 1, a, a + 1))
        d1, d2 = (q - p).normalized(), (r - q).normalized()
        n1, n2 = Vector((d1.y, -d1.x)), Vector((d2.y, -d2.x))
        m = (n1 + n2) / (1 + n1.dot(n2))
        out.append(tuple(q + m * k))
    return out


T = (0, 0, 90)
for s in (-1, 1):
    i.plate(side, .34, (s * 1.12, 0, 0), "indigo", rot=T, bevel=0.07, segments=1)
    i.plate(grow(.06), .12, (s * 1.12, 0, 0), "hotpink", rot=T, bevel=0.03, segments=1)
i.plate(grow(-.09), 2.1, (0, 0, 0), "plum", rot=T, bevel=0)

# Screen, tilted back. Everything on it is placed in a local frame: x right, z up, y towards the back.
A = Vector((-.72, -.05)); B = Vector((-.35, 1.2)); mid = (A + B) / 2
F = Matrix.Translation((0, mid.x, mid.y)) @ Matrix.Rotation(-math.atan2(B.x - A.x, B.y - A.y), 4, "X")
i.box((1.98, .16, 1.24), (0, .04, 0), "navy", bevel=0.0, shade=False).matrix_basis = F @ Matrix.Translation((0, .04, 0))


def pixels(rows, px, frame, y, colors, depth=.1):
    """Pixel art made of merged rectangles."""
    h, w = len(rows), max(map(len, rows)); used = set()
    for r in range(h):
        for c in range(len(rows[r])):
            ch = rows[r][c]
            if ch not in colors or (r, c) in used: continue
            c2 = c
            while c2 + 1 < len(rows[r]) and rows[r][c2 + 1] == ch and (r, c2 + 1) not in used: c2 += 1
            r2 = r
            while r2 + 1 < h and all(k < len(rows[r2 + 1]) and rows[r2 + 1][k] == ch and (r2 + 1, k) not in used for k in range(c, c2 + 1)): r2 += 1
            used |= {(a, b) for a in range(r, r2 + 1) for b in range(c, c2 + 1)}
            col, glow = colors[ch]
            o = i.box(((c2 - c + 1) * px, depth, (r2 - r + 1) * px), (0, 0, 0), col, bevel=0, glow=glow, shade=False)
            o.matrix_basis = frame @ Matrix.Translation((((c + c2 + 1) / 2 - w / 2) * px, y, (h / 2 - (r + r2 + 1) / 2) * px))


# The scene: a pixel safe about to land on a pixel somebody
pixels(["....y....y......",
        "....y....y....w.",
        ".w.pppppppp.....",
        "...pyypp..p.....",
        "...pyypp..p...w.",
        "...pppppppp.....",
        "................",
        "....c.cc.c......",
        "....ccwwcc..ccc.",
        "......cc....ccc.",
        "cccccccccccccccc"], .112, F, -.08,
       {"p": ("hotpink", True), "c": ("cyan", True), "w": ("white", False), "y": ("yellow", False)})

# Marquee
M = Matrix.Translation((0, -.97, 1.63))
i.box((1.94, .2, .56), (0, -.92, 1.635), "hotpink", glow=True, bevel=0.04, segments=1)
pixels(["yy..yyy.yyy.yyy",
        "y.y.y.y.y.y.y.y",
        "y.y.yy..y.y.yyy",
        "yy..y.y.yyy.y.."], .108, M, -.08, {"y": ("white", False)})

# Control deck: joystick and fat buttons
D = Matrix.Translation((0, -1.05, -.13)) @ Matrix.Rotation(math.radians(13.4), 4, "X")
i.box((1.98, .74, .14), color="charcoal", bevel=0.04, segments=1).matrix_basis = D
i.cyl(.09, .42, color="lightgrey", sides=8, bevel=0).matrix_basis = D @ Matrix.Translation((-.52, 0, .24)) @ Matrix.Rotation(.25, 4, "Y")
i.ball(.4, color="red", detail=2).matrix_basis = D @ Matrix.Translation((-.45, 0, .52))
for x, y, c in ((.12, -.1, "yellow"), (.46, .08, "cyan"), (.8, -.04, "lime")):
    i.cyl(.15, .16, color=c, sides=12, bevel=0.04, segments=1).matrix_basis = D @ Matrix.Translation((x, y, .12))

# Coin door
i.box((1.05, .16, .72), (-.35, -.8, -1.12), "charcoal", bevel=0.05, segments=1)
for x in (-.58, -.12):
    i.box((.3, .12, .42), (x, -.89, -1.08), "amber", bevel=0.04, segments=1)
    i.box((.09, .1, .26), (x, -.94, -1.08), "black", bevel=0, shade=False)

# A coin that will clearly never fit in it
C = Matrix.Translation((1.28, -1.42, -1.0)) @ Matrix.Rotation(math.radians(-14), 4, "X") @ Matrix.Rotation(math.radians(-18), 4, "Z")
i.cyl(.78, .24, color="gold", sides=22, bevel=0.06, segments=1).matrix_basis = C @ Matrix.Rotation(math.pi / 2, 4, "X")
i.cyl(.6, .3, color="darkgold", sides=20, bevel=0.0).matrix_basis = C @ Matrix.Rotation(math.pi / 2, 4, "X")
star = [(math.sin(a * math.pi / 5) * (.44 if a % 2 == 0 else .21), math.cos(a * math.pi / 5) * (.44 if a % 2 == 0 else .21)) for a in range(10)]
i.plate(star, .4, color="lemon", bevel=0.03, segments=1).matrix_basis = C

# Side art and back vent so it is not a slab from behind
bolt = [(-.1, .62), (.34, .62), (.12, .14), (.4, .14), (-.26, -.66), (-.06, -.08), (-.36, -.08)]
for s in (-1, 1):
    i.plate([(x * 1.15, z * 1.15) for x, z in bolt], .12, (s * 1.29, .3, .2), "yellow", rot=T, bevel=0.02, segments=1)
i.box((1.5, .16, 2.3), (0, .9, .2), "indigo", bevel=0.05, segments=1)
for z in (.75, .45, .15):
    i.box((1.0, .12, .13), (0, .98, z), "black", bevel=0, shade=False)
i.finish()
