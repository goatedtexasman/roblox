"""Tests for reel.ReelController. Run with pytest or `python tests/test_reel.py`."""
from __future__ import annotations

import sys
import unittest
from dataclasses import dataclass, replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import Config  # noqa: E402
from reel import ReelController  # noqa: E402

W = 600
DT = 1 / 90


@dataclass
class S:
    width: int
    fish_x: float | None
    bar_left: float | None
    bar_right: float | None


def st(fish, left, right, width=W):
    return S(width, fish, left, right)


class ReelControllerTests(unittest.TestCase):
    def setUp(self):
        self.cfg = Config()
        self.c = ReelController(self.cfg)

    def test_fish_right_of_bar_holds(self):
        self.assertTrue(self.c.update(st(450, 100, 260), 0.0))

    def test_fish_left_of_bar_releases(self):
        self.assertFalse(self.c.update(st(120, 300, 460), 0.0))

    def test_fish_centered_follows_sign(self):
        self.assertTrue(self.c.update(st(305, 220, 380), 0.0))   # center 300, fish 305
        self.c.reset()
        self.assertFalse(self.c.update(st(295, 220, 380), 0.0))

    def test_left_edge_releases_even_if_bar_is_left_of_fish(self):
        # bar pinned left, fish slightly right of its center but within edge margin
        self.assertFalse(self.c.update(st(20, 0, 30), 0.0))

    def test_right_edge_holds_even_if_bar_is_right_of_fish(self):
        self.assertTrue(self.c.update(st(W - 20, W - 30, W), 0.0))

    def test_none_fish_reuses_last_known(self):
        c = self.c
        self.assertTrue(c.update(st(450, 100, 260), 0.0))
        # fish lost: still chase the last known position
        self.assertTrue(c.update(st(None, 102, 262), DT))
        self.assertTrue(c.update(st(None, 104, 264), 2 * DT))

    def test_none_bar_reuses_last_known(self):
        c = self.c
        self.assertFalse(c.update(st(100, 300, 460), 0.0))
        self.assertFalse(c.update(st(101, None, None), DT))

    def test_one_bar_edge_missing_uses_last_width(self):
        c = self.c
        c.update(st(300, 220, 380), 0.0)                 # width 160
        c.update(st(300, None, 380), DT)                 # left hidden -> center 300
        self.assertAlmostEqual(c.bar, 300 / W, places=6)
        c.update(st(300, 200, None), 2 * DT)             # right hidden -> center 280
        self.assertAlmostEqual(c.bar, 280 / W, places=6)

    def test_first_frame_without_bar(self):
        self.assertTrue(self.c.update(st(500, None, None), 0.0))
        self.c.reset()
        self.assertFalse(self.c.update(st(100, None, None), 0.0))

    def test_nothing_known_is_safe(self):
        self.assertFalse(self.c.update(st(None, None, None), 0.0))
        self.assertFalse(self.c.update(None, 0.1))
        self.assertFalse(self.c.update(st(300, 200, 400, width=0), 0.2))

    def test_reset_forgets_history(self):
        self.c.update(st(450, 100, 260), 0.0)
        self.c.reset()
        self.assertIsNone(self.c.fish)
        self.assertIsNone(self.c.bar)
        self.assertFalse(self.c.hold)
        self.assertEqual(self.c.v_bar, 0.0)

    def test_velocity_damping_releases_before_reaching_fish(self):
        # Bar is rushing right toward a still fish: it should brake (release)
        # while still short of the fish, instead of holding until it overshoots.
        c = self.c
        fish = 400
        left = 60.0
        t = 0.0
        decisions = []
        for _ in range(12):                  # bar moving at ~1.2 widths/s
            decisions.append(c.update(st(fish, left, left + 160), t))
            left += 1.2 * W * DT
            t += DT
        center = left + 80 - 1.2 * W * DT
        self.assertLess(center, fish, "test setup: bar should still be left of the fish")
        self.assertFalse(decisions[-1], "controller should brake before reaching the fish")
        # and the same position with zero velocity would hold
        c2 = ReelController(self.cfg)
        self.assertTrue(c2.update(st(fish, center - 80, center + 80), 0.0))

    def test_fish_lead_anticipates_motion(self):
        # bar centered just right of the fish, but the fish is moving right fast
        c = self.c
        t = 0.0
        x = 250.0
        for _ in range(13):
            hold = c.update(st(x, 225, 385), t)      # bar center 305, still
            x += 0.6 * W * DT
            t += DT
        self.assertLess(x - 0.6 * W * DT, 305)
        self.assertTrue(hold, "should start chasing where the fish is going")

    def test_deadzone_keeps_previous_decision(self):
        c = ReelController(replace(self.cfg, deadzone=0.05))
        self.assertTrue(c.update(st(450, 100, 260), 0.0))
        # small error to the left (inside deadzone): keep holding
        self.assertTrue(c.update(st(295, 220, 380), 1.0))
        # large error to the left: release
        self.assertFalse(c.update(st(100, 220, 380), 2.0))

    def test_glitch_does_not_explode_velocity(self):
        c = self.c
        c.update(st(300, 220, 380), 0.0)
        c.update(st(300, 220, 380), 1e-6)            # near-duplicate timestamp
        c.update(st(300, 220, 380), DT)
        self.assertLess(abs(c.v_fish), 1e-9)
        c.update(st(590, 220, 380), 2 * DT)          # one-frame detection glitch
        self.assertLessEqual(abs(c.v_fish), 4.0)


