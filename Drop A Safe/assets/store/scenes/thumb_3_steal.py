# compose: python compose.py thumb_3_steal --sat 1.1 --contrast 1.1
import bpy, math
from mathutils import Quaternion, Vector
from artkit import Art, kit
kit.PALETTE.update({'pad': 'A878EE', 'carpet': 'D9C2FA', 'paper': 'F4F1EC', 'pedestal': 'BBA6E6', 'spot': 'FFFDF0', 'crease': '8F88A3'})
a = Art("thumb_3_steal")
a.sky(); a.ground(); a.sun((50, 0, 35), 3.2)


CAM = Vector((-0.6, -12.6, 2.6))


def ribbon(points, width, color="paper", n=16, twist=40):
    """Loo paper: flat strip through points (Catmull-Rom), turned to the camera, rocking by `twist` degrees."""
    P = [Vector(p) for p in points]
    P2 = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    row = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P2[i:i + 4]
        for k in range(n + (i == len(P) - 2)):
            t = k / n
            row.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    v, f, W = [], [], []
    for i, q in enumerate(row):
        tan = (row[min(i + 1, len(row) - 1)] - row[max(i - 1, 0)]).normalized()
        w = tan.cross(q - CAM).normalized()
        w.rotate(Quaternion(tan, math.radians(twist) * math.sin(i / 9)))
        W.append(w); v += [q - w * width / 2, q + w * width / 2]
    for i in range(len(row) - 1): f.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    me = bpy.data.meshes.new("ribbon"); me.from_pydata(v, [], f)
    o = a.add(bpy.data.objects.new("ribbon", me), color)
    o.data.polygons.foreach_set("use_smooth", [False] * len(o.data.polygons))
    m = o.modifiers.new("s", "SOLIDIFY"); m.thickness = 0.04
    run = 0   # tear lines, one per sheet
    for i in range(1, len(row) - 1):
        run += (row[i] - row[i - 1]).length
        if run < 1.15: continue
        run = 0; tan = (row[i + 1] - row[i - 1]).normalized(); w = W[i] * width / 2
        me = bpy.data.meshes.new("tear"); me.from_pydata([row[i] + x + y for x, y in ((-w, -tan * .045), (w, -tan * .045), (w, tan * .045), (-w, tan * .045))], [], [(0, 1, 2, 3)])
        m = a.add(bpy.data.objects.new("tear", me), "crease", smooth=0).modifiers.new("s", "SOLIDIFY"); m.thickness, m.offset = 0.09, 0


# ---- the base, simplified from PlotBuilder: posts, beams, walls, bunting, carpet, pedestals
W, D = 48, 26
with a.group((-3, 27, 0)):
    a.box((W, D, 1), (0, 0, 0), "pad", bevel=0.1)
    a.box((9, D - 1, 0.2), (0, -0.4, 0.5), "carpet", bevel=0)
    for x in (-W / 2, W / 2):
        a.box((1.5, D, 8), (x, 0, 4), "purple", bevel=0.1)
        a.box((2.2, D, 0.8), (x, 0, 8.2), "white", bevel=0.1)
        a.box((2, D, 1.8), (x, 0, 15.4), "purple", bevel=0.15)
        for y in (-D / 2, D / 2):
            a.box((2.4, 2.4, 16), (x, y, 8), "white", bevel=0.2)
            a.ball(2.9, (x, y, 17.6), "gold")
    a.box((W, 1.5, 8), (0, D / 2, 4), "purple", bevel=0.1)
    a.box((W, 2.2, 0.8), (0, D / 2, 8.2), "white", bevel=0.1)
    for y in (-D / 2, D / 2): a.box((W, 2, 1.8), (0, y, 15.5), "purple", bevel=0.15)
    for i in range(6):
        a.plate([(-2.6, 0), (2.6, 0), (0, -3.4)], 0.3, (-18 + i * 6, -D / 2 - 0.3, 14.6), ("gold", "white", "magenta")[i % 3], bevel=0.04)
    for x, y, id, r in ((-20, -5, "Dino", 25), (8.3, 2, "Piano", -8)):
        a.box((5, 5, 2.5), (x, y, 1.7), "white", bevel=0.2)
        a.loot(id, (x, y, 2.95), (0, 0, r), 1.25)
