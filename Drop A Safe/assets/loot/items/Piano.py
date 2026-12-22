from kit import Item

i = Item("Piano", size=3.9)

# Cabinet
i.box((3.1, 1.2, 1.75), (0, 0.5, 2.75), "plum", bevel=0.12, segments=1, smooth=50)
i.box((3.5, 1.6, 0.24), (0, 0.42, 3.72), "darkpurple", rot=(0, -2, 0), bevel=0.1, segments=1, smooth=50)
i.box((3.0, 0.9, 1.3), (0, 0.55, 0.65), "plum", bevel=0.12, segments=1, smooth=50)
i.box((3.0, 0.3, 2.2), (0, 0.98, 1.4), "plum", bevel=0.1, segments=1, smooth=50)      # back board
for x in (-0.8, 0.8):
    i.box((0.5, 0.24, 2.9), (x, 1.12, 1.95), "darkpurple", bevel=0.07, segments=1, smooth=50)
i.box((2.75, 0.5, 1.1), (0, 0.62, 1.75), "darkred", bevel=0, shade=False)        # throat
for s in (-1, 1):
    # cheeks: the piano's side arms
    i.plate([(-0.95, 0), (0.95, 0), (0.95, 1.4), (0.2, 1.4), (-0.3, 0.75), (-0.95, 0.6)], 0.3, (s * 1.55, 0.05, 1.0), "darkpurple", rot=(0, 0, 90), bevel=0.08, segments=1, smooth=50)
    i.lathe([(0.3, 0), (0.34, 0.12), (0.16, 0.45), (0.28, 0.75), (0.3, 1.05)], (s * 1.4, -0.95, 0), "gold", sides=8, smooth=60)

# Lower jaw with the keyboard: ivory teeth, a bit crooked
i.box((3.0, 1.5, 0.36), (0, -0.55, 1.1), "plum", rot=(6, 0, 0), bevel=0.1, segments=1, smooth=50)
W = 0.385
wob = [0.05, -0.02, 0.09, 0.0, 0.03, -0.03, 0.08]
for k in range(7):
    x = (k - 3) * W
    i.box((W - 0.03, 1.3, 0.3), (x, -0.8, 1.32 + wob[k]), "white", rot=(-7 - 35 * wob[k], 0, 0), bevel=0.08, segments=1, smooth=50, shade=False)
for k in (0, 1, 4, 5):
    i.box((0.22, 0.62, 0.26), ((k - 2.5) * W, -0.42, 1.56), "black", rot=(-7, 0, 0), bevel=0.05, segments=1)

# Upper teeth: keys that bite
ln = [0.62, 0.95, 0.5, 0.56, 0.5, 0.95, 0.62]
for k in range(7):
    x = (k - 3) * W
    i.box((W - 0.03, 0.34, ln[k]), (x, -0.2, 2.25 - ln[k] / 2), "white", rot=(-6, 180, 0), bevel=0.08, segments=1, taper=0.55 if ln[k] > 0.9 else 0.82, smooth=50, shade=False)
i.box((3.0, 0.5, 0.28), (0, -0.15, 2.22), "darkpurple", bevel=0.1, segments=1, smooth=50)   # lip

# Tongue lolling out over the keys
i.tube([(0.15, 0.2, 1.65), (0.2, -0.6, 1.66), (0.28, -1.35, 1.55), (0.34, -1.72, 1.15), (0.36, -1.72, 0.75)], [0.34, 0.36, 0.38, 0.36, 0.2], color="coral", sides=7, steps=2, smooth=70)

# Furious eyes
for s in (-1, 1):
    i.ball((0.82, 0.5, 0.82), (s * 0.68, -0.1, 2.92), "yellow", glow=True, detail=2)
    i.ball((0.2, 0.2, 0.5), (s * 0.6, -0.31, 2.88), "black", detail=2, shade=False)
    i.box((1.15, 0.5, 0.3), (s * 0.7, -0.2, 3.3), "darkpurple", rot=(0, s * -22, 0), bevel=0.1, segments=1, smooth=50)
i.finish()
