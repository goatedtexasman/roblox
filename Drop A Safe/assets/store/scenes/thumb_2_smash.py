# python compose.py thumb_2_smash --sat 1.15
import math, random
import bpy
from mathutils import Vector
from artkit import Art, kit
kit.PALETTE["pit"] = "07050D"   # darkness inside the safe
a = Art("thumb_2_smash", seed=7)
R = a.rng
a.sky()
TOWER, SPIN = (-88, 74, -0.42), 40   # the crane stays clear of the mascot, a dark base sits behind the girl
def keep(name, x, y, z):
    """Plaza, tower and hills, nothing close to the smash and no blank signs."""
    if name.startswith(("Yard", "Height", "Board", "Body", "Title", "Core", "Luck", "Help", "Start", "Lift", "Theme", "Stand", "Sign", "Warning", "Post", "Foot", "Frame", "glow", "Gate", "Chevron")): return False
    if name == "PlazaWedge": return True
    c, s = math.cos(math.radians(SPIN)), math.sin(math.radians(SPIN))
    x, y = x * c - y * s + TOWER[0], x * s + y * c + TOWER[1]
    return math.hypot(x, y) > 48 and not name.startswith("Base") or name == "BasePurple"
a.map(keep, TOWER, (0, 0, SPIN))

# ---- the hole: jagged black star in the road, and slabs of road tipped up round it
star = []
for i in range(26):
    t = math.tau * i / 26 + R.uniform(-0.08, 0.08); r = R.uniform(9.5, 14) if i % 2 else R.uniform(6.2, 7.2)
    star.append((r * math.cos(t), r * math.sin(t) * 0.9))
a.plate(star, 0.05, (0, 2.5, 0.04), "charcoal", (-90, 0, 0), bevel=0)
for ang in (186, 208, 229, 243, 281, 296, 322, 350, 12, 168):
    r = R.uniform(6.4, 8.2); t = math.radians(ang); s = R.uniform(0.8, 2.1)
    with a.group((r * math.cos(t), 2.5 + r * math.sin(t) * 0.9, 0.25), (0, 0, ang + 90 + R.uniform(-22, 22))):
        a.plate([(-s, -s * .5), (s * .8, -s * .6), (s, s * .3), (0, s * .7), (-s * .8, s * .4)], 0.7, (0, 0, 0), R.choice(("cream", "sand")), (-90 - R.uniform(14, 40), 0, 0), bevel=0.08)

# ---- burst Void Safe (shapes from ../safes/items/Void.py): horns, claw feet, runes, swirl door
B, T = "void", "magenta"
def torn(w, h, teeth, pit=False):
    """Wall with a ripped, pale top edge, standing on z=0, thick along Y. pit: black inside face."""
    n = len(teeth) - 1
    top = [(w / 2 - w * i / n, h * k) for i, k in enumerate(teeth)]
    a.plate([(-w / 2, 0), (w / 2, 0)] + top, 0.8, (0, 0, 0), B, bevel=0.1, finish="gloss")
    a.tube([(x, 0, z) for x, z in top], 0.2, color="lavender", sides=6, steps=1)
    if pit: a.plate([(-w / 2 + .4, 0.3), (w / 2 - .4, 0.3)] + [(x * 0.9, z - 0.55) for x, z in top], 0.2, (0, -0.4, 0), "pit", bevel=0)
def horn(at, rot=(0, 0, 0), scale=1):
    with a.group(at, rot, scale):
        a.tube([(0, 0, -0.3), (0.25, 0, 0.7), (0, 0, 1.7), (-0.9, 0, 2.4)], [0.62, 0.54, 0.36, 0.03], color="lavender", sides=8, steps=4)
        a.torus(0.6, 0.13, (0.05, 0, 0.1), T, sides=16, glow=True)
def claw(x, y):
    a.box((1.7, 1.7, 1.5), (x, y, 0.85), "darkpurple", bevel=0.25, finish="gloss")
    a.tube([(x * 0.93, y * 0.95, 1.5), (x * 1.1, y * 1.18, 1.25), (x * 1.22, y * 1.38, 0.55)], [0.5, 0.55, 0.06], color="lavender", sides=6, steps=2)
EYE = [[(-0.95, 0), (-0.4, 0.42), (0.4, 0.42), (0.95, 0), (0.4, -0.42), (-0.4, -0.42), (-0.95, 0)], [(0, 0.3), (0, -0.3)],
       [(0, 0.72), (0, 1.02)], [(-0.55, 0.68), (-0.72, 0.9)], [(0.55, 0.68), (0.72, 0.9)]]
def void_door():
    a.cyl(1.9, 0.5, (0, 0.1, 0), "darkpurple", (90, 0, 0), sides=16)
    a.lathe([(1.42, 0), (1.42, 0.5), (1.55, 0.62), (1.85, 0.62), (2.0, 0.5), (2.0, -0.2)], (0, 0, 0), "purple", (90, 0, 0), sides=20, finish="gloss")
    a.cyl(1.5, 0.3, (0, -0.1, 0), "black", (90, 0, 0), sides=20, bevel=0)
    for k in range(5):
        out, inn = [], []
        for t in range(8):
            u = t / 7; g = math.radians(72 * k) + u * 1.75; q = 1.38 - 0.55 * u; w = 0.04 + 0.26 * math.sin(math.pi * min(u * 1.15, 1)) ** 0.8
            out.append((q * math.cos(g), q * math.sin(g))); inn.append(((q - w) * math.cos(g), (q - w) * math.sin(g)))
        a.plate(out + inn[::-1], 0.2, (0, -0.3, 0), T, bevel=0, glow=True)
    a.torus(0.66, 0.11, (0, -0.36, 0), "cyan", (90, 0, 0), sides=28, glow=True)
    a.ball((1.15, 0.8, 1.15), (0, -0.3, 0), "black", detail=4, finish="gloss")
    for k in range(3):
        g = math.radians(120 * k + 90)
        pt = lambda q, da, y: (q * math.cos(g + da), -y, q * math.sin(g + da))
        a.tube([pt(1.7, 0, 0.4), pt(1.55, 0.03, 0.95), pt(1.05, 0.25, 1.1), pt(0.5, 0.75, 0.85)], [0.28, 0.28, 0.2, 0.02], color="lavender", sides=8)
    for z in (-0.7, 0.7):
        a.box((0.9, 0.4, 0.5), (-2.05, -0.1, z), "darkpurple", bevel=0.07); a.cyl(0.27, 0.9, (-2.5, -0.1, z), "lavender", sides=12)
