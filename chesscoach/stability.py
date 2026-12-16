"""chesscoach/stability.py

Keeps a STILL board from being "re-read" into a different position, and keeps the eval bar from twitching.

Pure Python + numpy.  No Qt, no python-chess, no cv2, no cfg: every function takes plain values, so it
can be tested headless.  Nothing here touches detection, geometry, TurnTracker.update(), the engine or
the overlays; it only decides WHICH reads / scores are allowed to reach them.

Pieces
------
changed_squares()  which board squares changed PIXELS between two 32x32 settle frames (chess numbering)
vet_read()         "pixel-support" check: a recognised read may only differ from the accepted position on
                   squares whose pixels really changed, and a legal move changes at least two squares
occupancy_*/veto_flat()  "is there really a piece?": a square that looks flat (empty, or tinted by the
                   site's last-move highlight) cannot hold the rook the recogniser claims is there
MateHold           a checkmate must still be the accepted position ~1 s later before it ends the game
GapPacer           at most one unexplained read is COUNTED per `min_gap` seconds, so re-reading one frozen
                   frame can never walk the tracker to a history restart in under a second
EvalFilter         decides whether an engine score may touch the eval bar (depth ramp, dead-band, rate)
DelayedFlag        "stale" dimming that only appears if the new score is still missing after `delay`
PhantomLog         rate-limited text for the log, plus counters for diagnostics

Run `python stability.py` for the built-in checks (also exposed as stability_checks() for --selftest).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, FrozenSet, Hashable, List, Optional, Tuple

import numpy as np

# A legal move changes at least this many squares on screen: from + to (castling 4, en passant 3).
MIN_MOVE_SQUARES = 2


# ── 1. pixel evidence ────────────────────────────────────────────────────────────────────────────
def changed_squares(prev_small: Optional[np.ndarray], curr_small: Optional[np.ndarray],
                    black_bottom: bool, threshold: float) -> Optional[FrozenSet[int]]:
    """Squares (python-chess numbering, a1 = 0 ... h8 = 63) whose mean abs pixel diff between two 32x32x3
    settle frames exceeds `threshold`.  Same arithmetic as squares_moved(), but it returns WHICH squares.
    Returns None when there is no usable reference (missing / different shape): "no evidence"."""
    if prev_small is None or curr_small is None:
        return None
    if prev_small.shape != curr_small.shape or curr_small.shape != (32, 32, 3):
        return None
    d = np.abs(curr_small.astype(np.int16) - prev_small.astype(np.int16)).mean(axis=2)
    blocks = d.reshape(8, 4, 8, 4).mean(axis=(1, 3))
    rows, cols = np.nonzero(blocks > float(threshold))
    out = set()
    for r, c in zip(rows.tolist(), cols.tolist()):
        if black_bottom:                     # screen top row = rank 1, screen left = h-file
            rank, file = r, 7 - c
        else:                                # screen top row = rank 8, screen left = a-file
            rank, file = 7 - r, c
        out.add(rank * 8 + file)
    return frozenset(out)


@dataclass(frozen=True)
class Vetted:
    kind: str                       # "same" | "merged" | "pass"
    pieces: Dict[int, Hashable]     # position to carry on with (the baseline itself for "same")
    ignored: Tuple[int, ...]        # squares where the read differed but the pixels did NOT (sorted)
    reason: str


def vet_read(baseline: Dict[int, Hashable], read: Dict[int, Hashable],
             changed: Optional[FrozenSet[int]]) -> Vetted:
    """Pixel-support check of a recognised position against the last accepted one.

    baseline / read   {square: piece} (anything comparable with ==, e.g. chess.Piece)
    changed           squares whose pixels changed since the frame the baseline was accepted on
                      (changed_squares()); None = no evidence -> "pass", nothing is altered.

    "same"    the read adds nothing real: it equals the baseline, or differs only on squares whose pixels
              did not change, or fewer than two squares changed (no move is possible) -> keep baseline.
    "merged"  some differences are pixel-supported and some are not: take the read ONLY on changed squares.
    "pass"    every difference is pixel-supported: use the read unchanged (the normal path then decides)."""
    if changed is None:
        return Vetted("pass", read, (), "no pixel evidence")
    diff = [sq for sq in range(64) if baseline.get(sq) != read.get(sq)]
    if not diff:
        return Vetted("same", baseline, (), "identical")
    if len(changed) < MIN_MOVE_SQUARES:
        return Vetted("same", baseline, tuple(diff),
                      f"{len(changed)} square(s) changed on screen: no move is possible")
    ignored = tuple(sq for sq in diff if sq not in changed)
    if not ignored:
        return Vetted("pass", read, (), "every difference is pixel-supported")
    merged: Dict[int, Hashable] = {}
    for sq in range(64):
        src = read if sq in changed else baseline
        if sq in src:
            merged[sq] = src[sq]
    if merged == baseline:
        return Vetted("same", baseline, ignored, "differences only on unchanged squares")
    return Vetted("merged", merged, ignored, "ignored differences on unchanged squares")


# ── 1b. occupancy: is there really a piece on that square? ────────────────────────────────────────
def occupancy_scores(tex: Optional[np.ndarray], black_bottom: bool) -> Optional[np.ndarray]:
    """Re-index the app's 8x8 square_texture() (screen orientation, [row][col]) to 64 scores in
    python-chess numbering.  A flat square (empty, or tinted by a last-move highlight) scores ~0; a square
    with a piece on it scores high."""
    if tex is None:
        return None
    t = np.asarray(tex, dtype=np.float32)
    if t.shape != (8, 8):
        return None
    out = np.zeros(64, dtype=np.float32)
    for r in range(8):
        for c in range(8):
            rank, file = (r, 7 - c) if black_bottom else (7 - r, c)
            out[rank * 8 + file] = t[r, c]
    return out


def calibrate_occupancy(scores: Optional[np.ndarray], baseline: Dict[int, Hashable],
                        trusted: Optional[FrozenSet[int]] = None,
                        min_ratio: float = 1.6, floor: float = 2.0) -> Optional[float]:
    """Flat/textured threshold learned from THIS frame on squares whose content is known (the accepted
    position, restricted to `trusted` = squares whose pixels did not change).  Leans to the flat side so a
    real piece is never called empty.  None = the theme does not separate pieces from empties: do nothing."""
    if scores is None:
        return None
    pool = range(64) if trusted is None else trusted
    occ = [float(scores[s]) for s in pool if s in baseline]
    emp = [float(scores[s]) for s in pool if s not in baseline]
    if len(occ) < 4 or len(emp) < 6:
        return None
    e_hi = float(np.percentile(emp, 90))
    o_lo = float(np.percentile(occ, 10))
    if o_lo < max(floor, e_hi * min_ratio):
        return None
    return e_hi + 0.35 * (o_lo - e_hi)


def veto_flat(baseline: Dict[int, Hashable], read: Dict[int, Hashable], scores: Optional[np.ndarray],
              thr: Optional[float], changed: Optional[FrozenSet[int]]
              ) -> Tuple[Dict[int, Hashable], Tuple[int, ...]]:
    """Remove pieces the recogniser claims on squares that look FLAT (no piece-like texture).  Typical
    case: the square a piece just left carries the site's last-move tint and is read as a rook.
    Only squares whose content is in question are touched: empty in the baseline, or pixel-changed."""
    if scores is None or thr is None:
        return read, ()
    out, vetoed = dict(read), []
    for sq in sorted(read):
        if float(scores[sq]) >= thr:
            continue
        if sq not in baseline or (changed is not None and sq in changed):
            del out[sq]
            vetoed.append(sq)
    return out, tuple(vetoed)


# ── 2. gap pacing ────────────────────────────────────────────────────────────────────────────────
class GapPacer:
    """Counts at most one unexplained read per `min_gap` seconds.

    Re-reading a frozen frame returns the same wrong answer every ~0.1 s, so without pacing the
    GAP_RESET_LIMIT counter and the "same read twice" rule are both satisfied inside a second.  Paced, a
    restart needs the SAME unexplained position to persist for several seconds."""
    def __init__(self, min_gap: float = 0.75):
        self.min_gap = float(min_gap)
        self._last = -1e9
        self.held = 0                         # reads that were not counted (diagnostics)

    def allow(self, now: float) -> bool:
        if now - self._last >= self.min_gap:
            self._last = now
            return True
        self.held += 1
        return False

    def reset(self) -> None:
        self._last = -1e9


# ── 3. eval filter ───────────────────────────────────────────────────────────────────────────────
def win_pct(cp: float) -> float:
    """Same curve as the app's win_pct() (kept local so this module has no imports from the app)."""
    return 50.0 + 50.0 * (2.0 / (1.0 + math.exp(-0.00368208 * float(cp))) - 1.0)