class SuddenTinyBarTests(unittest.TestCase):
    """2026-12-23 log, 1420 px strip: the real bar (555 px) dimmed at the left wall, and a bright
    patch beside the fish line was read as a 15-30 px bar on the fish, so the mouse was let go."""
    W = 1420

    def setUp(self):
        self.c = ReelController(Config())

    def s(self, fish, left, right):
        return st(fish, left, right, width=self.W)

    def test_tiny_patch_beside_the_fish_is_not_the_bar(self):
        c = self.c
        self.assertTrue(c.update(self.s(584, 16, 567), 0.0))
        t = DT
        for fish, l, r in [(688, 694, 710), (720, 726, 744), (934, 952, 974), (959, 976, 1002),
                           (878, 830, 856), (819, 822, 835)]:
            self.assertTrue(c.update(self.s(fish, l, r), t), (fish, l, r))
            t += 0.25

    def test_gradual_shrink_is_followed(self):
        c = self.c
        t, l, r = 0.0, 432, 987
        while r - l > 160:
            c.update(self.s((l + r) / 2, l, r), t)
            t, l, r = t + DT, l + 1, r - 1
        # Bar now ~160 px wide at the centre; a fish left of it lets go.
        self.assertFalse(c.update(self.s(l - 100, l, r), t))
        self.assertAlmostEqual(c.bar_w * self.W, r - l, delta=1)

    def test_tiny_reading_believed_after_a_while(self):
        c = self.c
        c.update(self.s(584, 16, 567), 0.0)
        # Nothing of the usual width for longer than BAR_JUMP_TRUST_S: the old width may be wrong.
        self.assertFalse(c.update(self.s(700, 705, 725), 3.5))
        self.assertAlmostEqual(c.bar_w * self.W, 20, delta=1)


class ExtremeBarTests(unittest.TestCase):
    """Control sets the bar size: the whole track from Control 0.7, ~1% at very negative Control."""

    def setUp(self):
        self.c = ReelController(Config())

    def test_full_width_bar(self):
        c = self.c
        for i, fish in enumerate((10, 150, 300, 450, 590)):
            hold = c.update(st(fish, 0, W - 1), i * DT)
            self.assertIsInstance(hold, bool)
            self.assertEqual(c.v_bar, 0.0)
            self.assertAlmostEqual(c.bar, (W - 1) / 2 / W)
        self.assertTrue(c.update(st(590, 0, W - 1), 10 * DT))      # right edge: hold
        self.assertFalse(c.update(st(10, 0, W - 1), 11 * DT))      # left edge: release

    def test_one_percent_bar_chases_fish(self):
        c = self.c
        self.assertTrue(c.update(st(320, 297, 303), 0.0))          # fish right of the bar
        c.reset()
        self.assertFalse(c.update(st(280, 297, 303), 0.0))         # fish left of the bar
        c.reset()
        self.assertTrue(c.update(st(301, 297, 303), 0.0))          # just right of centre
        c.reset()
        self.assertFalse(c.update(st(299, 297, 303), 0.0))         # just left of centre

    def test_tiny_bar_pinned_left_still_chases_fish_near_wall(self):
        # 6 px bar pinned at the left wall, fish 18 px (3%) from it: inside the usual edge
        # margin, but releasing would leave the fish outside the pinned bar.
        self.assertTrue(self.c.update(st(18, 0, 6), 0.0))
        self.c.reset()
        self.assertFalse(self.c.update(st(W - 18, W - 7, W - 1), 0.0))

    def test_tiny_bar_edge_rule_still_applies_at_the_wall(self):
        self.assertFalse(self.c.update(st(1, 2, 8), 0.0))          # fish against the left wall
        self.c.reset()
        self.assertTrue(self.c.update(st(W - 1, W - 9, W - 3), 0.0))

    def test_normal_bar_edge_margin_unchanged(self):
        # 30% bar: the margin stays cfg.edge_margin (6%).
        self.assertFalse(self.c.update(st(30, 0, 180), 0.0))
        self.c.reset()
        self.assertTrue(self.c.update(st(W - 30, W - 180, W), 0.0))

    def test_zero_width_bar_no_division(self):
        c = self.c
        for i in range(5):
            self.assertIsInstance(c.update(st(300 + i, 300, 300), i * DT), bool)
        self.assertEqual(c.bar_w, 0.0)

    def test_tiny_bar_sim_does_not_crash(self):
        import sim_reel
        for bw in (0.01, 1.0):
            r = sim_reel.run_episode(ReelController(Config()).update, sim_reel.PROFILES["easy"],
                                     1, bar_w=bw)
            self.assertGreaterEqual(r.in_bar, 0.0)
        r = sim_reel.run_episode(ReelController(Config()).update, sim_reel.PROFILES["hard"], 1,
                                 bar_w=1.0)
        self.assertTrue(r.caught)


