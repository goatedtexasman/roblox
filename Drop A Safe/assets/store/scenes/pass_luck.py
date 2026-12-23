"""2x Luck: one fat four-leaf clover."""
import math
from artkit import Art
import passkit
a = Art("pass_luck", 512, 512)
a.tube([(0.2, 0.9, 4.2), (0.7, 0.9, 1.8), (1.9, 0.9, 0.2)], 0.34, color="darkgreen")
for k in range(4):   # each leaf is a fat heart
    with a.group((0, 0.6, 4.7), (0, 45 + k * 90 + (4 if k % 2 else -3), 0)):
        heart = []
        for i in range(72):
            t = math.tau * i / 72
            heart.append((0.145 * 16 * math.sin(t) ** 3, 0.145 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) + 2.05))
        with a.group((0, 0, 0), (13, 0, 0)):   # cupped, so each leaf catches the light differently
            a.plate(heart[::-1], 1.0, (0, 0, 0), "darkgreen", bevel=0.3)
            a.plate([(x * 0.84, (z - 2.05) * 0.84 + 2.1) for x, z in heart[::-1]], 0.5, (0, -0.42, 0), "green", bevel=0.2)
            a.box((0.2, 0.14, 1.9), (0, -0.7, 2.0), "lime", bevel=0.06)
passkit.letters(a, "2X", (0.4, -2.4, 1.75), (0, -5, 4), 5.4, "gold", "palegold", "darkorange", 1.4, 0.5)
a.lamp((-7, -12, 8), (0, 0, 3), 500, 6)
a.lamp((8, 8, 9), (0, 0, 4), 500, 5)
a.camera((-1.5, -21, 5.0), (0.1, 0, 4.1), 64, roll=-3)
passkit.render(a)
