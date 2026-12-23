"""The real map from a few sides, and single pieces: what map() and piece() give you."""
import os, sys
from artkit import Art
for name, cam, aim, lens in (("map_test_a", (330, -420, 330), (0, 0, 130), 30), ("map_test_b", (8, -150, 10), (0, 0, 60), 18)):
    a = Art(name); a.sky(); a.sun(); a.map(); a.camera(cam, aim, lens); a.render()
a = Art("map_test_c"); a.sky(); a.sun(); a.ground(z=-1)
a.piece("BasePurple", (-45, 20, 0)); a.piece("Garage", (45, 30, 0)); a.piece("Taxi", (-5, -30, 0)); a.piece("TopSafe", (0, 10, 0), scale=.6)
a.piece("CandySlab", (40, -20, 5)); a.piece("CandyDecorA", (20, -30, 0)); a.piece("VolcanoDecorA", (-20, -30, 0)); a.piece("Pedestal", (8, -40, 0))
a.avatar((-12, -40, 0))
a.camera((0, -110, 40), (0, 0, 8), 28); a.render()
