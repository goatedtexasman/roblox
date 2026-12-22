from kit import Item

i = Item("Duck", size=3.6)

# Body: fat teardrop with a perky tail
i.ball((2.5, 3.0, 1.9), (0, 0.15, 0), "yellow", detail=3)
i.tube([(0, 1.1, 0.3), (0, 1.6, 0.75), (0, 1.85, 1.2)], [0.6, 0.38, 0.06], color="yellow")
wing = i.ball((0.45, 1.6, 1.0), (1.22, 0.25, 0.12), "amber", rot=(-14, 0, 6), detail=2)
i.mirror(wing)

# Head: oversized, that is the joke of a rubber duck
i.ball(1.95, (0, -0.75, 1.55), "yellow")
i.tube([(0, -0.7, 2.4), (0.05, -0.62, 2.65), (0.0, -0.4, 2.78)], [0.16, 0.12, 0.02], color="yellow", sides=6, steps=3)

# Bill: flat, wide, slightly open
i.ball((1.0, 0.95, 0.3), (0, -1.72, 1.42), "orange", rot=(8, 0, 0))
i.ball((0.8, 0.75, 0.22), (0, -1.6, 1.22), "darkorange", rot=(-10, 0, 0), detail=2)

i.eyes(0.42, -1.55, 1.86, 0.5, look=(0.4, 0.1))
i.finish()