# the empty pedestal, out front, still rocking from the grab so its top shows
E = (-1.6, 11, 0)
with a.group(E, (20, 0, 6)) as PED:
    a.box((5.8, 5.8, 1.1), (0, 0, 0.8), "gold", bevel=0.15)
    a.box((5, 5, 2.4), (0, 0, 2.2), "pedestal", bevel=0.2)
    a.cyl(1.75, 0.06, (0, 0, 3.42), "spot", sides=40, bevel=0)      # clean spot where the toilet stood

# ---- owner
o = a.avatar((-7.5, 2.6, 0.5), (0, 0, 42), 1.25, shirt="purple", hair="ponytail", hair_color="coral", skin="skin", face="scream",
             arms=((172, 20, 5), (95, 30, 10)), legs=((85, 4, 45), (-65, 4, 45)), lean=(30, 17, 0), head=(-28, -6, 0), look=(0.6, 0), head_scale=1.3)
a.stack.append(o["hands"][0]); a.pan(rot=(-75, 0, 0), scale=1.15); a.stack.pop()
for b in [x for x in a.pieces if x.data.materials[0].name == "matte_darkbrown"]:   # angry brows on the yelling face
    side = 1 if b.location.x > 0 else -1
    b.rotation_euler.y = -side * math.radians(24); b.location.z = 1.2; b.location.y -= 0.08; b.scale = (1.15, 1, 1.4)

# ---- thief and toilet
LEAN = (16, 9, 0)
with a.group((2.35, -4.5, 0.3), hero=True):
    t = a.avatar((0, 0, 0), (0, 0, -14), shirt="red", pants="denim", hair="messy", face="smirk", look=(-0.9, 0),
                 arms=((190, -5, 0), (190, -3, 0)), legs=((70, 2, 60), (-35, 2, 60)), lean=LEAN, head=(-12, -4, 8), head_scale=1.3)
    a.stack.append(t["head"]); a.box((1.54, 0.3, 0.5), (0, -0.59, 0.88), "black", bevel=0.1)
    for x, y, lean_x, tilt, L in ((-.72, -.35, 25, -48, .95), (-.36, -.5, 35, -18, .85), (.1, -.52, 38, 8, .95), (.5, -.45, 30, 30, .8), (.76, -.2, 15, 55, .95)):
        a.cyl(0.34, L, (x, y, 1.62), "darkbrown", (lean_x, tilt, 0), top=0.04, sides=8, bevel=0.03)   # spikes the toilet can't flatten
    a.stack.pop()   # bandit mask
    for h in t["hands"]: h.parent.parent.parent.scale.z = 1.55   # stretch to reach over the hair
    a.stack.append(t["root"])
    with a.group((0, 0, 2.05), LEAN):
        for z in (0.45, 1.15): a.box((2.04, 1.04, 0.32), (0, 0, z), "charcoal", bevel=0.05)
        with a.group((0.2, 1.0, 3.98), (34, -11, 0), 0.94):   # tipped at us, turned nearly side-on
            a.loot("Toilet", rot=(0, 0, 56)); TR = a.stack[-1].children[-1]
    a.stack.pop()
bpy.context.view_layer.update()
r = TR.matrix_world @ Vector((-1.4, .5, 1.6))
top = [PED.matrix_world @ Vector(q) for q in ((0, 0.3, 3.55), (0.5, -2.6, 3.5), (0.6, -2.85, 1.2))]
ribbon([r, r + Vector((-0.9, 0.3, -0.7)), r + Vector((-1.8, 2.6, -0.9)), (-0.6, 4, 7.6), (-0.9, 7, 5.6), (-2.6, 9, 6.0), *top], 0.95)
for x, y, z, d in ((6.1, 1.2, .35, 1.3), (7.1, 2.0, .5, .9), (6.9, 3.2, 1.2, .6)): a.ball(d, (x, y, z), "smoke", detail=4)

a.lamp((9, -16, 9), (3.5, -2, 4), 900, 8, (1, .95, .9))
a.lamp((-3, -10, 13), (3.8, -2, 9), 700, 4, (1, .72, .4))   # warms the gold
a.lamp((1, -11, 1.5), (2.4, -4, 9), 450, 4, (1, .8, .55))   # beats the green bounce from the grass
a.camera(CAM, (0.45, 6, 8.5), 16, roll=-6)
a.render()
