"""Offline simulation of the Fisch reel minigame, for tuning reel.ReelController.

    python sim_reel.py            # evaluate the config.py defaults (+ naive baseline)
    python sim_reel.py --grid     # also grid-search kd / fish_lead_s / deadzone
    python sim_reel.py --seeds 60 # more episodes per profile (default 30)

Model (track normalised to 0..1):
  * Player bar: width 25-35% of the track. Holding accelerates it right,
    releasing accelerates it left (gravity-like, 0.8-1.25x the hold accel).
    Speed is clamped; at an edge it stops (with a small random bounce).
  * Fish: chases random targets at a profile-dependent speed, retargets at
    random intervals and occasionally dashes far at 2.5-3x speed.
  * Capture: decisions at 60-90 Hz with jitter; each decision sees the world as
    it was 1-2 frames earlier plus a few ms, quantised to pixels with +-1 px
    noise and occasional missing values (None).
  * Progress: starts at 0.3, rises while the fish is inside the bar, drains
    otherwise. Catch at 1.0, escape at 0.0 (or after 60 s).
"""
from __future__ import annotations

import argparse
import math
import random
import sys
from dataclasses import dataclass, replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import Config  # noqa: E402
from reel import ReelController  # noqa: E402


@dataclass
class SimState:
    """Stand-in for vision.ReelState (same attributes the controller reads)."""
    width: int
    fish_x: float | None
    bar_left: float | None
    bar_right: float | None

    @property
    def bar_center(self) -> float | None:
        if self.bar_left is None or self.bar_right is None:
            return None
        return (self.bar_left + self.bar_right) / 2


@dataclass(frozen=True)
class Profile:
    name: str
    fish_speed: float          # widths / s when chasing a target
    retarget: tuple[float, float]   # seconds between new targets
    dash_rate: float           # dashes per second (sudden jumps)
    gain: float                # progress / s with fish in bar
    loss: float                # progress / s with fish outside


PROFILES = {
    "easy": Profile("easy", 0.25, (1.0, 2.5), 0.00, 0.25, 0.15),
    "medium": Profile("medium", 0.45, (0.6, 1.8), 0.15, 0.22, 0.18),
    "hard": Profile("hard", 0.80, (0.3, 1.2), 0.50, 0.20, 0.22),
}
BAR_WIDTHS = (0.25, 0.30, 0.35)
PHYS_DT = 1 / 240
TIMEOUT_S = 60.0
PX = 600                     # simulated region width in pixels


@dataclass
class Result:
    caught: bool
    in_bar: float              # fraction of time fish inside bar
    duration: float


def run_episode(policy, profile: Profile, seed: int, bar_w: float | None = None) -> Result:
    """policy(state, t) -> bool. Returns how the episode went."""
    rng = random.Random(seed)
    if bar_w is None:
        bar_w = BAR_WIDTHS[seed % len(BAR_WIDTHS)]
    acc_up = rng.uniform(3.0, 5.0)
    acc_down = acc_up * rng.uniform(0.8, 1.25)
    vmax = rng.uniform(1.0, 1.6)
    bounce = rng.uniform(0.0, 0.3)
    fps = rng.uniform(60, 90)
    lat_frames = rng.choice((1, 2))
    extra_lat = rng.uniform(0.003, 0.012)

    # world state
    bx = rng.uniform(0, 1 - bar_w)      # bar left edge
    bv = 0.0
    f = rng.uniform(0.1, 0.9)
    fv = 0.0
    target = rng.uniform(0.05, 0.95)
    speed = profile.fish_speed
    next_retarget = rng.uniform(*profile.retarget)
    progress = 0.3

    hist_f: list[float] = []
    hist_b: list[float] = []
    hold = False
    t = 0.0
    next_decision = 0.0
    in_bar_t = 0.0
    step = 0
    while t < TIMEOUT_S:
        hist_f.append(f)
        hist_b.append(bx)

        # --- controller (sees a delayed, quantised, noisy view) ---
        if t >= next_decision:
            frame = 1.0 / fps
            delay = int(round((lat_frames * frame + extra_lat) / PHYS_DT))
            i = max(0, step - delay)
            of, ob = hist_f[i], hist_b[i]
            fish_px = round(of * PX) + rng.randint(-1, 1)
            left_px = round(ob * PX) + rng.randint(-1, 1)
            right_px = round((ob + bar_w) * PX) + rng.randint(-1, 1)
            r = rng.random()
            st = SimState(PX,
                          None if r < 0.02 else fish_px,
                          None if 0.02 <= r < 0.04 else left_px,
                          None if 0.04 <= r < 0.05 else right_px)
            hold = bool(policy(st, t))
            next_decision = t + frame * rng.uniform(0.8, 1.2)

        # --- bar physics ---
        bv += (acc_up if hold else -acc_down) * PHYS_DT
        bv = max(-vmax, min(vmax, bv))
        bx += bv * PHYS_DT
        if bx < 0:
            bx = 0.0
            bv = -bv * bounce if bv < 0 else bv
        elif bx > 1 - bar_w:
            bx = 1 - bar_w
            bv = -bv * bounce if bv > 0 else bv

        # --- fish behaviour ---
        next_retarget -= PHYS_DT
        if profile.dash_rate and rng.random() < profile.dash_rate * PHYS_DT:
            # sudden jump: far target, high speed
            target = rng.uniform(0.02, 0.3) if f > 0.5 else rng.uniform(0.7, 0.98)
            speed = profile.fish_speed * rng.uniform(2.5, 3.0)
            next_retarget = rng.uniform(*profile.retarget)
        elif next_retarget <= 0:
            target = rng.uniform(0.02, 0.98)
            speed = profile.fish_speed * rng.uniform(0.6, 1.4)
            next_retarget = rng.uniform(*profile.retarget)
        desired = max(-speed, min(speed, 6.0 * (target - f)))
        fv += (desired - fv) * min(1.0, PHYS_DT / 0.08)
        f = max(0.0, min(1.0, f + fv * PHYS_DT))

        # --- scoring ---
        inside = bx <= f <= bx + bar_w
        if inside:
            in_bar_t += PHYS_DT
            progress += profile.gain * PHYS_DT
        else:
            progress -= profile.loss * PHYS_DT
        t += PHYS_DT
        step += 1
        if progress >= 1.0:
            return Result(True, in_bar_t / t, t)
        if progress <= 0.0:
            return Result(False, in_bar_t / t, t)
    return Result(False, in_bar_t / t, t)