class EvalFilter:
    """Decides whether an engine score may touch the eval bar.  Call offer() for every score; apply it to
    the bar only when it returns True.  Per position (`seq`):

      * the FIRST score is shown once it is deep enough (>= min_depth), final, or `first_after` s old
      * a shallower partial than one already seen is ignored (the search never "goes backwards")
      * partial scores move the bar only when win-% changes by >= win_deadband, at most every min_interval
      * a final score replaces the shown one when it differs by >= cp_deadband (stops +1.3 <-> +1.2 flicker)
      * mate scores: a change of mate state shows only from a deep or final result"""
    def __init__(self, min_depth: int = 10, first_after: float = 0.8, win_deadband: float = 1.0,
                 cp_deadband: float = 8.0, min_interval: float = 0.30):
        self.min_depth, self.first_after = int(min_depth), float(first_after)
        self.win_deadband, self.cp_deadband = float(win_deadband), float(cp_deadband)
        self.min_interval = float(min_interval)
        self.accepted = self.rejected = 0
        self._seq: Optional[int] = None
        self._reset(None, 0.0)

    def _reset(self, seq: Optional[int], now: float) -> None:
        self._seq = seq
        self._t0 = now
        self._shown: Optional[Tuple[float, Optional[int]]] = None      # (cp_white, mate_white)
        self._depth = 0
        self._t_last = -1e9

    def begin(self, seq: int, now: float) -> None:
        """A new position was published: the next score is the first one for it."""
        self._reset(seq, now)

    def rebind(self, seq: int) -> None:
        """The SAME position was published again (new seq, nothing changed): keep what is already shown."""
        self._seq = seq

    def offer(self, seq: int, cp_white: Optional[float], mate_white: Optional[int], depth: int,
              final: bool, now: float) -> bool:
        if seq != self._seq:
            self._reset(seq, now)
        if cp_white is None and mate_white is None:
            return self._no()
        cp = float(cp_white) if cp_white is not None else (1000.0 if (mate_white or 0) > 0 else -1000.0)
        depth = int(depth or 0)
        deep = final or depth >= self.min_depth
        if self._shown is None:
            if deep or now - self._t0 >= self.first_after:
                return self._yes(cp, mate_white, depth, now)
            self._depth = max(self._depth, depth)
            return self._no()
        if depth < self._depth and not final:
            return self._no()
        s_cp, s_mate = self._shown
        if mate_white != s_mate:
            return self._yes(cp, mate_white, depth, now) if deep else self._no()
        if mate_white is not None:                     # same mate announcement: nothing new to show
            return self._no()
        d_cp = abs(cp - s_cp)
        if final:
            return self._yes(cp, mate_white, depth, now) if d_cp >= self.cp_deadband else self._no()
        if now - self._t_last < self.min_interval:
            return self._no()
        if abs(win_pct(cp) - win_pct(s_cp)) >= self.win_deadband:
            return self._yes(cp, mate_white, depth, now)
        return self._no()

    def _yes(self, cp: float, mate: Optional[int], depth: int, now: float) -> bool:
        self._shown, self._t_last = (cp, mate), now
        self._depth = max(self._depth, depth)
        self.accepted += 1
        return True

    def _no(self) -> bool:
        self.rejected += 1
        return False


