"""Turning the camera back to where it was before the nuke.

The macro can't read the camera, so it remembers what the view looked like (signature) and, if it
looks different afterwards, turns a step at a time until it matches again.

All pictures are RGB, as vision.Grabber returns them.
"""
from __future__ import annotations

import numpy as np

MATCH = 0.8          # views this alike are the same direction
STEP_PX = 20         # mouse travel per step while turning
MAX_STEPS = 150      # give up if a full turn has not shown up by then


def signature(img: np.ndarray) -> np.ndarray:
    """A small, brightness-independent picture of the scenery: the upper middle of the window,
    clear of the chat, the player list, the hotbar and the reel."""
    h, w = img.shape[:2]
    part = img[int(h * 0.15):int(h * 0.65), int(w * 0.15):int(w * 0.7)]
    if part.shape[0] < 36 or part.shape[1] < 64:
        return np.zeros((36, 64))
    ys = np.linspace(0, part.shape[0], 37).astype(int)[:-1]
    xs = np.linspace(0, part.shape[1], 65).astype(int)[:-1]
    cells = np.add.reduceat(np.add.reduceat(part.sum(axis=2, dtype=np.float64), ys, axis=0),
                            xs, axis=1)
    cells /= np.outer(np.diff(np.append(ys, part.shape[0])), np.diff(np.append(xs, part.shape[1])))
    cells -= cells.mean()
    norm = np.linalg.norm(cells)
    return cells / norm if norm > 1e-6 else cells


def likeness(a: np.ndarray, b: np.ndarray) -> float:
    return float((a * b).sum())


def turn_back(home: np.ndarray, look, turn) -> tuple[bool, float]:
    """Turn until the view matches home. look() returns the current signature, turn(n) turns the
    camera n steps (negative: the other way). Returns (matched, best likeness seen). Without a
    match, the camera ends on the best view found."""
    start = look()
    best, best_at = likeness(home, start), 0
    if best >= MATCH:
        return True, best
    steps, away = 0, False
    while steps < MAX_STEPS:
        turn(1)
        steps += 1
        now = look()
        score = likeness(home, now)
        if score > best:
            best, best_at = score, steps
        # Past the match: step back to the best view.
        if best >= MATCH and score < best - 0.02:
            break
        again = likeness(start, now)
        away = away or again < 0.5
        if away and again >= 0.9:            # all the way round
            break
    if best_at != steps:
        turn(best_at - steps)
    return best >= MATCH, best
