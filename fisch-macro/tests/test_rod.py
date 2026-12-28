import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402

import rod  # noqa: E402

H, W = 1408, 1712


def window(outlined: bool, ground: int = 150) -> np.ndarray:
    """A game window with three hotbar slots, the first outlined in white or not."""
    img = np.full((H, W, 3), ground, np.uint8)
    for i in range(3):
        x = 547 + 69 * i
        img[1338:1406, x:x + 68] = 40
    if outlined:
        img[1338, 547:615] = img[1405, 547:615] = 250
        img[1338:1406, 547] = img[1338:1406, 614] = 250
    return img


@unittest.skipIf(rod.cv2 is None, "needs OpenCV")
class TestEquipped(unittest.TestCase):
    def test_outlined_slot(self):
        self.assertTrue(rod.equipped(window(True)))

    def test_no_outline(self):
        self.assertFalse(rod.equipped(window(False)))

    def test_bright_ground_is_not_an_outline(self):
        self.assertFalse(rod.equipped(window(False, ground=215)))

    def test_small_picture(self):
        self.assertIsNone(rod.equipped(np.zeros((16, 400, 3), np.uint8)))


if __name__ == "__main__":
    unittest.main()