# ── 4. delayed "stale" dimming ───────────────────────────────────────────────────────────────────
class DelayedFlag:
    """request() starts a countdown; poll() turns the flag ON only if cancel() has not come within `delay`.
    A score that arrives quickly therefore never dims the bar at all."""
    def __init__(self, delay: float = 0.35):
        self.delay = float(delay)
        self.on = False
        self._t: Optional[float] = None

    def request(self, now: float) -> None:
        if not self.on and self._t is None:
            self._t = now

    def cancel(self) -> None:
        self._t, self.on = None, False

    def pending(self) -> bool:
        return self._t is not None

    def poll(self, now: float) -> bool:
        if self._t is not None and now - self._t >= self.delay:
            self._t, self.on = None, True
        return self.on


# ── 4b. checkmate must be stable before it ends the game ─────────────────────────────────────────
class MateHold:
    """A checkmate seen in ONE read (often a phantom rook on a highlighted square) must not declare a
    result.  arm() when a mate position is accepted; ready() is True only if the SAME position is still the
    accepted one `hold` seconds later (the next real move or a corrected read replaces it)."""
    def __init__(self, hold: float = 1.0):
        self.hold = float(hold)
        self._p: Optional[str] = None
        self._t = 0.0

    def arm(self, placement: str, now: float) -> None:
        if placement != self._p:
            self._p, self._t = placement, now

    def armed(self) -> bool:
        return self._p is not None

    def ready(self, placement: str, now: float) -> bool:
        return self._p is not None and self._p == placement and now - self._t >= self.hold

    def clear(self) -> None:
        self._p = None


