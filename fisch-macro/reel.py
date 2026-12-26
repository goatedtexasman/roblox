"""Hold/release controller for the Fisch reel minigame (pure logic, no I/O).

The player bar behaves like a mass on a rail: holding the mouse accelerates it
to the right, releasing lets it accelerate back to the left, and it stops at
the edges. Because we can only choose "push right" or "push left", this is a
bang-bang controller on a double integrator:

    signal = kp * (predicted_fish - bar_center) - kd * bar_velocity
    hold   = signal > 0

bar_center and bar_velocity are where the bar will be once the last few
clicks have worked (_ahead). The kd term brakes early so the bar does not overshoot the fish, and
fish_lead_s aims at where the fish is about to be rather than where it was
(the capture is always a frame or two old). Everything is normalised by the
region width, so tuning does not depend on screen resolution.

The controller takes any object with ``width``, ``fish_x``, ``bar_left`` and
``bar_right`` attributes (vision.ReelState); it does not import vision.py.
"""
from __future__ import annotations

import math
from typing import Any

# Smoothing time constants for the velocity estimates (seconds). Short enough
# to follow a fish that changes direction, long enough to average out 1 px
# jitter at 60-90 captures per second.
FISH_VEL_TAU_S = 0.05
BAR_VEL_TAU_S = 0.04
# Instantaneous velocity readings are clamped to this (region widths per
# second); a detection glitch should not fling the prediction across the bar.
MAX_SPEED = 4.0
# If a value has been missing for longer than this, its velocity estimate is
# stale: restart it instead of differencing across the gap.
MAX_GAP_S = 0.25
# dt below this is treated as a duplicate frame (no new information).
MIN_DT_S = 1e-4
# The bar's width changes only gradually during a reel (it shrinks over seconds). A "bar" under
# this fraction of the last seen width is something else: with the Luminescent Oath rod a bright
# patch 15-30 px wide beside the fish line was read as the bar while the real 555 px bar sat
# dimmed at the left wall, so the bar was "on" the fish, the mouse was let go and the fish got
# away (2026-12-23 log). Such a reading is ignored, unless no reading of the usual width has come
# for BAR_JUMP_TRUST_S (the width seen before may itself have been wrong).
BAR_JUMP_MIN_FRAC = 0.4
BAR_JUMP_TRUST_S = 3.0
# A marked spot (ReelState.mark_x, Halibut Harpoon's "!" bubble) should be in the bar as well as
# the fish. The harpoons land for ~0.5 s after the bubble has gone, so it counts this much longer.
MARK_HOLD_S = 0.7
# Fish and mark are kept this share of the bar's width inside its edges if they fit that way; if
# they are further apart than MARK_MAX_SPAN of the bar, the fish alone is followed.
MARK_MARGIN = 0.2
MARK_MAX_SPAN = 0.88
# What is on screen is old: the last few clicks have not moved the bar there yet. Without counting
# them in, every press and release comes too late and the bar wobbles around the fish. This much of
# the hold/release history is added to the bar's place and speed, at a gentle acceleration
# (track widths / s^2; measured 1.3-2.3 with Black Fairy, other rods are likely faster). Too low
# only means a little more wobble.
ACT_LAG_S = 0.06
ACT_ACCEL = 1.5
# Falling notes (Pinion's Aria): a missed one costs far more progress than a moment away from the
# fish, so the bar leaves the fish when it must to be under the note in time, not sooner.
# NOTE_ACCEL is what the bar can surely do (it reached ~3 track widths / s^2 in a recording).
NOTE_ACCEL = 2.2
NOTE_SPARE_S = 0.18             # be there this much earlier
NOTE_MARGIN = 0.25              # aim to have the note this share of the bar inside its edges


def _norm(value: Any, width: float) -> float | None:
    if value is None:
        return None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(v):
        return None
    return v / width


