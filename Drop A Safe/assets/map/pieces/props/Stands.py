"""Stalls, hot dogs, vending machines, a phone box and an occupied loo."""
import math
from kit import Piece

R = math.radians
SIDE = (0, 0, 90)      # turns a plate so its outline reads (y, z)
disc = lambda r, n=10: [(r * math.cos(R(a)), r * math.sin(R(a))) for a in range(0, 360, 360 // n)]


def fruit(p, d, at, color, rot=(0, 0, 0), tall=1):
    p.lathe([(d * .3, 0), (d * .5, d * .35 * tall), (d * .36, d * .75 * tall), (0, d * .85 * tall)], at, color, rot=rot, sides=8, smooth=80)


# ---- market stalls: the goods are not quite what the awning promises
for id, main, dark in (("StallRed", "red", "darkred"), ("StallGreen", "green", "darkgreen")):
    p = Piece(id, budget=1300)
    p.box((9.2, 3.6, 2.3), (0, -1.25, 1.2), "wood", bevel=.16, segments=1)
    for k in range(3): p.box((.26, .2, 2.0), (-2.3 + k * 2.3, -3.05, 1.15), "brown", bevel=0)
    p.box((9.7, 4.1, .45), (0, -1.3, 2.5), "bread", bevel=.15, segments=1)
    for x in (-4.55, 4.55):
        p.box((.5, .5, 7.0), (x, -2.75, 3.5), "white", bevel=0); p.box((.5, .5, 7.5), (x, 2.75, 3.75), "white", bevel=0)
        p.box((.36, 5.2, .36), (x, 0, 1.0), "brown", bevel=0)
    # awning: eight fat stripes with a scalloped front, sloping down to the customers
    slope = math.degrees(math.atan2(.8, 6.4))
    for k in range(8):
        x, c = -4.375 + k * 1.25, "white" if k % 2 else main
        p.box((1.25, 6.6, .4), (x, 0.05, 7.36), c, rot=(slope, 0, 0), bevel=0)
        for y, z in ((-3.22, 6.96), (3.3, 7.78)):
            p.plate([(-.625, .1), (-.56, -.5), (-.3, -.75), (.3, -.75), (.56, -.5), (.625, .1)] if y < 0 else [(-.625, .1), (-.45, -.65), (.45, -.65), (.625, .1)], .34, (x, y, z), c, bevel=0)
    # three tilted trays
    for x in (-3.1, 0, 3.1):
        p.box((2.8, 2.7, .7), (x, -1.75, 3.05), "tan", rot=(14, 0, 0), bevel=0)
        p.box((2.4, 2.3, .1), (x, -1.8, 3.38), "darkbrown", rot=(14, 0, 0), bevel=0)
    Z = lambda y: 3.33 + (y + 1.75) * .25
    first = len(p.pieces)
    if id == "StallRed":
        for x, y in ((-3.7, -1.75), (-2.45, -1.65), (-3.75, -.4), (-2.5, -.35)):            # apples
            fruit(p, 1.3, (x, y, Z(y)), "red"); p.box((.16, .16, .4), (x, y, Z(y) + 1.18), "brown", rot=(0, 15, 0), bevel=0)
        for x, y in ((-.6, -1.7), (.62, -1.4), (-.1, -.4)):                                              # and bombs
            p.lathe([(.35, 0), (.68, .4), (.6, .95), (.28, 1.25), (.28, 1.42), (0, 1.42)], (x, y, Z(y)), "charcoal", sides=8, smooth=70)
            p.tube([(x, y, Z(y) + 1.4), (x + .1, y, Z(y) + 1.75), (x + .42, y - .05, Z(y) + 1.95)], .09, color="tan", sides=4, steps=1)
            p.ball(.42, (x + .48, y - .05, Z(y) + 1.98), "yellow", detail=1, smooth=0, shade=False)
        for x, y in ((2.45, -1.65), (3.7, -1.75), (2.5, -.35), (3.75, -.4)):                # oranges
            fruit(p, 1.3, (x, y, Z(y)), "orange")
    else:
        for x, y in ((-3.7, -1.6), (-2.5, -.6)):                                                         # melons, one bitten
            p.ball((1.5, 1.9, 1.4), (x, y, Z(y) + .5), "darkgreen", rot=(0, 0, 20), detail=2)
            p.torus(.72, .1, (x, y, Z(y) + .5), "lime", rot=(0, 90, 20), sides=8, ring=3)
        for x, y, a, c in ((-.75, -1.3, -12, "blue"), (.1, -.7, 6, "teal"), (.8, -1.4, 14, "blue")):     # fish, not dead at all
            z = Z(y) - .1
            p.lathe([(.32, 0), (.5, .7), (.42, 1.5), (0, 2.15)], (x, y, z), c, rot=(0, a, 0), sides=8, smooth=80)
            for s in (-1, 1):
                q = R(a); u, v = s * .3, 1.45
                gx, gz = x + u * math.cos(q) + v * math.sin(q), z + v * math.cos(q) - u * math.sin(q)
                p.plate(disc(.27, 8), .2, (gx, y - .42, gz), "white", bevel=0, shade=False)
                p.box((.2, .2, .24), (gx + .03, y - .5, gz), "black", bevel=0, shade=False)
            p.plate(disc(.17, 6), .2, (x + .92 * math.sin(R(a)), y - .47, z + .92), "coral", bevel=0)
        for x, y in ((2.45, -1.65), (3.7, -1.75), (2.5, -.35), (3.75, -.4)):                # lemons
            fruit(p, 1.25, (x, y, Z(y)), "yellow", tall=1.15)
    for o in p.pieces[first:]: o.location.y -= .6; o.location.z -= .15
    p.cull(lambda c, n: n.z < -.9 and (c.z < .15 or 2.8 < c.z < 4.2))
    p.cull(lambda c, n: 3 < c.z < 5.6 and abs(c.x) < 4.2 and n.y > .95 and c.y < -.9)   # backs of the eyes
    p.cull(lambda c, n: c.z > 6.6 and ((abs(c.x) < 4.9 and abs(n.x) > .99) or (abs(c.y) > 3.15 and n.z > .99)))
    p.hull("box", (9.7, 4.1, 3.6), (0, -1.3, 1.8), color="wood"); p.hull("box", (10, 6.8, 1.5), (0, 0, 7.2), color=main)
    p.finish()

# ---- hot dog stand: the hot dog is dressing itself
p = Piece("HotDogStand", budget=1300)
p.box((7.2, 3.4, 2.7), (0, 0, 2.2), "red", bevel=.22, segments=1)
p.box((7.9, 3.9, .45), (0, 0, 3.7), "lightgrey", bevel=.15, segments=1)
p.box((7.3, .2, .8), (0, -1.68, 2.3), "white", bevel=0, shade=False)
for k in range(5): p.plate([(-.55, .38), (.55, .38), (0, -.45)], .2, (-2.8 + k * 1.4, -1.76, 2.3), "yellow", bevel=0, shade=False)
for x in (-2.5, 2.5):
    for y in (-1.6, 1.6):
        p.cyl(.95, .45, (x, y, .95), "charcoal", rot=(90, 0, 0), sides=8, bevel=0); p.cyl(.42, .6, (x, y, .95), "yellow", rot=(90, 0, 0), sides=6, bevel=0)
for x in (-3.2, 3.2): p.box((.45, .45, 3.6), (x, 1.2, 5.4), "white", bevel=0)
p.box((7.6, 2.2, .4), (0, .35, 7.05), "yellow", bevel=.12, segments=1)
for x, c in ((-2.9, "red"), (-2.1, "yellow")):                                         # sauce bottles
    p.cyl(.36, 1.1, (x, -1.0, 4.4), c, sides=7, bevel=0); p.cyl(.2, .5, (x, -1.0, 5.2), c, top=.05, sides=6, bevel=0)
p.box((2.2, 1.6, .6), (1.7, -.4, 4.15), "steel", bevel=0)
for k in range(3): p.tube([(1.1 + k * .6, -1.0, 4.5), (1.1 + k * .6, .2, 4.5)], .24, color="terracotta", sides=5, steps=1)
for y, a in ((-.35, 12), (1.25, -12)): p.box((7.0, 1.3, 1.9), (0, y, 8.05), "bread", rot=(a, 0, 0), bevel=.5, segments=2)
p.tube([(-3.8, .3, 9.35), (-3.4, .3, 8.8), (-1.2, .3, 8.6), (1.2, .3, 8.6), (3.4, .3, 8.8), (3.8, .3, 9.35)], [.3, .95, 1.0, 1.0, .95, .3], color="terracotta", sides=10, steps=1, smooth=80)
p.tube([(-.6 + k * .72, .05 + (.38 if k % 2 else -.38), 9.62 - (0 if k % 2 else .06)) for k in range(6)], .19, color="yellow", sides=5, steps=1)
for s in (-1, 1): p.ball((.85, .5, .95), (-2.2 + s * .48, -.62, 9.25), "white", detail=2, shade=False); p.plate(disc(.24, 8), .2, (-2.2 + s * .48 + .1, -.86, 9.33), "black", bevel=0, shade=False)
p.tube([(-2.85, -.98, 8.72), (-2.5, -1.08, 8.42), (-1.9, -1.08, 8.42), (-1.55, -.98, 8.72)], .14, color="darkred", sides=5, steps=1, shade=False)
p.tube([(3.0, -.1, 9.2), (3.65, -.2, 9.85), (3.0, -.2, 10.42)], .24, color="terracotta", sides=6, steps=2)      # arm with a bottle
p.ball(.75, (2.95, -.2, 10.5), "white", detail=1)
p.cyl(.4, 1.0, (2.5, -.2, 10.55), "yellow", rot=(0, -115, 0), sides=8, bevel=0); p.cyl(.24, .5, (1.86, -.2, 10.25), "red", rot=(0, -115, 0), top=.08, sides=6, bevel=0)
p.tube([(1.8, -.2, 10.2), (1.55, -.1, 9.9), (1.5, 0, 9.5)], .14, color="yellow", sides=4, steps=1)
p.cull(lambda c, n: (c.z < 2.8 and n.y * c.y < 0 and abs(n.y) > .99 and 1.2 < abs(c.y) < 1.34) or (3.5 < c.z < 3.9 and n.z < -.9 and abs(c.x) > .5) or (7.1 < c.z < 7.22 and n.z > .9 and abs(c.x) > 3))
p.hull("box", (7.8, 3.8, 3.9), (0, 0, 1.95), color="red"); p.hull("box", (7.6, 2.6, 3.1), (0, .4, 8.4), color="terracotta")
p.finish()

# ---- vending machines: one of them has eaten a customer
p = Piece("VendingMachines", budget=1000)
for x, body, dark in ((-2.27, "red", "darkred"), (2.27, "teal", "forest")):
    p.box((4.4, 3.0, 7.3), (x, .4, 3.85), body, bevel=.26, segments=1)
    p.box((4.1, 2.7, .4), (x, .4, .2), "charcoal", bevel=0)
    p.box((2.75, .2, 4.1), (x - .55, -1.1, 4.75), "plum" if x < 0 else "navy", bevel=0, shade=False)
    p.box((2.9, .3, .2), (x - .55, -1.18, 2.72), "lightgrey", bevel=0)
    p.box((.85, .2, 1.3), (x + 1.45, -1.12, 5.6), "charcoal", bevel=0)
    for k in range(2): p.box((.5, .2, .34), (x + 1.45, -1.2, 5.9 - k * .55), "yellow" if k else "lime", bevel=0, shade=False)
    p.box((.5, .24, .16), (x + 1.45, -1.14, 4.6), "black", bevel=0, shade=False)
    p.box((2.9, .24, 1.3), (x - .4, -1.08, 1.55), "black", bevel=0, shade=False)
    p.box((3.3, .5, .28), (x - .4, -1.15, 2.28), dark, bevel=0)
    for j in range(2): p.box((2.87, .3, .2), (x - .55, -1.18, 4.0 + j * 1.35), "lightgrey", bevel=0)
for x in (-2.27, 2.27):                                                                 # grilles on the back
    for k in range(3): p.box((2.6, .24, .34), (x, 1.88, 1.4 + k * .75), "charcoal", bevel=0)
for j in range(3):
    for k in range(3):
        c = ("sky", "yellow", "lime")[(j + k) % 3]
        if (j, k) != (1, 1): p.cyl(.33, .85, (-3.68 + k * .86, -1.2, 3.25 + j * 1.35), c, sides=7, bevel=0)
        c = ("orange", "hotpink", "yellow")[(j * 2 + k) % 3]
        if (j, k) not in ((2, 0), (0, 2)): p.box((.6, .3, .8), (.86 + k * .86, -1.24, 3.24 + j * 1.35), c, rot=(0, (j - k) * 5, 0), bevel=0)
for x, z, y in ((1.35, 1.45, -1.72), (2.35, 1.3, -1.6)):                                # legs of the customer
    p.tube([(x, -.95, z), (x, y + .15, z + .1), (x + .05, y + .05, .75)], .36, color="blue", sides=7, steps=2)
    p.box((.62, .55, .5), (x + .05, y + .1, .42), "white", bevel=0)
    p.box((.72, .85, .42), (x + .05, y - .02 + (.1 if x > 2 else .28), .24), "red", bevel=.1, segments=1)
p.box((4.3, .5, .5), (-2.27, -1.05, 7.0), "amber", bevel=.12, segments=1)
p.box((4.3, .5, .5), (2.27, -1.05, 7.0), "hotpink", bevel=.12, segments=1)
p.cull(lambda c, n: (n.z < -.9 and c.z < .1) or (n.y > .9 and c.y < -.7 and c.z > 2.6))
p.hull("box", (4.5, 3.2, 7.5), (-2.27, .3, 3.75), color="red"); p.hull("box", (4.5, 3.2, 7.5), (2.27, .3, 3.75), color="teal")
p.finish()

# ---- phone box: ring ring, it is for you
p = Piece("PhoneBox", budget=900)
p.box((4.6, 4.6, .5), (0, 0, .25), "indigo", bevel=.14, segments=1)
for x in (-1, 1):
    for y in (-1, 1): p.box((.5, .5, 6.2), (x * 1.9, y * 1.9, 3.5), "sky", bevel=0)
p.box((4.6, 4.6, .9), (0, 0, 6.7), "indigo", bevel=.24, segments=1)
p.box((3.5, .3, 5.8), (0, 1.9, 3.5), "blue", bevel=0)
for s in (-1, 1): p.box((.3, 3.5, 2.0), (s * 1.9, 0, 1.4), "blue", bevel=0); p.box((.3, 3.5, .3), (s * 1.9, 0, 4.3), "sky", bevel=0)
p.box((1.9, .8, 2.2), (.1, 1.5, 3.9), "yellow", bevel=.16, segments=1)                    # the phone, off the hook
p.plate(disc(.55), .2, (.1, 1.06, 3.7), "white", bevel=0, shade=False); p.plate(disc(.22, 8), .2, (.1, .98, 3.7), "indigo", bevel=0)
p.box((1.5, .3, .3), (.1, 1.0, 4.65), "charcoal", bevel=0)
p.tube([(-.7, 1.2, 3.2), (-1.1, .7, 2.0), (-1.0, .1, 1.0), (-.85, -.3, 1.45)], .12, color="charcoal", sides=5, steps=2)
p.box((.36, .36, 1.7), (-.55, -.3, 2.2), "red", rot=(0, 14, 0), bevel=0)
for z, x in ((1.5, -.82), (2.95, -.46)): p.box((.55, .75, .5), (x, -.5, z), "red", rot=(0, 14, 0), bevel=.1, segments=1)
p.box((2.5, .3, 2.9), (0, 2.02, 4.2), "sky", bevel=0); p.box((2.5, .36, .3), (0, 2.02, 4.2), "blue", bevel=0)
p.box((1.5, 1.3, .7), (0, 0, 7.3), "amber", bevel=.15, segments=1)                        # banana on the cradle
b = p.tube([(-2.1, 0, 9.1), (-1.9, 0, 8.6), (-1.1, 0, 7.95), (0, 0, 7.75), (1.1, 0, 7.95), (1.9, 0, 8.6), (2.05, 0, 9.0)], [.2, .42, .68, .74, .68, .42, .2], color="yellow", sides=7, steps=1, smooth=40)
p.box((.36, .36, .5), (2.08, 0, 9.05), "brown", rot=(0, 8, 0), bevel=0); p.box((.36, .36, .3), (-2.1, 0, 9.13), "brown", rot=(0, -20, 0), bevel=0)
p.cull(lambda c, n: n.z < -.9 and c.z < .1)
p.hull("box", (4.6, 4.6, 7.1), (0, 0, 3.55), color="indigo"); p.hull("box", (4.2, 1.5, 1.6), (0, 0, 8.1), color="yellow")
p.finish()

# ---- porta-loo: occupied
p = Piece("PortaLoo", budget=900)
p.box((4.6, 4.6, .45), (0, 0, .22), "charcoal", bevel=.12, segments=1)
p.box((4.2, .35, 7.2), (0, 1.95, 4.0), "teal", bevel=0)
for s in (-1, 1):
    p.box((.35, 4.1, 7.2), (s * 1.95, 0, 4.0), "teal", bevel=0)
    p.box((.55, .55, 7.3), (s * 1.95, -1.95, 4.0), "darkgreen", bevel=0); p.box((.55, .55, 7.3), (s * 1.95, 1.95, 4.0), "darkgreen", bevel=0)
    for z in (2.6, 5.4): p.box((.3, 2.6, .5), (s * 2.1, 0, z), "darkgreen", bevel=0)
for z in (2.6, 5.4): p.box((2.6, .3, .5), (0, 2.1, z), "darkgreen", bevel=0)
p.box((3.5, .4, 4.9), (0, -1.95, 5.1), "mint", bevel=.12, segments=1)
p.box((4.6, 4.6, .55), (0, 0, 7.75), "white", bevel=.2, segments=1); p.box((3.4, 3.4, .6), (0, 0, 8.2), "white", taper=.75, bevel=.15, segments=1)
p.cyl(.36, 1.2, (1.0, .9, 8.2), "darkgrey", sides=8, bevel=0)
moon = [(math.cos(R(a)), math.sin(R(a))) for a in range(60, 301, 30)] + [(.12 + .62 * math.cos(R(a)), .72 * math.sin(R(a))) for a in range(270, 89, -45)]
p.plate([(x * .8 + .2, z * .8) for x, z in moon], .2, (0, -2.16, 6.2), "yellow", bevel=0, shade=False)
p.box((.3, .3, .8), (1.3, -2.15, 4.5), "charcoal", bevel=0); p.box((.8, .2, .36), (-1.0, -2.12, 4.6), "red", bevel=0, shade=False)
p.lathe([(.8, 0), (.62, .9), (1.0, 1.7), (0, 1.7)], (0, .5, .4), "white", sides=9, smooth=30)
for s in (-1, 1):                                                                         # legs, and trousers where they fell
    p.tube([(s * .65, .2, 2.75), (s * .7, -1.0, 2.6), (s * .75, -1.15, 1.6), (s * .75, -1.15, .9)], .33, color="skin", sides=7, steps=1)
    p.lathe([(.62, 0), (.7, .25), (.5, .4), (.6, .65), (.42, .85), (0, .8)], (s * .75, -1.15, .72), "blue", sides=8, smooth=0)
    p.box((.75, 1.15, .5), (s * .78, -1.55, .66), "brown", bevel=.15, segments=1)
p.hull("box", (4.6, 4.6, 7.9), (0, 0, 3.95), color="teal"); p.hull("box", (3.4, 3.4, .8), (0, 0, 8.3), color="white")
p.cull(lambda c, n: n.z < -.9 and c.z < .1)
p.finish()