class MarkedSpotTests(unittest.TestCase):
    """Halibut Harpoon: the fish and the "!" bubble should both be in the bar (30% wide here)."""

    def aim(self, fish, mark, t=0.0, c=None):
        c = c or ReelController(Config())
        s = st(fish * W, 0.35 * W, 0.65 * W)
        s.mark_x = None if mark is None else mark * W
        c.update(s, t)
        return c._cover_mark(fish, fish), c

    def test_no_mark_changes_nothing(self):
        self.assertAlmostEqual(self.aim(0.5, None)[0], 0.5)

    def test_moves_to_cover_both(self):
        for mark in (0.7, 0.3, 0.62, 0.45, 0.5):
            x, _ = self.aim(0.5, mark)
            self.assertLess(abs(x - 0.5), 0.15, mark)
            self.assertLess(abs(x - mark), 0.15, mark)

    def test_too_far_apart_follows_the_fish(self):
        self.assertAlmostEqual(self.aim(0.5, 0.85)[0], 0.5)

    def test_stays_a_moment_after_the_bubble_has_gone(self):
        x, c = self.aim(0.5, 0.7)
        self.assertAlmostEqual(self.aim(0.5, None, 0.5, c)[0], x)
        self.assertAlmostEqual(self.aim(0.5, None, 1.0, c)[0], 0.5)

    def test_reset_forgets_the_mark(self):
        _, c = self.aim(0.5, 0.7)
        c.reset()
        self.assertIsNone(c.mark)


class SimRegressionTest(unittest.TestCase):
    def test_medium_profile(self):
        import sim_reel
        catch, in_bar = sim_reel.evaluate(Config(), sim_reel.PROFILES["medium"], seeds=30)
        naive_catch, naive_in_bar = sim_reel.evaluate(None, sim_reel.PROFILES["medium"], seeds=30)
        self.assertGreaterEqual(in_bar, 0.85, f"in-bar {in_bar:.3f}")
        self.assertGreaterEqual(catch, 0.95, f"catch {catch:.3f}")
        self.assertGreater(in_bar, naive_in_bar + 0.10)

    def test_hard_profile(self):
        import sim_reel
        catch, in_bar = sim_reel.evaluate(Config(), sim_reel.PROFILES["hard"], seeds=30)
        self.assertGreaterEqual(in_bar, 0.70, f"in-bar {in_bar:.3f}")
        self.assertGreaterEqual(catch, 0.85, f"catch {catch:.3f}")


class TestActLag(unittest.TestCase):
    """The bar is seen late: clicks already made must be counted in, or it wobbles."""

    def wobble(self, accel):
        import random
        rng, ctrl = random.Random(3), ReelController(Config())
        dt, w = 1 / 240, 0.4
        x, v, hold, seen, queue, off, nxt = 0.3, 0.0, False, [], [], [], 0.0
        for k in range(int(10 / dt)):
            t = k * dt
            seen.append(x)
            if t >= nxt:                         # seen 30 ms late, the click works 25 ms later
                left = seen[max(0, k - 7)] + rng.uniform(-0.002, 0.002)
                state = st(300.0, left * 600, (left + w) * 600, 600)
                queue.append((t + 0.025, ctrl.update(state, t)))
                nxt = t + 0.015
            while queue and queue[0][0] <= t:
                hold = queue.pop(0)[1]
            v += (accel if hold else -accel) * dt
            x = min(max(x + v * dt, 0.0), 1 - w)
            if t > 3:
                off.append(x + w / 2 - 0.5)
        mean = sum(off) / len(off)
        return (sum((o - mean) ** 2 for o in off) / len(off)) ** 0.5, mean

    def test_bar_stands_still_on_a_still_fish(self):
        for accel, most in ((0.8, 0.005), (1.5, 0.005), (2.3, 0.006), (4.0, 0.013)):
            spread, mean = self.wobble(accel)
            self.assertLess(spread, most, accel)
            self.assertLess(abs(mean), 0.01, accel)


if __name__ == "__main__":
    unittest.main(verbosity=2)
