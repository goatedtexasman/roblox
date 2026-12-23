# compose: python compose.py thumb_1_drop
import math
from mathutils import Vector
from artkit import Art
a = Art("thumb_1_drop", seed=4)

CAM, AIM, LENS = Vector((0, -17, 2.3)), Vector((0, 0, 9.0)), 18
F = (AIM - CAM).normalized(); R = F.cross(Vector((0, 0, 1))).normalized(); U = R.cross(F)
def at(u, v, d):
    """World point at screen u, v (0..1, from bottom left) and depth d."""
    return CAM + F * d + R * ((u - .5) * 36 / LENS * d) + U * ((v - .5) * 20.25 / LENS * d)

a.sky(top="skyblue", low="sky")
a.sun((42, 0, -32), 4.2)

# street
a.ground("grass"); a.pieces[-1].visible_diffuse = False   # no green glow on faces and clouds
a.box((34, 400, 0.1), (0, 100, 0.05), "road", bevel=0)
for s in (-1, 1): a.box((2, 400, 0.6), (s * 18, 100, 0.3), "lightgrey", bevel=0.1)
for y in range(-12, 160, 11): a.box((0.9, 5.5, 0.06), (-1.5, y, 0.12), "white", bevel=0)

# tower: a theme per floor like the real one (building site, candy, jungle, disco), dropper on top
TX, TY, G, S, TURN = 19, 30, 7.0, 19, 14
THEMES = (("orange", "yellow", None), ("pink", "magenta", "blush"), ("grass", "brown", "green"), ("purple", "purple", None))
def lollipop():
    a.cyl(0.35, 5, (0, 0, 2.5), "white")
    for k, (r, c) in enumerate(((2.1, "magenta"), (1.5, "white"), (0.95, "magenta"), (0.45, "yellow"))):
        a.cyl(r, 0.7 + k * 0.15, (0, 0, 5.6), c, (90, 0, 0), sides=32)
def palm():
    a.tube([(0, 0, 0), (0.3, 0, 2.5), (0.9, 0, 5)], [0.6, 0.5, 0.4], color="brown")
    for k in range(6):
        with a.group((0.9, 0, 5.1), (0, 0, k * 60 + 10)):
            a.box((2.8, 1.2, 0.35), (1.3, 0, -0.3), "green" if k % 2 else "lime", (0, 24, 0), bevel=0.12)
def speaker():
    a.box((3, 2.6, 4.6), (0, 0, 2.3), "black", bevel=0.2)
    for z, r, c in ((1.4, 1.1, "magenta"), (3.4, 0.8, "cyan")):
        a.cyl(r, 0.3, (0, -1.35, z), c, (90, 0, 0), sides=28); a.cyl(r * .6, 0.4, (0, -1.4, z), "charcoal", (90, 0, 0), sides=28)
def barrel():
    a.cyl(1.2, 3, (0, 0, 1.5), "orange", bevel=0.1)
    for z in (0.9, 2.2): a.cyl(1.26, 0.45, (0, 0, z), "white")
with a.group((TX, TY, 0), (0, 0, TURN)) as tower:
    h = S / 2 - 1.2
    for f, (slab, post, drip) in enumerate(THEMES):
        z = G * (f + 1); below = THEMES[f - 1][1] if f else "yellow"
        a.deck((0, 0, z), S, slab, 1.5)
        a.box((5, 5, G), (0, 0, z - G / 2 - .7), THEMES[f - 1][0] if f else "navy", bevel=0.1)
        for x in (-h, h):
            for y in (-h, h): a.box((1.5, 1.5, G), (x, y, z - G / 2 - .7), below, bevel=0.12)
        if drip:
            for face in range(4):
                with a.group((0, 0, z - 1.4), (0, 0, face * 90)):
                    for k in range(9):
                        L = a.rng.uniform(0.4, 2.6); w = 1.25 if drip == "blush" else 0.8
                        a.cyl(w / 2, L, (-8.4 + k * 2.1, -S / 2 + .5, -L / 2), drip); a.ball(w, (-8.4 + k * 2.1, -S / 2 + .5, -L), drip, detail=3)
    for z, make, x in ((G, barrel, 5.2), (G, barrel, 2.4), (2 * G, lollipop, 5), (2 * G, lollipop, -5.4), (3 * G, palm, -5.6), (3 * G, palm, 4.6), (4 * G, speaker, 5.6)):
        with a.group((x, -6.4, z), scale=.72): make()
    DX, DY, DS = -4.6, -9.9, 2.2
    a.avatar((DX, DY, 4 * G + .05), (0, 0, -12), DS, shirt="red", face="happy", lean=(12, 0, 6), head=(12, 0, -14),
             arms=((168, 24, 10), (155, 32, 15)), legs=((0, 8, 0), (0, 8, 0)))
t = math.radians(TURN)
boss = Vector((TX + DX * math.cos(t) - DY * math.sin(t), TY + DX * math.sin(t) + DY * math.cos(t), 4 * G + 5))

# the safe, with streaks running back along its path to the dropper
sp = at(.395, .645, 13.6)
with a.group(sp, (34, 16, 16), 1.2): a.game_safe("Steel", (0, 0, -2.8))
path = boss - sp
with a.group(sp) as g:
    g.rotation_euler = Vector((0, 0, 1)).rotation_difference(path.normalized()).to_euler()
    for ang, rad_, lo, L in ((20, 2.6, 3.5, 13), (75, 2.9, 4, 8), (130, 2.4, 3.5, 15), (190, 3, 3, 9), (245, 2.5, 4, 14), (310, 3, 3.5, 7)):
        x, y = rad_ * math.cos(math.radians(ang)), rad_ * math.sin(math.radians(ang))
        a.tube([(x, y, lo), (x * .75, y * .75, lo + L)], [0.27, 0.02], color="white", glow=True)
# its shadow on the road, right where it will land
a.cyl(6.3, 0.05, (-2.6, 5.6, 0.13), "black", sides=64, bevel=0)

# one runs for it, one runs for the loot
a.avatar((-8.3, -3.6, 0.1), (0, -8, -30), 1.05, shirt="orange", pants="cream", hair="cap", hair_color="purple", face="scream", look=(.7, .7), lean=(26, 0, 0),
         head=(-28, 0, 26), arms=((150, 62, 15), (165, 40, 15)), legs=((75, 0, 70), (-45, 0, 60)))
a.avatar((9.2, -2.4, 0.1), (0, 0, -58), 1.05, shirt="purple", pants="lemon", hair="ponytail", hair_color="coral", skin="skin", face="grin", look=(.3, .6), lean=(28, 0, 0),
         head=(-30, 0, 18), arms=((100, 12, 5), (118, 14, 10)), legs=((-48, 0, 60), (72, 0, 65)))
a.loot("Cone", (0.9, 3.4, 0.15), (0, 0, 5), 1.1)
a.lamp((0, -6, 1.5), (0.9, 3.4, 2), 260, 3, (1, .95, .9))
a.lamp((-7, -15, 3), (-8.3, -3.6, 4.5), 450, 3, (1, .95, .9))
for x in (-8.3, 9.2): a.lamp((x * 1.5, 6, 9), (x, -3, 3.5), 1500, 4)      # rim light instead of an outline

a.cloud((-75, 120, 62), 5); a.cloud((25, 170, 45), 4)
a.lamp(boss + Vector((-6, -22, -1)), boss + Vector((0, 0, 2)), 6500, 6, (1, .95, .88))
a.lamp((-5, -16, 1), sp, 750, 5, (1, .93, .85))
a.camera(CAM, AIM, LENS)
a.render()
