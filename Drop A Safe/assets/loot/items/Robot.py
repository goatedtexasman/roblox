from kit import Item

i = Item("Robot", size=3.9)

# Tuxedo: an egg with a big starched shirt
i.lathe([(0, -1.2), (.62, -1.16), (.92, -.85), (1.0, -.4), (.9, .08), (.62, .42), (.3, .55), (0, .56)], color="charcoal", sides=18, smooth=60)
i.ball((1.12, .8, 1.5), (0, -.62, -.12), "white", detail=3)
for s in (-1, 1):                                   # lapels
    i.plate([(s * .12, -.62), (s * .3, -.7), (s * .78, .02), (s * .7, .3), (s * .5, .22), (s * .52, .48), (s * .34, .5)],
            .2, (0, -.94, 0), "black", rot=(-14, 0, 0), bevel=0.04, segments=1)
    # coat tails
    i.plate([(s * .04, .3), (s * .72, .3), (s * .66, -.6), (s * .3, -1.05), (s * .1, -.7)], .2, (0, .86, -.75), "charcoal",
            rot=(16, 0, 0), bevel=0.06, segments=1)
    i.ball(.17, (s * .24, .98, -.42), "gold", detail=1)
    # legs, spats, shoes
    i.cyl(.2, .6, (s * .42, 0, -1.35), "grey", sides=10, bevel=0)
    i.cyl(.33, .3, (s * .44, .02, -1.62), "white", top=.24, sides=12, bevel=0.03, segments=1)
    i.ball((.66, 1.0, .5), (s * .46, -.16, -1.82), "black", detail=2)

# Bow tie
for s in (-1, 1):
    i.plate([(0, .1), (s * .5, .3), (s * .58, 0), (s * .5, -.3), (0, -.1)], .3, (0, -.98, .46), "red", bevel=0.08)
i.ball((.32, .36, .34), (0, -1.02, .46), "darkred", detail=2)
for z in (0, -.36):
    i.ball(.15, (0, -1.04, z), "gold", detail=1)

# Head: a little television with impeccable manners
i.cyl(.3, .3, (0, 0, .62), "grey", sides=12, bevel=0)
i.box((2.0, 1.45, 1.4), (0, -.05, 1.38), "lightgrey", bevel=0.3, segments=3)
i.box((1.62, .24, .98), (0, -.72, 1.44), "navy", bevel=0.1, segments=2, shade=False)
i.ball((.3, .14, .44), (-.4, -.85, 1.52), "cyan", glow=True, detail=2)
i.ball((.3, .14, .44), (.4, -.85, 1.52), "cyan", glow=True, detail=2)
i.torus(.33, .065, (.4, -.9, 1.52), "gold", rot=(90, 0, 0), sides=16, ring=6)       # monocle
i.tube([(.72, -.9, 1.45), (.9, -.86, 1.1), (.72, -.92, .7), (.42, -1.02, .3)], .035, color="gold", sides=5, steps=3)
i.plate([(-.24, -.07), (.24, .07), (.22, .17), (-.26, .03)], .14, (-.42, -.86, 1.86), "black", rot=(0, -8, 0), bevel=0.02, segments=1)
for s in (-1, 1):                                   # moustache, ear bolts
    i.tube([(0, -.93, 1.13), (s * .3, -.98, 1.08), (s * .56, -.95, 1.08), (s * .72, -.92, 1.26)], [.13, .15, .1, .03], color="black", sides=8, steps=3)
    i.cyl(.3, .24, (s * 1.04, -.05, 1.38), "red", rot=(0, 90, 0), sides=12, bevel=0.05, segments=1)
i.cyl(.07, .42, (.25, 0, 2.22), "grey", rot=(0, 10, 0), sides=8, bevel=0)
i.ball(.32, (.3, 0, 2.5), "cyan", glow=True, detail=2)

# Raised arm with the silver service
i.tube([(-.78, 0, .12), (-1.35, -.1, -.22), (-1.78, -.28, .1), (-1.85, -.35, .62)], [.25, .24, .21, .18], color="charcoal", sides=9, steps=3)
i.cyl(.24, .16, (-1.85, -.35, .62), "white", sides=10, bevel=0)
i.ball((.48, .48, .36), (-1.85, -.35, .8), "white", detail=2)
T = (-1.85, -.4)
i.lathe([(0, .92), (.72, .92), (.98, 1.04), (.98, 1.12), (.7, 1.02), (0, 1.02)], (*T, 0), "gold", sides=20, smooth=50)
i.lathe([(.7, 1.0), (.7, 1.12), (.62, 1.4), (.42, 1.62), (.2, 1.71), (0, 1.73)], (*T, 0), "steel", sides=18, smooth=60)
i.ball(.24, (*T, 1.8), "gold", detail=2)

# Folded arm with a napkin
i.tube([(.78, 0, .12), (1.32, -.05, -.25), (1.25, -.65, -.5), (.72, -1.15, -.42)], [.25, .24, .21, .18], color="charcoal", sides=9, steps=3)
i.ball((.44, .44, .4), (.6, -1.22, -.4), "white", detail=2)
i.box((.5, .5, .74), (1.08, -.86, -.62), "white", rot=(0, 0, 40), bevel=0.08, segments=1, taper=.95)
i.box((.53, .53, .1), (1.08, -.86, -.82), "red", rot=(0, 0, 40), bevel=0.02, segments=1)
i.finish()