def naive_policy_factory():
    def policy(st: SimState, t: float) -> bool:
        if st.fish_x is None or st.bar_left is None or st.bar_right is None:
            return policy.last
        policy.last = st.fish_x > (st.bar_left + st.bar_right) / 2
        return policy.last
    policy.last = False
    return policy


def evaluate(cfg: Config | None, profile: Profile, seeds: int, seed0: int = 0) -> tuple[float, float]:
    """Mean (catch rate, in-bar fraction). cfg=None -> naive baseline."""
    caught = 0
    in_bar = 0.0
    for s in range(seed0, seed0 + seeds):
        if cfg is None:
            policy = naive_policy_factory()
        else:
            policy = ReelController(cfg).update
        r = run_episode(policy, profile, s)
        caught += r.caught
        in_bar += r.in_bar
    return caught / seeds, in_bar / seeds


def _score(args):
    kd, lead, dz, seeds = args
    cfg = replace(Config(), kd=kd, fish_lead_s=lead, deadzone=dz)
    out = []
    for p in PROFILES.values():
        out.append(evaluate(cfg, p, seeds, seed0=10_000))   # tuning seeds != report seeds
    catch = sum(c for c, _ in out) / len(out)
    inbar = sum(i for _, i in out) / len(out)
    return kd, lead, dz, catch, inbar, out


def grid_search(seeds: int) -> list[tuple]:
    from concurrent.futures import ProcessPoolExecutor
    kds = (0.0, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.80)
    leads = (0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40)
    dzs = (0.0, 0.005, 0.01)
    jobs = [(kd, ld, dz, seeds) for kd in kds for ld in leads for dz in dzs]
    with ProcessPoolExecutor() as ex:
        results = list(ex.map(_score, jobs, chunksize=4))
    # rank by catch rate first, in-bar time second
    results.sort(key=lambda r: (r[3] + r[4]), reverse=True)
    return results


def print_table(rows: list[tuple[str, dict]]) -> None:
    names = list(PROFILES)
    head = f"{'controller':<34}" + "".join(f"{n + ' catch':>14}{n + ' inbar':>14}" for n in names)
    print(head)
    print("-" * len(head))
    for label, res in rows:
        line = f"{label:<34}"
        for n in names:
            c, i = res[n]
            line += f"{c * 100:>13.1f}%{i * 100:>13.1f}%"
        print(line)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", type=int, default=30, help="episodes per profile for the report")
    ap.add_argument("--grid", action="store_true", help="grid-search kd / fish_lead_s / deadzone")
    ap.add_argument("--grid-seeds", type=int, default=12, help="episodes per profile per grid point")
    args = ap.parse_args()

    base = Config()
    rows = []
    rows.append(("naive (fish > bar center)",
                 {n: evaluate(None, p, args.seeds) for n, p in PROFILES.items()}))
    label = f"defaults kd={base.kd} lead={base.fish_lead_s} dz={base.deadzone}"
    rows.append((label, {n: evaluate(base, p, args.seeds) for n, p in PROFILES.items()}))

    if args.grid:
        print(f"grid search ({args.grid_seeds} episodes per profile per point)...", flush=True)
        results = grid_search(args.grid_seeds)
        print("\ntop 10 (tuning seeds; mean over profiles):")
        print(f"{'kd':>6}{'lead':>7}{'dz':>7}{'catch':>9}{'inbar':>9}")
        for kd, ld, dz, c, i, _ in results[:10]:
            print(f"{kd:>6.2f}{ld:>7.2f}{dz:>7.3f}{c * 100:>8.1f}%{i * 100:>8.1f}%")
        kd, ld, dz = results[0][:3]
        best = replace(base, kd=kd, fish_lead_s=ld, deadzone=dz)
        rows.append((f"best    kd={kd} lead={ld} dz={dz}",
                     {n: evaluate(best, p, args.seeds) for n, p in PROFILES.items()}))
        print()

    print(f"{args.seeds} episodes per profile, bar widths {BAR_WIDTHS}, 60-90 Hz, 1-2 frame latency\n")
    print_table(rows)


if __name__ == "__main__":
    main()