with a.group((0, 3.4, -0.5), (-3, -5, 4)):
    a.box((8, 7, 0.9), (0, 0, 0.45), B, bevel=0.2, finish="gloss")
    a.box((7, 6.2, 0.1), (0, 0, 0.92), "pit", bevel=0)
    with a.group((0, 3.1, 0.4), (-5, 0, 0)): torn(8, 7, (0.72, 0.95, 0.78, 1.0, 0.86, 0.98, 0.9), pit=True)
    with a.group((-3.7, 0, 0.4), (0, -12, 90)): torn(6.6, 6.2, (1.0, 0.8, 0.92, 0.55, 0.7, 0.45))
    for x, y in ((-3.6, -3), (3.6, -3), (3.6, 3)): claw(x, y)
    horn((-4.3, 3.1, 6.7), (0, -8, 180), 1.25)
with a.group((4.4, 3.4, 0.5), (-42, 0, -80)):
    torn(6.4, 5.6, (0.9, 0.7, 1.0, 0.75, 0.95))
    for st in EYE: a.tube([(u * 1.3 + 0.2, -0.45, v * 1.3 + 2.4) for u, v in st], 0.14, color="cyan", sides=6, steps=1, glow=True)
with a.group((6.9, -3.9, 1.75), (-42, 8, 20), 1.42): void_door()

# ---- the prize, one eyebrow up
with a.group((0.3, -0.1, 0.3), (0, -9, 0)):
    d = a.loot("Dino", scale=1.85)
bpy.context.view_layer.update()
def brow(x, z, tilt):
    best = None
    for o in d.children:
        ok, p, n, _ = o.ray_cast(Vector((x, -10, z - 1.8)), Vector((0, 1, 0)))
        if ok and (best is None or p.y < best): best = p.y
    a.stack.append(d); a.box((0.62, 0.16, 0.15), (x, (best or -1) - 0.05, z), "darkbrown", (0, tilt, 0), bevel=0.06); a.stack.pop()
brow(-0.26, 3.34, -22); brow(0.6, 3.2, 12)

# ---- three greedy players
a.avatar((-8.0, -2.6, 0.7), (0, 0, 60), 1.5, shirt="red", face="grin", look=(0.9, -0.2), lean=(44, 0, 0), head=(-34, 0, -26),
         arms=((100, 2, 5), (118, 4, 5)), legs=((95, 0, 85), (-68, 0, 25)))
a.avatar((11.9, 1.8, 4.4), (58, 0, -62), 1.4, shirt="orange", skin="skin", hair="ponytail", hair_color="coral", face="scream",
         look=(-0.9, -0.3), lean=(12, 0, 0), head=(-52, 0, 20), arms=((150, 6, 0), (138, 10, 0)), legs=((-8, 6, 20), (22, 8, 70)))
m = a.avatar((5.0, 8.0, 3.3), (0, 0, -40), 1.5, shirt="white", pants="navy", skin="tan", hair="beanie", hair_color="blue", face="smirk",
         look=(-0.7, -0.8), lean=(50, 0, 0), head=(-34, 0, 22), arms=((108, 6, 5), (100, -6, 5)), legs=((-45, 0, 40), (60, 0, 70)), head_scale=1.35)
for o in m["head"].children:   # his eyebrows would poke through the beanie
    if o.data and o.data.materials[0].name == "matte_darkbrown": bpy.data.objects.remove(o)

# ---- dust: a few big squashed clouds with little ones tucked in: (x, y, width, height)
for x, y, w, h in ((-14.2, 5, 5.6, 4.6), (-10.6, 6.4, 4.4, 5.2), (-17.4, 3.4, 5, 2.8), (-12.2, 3, 3.4, 2.3), (-8.2, 7, 2.6, 2.4), (-14.6, 0.8, 2.3, 1.3),
                   (12.2, 7.4, 4.6, 4.4), (15.4, 6.6, 5.2, 3.2), (13.6, 4.6, 2.8, 1.9), (18.4, 5.6, 2.8, 1.5), (9.8, 6.4, 2.2, 1.9)):
    a.ball((w, w * 0.8, h), (x, y, h * 0.22), "smoke", detail=5)
for _ in range(70): R.random()   # keeps the shards where they were
a.shards((-2.5, 9, 9.5), n=7, spread=5, colors=(B, T), size=(0.7, 1.5), finish="gloss")
a.sun((50, 0, -32), 3.4)
a.lamp((-4, -16, 10), (0, 0, 4), 1800, 8)
a.lamp((3, -6, 11), (0.3, 0, 4), 800, 2.5, (1, 0.66, 0.25))   # warm light on Dino
pit = kit._bsdf(bpy.data.materials["matte_pit"])
pit.inputs["Roughness"].default_value = 1; pit.inputs["Specular IOR Level"].default_value = 0
a.camera((-1, -22, 7.5), (0.3, 0, 4.6), 30, roll=-3, blur=0.2)
a.render()
