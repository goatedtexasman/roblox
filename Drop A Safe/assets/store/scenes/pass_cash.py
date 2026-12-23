"""2x Cash: the Gold Safe bursting with notes."""
from artkit import Art
import passkit
a = Art("pass_cash", 512, 512)
for at, rot in (((-2.6, 1.0, 5.4), (10, -38, 10)), ((2.5, 1.2, 5.6), (12, 34, -14)), ((0, 1.6, 6.6), (24, -6, 4)), ((-0.6, 0.2, 5.3), (0, 8, 24))):
    passkit.bundle(a, at, rot, 0.95)
a.game_safe("Gold", (0, 1.2, 0), (0, 0, 14), 1.12)
passkit.letters(a, "2X", (0.3, -3.4, 1.55), (0, -5, 4), 5.4, "green", "mint", "forest", 1.4, 0.5)
a.lamp((-7, -12, 8), (0, 0, 3), 500, 6)
a.lamp((8, 8, 9), (0, 0, 4), 500, 5)
a.camera((-1.5, -21, 5.2), (0.1, 0, 3.55), 64, roll=-3)
passkit.render(a)
