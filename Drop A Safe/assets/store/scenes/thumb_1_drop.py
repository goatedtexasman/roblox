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

# the real plaza with its target rings, bases and hills, and a short tower from the real floors
TX, TY, G, S, TURN = 19, 30, 7.0, 19, 14
K = S / 56
def keep(name, x, y, z):
    if name in ("PlazaWedge", "Hill", "Mountain", "Grass", "Meadow"): return True
    return name[:4] in ("Tree", "Base", "Path", "Bush") and y > 0
a.map(keep, (TX, TY, -0.27), (0, 0, 8), .62)
for p in ((4.2, 27, 0), ): a.piece("Taxi", p, (0, 0, 118), .62)
with a.group((TX, TY, 0), (0, 0, TURN)):
    a.real_tower(("Site", "Candy", "Jungle", "Disco"), G / K, scale=K, truss=False)
    DX, DY, DS = -4.6, -8.6, 2.2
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
