"""VIP: gold letters, and the V has the crown on."""
from artkit import Art
import passkit
a = Art("pass_vip", 512, 512)
passkit.letters(a, "VIP", (0.1, 0, 2.6), (0, -4, 8), 8.2, "gold", "palegold", "darkorange", 2.0, 0.62)
a.loot("Crown", (-2.75, -0.1, 5.0), (4, -10, 8), 0.95)
a.lamp((-7, -12, 8), (0, 0, 3), 500, 6)
a.lamp((8, 8, 9), (0, 0, 4), 500, 5)
a.camera((-2.5, -21, 3.2), (-0.1, 0, 3.75), 60, roll=-2)
passkit.render(a)