class ReelController:
    def __init__(self, cfg: Any):
        self.cfg = cfg
        self.reset()

    def reset(self) -> None:
        """Forget all history. Call at the start of each reel."""
        self.hold = False
        self.fish: float | None = None      # last known fish position (0..1)
        self.bar: float | None = None       # last known bar center (0..1)
        self.bar_w: float | None = None     # last known bar width (0..1)
        self.v_fish = 0.0                   # smoothed, widths / s
        self.v_bar = 0.0
        self.signal = 0.0                   # last control signal (for debugging)
        self._t_fish: float | None = None   # time of last fish observation
        self._t_bar: float | None = None
        self._t_bar_w: float | None = None  # time bar_w was last confirmed
        self.mark: float | None = None      # last marked spot (0..1)
        self._t_mark: float | None = None
        self._held: list[tuple[float, bool]] = []   # recent decisions: time, hold
        self.note: float | None = None      # the note being fetched (0..1), if any
        # Set by the caller while an effect may cover the reel and the fish is likely stunned.
        self.doubt = False
        self._blind: tuple[float, float, float] | None = None   # coast(): time, place, speed

    # -- estimation ---------------------------------------------------------
    @staticmethod
    def _smooth(v_old: float, prev: float | None, new: float, t_prev: float | None,
                t: float, tau: float) -> tuple[float, bool]:
        """Return (new velocity estimate, whether history was usable)."""
        if prev is None or t_prev is None:
            return 0.0, False
        dt = t - t_prev
        if dt > MAX_GAP_S or dt < 0:
            return 0.0, False                # stale or clock went backwards: restart
        if dt < MIN_DT_S:
            return v_old, True               # duplicate frame
        inst = (new - prev) / dt
        if inst > MAX_SPEED:
            inst = MAX_SPEED
        elif inst < -MAX_SPEED:
            inst = -MAX_SPEED
        a = 1.0 - math.exp(-dt / tau)
        return v_old + a * (inst - v_old), True

    def _bar_center(self, left: float | None, right: float | None,
                    t: float | None = None) -> float | None:
        if left is not None and right is not None:
            if right < left:
                left, right = right, left
            w = right - left
            if (self.bar_w is not None and w < BAR_JUMP_MIN_FRAC * self.bar_w
                    and t is not None and self._t_bar_w is not None
                    and 0 <= t - self._t_bar_w < BAR_JUMP_TRUST_S):
                return None                  # not the bar: keep the last known one
            self.bar_w, self._t_bar_w = w, t
            return (left + right) * 0.5
        # One edge hidden (e.g. behind the fish icon): use the last known width.
        if self.bar_w is not None:
            if left is not None:
                return left + self.bar_w * 0.5
            if right is not None:
                return right - self.bar_w * 0.5
        return None

    def _cover_mark(self, fish: float, pred: float) -> float:
        """Where the bar's middle should be: pred, moved as little as needed to have both the fish
        and the marked spot (if there is one) in the bar."""
        if self.mark is None or self.bar_w is None:
            return pred
        lo, hi = min(fish, self.mark), max(fish, self.mark)
        if hi - lo > MARK_MAX_SPAN * self.bar_w:
            return pred                      # can't have both: the fish matters more
        reach = self.bar_w / 2 - min(MARK_MARGIN * self.bar_w, (self.bar_w - (hi - lo)) / 2)
        return min(max(pred, hi - reach), lo + reach)

    def _ahead(self, bar: float, t: float) -> tuple[float, float]:
        """(place, speed) of the bar once the decisions of the last ACT_LAG_S have worked."""
        since = t - ACT_LAG_S
        while len(self._held) > 1 and self._held[1][0] <= since:
            self._held.pop(0)
        v, x = self.v_bar, bar + self.v_bar * ACT_LAG_S
        dv = 0.0
        for i, (start, held) in enumerate(self._held):
            end = self._held[i + 1][0] if i + 1 < len(self._held) else t
            dt = end - max(start, since)
            if dt <= 0:
                continue
            a = ACT_ACCEL if held else -ACT_ACCEL
            x += dv * dt + a * dt * dt / 2
            dv += a * dt
        half = (self.bar_w or 0.0) / 2
        if bar - half <= 0.005 and dv < 0 or bar + half >= 0.995 and dv > 0:
            return bar, v                    # pushed against the wall: it stays there
        return x, v + dv

    # -- falling notes ------------------------------------------------------
    @staticmethod
    def _travel_s(dist: float, v: float) -> float:
        """Least time to move dist (signed) from speed v and stop there."""
        if dist < 0:
            dist, v = -dist, -v
        a = NOTE_ACCEL
        extra = 0.0
        if v < 0:                            # moving away: turn round first
            extra, dist, v = -v / a, dist + v * v / (2 * a), 0.0
        elif v * v / (2 * a) > dist:         # too fast to stop there: come back
            over = v * v / (2 * a) - dist
            return v / a + 2 * math.sqrt(over / a)
        top = math.sqrt(a * dist + v * v / 2)
        return extra + (2 * top - v) / a

    def _zone(self, x: float) -> tuple[float, float]:
        """Where the bar's middle can be to have a note at x well inside the bar."""
        half = self.bar_w / 2
        reach = self.bar_w * (0.5 - NOTE_MARGIN)
        lo, hi = max(half, x - reach), min(1 - half, x + reach)
        if lo > hi:                          # at the very end of the track
            lo = hi = min(max(x, half), 1 - half)
        return lo, hi

    def _fetch(self, notes: list, follows: bool, want: float | None, bar: float,
               v: float) -> float | None:
        """Where the bar's middle must go for the next note, or None: follow the fish for now.
        want: where it would go for the fish."""
        if self.bar_w is None or not notes:
            return 0.5 if follows else None  # the next note can come down anywhere
        x, eta = notes[0]
        lo, hi = self._zone(x)
        if follows or want is None:
            want = 0.5
        if len(notes) > 1:
            # Can the one after it still be reached from there? If not, lean towards it.
            lo2, hi2 = self._zone(notes[1][0])
            there = min(max(want, lo), hi)
            next_ = min(max(there, lo2), hi2)
            if follows or (self._travel_s(next_ - there, 0.0) + NOTE_SPARE_S
                           > notes[1][1] - eta):
                want = next_
        goal = min(max(want, lo), hi)
        if follows:
            return goal
        if lo <= want <= hi:                 # the fish and the note at once
            return goal
        late = self._travel_s(goal - bar, v) + ACT_LAG_S + NOTE_SPARE_S >= eta
        return goal if late or self.note is not None and abs(self.note - x) < 0.03 else None

    # -- control ------------------------------------------------------------
    def coast(self, t: float) -> bool:
        """The reel can't be seen for a moment (a hit shakes it): keep the bar where the fish was
        last, going by what the clicks should be doing to it. Returns True to hold the mouse."""
        if self.bar is None or self.fish is None or not self._held:
            return False
        if self._blind is None:
            self._blind = (t, *self._ahead(self.bar, t))
        t0, x, v = self._blind
        dt = min(max(t - t0, 0.0), 0.1)
        a = ACT_ACCEL if self.hold else -ACT_ACCEL
        x, v = x + v * dt + a * dt * dt / 2, v + a * dt
        half = (self.bar_w or 0.0) / 2
        if x <= half or x >= 1 - half:
            x, v = min(max(x, half), 1 - half), 0.0
        self._blind = (t, x, v)
        goal = min(max(self.fish, half), 1 - half)
        self.signal = self.cfg.kp * (goal - x) - self.cfg.kd * v
        self.hold = self.signal > 0
        self._held.append((t, self.hold))
        return self.hold

    def _doubtful_bar(self, left: float, right: float) -> float | None:
        """While smoke covers part of the bar one of its ends may be misread. Its width doesn't
        change that fast: go by the end that fits where the bar was."""
        w, seen = self.bar_w, right - left
        if w is None or self.bar is None or abs(seen - w) <= 0.08 * w:
            return None
        return min((left + w / 2, right - w / 2), key=lambda c: abs(c - self.bar))

    def update(self, state: Any, t: float) -> bool:
        """Feed one ReelState captured at time t. Returns True to hold the mouse."""
        self._blind = None
        if self._held and t < self._held[-1][0]:
            self._held.clear()               # clock went backwards
        hold = self._decide(state, t)
        self._held.append((t, hold))
        return hold

    def _decide(self, state: Any, t: float) -> bool:
        if state is None:
            return self.hold
        try:
            width = float(state.width)
        except (TypeError, ValueError, AttributeError):
            return self.hold
        if not width > 0:
            return self.hold
        cfg = self.cfg

        fish = _norm(getattr(state, "fish_x", None), width)
        left = _norm(getattr(state, "bar_left", None), width)
        right = _norm(getattr(state, "bar_right", None), width)
        bar = None
        if self.doubt and left is not None and right is not None:
            bar = self._doubtful_bar(left, right)
        if bar is None:
            bar = self._bar_center(left, right, t)

        if fish is not None:
            self.v_fish, _ = self._smooth(self.v_fish, self.fish, fish, self._t_fish, t,
                                          FISH_VEL_TAU_S)
            self.fish, self._t_fish = fish, t
        elif self.doubt:
            self.v_fish = 0.0                # stunned under the smoke: it stays where it was
        if bar is not None:
            self.v_bar, _ = self._smooth(self.v_bar, self.bar, bar, self._t_bar, t,
                                         BAR_VEL_TAU_S)
            self.bar, self._t_bar = bar, t

        mark = _norm(getattr(state, "mark_x", None), width)
        if mark is not None:
            self.mark, self._t_mark = mark, t
        elif self._t_mark is not None and not 0 <= t - self._t_mark <= MARK_HOLD_S:
            self.mark = self._t_mark = None

        fish, bar = self.fish, self.bar
        notes = [(x / width, eta) for x, eta in getattr(state, "notes", ())]
        follows = bool(getattr(state, "follows", False))
        if bar is not None and (notes or follows):
            ahead, v_bar = self._ahead(bar, t)
            want = None if fish is None else fish + self.v_fish * cfg.fish_lead_s
            goal = self._fetch(notes, follows, want, ahead, v_bar)
            self.note = notes[0][0] if notes and goal is not None else None
            if goal is not None:
                # Full speed there, braking just in time.
                self.signal = (goal - ahead - v_bar * abs(v_bar) / (2 * NOTE_ACCEL)
                               - 0.06 * v_bar)
                self.hold = self.signal > 0
                return self.hold
        else:
            self.note = None
        if fish is None:
            return self.hold                 # nothing to chase yet
        if bar is None:
            bar = 0.5                        # never seen the bar: assume the middle

        # Edge rules: let the wall do the work. Pinned to a wall, the bar only covers a fish
        # within its own width of the wall, so a tiny bar (very negative Control) narrows the
        # margin (to 3/4 of the bar, a little inside it); otherwise the fish would sit just
        # outside the pinned bar.
        margin = cfg.edge_margin
        if self.bar_w is not None:
            margin = min(margin, 0.75 * self.bar_w)
        if fish <= margin:
            self.signal = -1.0
            self.hold = False
            return False
        if fish >= 1.0 - margin:
            self.signal = 1.0
            self.hold = True
            return True

        pred = self._cover_mark(fish, fish + self.v_fish * cfg.fish_lead_s)
        bar, v_bar = self._ahead(bar, t)
        self.signal = cfg.kp * (pred - bar) - cfg.kd * v_bar
        if abs(self.signal) > cfg.deadzone:
            self.hold = self.signal > 0
        return self.hold