# ── 5. diagnostics ───────────────────────────────────────────────────────────────────────────────
class PhantomLog:
    """Counters + a log line at most every `every` seconds (a still board must not spam the log)."""
    def __init__(self, every: float = 10.0):
        self.every = float(every)
        self.same = self.merged = self.paced = 0
        self._t = -1e9

    def note(self, kind: str, text: str, now: float) -> Optional[str]:
        if kind == "same":
            self.same += 1
        elif kind == "merged":
            self.merged += 1
        else:
            self.paced += 1
        if now - self._t >= self.every:
            self._t = now
            return (f"[PHANTOM] {text}  (ignored: {self.same} unchanged-picture, {self.merged} merged, "
                    f"{self.paced} paced)")
        return None


# ── built-in checks (plain asserts; also exposed for --selftest) ─────────────────────────────────
def _frame(seed: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.integers(40, 200, size=(32, 32, 3), dtype=np.uint8)


def _bump(img: np.ndarray, rank: int, file: int, black_bottom: bool, amount: int = 60) -> np.ndarray:
    out = img.copy()
    r, c = (rank, 7 - file) if black_bottom else (7 - rank, file)
    out[r * 4:(r + 1) * 4, c * 4:(c + 1) * 4, :] = np.clip(
        out[r * 4:(r + 1) * 4, c * 4:(c + 1) * 4, :].astype(int) + amount, 0, 255).astype(np.uint8)
    return out


def stability_checks() -> List[Tuple[str, bool, str]]:
    res: List[Tuple[str, bool, str]] = []

    def check(name: str, cond: bool, detail: str = "") -> None:
        res.append((name, bool(cond), detail))

    # changed_squares: parity with squares_moved(), both orientations, None on missing reference
    base = _frame()
    for bb in (False, True):
        cur = _bump(_bump(base, 1, 4, bb), 3, 4, bb)                  # e2 and e4
        got = changed_squares(base, cur, bb, 3.0)
        check(f"changed_squares e2+e4 (black_bottom={bb})", got == frozenset({12, 28}), str(sorted(got or [])))
    d = np.abs(_bump(base, 0, 0, False).astype(np.int16) - base.astype(np.int16)).mean(axis=2)
    legacy = int((d.reshape(8, 4, 8, 4).mean(axis=(1, 3)) > 3.0).sum())
    check("changed_squares count equals squares_moved arithmetic",
          len(changed_squares(base, _bump(base, 0, 0, False), False, 3.0)) == legacy == 1)
    check("changed_squares: no reference -> None", changed_squares(None, base, False, 3.0) is None
          and changed_squares(base[:16], base, False, 3.0) is None)

    # vet_read
    P, N = "P", "N"
    start = {12: P, 6: N, 52: "p"}                                    # e2 pawn, g1 knight, e7 pawn
    check("vet: still frame, hallucinated piece -> same",
          vet_read(start, {**start, 62: "n"}, frozenset()).kind == "same")
    v = vet_read(start, {**start, 36: "q"}, frozenset({36}))          # one square changed (hover highlight)
    check("vet: one changed square can never be a move -> same", v.kind == "same" and v.pieces == start, v.reason)
    moved = {6: N, 52: "p", 28: P}                                    # e2e4
    v = vet_read(start, moved, frozenset({12, 28}))
    check("vet: real move, all differences supported -> pass", v.kind == "pass" and v.pieces == moved, v.reason)
    v = vet_read(start, {**moved, 62: "n"}, frozenset({12, 28}))      # real move + phantom on g8
    check("vet: real move + phantom on an unchanged square -> merged without the phantom",
          v.kind == "merged" and v.pieces == moved and v.ignored == (62,), f"{v.kind} {v.ignored}")
    v = vet_read(start, start, frozenset({1, 2, 3}))
    check("vet: identical read -> same", v.kind == "same")
    check("vet: no evidence -> pass untouched", vet_read(start, moved, None).kind == "pass")
    castle_b = {4: "K", 7: "R"}
    castle_a = {6: "K", 5: "R"}
    v = vet_read(castle_b, castle_a, frozenset({4, 5, 6, 7}))
    check("vet: castling (4 squares) passes", v.kind == "pass")

    # occupancy (the "R on the square the piece just left" case seen in the real log)
    tex = np.full((8, 8), 0.8, dtype=np.float32)                      # screen orientation, white at bottom
    def put(file: int, rank: int, val: float) -> None:
        tex[7 - rank, file] = val
    base_pm = {}
    sqn = lambda f, r: r * 8 + f                                      # noqa: E731  (file a=0, rank 1=0)
    pieces = [(0, 0, "R"), (7, 0, "R"), (4, 0, "K"), (3, 0, "Q"), (0, 1, "P"), (1, 1, "P"), (2, 1, "P"),
              (5, 1, "P"), (2, 4, "p"), (3, 3, "P"), (4, 7, "k"), (0, 7, "r"), (3, 7, "q")]   # c5 = black pawn, d4 = white pawn
    for f, r, p in pieces:
        base_pm[sqn(f, r)] = p
        put(f, r, 24.0 + (f * 3) % 9)
    scores = occupancy_scores(tex, False)
    c5, d4 = sqn(2, 4), sqn(3, 3)
    check("occupancy_scores: orientation (white bottom) maps rank/file", float(scores[sqn(4, 0)]) > 20 and float(scores[sqn(4, 4)]) < 2)
    tex_b = tex[::-1, ::-1].copy()
    check("occupancy_scores: orientation (black bottom) maps rank/file",
          float(occupancy_scores(tex_b, True)[sqn(4, 0)]) > 20 and float(occupancy_scores(tex_b, True)[sqn(4, 4)]) < 2)
    thr = calibrate_occupancy(scores, base_pm, None)
    check("calibrate_occupancy: separable theme gives a threshold between flat and piece", thr is not None and 1.0 < thr < 20.0, str(thr))
    wood = np.full((8, 8), 12.0, dtype=np.float32)
    for f, r, p in pieces:
        wood[7 - r, f] = 17.0
    check("calibrate_occupancy: inseparable (wood-like) theme -> None, nothing is vetoed",
          calibrate_occupancy(occupancy_scores(wood, False), base_pm, None) is None)
    # black pawn takes c5xd4; the vacated c5 carries the last-move tint (flat) and is read as a rook
    read_pm = dict(base_pm)
    del read_pm[c5]
    read_pm[d4] = "p"
    read_pm[c5] = "R"                                                 # the hallucination
    put(2, 4, 0.9)                                                    # c5 flat (tinted, empty)
    put(3, 3, 26.0)                                                   # d4 now holds a black pawn
    scores2 = occupancy_scores(tex, False)
    changed = frozenset({c5, d4})
    thr2 = calibrate_occupancy(scores2, base_pm, frozenset(range(64)) - changed)
    cleaned, vetoed = veto_flat(base_pm, read_pm, scores2, thr2, changed)
    expect = dict(base_pm)
    del expect[c5]
    expect[d4] = "p"
    check("veto_flat: phantom R on the vacated flat square is removed", vetoed == (c5,) and cleaned == expect, f"{vetoed}")
    cleaned2, vetoed2 = veto_flat(base_pm, expect, scores2, thr2, changed)
    check("veto_flat: a real piece on a textured square is kept", vetoed2 == () and cleaned2 == expect)
    weak = dict(base_pm)
    weak_scores = scores2.copy()
    weak_scores[sqn(0, 1)] = 0.5                                      # baseline piece with a weak score, pixels unchanged
    cleaned3, vetoed3 = veto_flat(base_pm, weak, weak_scores, thr2, frozenset({sqn(6, 0), sqn(6, 1)}))
    check("veto_flat: an unchanged baseline piece is never vetoed", vetoed3 == () and cleaned3 == weak)
    check("veto_flat: no calibration -> untouched", veto_flat(base_pm, read_pm, scores2, None, changed) == (read_pm, ()))
    check("vet then veto: both phantoms (unchanged g8 + flat c5) are gone",
          veto_flat(base_pm, vet_read(base_pm, {**read_pm, sqn(6, 7): "n"}, changed).pieces, scores2, thr2, changed)[0] == expect)

    # mate hold
    mh = MateHold(1.0)
    mh.arm("fakemate", 0.0)
    mh.arm("fakemate", 0.6)
    check("MateHold: not ready before the hold, re-arming does not restart it", not mh.ready("fakemate", 0.9) and mh.ready("fakemate", 1.05))
    check("MateHold: a different position is never ready", not mh.ready("other", 5.0))
    mh.clear()
    check("MateHold: cleared", not mh.armed() and not mh.ready("fakemate", 9.0))

    # the failure chain: one frozen frame, same wrong read every 90 ms, for 5 s
    pacer, counted, t = GapPacer(0.75), 0, 0.0
    while t < 5.0:
        counted += pacer.allow(t)
        t += 0.09
    check("GapPacer: 5 s of re-reads of one frame count <= 7 gaps (was ~55)", counted <= 7, f"counted {counted}")
    first_second = GapPacer(0.75)
    n1 = sum(first_second.allow(i * 0.09) for i in range(11))
    check("GapPacer: history restart (5 gaps + 2 identical) cannot happen inside 1 s", n1 <= 2, f"{n1}")
    pacer.reset()
    check("GapPacer.reset lets the next read through", pacer.allow(100.0))

    # EvalFilter
    f = EvalFilter()
    f.begin(1, 0.0)
    ok = [f.offer(1, 30 + i, None, d, False, 0.05 * (i + 1)) for i, d in enumerate([1, 4, 6, 8, 9])]
    check("EvalFilter: shallow first scores are held back", not any(ok), str(ok))
    check("EvalFilter: first deep score is shown", f.offer(1, 35, None, 12, False, 0.5))
    check("EvalFilter: tiny jitter is ignored", not f.offer(1, 37, None, 13, False, 1.0))
    check("EvalFilter: a shallower partial is ignored", not f.offer(1, 120, None, 9, False, 1.4))
    check("EvalFilter: a real swing passes", f.offer(1, 120, None, 14, False, 2.0))
    check("EvalFilter: rate limit on partials", not f.offer(1, 210, None, 15, False, 2.1))
    check("EvalFilter: final within dead-band keeps the label steady", not f.offer(1, 124, None, 18, True, 2.5))
    check("EvalFilter: final beyond dead-band applies", f.offer(1, 140, None, 18, True, 2.6))
    h = EvalFilter()
    h.begin(1, 0.0)
    h.offer(1, 50, None, 20, True, 0.1)
    h.rebind(2)
    check("EvalFilter: rebind keeps the shown score (same position republished)",
          not h.offer(2, 52, None, 20, True, 0.5))
    check("EvalFilter: new position resets", f.offer(2, 10, None, 3, True, 3.0))
    g = EvalFilter()
    g.begin(5, 0.0)
    check("EvalFilter: a score older than first_after is shown even if shallow", g.offer(5, 20, None, 2, False, 0.9))
    m = EvalFilter()
    m.begin(7, 0.0)
    check("EvalFilter: mate shown from a deep result", m.offer(7, None, 3, 20, False, 0.2))
    check("EvalFilter: same mate announcement is not re-applied", not m.offer(7, None, 3, 22, False, 0.9))
    check("EvalFilter: mate distance change applies", m.offer(7, None, 2, 24, True, 1.4))
    check("EvalFilter: empty score rejected", not EvalFilter().offer(1, None, None, 20, True, 0.0))

    # DelayedFlag
    fl = DelayedFlag(0.35)
    fl.request(0.0)
    check("DelayedFlag: not on before the delay", not fl.poll(0.2) and fl.pending())
    fl.cancel()
    check("DelayedFlag: cancel before the delay -> never on", not fl.poll(1.0) and not fl.pending())
    fl.request(2.0)
    check("DelayedFlag: on after the delay", fl.poll(2.4))
    fl.cancel()
    check("DelayedFlag: cancel clears it", not fl.on)

    # PhantomLog
    pl = PhantomLog(10.0)
    lines = [pl.note("same", "x", t) for t in (0.0, 1.0, 5.0, 11.0)]
    check("PhantomLog: rate-limited", [l is not None for l in lines] == [True, False, False, True])
    return res


if __name__ == "__main__":
    bad = 0
    for name, ok, detail in stability_checks():
        print(("PASS  " if ok else "FAIL  ") + name + (f"   [{detail}]" if (detail and not ok) else ""))
        bad += (not ok)
    print("ALL OK" if not bad else f"{bad} FAILED")
    raise SystemExit(1 if bad else 0)