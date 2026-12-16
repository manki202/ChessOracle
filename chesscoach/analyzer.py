"""chesscoach.analyzer — mechanically split from Chess.py."""

import os
import time
import glob
import threading
import traceback
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import numpy as np
import cv2
import chess
import chess.pgn
import mss
from PyQt5.QtCore import QThread, pyqtSignal

from .constants import (
    EMPTY_PLACEMENT, CLEAR_GRACE, POLL_WATCH, POLL_PENDING, NO_BOARD_RETRY, REFINE_PERIOD,
    SETTLE_SECONDS, SETTLE_NAP, SETTLE_MAX_WAIT, SNAPSHOT_FRESHNESS, FAIL_BACKOFF,
    REDETECT_MIN_GAP, SHOT_POLL, SHOT_SETTLE, SHOT_QUEUE_MAX, SHOT_LAG, SHOT_BACKOFF_STEP,
    SHOT_BACKOFF_MAX, SHOT_BACKOFF_SECS, SHOT_STATS_PERIOD, REPAIR_MAX_DIFF, REPAIR_MIN_MARGIN,
    SETTLE_PIXEL_THR,
    MAIA_EVAL_DEPTH, GAP_RESET_LIMIT, DEBUG_KEEP, GAMES_DIR, DEBUG_DIR
)
from .config import DEFAULTS, cfg, file_log
from .chesslogic import (
    score_cp_white, pov_cp, win_pct, move_accuracy, is_sacrifice, is_book_line, classify_move_ex,
    expected_points, weighted_accuracy, game_phase,
    _STRUCT_BAD, board_from_placement, _status_ok, position_is_legal, find_transition,
    diff_squares, describe_gap, TrackResult, TrackerStore, TurnTracker, identify_opening
)
from .vision import (
    predictor_loaded, get_predictor, BoardGeometry, make_geometry, snap_board_edges, shot_to_bgr,
    bgr_to_pil, settle_pixels, squares_moved, BoardDetector, parse_bbox_candidates,
    estimate_orientation, CursorProbe, GateVerdict, MoveGate, square_texture
)
from .engine import (
    Backoff, Job, AnalysisResult, terminal_cp_white, EngineWorker
)
from .profiles import ProfileLearner
from .stability import (
    changed_squares, vet_read, occupancy_scores, calibrate_occupancy, veto_flat, GapPacer, MateHold,
    PhantomLog
)
from .review import tactical_coach



# ═══════════════════════════════════════════════════════════════════════════════
#  Events / jobs / results passed between threads
# ═══════════════════════════════════════════════════════════════════════════════
@dataclass
class PositionEvent:
    seq:            int
    board:          chess.Board
    placement:      str
    confidence:     float = 1.0
    turn_known:     bool = False
    turn_source:    str = "unknown"
    my_color:       bool = chess.WHITE
    black_bottom:   bool = False
    detected_bb:    Optional[bool] = None
    orient_conf:    float = 0.0
    orient_source:  str = "default"
    move:           Optional[chess.Move] = None
    moves_sequence: List[chess.Move] = field(default_factory=list)
    prev_placement: Optional[str] = None
    gap:            bool = False
    changed:        bool = True
    reanalysis:     bool = False
    wants_arrows:   bool = False
    wants_eval:     bool = False
    message:        str = ""
    terminal:       bool = False
    terminal_cp:    Optional[float] = None     # White-POV cp when the TRUE position is game over
    san:            str = ""
    result:         str = ""                   # declared / auto-declared result ("1-0" | "0-1" | "1/2-1/2")


@dataclass
class Snapshot:
    """One settled, gate-confirmed board picture (a move was played)."""
    ts:      float                          # monotonic capture time
    bgr:     object                         # full board crop (numpy BGR)
    small:   object = None                  # 32x32 settle frame
    texture: object = None                  # 8x8 square texture (optional)
    verdict: Optional["GateVerdict"] = None


class PollBackoff:
    """Queue overflow = the player is faster than capture can keep up: slow the collector down
    (x1.5 per overflow, up to x3) for SHOT_BACKOFF_SECS, then restore SHOT_POLL."""
    def __init__(self, base: float = SHOT_POLL):
        self.base = float(base)
        self._mult = 1.0
        self._until = 0.0

    def overflow(self, now: float) -> None:
        self._mult = min(SHOT_BACKOFF_MAX, self._mult * SHOT_BACKOFF_STEP) if now < self._until \
            else SHOT_BACKOFF_STEP
        self._until = now + SHOT_BACKOFF_SECS

    def poll(self, now: float) -> float:
        if now >= self._until:
            self._mult = 1.0
        return self.base * self._mult


class EngineHold:
    """While a burst of queued snapshots is replayed no engine job is submitted; when the queue has
    drained (and stayed idle for SHOT_LAG) exactly one release() fires, so only the newest board is analysed."""
    def __init__(self):
        self.dirty = False

    def hold(self) -> None:
        self.dirty = True

    def release(self, pending: bool, idle: float) -> bool:
        if self.dirty and not pending and idle >= SHOT_LAG:
            self.dirty = False
            return True
        return False


class ShotQueue:
    """Thread-safe FIFO of Snapshot objects, one per detected board change."""
    def __init__(self, maxlen: int = SHOT_QUEUE_MAX, lag: float = SHOT_LAG):
        self._dq = deque()
        self._lock = threading.Lock()
        self.maxlen = int(maxlen)
        self.lag = float(lag)
        self.overflowed = 0
        self.last_activity = 0.0                       # monotonic time of the last push / pop
        self.stats = {"queued": 0, "replayed": 0, "skipped": 0, "dropped": 0}

    def note(self, name: str, n: int = 1) -> None:
        with self._lock:
            self.stats[name] = self.stats.get(name, 0) + n

    def push(self, ts: float, bgr, small=None, texture=None, verdict=None) -> bool:
        """Queue a snapshot; returns True when the oldest one had to be dropped to make room."""
        with self._lock:
            dropped = False
            if len(self._dq) >= self.maxlen:
                self._dq.popleft()
                self.overflowed += 1
                self.stats["dropped"] += 1
                dropped = True
            self._dq.append(Snapshot(ts, bgr, small, texture, verdict))
            self.stats["queued"] += 1
            self.last_activity = time.monotonic()
            return dropped

    def pop(self) -> Optional["Snapshot"]:
        with self._lock:
            if not self._dq:
                return None
            self.last_activity = time.monotonic()
            return self._dq.popleft()

    def idle_for(self, now: Optional[float] = None) -> float:
        """Seconds since the queue was last touched (large when never)."""
        now = time.monotonic() if now is None else now
        return now - self.last_activity

    def stats_line(self) -> str:
        with self._lock:
            st = dict(self.stats)
        return (f"queue stats: queued {st['queued']} · replayed {st['replayed']} · "
                f"skipped {st['skipped']} · dropped {st['dropped']}")

    def clear(self):
        with self._lock:
            self._dq.clear()

    def __len__(self):
        with self._lock:
            return len(self._dq)

    def pending(self, now: Optional[float] = None) -> bool:
        """True when the reader should drain the queue: two or more snapshots are waiting,
        or the only one has been waiting longer than `lag` (the live reader is behind)."""
        with self._lock:
            if not self._dq:
                return False
            if len(self._dq) >= 2:
                return True
            now = time.monotonic() if now is None else now
            return now - self._dq[0].ts >= self.lag


class ShotCollector(threading.Thread):
    """Watches the detected board on its own screen grabber and queues one snapshot every time
    the board changes and then holds still (= a move was played). Works while the analyzer is
    busy recognising, so quick moves in fast games are not lost."""
    def __init__(self, owner):
        super().__init__(daemon=True, name="ShotCollector")
        self._owner = owner
        self._halt = False

    def halt(self):
        self._halt = True

    @staticmethod
    def _queue(owner, backoff: "PollBackoff", now: float, bgr, small, verdict) -> bool:
        """Queue one confirmed snapshot; True when the oldest was dropped (and backoff started)."""
        dropped = owner._shots.push(now, bgr, small, None, verdict)
        if dropped:
            backoff.overflow(now)
        try:
            owner.snapshot_queued.emit(len(owner._shots))
        except Exception:
            pass
        return dropped

    @staticmethod
    def _warn(owner, now: float, last: float) -> float:
        if now - last > 4.0:
            owner.log_message.emit(f"[{time.strftime('%H:%M:%S')}] Snapshot queue full — dropped the oldest "
                                   f"(playing faster than the board can be read); capture slowed briefly.")
            file_log("snapshot queue overflow: oldest dropped")
            return now
        return last

    def run(self):
        owner = self._owner
        try:
            factory = owner._frame_source_factory or getattr(mss, "MSS", None) or mss.mss
            with factory() as sct:
                prev = last_q = None
                changed = False
                stable_since = None
                geom_ts = None
                gate = MoveGate(owner._cursor, parent=owner._gate)      # own baseline: last QUEUED snapshot
                backoff = PollBackoff()
                last_warn = 0.0
                while owner.running and not self._halt:
                    geom = owner._geom
                    if geom is None or not cfg["fast_queue"] or time.monotonic() < owner._own_anim_until:
                        prev = None
                        time.sleep(0.05)
                        continue
                    if geom.timestamp != geom_ts:                 # board (re)detected: start fresh
                        geom_ts = geom.timestamp
                        prev = last_q = None
                        changed, stable_since = False, None
                        gate.reset()
                    x, y, w, h = geom.physical
                    try:
                        bgr = shot_to_bgr(sct.grab({"left": x, "top": y, "width": w, "height": h}))
                    except Exception:
                        time.sleep(0.1)
                        continue
                    now = time.monotonic()
                    small = settle_pixels(bgr)
                    gated = bool(cfg["move_gate"])
                    if gated and not gate.has_baseline():
                        gate.set_baseline(small, bgr)
                    if prev is not None:
                        if squares_moved(prev, small) > 0:
                            changed, stable_since = True, None
                        elif changed:
                            if stable_since is None:
                                stable_since = now
                            if now - stable_since >= SHOT_SETTLE:
                                if last_q is not None and squares_moved(last_q, small) == 0:
                                    changed, stable_since = False, None      # back to the last queued picture
                                elif not gated:
                                    changed, stable_since = False, None
                                    if self._queue(owner, backoff, now, bgr, small, None):
                                        last_warn = self._warn(owner, now, last_warn)
                                    last_q = small
                                else:
                                    # cursor + piece checks: queue only a CONFIRMED move (a piece in hand
                                    # or a highlight is not one). A doubtful change is re-checked every
                                    # poll and let through after GATE_MAX_HOLD, so nothing is ever lost.
                                    gv = gate.check(small, bgr, geom.physical, now)
                                    if gv.go:
                                        changed, stable_since = False, None
                                        if self._queue(owner, backoff, now, bgr, small, gv):
                                            last_warn = self._warn(owner, now, last_warn)
                                        last_q = small
                                        gate.set_baseline(small, bgr)
                    prev = small
                    time.sleep(backoff.poll(time.monotonic()))
        except Exception as exc:
            owner.log_message.emit(f"Snapshot queue stopped: {exc}")


def _piece_diff(a: dict, b: dict) -> int:
    return sum(1 for sq in (a.keys() | b.keys()) if a.get(sq) != b.get(sq))


def replay_snapshots(q: "ShotQueue", placement_of, tracker: "TurnTracker",
                     last_placement: Optional[str] = None, last_ts: float = 0.0) -> List["TrackResult"]:
    """Drain `q` oldest-first. Each snapshot is turned into a placement by `placement_of(snapshot)` and fed
    to `tracker.update()` exactly once, in order. Snapshots older than the last accepted one or with an
    unchanged placement are skipped. (The analyzer applies the same rules inside _cycle_queued; this is the
    headless form used by --selftest.)"""
    out: List[TrackResult] = []
    while True:
        snap = q.pop()
        if snap is None:
            return out
        if snap.ts <= last_ts:
            q.note("skipped")
            continue
        placement = placement_of(snap)
        if placement == last_placement:
            q.note("skipped")
            continue
        q.note("replayed")
        out.append(tracker.update(placement))
        last_placement, last_ts = placement, snap.ts


def repair_noisy_read(read: "chess.Board", baseline: Optional["chess.Board"]) -> Optional[str]:
    """An arrow / highlight drawn on the page can make the vision model see extra pieces, so the
    read is illegal. Look for the legal position nearest to the read among the confirmed baseline
    (or the standard start when there is none) and everything up to two plies after it.
    Returns that position's placement only if it is close (<= REPAIR_MAX_DIFF squares) and clearly
    closer than the runner-up; otherwise None."""
    try:
        if baseline is None:
            roots = [chess.Board()]
        else:
            first = baseline.copy(stack=False)
            other = baseline.copy(stack=False)
            other.turn = not baseline.turn                       # the turn may not be proven
            other.ep_square = None
            roots = [first, other]
        seen = {}
        frontier = []
        for r in roots:
            key = r.board_fen()
            if key not in seen:
                seen[key] = r.piece_map()
                frontier.append(r)
        for _ply in range(2):
            nxt = []
            for b in frontier:
                for mv in list(b.legal_moves):
                    c = b.copy(stack=False)
                    c.push(mv)
                    key = c.board_fen()
                    if key not in seen:
                        seen[key] = c.piece_map()
                        nxt.append(c)
            frontier = nxt
        rm = read.piece_map()
        ranked = sorted((_piece_diff(rm, pm), key) for key, pm in seen.items())
        best_d, best_key = ranked[0]
        if best_d > REPAIR_MAX_DIFF:
            return None
        if len(ranked) > 1 and ranked[1][0] - best_d < REPAIR_MIN_MARGIN:
            return None
        return best_key
    except Exception:
        return None


class AnalyzerThread(QThread):
    phase_changed      = pyqtSignal(str)
    geometry_ready     = pyqtSignal(object)      # BoardGeometry
    startup_frame      = pyqtSignal(object)      # first detected board crop, for one-time intro
    no_board           = pyqtSignal(str)
    scan_started       = pyqtSignal()            # a capture->recognise cycle is being performed
    frame_scanned      = pyqtSignal(bool)
    position_read      = pyqtSignal(object)      # {"fen","confidence"} for the Check-Position viewer
    position_confirmed = pyqtSignal(object)      # PositionEvent
    toast              = pyqtSignal(str)         # short notice for the panel toast
    snapshot_queued    = pyqtSignal(int)         # queue length after a snapshot was queued
    queue_drained      = pyqtSignal()            # burst over: the newest position is about to be analysed
    clear_requested    = pyqtSignal(str)
    read_rejected      = pyqtSignal(str)
    log_message        = pyqtSignal(str)
    debug_updated      = pyqtSignal(object)
    scan_state         = pyqtSignal(str)         # -> ScanOverlay.set_state (queued onto the GUI thread)
    hover_motion       = pyqtSignal(bool, object) # -> HoverBlurOverlay.set_motion (GUI thread)

    def __init__(self, region_logical, dpr, worker: EngineWorker, depth=DEFAULTS["depth"],
                 frame_source_factory=None, predictor_override=None, recorder=None):
        super().__init__()
        self.dpr = float(dpr)
        rx, ry, rw, rh = region_logical
        self._region_phys = (int(round(rx * dpr)), int(round(ry * dpr)),
                             int(round(rw * dpr)), int(round(rh * dpr)))
        self.worker  = worker
        self.depth   = int(depth)
        self.running = True
        self._frame_source_factory = frame_source_factory
        self._predictor_override = predictor_override
        self._recorder = recorder
        self._rec_frame_idx = 0
        self._last_gate_info = (True, False, "none")
        self._cur_rec_ctx: Optional[dict] = None
        self._profile_learner = ProfileLearner()
        self._profile_settle_seconds: Optional[float] = None
        self._last_settle_elapsed: Optional[float] = None

        self._geom: Optional[BoardGeometry] = None
        self._base_score: Optional[float] = None
        self._geom_fail = 0
        self._redetect = False
        self._last_detect_t = 0.0
        self._last_refine_t = time.monotonic()
        self._bbox_checked = False
        self._bbox_seeds: List[Tuple[int, int, int]] = []
        self._noboard_reported = False
        self._startup_frame_sent = False

        self.tracker = TurnTracker()
        self._cur_tr: Optional[TrackResult] = None
        self._orient_score = 0.0
        self._orient_n = 0
        self._orient_conf = 0.0
        self._pending_turn: Optional[bool] = None
        self._pending_release = False                 # "My turn" pressed again -> back to automatic
        self._manual_fen: Optional[str] = None        # placement the user declared "my move" for
        self._last_known_my_color: Optional[bool] = None   # colour backed by override / image
        self._last_good_turn: Optional[bool] = None        # last side to move that was proven
        self._stored: Optional[TrackerStore] = None        # persisted baseline (consumed once)

        self._candidate = None
        self._cand_reads = 0
        self._last_valid_fen = None
        self._bad_since = None
        self._cleared = False
        self._low_conf = 0
        self._replan = False
        self._seq = 0
        self._last_conf = 0.0
        self._last_read_emitted = None
        self._rec_backoff = Backoff()
        self._detect_ms = 0.0
        self._detect_method = "-"

        self._settle_prev: Optional[np.ndarray] = None
        self._settle_since: Optional[float] = None     # monotonic time the current stable run started
        self._settle_pending = False                   # a change was seen; we are waiting for it to settle
        self._orient_override_logged = False
        self._theme_toast_done = False
        self._pending_fen: Optional[str] = None
        self._last_perf_skip = 0.0
        self._read_size_logged = False
        self._fail_small: Optional[np.ndarray] = None  # last frame that could not be read (no re-scan of it)
        self._fail_t = -1e9
        self._quiet_read = False                       # doubtful/forced read: no scan sweep, no orange
        self._same_reads = 0                           # consecutive reads that only confirmed the old position
        self.scan_over = None                          # ScanOverlay, wired by bind_scan_overlay()
        self._moving_since: Optional[float] = None     # board has been changing since (monotonic)
        self._own_anim_until = 0.0                     # our own sweep is on screen until (only matters if captured)
        self._last_unsettled_log = 0.0
        self._qc_bad = False                           # quick_check failing -> persistent red
        self._read_small: Optional[np.ndarray] = None  # 32x32 of the last ACCEPTED frame
        self._vet_ref = None            # 32x32 settle frame of the frame the CURRENT baseline was accepted on
        self._ref_bb = None             # board orientation at that moment
        self._vet_off = False           # Ctrl+R: skip the pixel check for this read
        self._accept_n = 0              # incremented whenever _confirm accepts a (non-held) position
        self._gap_pacer = GapPacer(0.75)
        self._phantom = PhantomLog(10.0)
        self._mate_hold = MateHold(1.0)
        self._explain_memo = {}
        self._snapshot_bgr: Optional[np.ndarray] = None
        self._snapshot_fen: Optional[str] = None
        self._snapshot_conf: float = 0.0
        self._snapshot_t0: float = 0.0
        self._snapshot_placement: Optional[str] = None
        self._snapshot_geom_ts: Optional[float] = None
        self.hover_over = None
        self._clock_bottom_active: Optional[bool] = None
        self._clock_poll_last = 0.0
        self._clock_votes = []
        self._cursor = CursorProbe()                   # global pointer / button state (Windows)
        self._gate = MoveGate(self._cursor)            # cursor + piece checks in front of the recogniser
        self._last_gate_log = 0.0
        self._shots = ShotQueue()                      # fast-play snapshots (one per detected move)
        self._collector: Optional[ShotCollector] = None
        self._last_shot_ts = 0.0                       # capture time of the last accepted frame
        self._deferred_jobs = None                     # engine jobs held while the queue drains
        self._pending_result: Optional[str] = None     # "1-0" | "0-1" | "1/2-1/2" | "" (clear) requested by the user
        self._force_read = False                       # Ctrl+R: bypass the settle gate for one read
        self._reset_request = False                    # Ctrl+Shift+R: reset the tracker and re-baseline
        self._gap_seen: Optional[str] = None           # placement of a gap that would restart history (needs 2 identical)
        self._gap_diag_fen: Optional[str] = None
        self._hold = EngineHold()                      # burst: engine jobs held, newest board analysed once
        self._save_dirty = False                       # tracker baseline not persisted yet (burst)
        self._last_stats_log = time.monotonic()
        self._last_queue_log = 0.0
        self._repair_memo: Dict[tuple, Optional[str]] = {}
        self._last_repair_log = 0.0

    # ── control from the UI thread ────────────────────────────────────────────
    def stop(self):
        self.running = False

    def set_recorder(self, recorder) -> None:
        self._recorder = recorder

    def reload_site_profile(self) -> None:
        self._profile_learner.reset_session()
        self._profile_settle_seconds = None
        self._gate.use_pieces = True
        self._gate.hold_seconds = None

    def _emit_rec(self, status: str, reason: str = "", **extra) -> None:
        ctx, self._cur_rec_ctx = self._cur_rec_ctx, None
        if ctx is None or self._recorder is None or not self._recorder.active:
            return
        ctx["status"] = status
        if reason:
            ctx["reason"] = reason
        ctx.update(extra)
        self._recorder.record_event(ctx)

    def bind_scan_overlay(self, overlay) -> None:
        """Colour of the scanner is driven from here. The overlay lives on the GUI thread, so
        states travel through a signal (Qt widgets / timers must not be touched from run())."""
        self.scan_over = overlay
        if overlay is not None:
            self.scan_state.connect(overlay.set_state)

    def bind_hover_overlay(self, overlay):
        """Forward motion state to the hover overlay on the GUI thread."""
        self.hover_over = overlay
        if overlay is not None:
            self.hover_motion.connect(overlay.set_motion)

    def _set_scan_state(self, state: str):
        if self.scan_over is not None:
            self.scan_state.emit(state)

    def set_depth(self, depth):
        depth = int(depth)
        if depth != self.depth:
            self.depth = depth
            self._replan = True

    def refresh(self):
        """A setting changed (side, flip, ...): re-plan the CURRENT position. No re-scan."""
        self._replan = True

    def set_turn(self, color: bool):
        """User declares the side to move for the current position (applied on this thread)."""
        self._pending_turn = bool(color)
        self._pending_release = False
        self._replan = True

    def release_turn(self):
        """Drop the manual "My turn" override and go back to automatic turn handling."""
        self._pending_release = True
        self._pending_turn = None
        self._replan = True

    def request_redetect(self):
        self._redetect = True

    def declare_result(self, result: str):
        """User declares the result of the current position ("" clears the declaration)."""
        self._pending_result = str(result)
        self._replan = True

    def request_reread(self):
        self._force_read = True

    def request_replan(self):
        self._replan = True

    def request_set_fen(self, fen: str):
        """User supplies the position: used as the next baseline (a unique legal move from the current one is
        still recognised as a move)."""
        self._pending_fen = str(fen)
        self._replan = True

    def _apply_pending_fen(self):
        fen, self._pending_fen = self._pending_fen, None
        if fen is None:
            return
        try:
            b = chess.Board(fen)
        except Exception:
            self.toast.emit("Invalid FEN")
            return
        placement = b.board_fen()
        tk = self.tracker
        mv = find_transition(tk.board, placement) if tk.board is not None and tk.turn_known else None
        if mv is not None:
            tr = tk.update(placement)
        else:
            nb = b.copy(stack=False)
            tk.board, tk.turn_known, tk.source, tk.gap_count = nb, True, "manual", 0
            tk.result, tk.result_fen = "", ""
            tr = TrackResult(nb.copy(stack=False), None, None, False, True, True, "manual")
        self._last_valid_fen, self._cur_tr, self._gap_seen = placement, tr, None
        self._vet_ref = None
        self._ref_bb = None
        self._mate_hold.clear()
        self._explain_memo.clear()
        self._manual_fen = None
        self._save_tracker()
        self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] [OVERRIDE] position set from FEN ({tr.source}).")
        self.toast.emit("Position set")
        self._publish(tr, reanalysis=False)

    def request_tracker_reset(self):
        self._reset_request = True
        self._replan = True

    def _apply_pending_result(self):
        if self._reset_request:
            self._reset_request = False
            self.tracker.reset()
            self._cur_tr = None
            self._last_valid_fen = None
            self._read_small = None
            self._vet_ref = None
            self._ref_bb = None
            self._gap_pacer.reset()
            self._mate_hold.clear()
            self._explain_memo.clear()
            self._manual_fen = None
            self._gap_seen = None
            self._gate.reset()
            self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] [OVERRIDE] tracker reset — re-baselining from the image.")
            self.toast.emit("Tracker reset")
            return
        if self._pending_result is None:
            return
        res, self._pending_result = self._pending_result, None
        if not res:
            if self.tracker.clear_override():
                self._save_tracker()
                self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] [OVERRIDE] result cleared.")
                self.toast.emit("Result cleared")
            return
        ok, msg = self.tracker.declare_terminal(res)
        if not ok:
            self.toast.emit(msg)
            self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] {msg}")
            return
        self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] [OVERRIDE] result declared {res}"
                              + (f" — {msg}" if msg else ""))
        self.toast.emit(f"Result {res}" + (" (no rule makes it drawn)" if msg else ""))
        self._save_tracker()
        self._cur_tr = TrackResult(self.tracker.board.copy(stack=False), None, None, False, False,
                                   False, "result")

    def _nap(self, seconds):
        end = time.time() + seconds
        while self.running and time.time() < end:
            self.msleep(30)

    def _dlog(self, text):
        if cfg["debug"]:
            self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] [debug] {text}")

    # ── bad-read bookkeeping (report once) ────────────────────────────────────
    def _reset_candidate(self):
        self._candidate, self._cand_reads = None, 0

    def _note_bad(self, log_text, ui_text):
        self._reset_candidate()
        self._snapshot_bgr = None
        self._snapshot_fen = None
        self._snapshot_placement = None
        self._snapshot_geom_ts = None
        now = time.monotonic()
        if self._bad_since is None:
            self._bad_since = now
        if not self._cleared and now - self._bad_since >= CLEAR_GRACE:
            self._cleared = True
            self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] {log_text}")
            self.clear_requested.emit(ui_text)
            self._last_valid_fen = None
            self._vet_ref = None
            self._ref_bb = None
            self._mate_hold.clear()

    def _note_good(self):
        self._bad_since = None
        self._cleared = False
        self._rec_backoff.ok()

    def _recog_failure(self, log_text, ui_text) -> float:
        self.frame_scanned.emit(False)
        self._set_scan_state("failed")
        self._settle_pending = True                  # capture / predict error: retry after a settle window
        _first, delay = self._rec_backoff.fail()
        self._note_bad(log_text, ui_text)            # logs/reports once after the grace period
        return delay

    # ── orientation ───────────────────────────────────────────────────────────
    def _update_orientation(self, est):
        bb, conf = est
        if bb is None:
            return
        v = (1.0 if bb else -1.0) * conf
        self._orient_score = v if self._orient_n == 0 else 0.6 * self._orient_score + 0.4 * v
        self._orient_n += 1
        self._orient_conf = abs(self._orient_score)

    def _detected_bb(self) -> Optional[bool]:
        fo = cfg["force_orientation"]
        if fo in ("white_bottom", "black_bottom"):          # user pinned the orientation: no image opinion
            if not self._orient_override_logged:
                self._orient_override_logged = True
                self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] [OVERRIDE] orientation forced to {fo}")
            return fo == "black_bottom"
        if self._orient_n == 0 or abs(self._orient_score) < 0.25:
            return None
        return self._orient_score > 0

    def _effective_bb(self) -> bool:
        det = self._detected_bb()
        return bool(det if det is not None else False)

    # ── board detection / geometry ────────────────────────────────────────────
    def _probe_bbox(self, predictor, bgr):
        """Once: does chessvision expose a board box?  (assumption check, see header)."""
        self._bbox_checked = True
        try:
            pred = predictor.predict(bgr_to_pil(bgr))
            h, w = bgr.shape[:2]
            seeds = parse_bbox_candidates(pred, w, h) + parse_bbox_candidates(predictor, w, h)
            self._bbox_seeds = seeds
            self.log_message.emit("chessvision exposes a board box; using it as a seed."
                                  if seeds else
                                  "chessvision exposes no board box; using OpenCV grid detection.")
        except Exception as exc:
            self.log_message.emit(f"chessvision bbox probe failed: {exc}")

    def _detect_board(self, sct, predictor) -> bool:
        t0 = time.perf_counter()
        rx, ry, rw, rh = self._region_phys
        try:
            bgr = shot_to_bgr(sct.grab({"left": rx, "top": ry, "width": rw, "height": rh}))
        except Exception as exc:
            _f, delay = self._rec_backoff.fail()
            if self._rec_backoff.count == 1:
                self.log_message.emit(f"Capture failed: {exc}")
            self._nap(delay)
            return False
        t_cap = time.perf_counter()

        hint = None
        if self._geom is not None:
            px, py, ps, _ = self._geom.physical
            hint = (px - rx, py - ry, ps)
        if not self._bbox_checked and self._geom is None:
            self._probe_bbox(predictor, bgr)
        seeds = self._bbox_seeds if self._geom is None else ()
        res = BoardDetector.detect(bgr, hint, seeds)
        t_det = time.perf_counter()
        self._last_detect_t = time.monotonic()
        self._last_refine_t = self._last_detect_t
        self._redetect = False
        self._detect_ms = (t_det - t_cap) * 1000.0
        self._dlog(f"capture {(t_cap - t0) * 1000:.0f} ms, detect {self._detect_ms:.0f} ms "
                   f"-> {'none' if res is None else res.method}")

        if res is None:
            self._geom = None
            self._vet_ref = None
            self._ref_bb = None
            self._snapshot_bgr = None
            self._snapshot_fen = None
            self._snapshot_placement = None
            self._snapshot_geom_ts = None
            self._set_scan_state("nobard")           # stays red until a board is found again
            if not self._noboard_reported:
                self._noboard_reported = True
                self.log_message.emit("No board found in selection.")
            self.no_board.emit("No board found in selection")
            self._nap(NO_BOARD_RETRY)
            return False

        self._noboard_reported = False
        self._set_scan_state("idle")
        self._detect_method = res.method
        box = snap_board_edges(bgr, (res.x, res.y, res.s))
        if box != (res.x, res.y, res.s):
            self._dlog(f"board edges snapped {(res.x, res.y, res.s)} -> {box}")
        geom = make_geometry(self._region_phys, box, self.dpr, res.method, res.score)
        if self._geom is not None and geom.close_to(self._geom):
            # Do NOT adopt the drifted rect. Reuse the prior logical and physical rect exactly.
            old = self._geom
            geom = BoardGeometry(old.logical, old.physical, old.square_logical,
                                 old.square_physical, old.dpr, old.method, time.time(), old.score)
            self._geom = geom
            return True
        self._snapshot_bgr = None
        self._snapshot_fen = None
        self._snapshot_placement = None
        self._snapshot_geom_ts = None
        self._vet_ref = None
        self._ref_bb = None
        self._geom = geom
        self._base_score = None
        self._geom_fail = 0
        self._gate.reset()
        self._gate.use_pieces = True
        self._gate.hold_seconds = None
        self._profile_learner.reset_session()
        self._profile_settle_seconds = None
        self._shots.clear()
        self.geometry_ready.emit(geom)
        if self._recorder is not None and self._recorder.active:
            self._recorder.write_meta(geom)
        if not self._startup_frame_sent:
            bx, by, bs = box
            intro = np.ascontiguousarray(bgr[by:by + bs, bx:bx + bs])
            if intro.size:
                self._startup_frame_sent = True
                self.startup_frame.emit(intro)
        self.log_message.emit(
            f"[{time.strftime('%H:%M:%S')}] Board {geom.method}: logical={geom.logical} "
            f"physical={geom.physical} square={geom.square_logical:.1f}px dpr={geom.dpr:g}")
        return True

    # ── main loop ─────────────────────────────────────────────────────────────
    def run(self):
        try:
            if self._predictor_override is not None:
                predictor = self._predictor_override
            else:
                if not predictor_loaded():
                    self.phase_changed.emit("loading")
                predictor = get_predictor()
        except Exception as exc:
            self.log_message.emit(f"chessvision failed to load: {exc}")
            self.read_rejected.emit("chessvision failed to load (see log).")
            self.phase_changed.emit("error")
            return
        self._stored = TrackerStore.load()
        self.phase_changed.emit("scanning")
        mss_factory = self._frame_source_factory or getattr(mss, "MSS", None) or mss.mss
        try:
            with mss_factory() as sct:
                self._collector = ShotCollector(self)
                self._collector.start()
                while self.running:
                    if self._geom is None or self._redetect:
                        if not self._detect_board(sct, predictor):
                            continue
                    self._poll_clock_regions(sct)
                    self._apply_pending_turn()
                    self._apply_pending_result()
                    self._apply_pending_fen()
                    self._flush_deferred()
                    if self._replan and self._cur_tr is not None and not (
                            cfg["fast_queue"] and self._shots.pending()):
                        self._replan = False
                        self._publish(self._cur_tr, reanalysis=True)
                    delay = self._cycle(sct, predictor)
                    self._nap(delay)
        except Exception as exc:
            self.log_message.emit(f"Analyzer failed: {exc}\n{traceback.format_exc(limit=3)}")
        finally:
            if self._collector is not None:
                self._collector.halt()
            self.worker.submit([])

    def _clock_region_physical(self, rect):
        if not rect: return None
        if isinstance(rect, str):
            try: rect=tuple(int(v) for v in rect.split(","))
            except Exception: return None
        x,y,w,h=rect; dpr=self.dpr
        return (int(round(x*dpr)),int(round(y*dpr)),int(round(w*dpr)),int(round(h*dpr)))

    def _poll_clock_regions(self, sct):
        top=self._clock_region_physical(cfg["clock_top"]); bottom=self._clock_region_physical(cfg["clock_bottom"])
        if not top or not bottom: return
        now=time.monotonic()
        if now-self._clock_poll_last<0.12: return
        self._clock_poll_last=now
        try:
            def white_ratio(rect):
                shot=np.asarray(sct.grab({"left":rect[0],"top":rect[1],"width":rect[2],"height":rect[3]}))[:,:,:3]
                # MSS gives BGRA; brightness and low chroma isolate the white active-clock background.
                mx=shot.max(axis=2); mn=shot.min(axis=2)
                return float(np.mean((mx>215)&((mx-mn)<38)))
            rt,rb=white_ratio(top),white_ratio(bottom)
            active=None
            if rt>0.45 and rt>rb+0.18: active=False # top clock is opponent: not our turn
            elif rb>0.45 and rb>rt+0.18: active=True # bottom clock is ours
            self._clock_votes.append(active); self._clock_votes=self._clock_votes[-5:]
            known=[v for v in self._clock_votes if v is not None]
            if len(known)>=3 and known[-3:]==[known[-1]]*3:
                if self._clock_bottom_active!=known[-1]:
                    self._clock_bottom_active=known[-1]
                    cfg["clock_turn"]=bool(known[-1])
                    self.log_message.emit(f"Clock confirms {'YOUR' if known[-1] else 'OPPONENT'} turn (top {rt:.0%}, bottom {rb:.0%}).")
        except Exception as exc:
            file_log(f"Clock poll failed: {exc}")

    def _apply_pending_turn(self):
        """Apply the user's "My turn" declaration to the tracker (on this thread only)."""
        if self._pending_release:
            self._pending_release = False
            self._manual_fen = None
            if self._cur_tr is not None and self.tracker.source == "manual":
                self.tracker.source = "history"
                self._cur_tr = TrackResult(self._cur_tr.board, self._cur_tr.prev_board, None,
                                           False, False, self._cur_tr.turn_known, "history")
            return
        if self._pending_turn is None:
            return
        color, self._pending_turn = self._pending_turn, None
        if self._cur_tr is None or not self.tracker.set_turn(color):
            return
        self._manual_fen = self.tracker.board.board_fen()   # override holds until the position changes
        self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] Side to move set manually: "
                              f"{'White' if color == chess.WHITE else 'Black'}.")
        self._save_tracker()
        b = self.tracker.board
        self._cur_tr = TrackResult(b.copy(stack=False), self._cur_tr.prev_board, None,
                                   False, False, True, "manual")

    def _explained_by_one_move(self, placement: str) -> bool:
        """True when `placement` is exactly one legal move away from the confirmed position."""
        b = self.tracker.board
        if b is None:
            return False
        try:
            if self.tracker.turn_known:
                return find_transition(b, placement) is not None
            hits = 0
            for c in (chess.WHITE, chess.BLACK):
                t = b.copy(stack=False)
                t.turn = c
                t.ep_square = None
                hits += find_transition(t, placement) is not None
            return hits == 1
        except Exception:
            return False

    def _can_redetect(self) -> bool:
        return time.monotonic() - self._last_detect_t >= REDETECT_MIN_GAP

    def _flush_deferred(self):
        """During a burst no engine job runs. Once the queue is empty and idle, the newest position is
        re-published (arrows + eval + engine jobs) exactly once, and the tracker baseline is persisted."""
        pending = self._shots.pending()
        if self._hold.release(pending, self._shots.idle_for()):
            self._deferred_jobs = None
            self._replan = True                          # next loop: _publish(newest, reanalysis) -> one Job set
            self.queue_drained.emit()
        if self._save_dirty and not pending:
            self._save_dirty = False
            self._save_tracker()
        if cfg["debug"]:
            now = time.monotonic()
            if now - self._last_stats_log >= SHOT_STATS_PERIOD:
                self._last_stats_log = now
                if any(self._shots.stats.values()):
                    self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] {self._shots.stats_line()}")

    def _cycle(self, sct, predictor) -> float:
        if cfg["fast_queue"] and self._shots.pending():      # lagging behind a fast game: catch up in order
            d = self._cycle_queued(sct, predictor)
            if d is not None:
                return d
        geom = self._geom
        T0 = time.perf_counter()
        x, y, w, h = geom.physical
        try:
            bgr = shot_to_bgr(sct.grab({"left": x, "top": y, "width": w, "height": h}))
        except Exception as exc:
            return self._recog_failure(f"Capture failed: {exc}", "Could not capture the screen.")
        T1 = time.perf_counter()
        t_cap = time.monotonic()
        if cfg["fast_queue"] and self._shots.pending():      # snapshots queued meanwhile are older: read those first
            return 0.0

        # still exactly the board?  (moved / resized / covered)
        ok, gscore = BoardDetector.quick_check(bgr, self._base_score)
        if self._base_score is None and ok:
            self._base_score = gscore
        if not ok:
            self._geom_fail += 1
            self._qc_bad = True
            self._set_scan_state("nobard")           # board moved away / covered: red until it is back
            if self._geom_fail >= 2 and self._can_redetect():
                self._redetect = True
                return 0.0
        else:
            self._geom_fail = 0
            if self._qc_bad:
                self._qc_bad = False
                self._set_scan_state("idle")
            prof = self._profile_learner.on_board_frame(bgr, self._gate)
            if prof is not None:
                self._profile_settle_seconds = prof.settle_seconds
                self.log_message.emit(
                    f"[{time.strftime('%H:%M:%S')}] [CALIB] applied profile '{prof.name}' "
                    f"(pieces={prof.use_pieces}, settle={prof.settle_seconds:.3f}s)")
                self.toast.emit(f"Calibration loaded: {prof.name}")
        T2 = time.perf_counter()

        # ── settle gate: only recognise once the board has stopped changing ──────
        # (a failed quick_check keeps its red state: the gate does not overwrite it)
        def gate_state(state):
            if ok:
                self._set_scan_state(state)

        now = time.monotonic()
        if now < self._own_anim_until:               # our own sweep is in the capture: don't judge it
            return SETTLE_NAP
        small = settle_pixels(bgr)
        moved = squares_moved(self._settle_prev, small)
        self._settle_prev = small
        if self.hover_over is not None:
            self.hover_motion.emit(moved > 0, bgr if moved > 0 else None)
        force = False
        user_force = self._force_read                # Ctrl+R: one read right now, no settle / gate / cache
        if user_force:
            self._force_read = False
            self._vet_off = True
            force = True
            self._moving_since = self._settle_since = None
            self._settle_pending = False
            self._snapshot_t0 = -1e9                 # do not reuse the validated snapshot
            self._candidate = None
        if moved > 0 and not user_force:             # something is still moving on the board
            if self._moving_since is None:
                self._moving_since = now
            if now - self._moving_since < SETTLE_MAX_WAIT * min(4, 1 + self._same_reads):
                self._settle_since = None
                self._settle_pending = True
                gate_state("idle")                   # blue: nothing to do, board is in motion
                return SETTLE_NAP
            # never settles (ambient animation, or our own overlay visible to the capture)
            force = True
            self._moving_since = None
            self._settle_pending = False
            self._settle_since = None
            if now - self._last_unsettled_log > 30.0:
                self._last_unsettled_log = now
                self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] Board did not settle "
                                      f"({moved} squares still changing) - reading anyway.")
        else:
            self._moving_since = None
        if not force:
            if self._settle_pending:
                if self._settle_since is None:
                    self._settle_since = now
                settle_sec = (self._profile_settle_seconds if self._profile_settle_seconds is not None
                              else SETTLE_SECONDS)
                if now - self._settle_since < settle_sec:
                    return SETTLE_NAP                # (orange is reserved for a real recognition)
                # stable long enough - fall through to recognition
                self._last_settle_elapsed = now - self._settle_since
                self._settle_pending = False
                self._settle_since = None
            elif self._candidate is None and self.tracker.gap_count == 0:
                self._maybe_declare_mate(now)
                return POLL_WATCH                    # nothing changed, nothing pending
            # else: a debounce run / held gap is still being confirmed -> keep reading the
            # (unchanged) board, otherwise cfg["debounce"] > 1 could never be reached.

        # settled, but pixel-identical to the frame we already accepted: nothing to read
        if (not user_force and cfg["perf_skip_identical"] and self._candidate is None
                and self.tracker.gap_count == 0
                and self._last_valid_fen is not None and self._read_small is not None
                and squares_moved(self._read_small, small) == 0):
            if cfg["debug"] and now - self._last_perf_skip > 5.0:
                self._last_perf_skip = now
                self._dlog("[PERF] recognition skipped (identical frame)")
            gate_state("idle")
            self._maybe_declare_mate(now)
            return POLL_WATCH

        # ── movement gate: the board changed and settled - but is it a COMPLETED piece move? ──
        # (cursor check, piece-hover check, "something left a square and arrived on another").
        # Nothing is recognised, no FEN is made and the engine is not touched until it is.
        self._quiet_read = bool(force) and not user_force
        self._last_gate_info = (True, bool(force), "forced" if force else "bypass")
        if (cfg["move_gate"] and not force and self._candidate is None and self.tracker.gap_count == 0
                and self._gate.has_baseline()):
            gv = self._gate.check(small, bgr, geom.physical, now)
            self._last_gate_info = (bool(gv.go), bool(gv.forced), str(gv.reason))
            if not gv.go:
                self._settle_pending = True          # keep watching; re-check after a fresh settle window
                self._settle_since = None
                gate_state("idle")
                if cfg["debug"] and now - self._last_gate_log > 2.0:
                    self._last_gate_log = now
                    self._dlog(f"gate HOLD: {gv.reason}")
                return SETTLE_NAP
            if gv.forced:
                self._quiet_read = True
                self._dlog(f"gate forced through: {gv.reason}")

        return self._recognise_and_confirm(sct, predictor, bgr, small, gscore, T0, T1, T2, t_cap)

    def _cycle_queued(self, sct, predictor) -> Optional[float]:
        """Read the oldest queued snapshot (already settled by the collector) through the same
        recognise -> validate -> track -> publish path as a live frame."""
        self._vet_off = False
        shot = self._shots.pop()
        if shot is None:
            return None
        ts, bgr = shot.ts, shot.bgr
        if ts <= self._last_shot_ts:
            self._shots.note("skipped")
            return 0.0                                      # older than a frame we already accepted
        small = shot.small if shot.small is not None else settle_pixels(bgr)
        if self._read_small is not None and squares_moved(self._read_small, small) == 0:
            self._shots.note("skipped")
            return 0.0                                      # same picture as the accepted frame
        self._shots.note("replayed")
        if shot.verdict is not None:
            self._last_gate_info = (bool(shot.verdict.go), bool(shot.verdict.forced), str(shot.verdict.reason))
        else:
            self._last_gate_info = (True, False, "queued")
        n = len(self._shots)
        now = time.monotonic()
        if n >= 1 and now - self._last_queue_log > 4.0:
            self._last_queue_log = now
            self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] Fast play: {n + 1} board snapshots "
                                  f"queued — reading them in order.")
        t = time.perf_counter()
        delay = self._recognise_and_confirm(sct, predictor, bgr, small, float(self._base_score or 0.0),
                                            t, t, t, ts, queued=True)
        return 0.0 if self._shots.pending() else delay

    def _read_image(self, bgr: np.ndarray) -> np.ndarray:
        """Recognition works on a smaller copy of the crop (512..720 px); capture and detection stay full size."""
        if not cfg["perf_downscale"] or self._geom is None:
            return bgr
        h, w = bgr.shape[:2]
        side = min(h, w)
        target = min(720, max(512, int(self._geom.square_physical * 4)))
        if side <= target * 1.15:
            return bgr
        f = target / float(side)
        out = cv2.resize(bgr, (max(1, int(w * f)), max(1, int(h * f))), interpolation=cv2.INTER_AREA)
        if not self._read_size_logged:
            self._read_size_logged = True
            self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] [PERF] reading boards at {out.shape[1]}x{out.shape[0]} "
                                  f"(capture {w}x{h}).")
        return out

    def _repair_noisy_read(self, rb, placement) -> Optional[str]:
        base = self.tracker.board
        key = (placement, base.board_fen() if base is not None else "")
        if key in self._repair_memo:
            fixed = self._repair_memo[key]
        else:
            fixed = repair_noisy_read(rb, base)
            if len(self._repair_memo) > 32:
                self._repair_memo.clear()
            self._repair_memo[key] = fixed
        now = time.monotonic()
        if fixed is not None and now - self._last_repair_log > 5.0:
            self._last_repair_log = now
            self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] Read was illegal (an arrow or highlight "
                                  f"on the board?) — matched the nearest legal position instead.")
        return fixed

    def _explains_cached(self, placement: str) -> bool:
        key = (self.tracker.board.board_fen() if self.tracker.board is not None else "", placement,
               self.tracker.turn_known)
        hit = self._explain_memo.get(key)
        if hit is None:
            if len(self._explain_memo) > 64:
                self._explain_memo.clear()
            hit = self._explain_memo[key] = self.tracker.explains(placement)
        return hit

    def _vet_placement(self, placement: str, small, bgr) -> str:
        """Check unexplained reads for pixel-supported changes and piece-like texture."""
        tk = self.tracker
        if (not cfg["phantom_guard"] or self._vet_off or self._last_valid_fen is None
                or tk.board is None or tk.result or self._explains_cached(placement)):
            return placement
        base_pm = board_from_placement(self._last_valid_fen).piece_map()
        pm = board_from_placement(placement).piece_map()
        bb = self._effective_bb()
        changed = None
        if self._vet_ref is not None and bb is not None and bb == self._ref_bb:
            changed = changed_squares(self._vet_ref, small, bool(bb), SETTLE_PIXEL_THR)
        kinds, squares = [], []
        vetted = vet_read(base_pm, pm, changed)
        if vetted.kind != "pass":
            pm, kinds, squares = vetted.pieces, kinds + [vetted.kind], squares + list(vetted.ignored)
        if bb is not None:
            scores = occupancy_scores(square_texture(bgr), bool(bb))
            trusted = None if changed is None else frozenset(range(64)) - changed
            threshold = calibrate_occupancy(scores, base_pm, trusted)
            pm2, vetoed = veto_flat(base_pm, pm, scores, threshold, changed)
            if vetoed:
                pm, kinds, squares = pm2, kinds + ["flat"], squares + list(vetoed)
        if not kinds:
            return placement
        board = chess.Board(None)
        board.set_piece_map(pm)
        cleaned = board.board_fen()
        if cleaned != self._last_valid_fen and not self._explains_cached(cleaned):
            return placement
        names = ", ".join(chess.square_name(sq) for sq in sorted(set(squares))[:6])
        line = self._phantom.note(kinds[0], f"{'+'.join(kinds)} ({names})", time.monotonic())
        if line:
            self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] {line}")
        return cleaned

    def _maybe_declare_mate(self, now: float) -> None:
        tk = self.tracker
        if (not cfg["auto_declare_mate"] or tk.board is None or tk.result or not tk.turn_known
                or not self._mate_hold.armed()):
            return
        if not self._mate_hold.ready(tk.board.board_fen(), now):
            return
        if not tk.board.is_checkmate():
            self._mate_hold.clear()
            return
        result = "1-0" if tk.board.turn == chess.BLACK else "0-1"
        self.declare_result(result)
        self._mate_hold.clear()

    def _recognise_and_confirm(self, sct, predictor, bgr, small, gscore, T0, T1, T2, cap_ts,
                               queued=False) -> float:
        # ── recognition: reuse the validated snapshot while this candidate/geometry is stable ──
        T2r = time.perf_counter()
        now = time.monotonic()
        cache_valid = (
            not queued
            and self._snapshot_fen is not None
            and self._snapshot_placement == self._candidate
            and now - self._snapshot_t0 < SNAPSHOT_FRESHNESS
            and self._geom is not None
            and self._geom.timestamp == self._snapshot_geom_ts
        )
        if cache_valid:
            fen, conf = self._snapshot_fen, self._snapshot_conf
            self._dlog(f"snapshot hit ({now - self._snapshot_t0:.1f}s old)")
        else:
            if (not queued and self._fail_small is not None and now - self._fail_t < FAIL_BACKOFF
                    and squares_moved(self._fail_small, small) == 0):
                return POLL_PENDING                  # same unreadable picture: do not scan it again
            if not self._quiet_read or queued:
                self.scan_started.emit()
                self._set_scan_state("scanning")
            if self._recorder is not None and self._recorder.active:
                self._rec_frame_idx += 1
                self._recorder.record_frame(self._rec_frame_idx, bgr)
                self._cur_rec_ctx = {
                    "kind": "frame",
                    "frame_idx": self._rec_frame_idx,
                    "gate_go": self._last_gate_info[0],
                    "gate_forced": self._last_gate_info[1],
                    "gate_reason": self._last_gate_info[2],
                    "queued": bool(queued),
                }
            else:
                self._cur_rec_ctx = None
            _t_rec = time.perf_counter()
            try:
                work = self._read_image(bgr)
                try:
                    prediction = predictor.predict(bgr_to_pil(work))
                except Exception:
                    if work is bgr:
                        raise
                    prediction = predictor.predict(bgr_to_pil(bgr))      # downscaled read failed: full size
                fen = prediction.fen
                conf = float(prediction.confidence)
                if self._cur_rec_ctx is not None:
                    self._cur_rec_ctx["fen"] = str(fen)
                    self._cur_rec_ctx["confidence"] = conf
                if cfg["perf_log"]:
                    file_log(f"[PERF] recognition {1000 * (time.perf_counter() - _t_rec):.0f} ms "
                             f"({work.shape[1]}x{work.shape[0]})")
            except Exception as exc:
                self._emit_rec("rejected", reason=f"Recognition failed: {exc}")
                return self._recog_failure(f"Recognition failed: {exc}", "Could not read board.")
            # The FEN itself is stored only after all validation checks below pass.
            self._snapshot_t0 = now
        T3 = time.perf_counter()

        if conf < cfg["min_conf"] / 100.0:
            self._emit_rec("rejected", reason="low_conf")
            self.frame_scanned.emit(False)
            self._set_scan_state("failed")
            self._fail_small, self._fail_t = small, time.monotonic()
            self._settle_pending = True             # keep retrying (feeds the low-conf redetect)
            self._low_conf += 1
            if self._low_conf >= 3 and self._can_redetect():
                self._low_conf = 0
                self._redetect = True               # confidence dropped: maybe the board moved
            self._note_bad(f"Low confidence ({conf:.0%}).", "Low confidence — arrows hidden.")
            return POLL_PENDING
        self._low_conf = 0

        try:
            rb = chess.Board(fen)
        except Exception as exc:
            self._emit_rec("rejected", reason="bad_fen")
            self.frame_scanned.emit(False)
            self._set_scan_state("failed")
            self._fail_small, self._fail_t = small, time.monotonic()
            self._note_bad(f"Rejected (bad FEN): {exc}", "Unreadable position.")
            return POLL_PENDING
        placement = rb.board_fen()
        if placement == EMPTY_PLACEMENT:
            self._emit_rec("rejected", reason="empty_board")
            self.frame_scanned.emit(False)
            self._set_scan_state("failed")
            self._fail_small, self._fail_t = small, time.monotonic()
            self._note_bad("Board is empty.", "Board is empty — arrows hidden.")
            return POLL_PENDING
        repaired = False
        if (int(rb.status()) & ~int(_STRUCT_BAD | chess.STATUS_OPPOSITE_CHECK
                                    | chess.STATUS_IMPOSSIBLE_CHECK
                                    | chess.STATUS_TOO_MANY_CHECKERS)) != 0 \
                or not position_is_legal(board_from_placement(placement)):
            fixed = self._repair_noisy_read(rb, placement)
            if fixed is None:
                self._emit_rec("rejected", reason="illegal_position")
                self.frame_scanned.emit(False)
                self._set_scan_state("failed")
                self._fail_small, self._fail_t = small, time.monotonic()
                self._note_bad(f"Invalid position: {fen}",
                               "Illegal position — is something drawn on the board?")
                return POLL_PENDING
            placement, repaired = fixed, True

        # Cache the accepted predictor read so the next few cycles are free; never cache a
        # rejected FEN or extend freshness just because a cached FEN was reused.
        if not cache_valid and not repaired:
            self._snapshot_bgr = bgr.copy()
            self._snapshot_fen = fen
            self._snapshot_conf = conf
            self._snapshot_placement = placement
            self._snapshot_t0 = time.monotonic()
            self._snapshot_geom_ts = self._geom.timestamp if self._geom is not None else None

        self._fail_small = None
        self.frame_scanned.emit(True)
        self._note_good()
        self._last_conf = conf

        if cfg["debug"]:
            self.debug_updated.emit({
                "conf": conf, "placement": placement,
                "t_capture": (T1 - T0) * 1000, "t_validate": (T2 - T1) * 1000,
                "t_recognise": (T3 - T2r) * 1000, "t_cycle": (T3 - T0) * 1000,
                "detect_method": self._detect_method, "detect_ms": self._detect_ms,
                "grid_score": gscore, "scan_time": time.strftime("%H:%M:%S"),
            })
            self._dlog(f"scan capture {(T1 - T0) * 1000:.0f} ms, validate {(T2 - T1) * 1000:.0f} ms, "
                       f"recognise {(T3 - T2r) * 1000:.0f} ms, conf {conf:.0%}")

        placement = self._vet_placement(placement, small, bgr)
        if placement == self._last_valid_fen:
            self._emit_rec("unchanged", placement=placement)
            self._reset_candidate()
            self.tracker.gap_count = 0              # the read is back on the baseline: gaps not consecutive
            self._set_scan_state("idle")            # nothing new: back to blue
            self._read_small = small
            self._vet_ref = small
            self._ref_bb = self._effective_bb()
            self._gap_pacer.reset()
            self._gate.resolve_forced(False)        # the doubtful change was only cosmetic: gate was right
            self._same_reads += 1
            self._gate.set_baseline(small, bgr)
            self._last_shot_ts = max(self._last_shot_ts, cap_ts)
            if time.monotonic() - self._last_refine_t > REFINE_PERIOD and self._can_redetect():
                self._redetect = True               # periodic "did the board move?" check
            return POLL_WATCH

        if placement == self._candidate:
            self._cand_reads += 1
        else:
            self._candidate, self._cand_reads = placement, 1
        need = int(cfg["debounce"])
        if need > 1 and self._explained_by_one_move(placement):
            need = 1                                  # one legal move from the confirmed position: no waiting
        if self._cand_reads < need:
            self._emit_rec("debounce", placement=placement)
            return POLL_PENDING                       # waiting for a move to be confirmed

        self._reset_candidate()
        self._read_small = small
        self._same_reads = 0
        self._gate.set_baseline(small, bgr)
        self._last_shot_ts = max(self._last_shot_ts, cap_ts)
        n0 = self._accept_n
        self._confirm(sct, placement, conf, bgr)
        if self._accept_n != n0:
            self._vet_ref = small
            self._ref_bb = self._effective_bb()
        if self.tracker.gap_count == 0:
            self._set_scan_state("confirmed")       # position accepted: green success pop
        return POLL_WATCH

    # ── confirmed position ────────────────────────────────────────────────────
    def _try_restore(self, placement: str):
        """First confirmed placement equals the persisted one -> take its turn (source "persisted")."""
        st, self._stored = self._stored, None
        if (st is not None and self.tracker.board is None and st.placement == placement and st.result
                and st.turn is None):
            b = board_from_placement(placement)
            self.tracker.board, self.tracker.turn_known, self.tracker.source = b, False, "result"
            self.tracker.result, self.tracker.result_fen = st.result, placement
            self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] [OVERRIDE] result {st.result} restored "
                                  f"from the previous session.")
            return
        if st is None or self.tracker.board is not None or st.placement != placement \
                or st.turn is None:
            return
        b = board_from_placement(placement, st.turn)
        if not _status_ok(b):
            return
        self.tracker.board, self.tracker.turn_known, self.tracker.source = b, True, "persisted"
        self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] Turn restored from the previous "
                              f"session ({'White' if st.turn == chess.WHITE else 'Black'} to move).")

    def _save_tracker(self):
        b = self.tracker.board
        if b is None:
            return
        try:
            TrackerStore(b.board_fen(), b.turn if self.tracker.turn_known else None,
                         self.tracker.source, b.ply(), time.time(),
                         self.tracker.result if self.tracker.result_fen == b.board_fen() else "").save()
        except Exception as exc:
            self._dlog(f"tracker save failed: {exc}")

    # ── confirmed position ────────────────────────────────────────────────────
    def _confirm(self, sct, placement, conf, bgr):
        self._try_restore(placement)
        tk = self.tracker
        if (self._mate_hold.armed() and tk.board is not None
                and placement != tk.board.board_fen()):
            self._mate_hold.clear()
        if tk.result and placement != tk.result_fen:           # the board moved on (new game / takeback)
            tk.clear_override()
            self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] [OVERRIDE] result cleared — the position changed.")
        repaired, prev_gap = False, tk.gap_count
        if tk.board is not None and not tk.result and not tk.explains(placement):
            # 1) repair BEFORE the gap counter moves: nearest legal position (baseline / next plies)
            fixed = self._repair_noisy_read(board_from_placement(placement), placement)
            if fixed is not None and fixed != placement and tk.explains(fixed):
                self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] [GAP] repaired read: "
                                      + "; ".join(diff_squares(fixed, placement)[:4]))
                placement, repaired = fixed, True
            else:
                # 2) diagnosis (once per distinct read): which squares differ, nearest legal moves
                gap_now = time.monotonic()
                if cfg["phantom_guard"] and not self._gap_pacer.allow(gap_now):
                    message = self._phantom.note("paced", "unexplained read paced", gap_now)
                    if message:
                        self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] {message}")
                    return
                if placement != self._gap_diag_fen:
                    self._gap_diag_fen = placement
                    for line in describe_gap(tk.board, placement):
                        self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] {line}")
                # 3) a read that would RESTART history must be seen twice in a row, identical
                if tk.gap_count >= GAP_RESET_LIMIT - 1 and placement != self._gap_seen:
                    self._gap_seen = placement
                    self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] [GAP] waiting for the same read "
                                          f"twice before restarting history.")
                    self._emit_rec("gap_wait", placement=placement)
                    return
        tr = self.tracker.update(placement)
        if repaired:
            tk.gap_count = max(0, prev_gap - 1)                 # one jittery frame must not accumulate
        if not tr.gap:
            self._gap_seen = None
            self._gap_pacer.reset()
        if self._gate.forced_pending and self._gate.resolve_forced(tr.move is not None and not tr.gap):
            self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] Move gate: the piece check kept doubting real "
                                  f"moves on this board theme - using the cursor checks only.")
            if not self._theme_toast_done:
                self._theme_toast_done = True
                self.toast.emit("Theme detected — piece check off, cursor checks remain.")
        if not tr.gap and tr.move is not None:
            created_prof = self._profile_learner.on_confirmed_move(bgr, self._last_settle_elapsed, self._gate)
            if created_prof is not None:
                self._profile_settle_seconds = created_prof.settle_seconds
                self.log_message.emit(
                    f"[{time.strftime('%H:%M:%S')}] [CALIB] saved profile '{created_prof.name}' "
                    f"(pieces={created_prof.use_pieces}, settle={created_prof.settle_seconds:.3f}s)")
                self.toast.emit(f"Calibration saved: {created_prof.name}")
        if (cfg["auto_declare_mate"] and not tr.gap and tr.turn_known and not self.tracker.result
                and tr.board.is_checkmate()):
            if cfg["phantom_guard"]:
                if not repaired:
                    self._mate_hold.arm(tr.board.board_fen(), time.monotonic())
            else:
                res = "1-0" if tr.board.turn == chess.BLACK else "0-1"
                ok, _m = self.tracker.declare_terminal(res)
                if ok:
                    self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] [MATE] auto-declared {res}")
                    self.toast.emit(f"Checkmate — {res}")
        held = tr.gap and self.tracker.gap_count > 0   # unexplained read: last good baseline kept
        if not held:
            self._last_valid_fen = placement            # (a held gap is re-read until it settles)
            self._accept_n += 1
            self._cur_tr = tr
        if tr.gap or not (cfg["fast_queue"] and self._shots.pending()):
            self._save_tracker()                        # (during a burst: once, when the queue has drained)
        else:
            self._save_dirty = True
        read_board = board_from_placement(placement) if held else tr.board
        _t_or = time.perf_counter()
        self._update_orientation(estimate_orientation(bgr, read_board))
        if cfg["perf_log"]:
            file_log(f"[PERF] orientation {1000 * (time.perf_counter() - _t_or):.1f} ms")
        if placement != self._last_read_emitted:
            self._last_read_emitted = placement
            self.position_read.emit({"fen": read_board.fen(), "confidence": conf})
        if tr.gap:
            if held:
                self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] Read not explained by one legal "
                                      f"move ({self.tracker.gap_count}/{GAP_RESET_LIMIT}) — "
                                      f"keeping the last position.")
                self._emit_rec("gap_held", placement=placement, tracker_gap=True, gap_count=self.tracker.gap_count)
                return
            self.log_message.emit(f"[{time.strftime('%H:%M:%S')}] Position changed by more than "
                                  f"one legal move — history restarted.")
        self._publish(tr, reanalysis=not tr.changed)
        if tr.changed and cfg["debug"] and cfg["debug_frames"]:
            self._save_debug_frames(sct, bgr, tr.board)

    def _publish(self, tr: TrackResult, reanalysis: bool):
        """Decide what to show, build the event, submit the (at most two) engine jobs."""
        self._seq += 1
        board = tr.board
        override = cfg["side"]
        bb = self._effective_bb()
        det = self._detected_bb()
        if override == "white":
            my_color = chess.WHITE
        elif override == "black":
            my_color = chess.BLACK
        else:
            my_color = chess.BLACK if bb else chess.WHITE
        # Flip is a player-color toggle only; it does not change board orientation.
        if cfg["flip"]:
            my_color = not my_color
        if override != "auto" or det is not None:
            self._last_known_my_color = my_color       # a colour backed by an actual opinion
        manual = False
        if self._manual_fen is not None:
            if board.board_fen() == self._manual_fen:
                manual = True
            else:
                self._manual_fen = None                 # a move happened: automatic handling resumes
        clock_bottom = None if manual else self._clock_bottom_active
        if override == "auto" and clock_bottom is not None:
            clock_turn_color = my_color if clock_bottom else (not my_color)
            if clock_turn_color != board.turn:
                board = board.copy(stack=False); board.turn = clock_turn_color; board.ep_square = None
            source = "clock"
        if tr.turn_known:
            self._last_good_turn = board.turn

        arrow_board: Optional[chess.Board] = None
        message, source = "", tr.source
        if manual:
            # "My turn" beats clock / orientation / opponent-move handling for this position
            arrow_board = board.copy(stack=False)
            arrow_board.turn = my_color
            arrow_board.ep_square = None
            source = "manual"
        elif override != "auto":
            arrow_board = board.copy(stack=False)
            if arrow_board.turn != my_color:
                arrow_board.turn = my_color
                arrow_board.ep_square = None
            source = "override"
        elif clock_bottom is not None:
            arrow_board = board.copy(stack=False)
            arrow_board.turn = my_color if clock_bottom else (not my_color)
            arrow_board.ep_square = None
            source = "clock"
        elif tr.turn_known:
            if board.turn == my_color or cfg["show_opponent"]:
                arrow_board = board.copy(stack=False)
            else:
                message = "Opponent to move — no arrows."
        else:
            # turn not proven: never give up on one failed frame -> sticky fallback chain
            forced: Optional[bool] = None
            if self._orient_n > 0:                      # a) image orientation opinion exists
                forced, source = my_color, "orientation"
            elif self._last_known_my_color is not None:  # b) last colour we were sure about
                forced, source = self._last_known_my_color, "sticky"
            elif self._last_good_turn is not None:       #    ... or the last proven side to move
                forced, source = self._last_good_turn, "sticky"
            if forced is not None:
                arrow_board = board.copy(stack=False)
                if arrow_board.turn != forced:
                    arrow_board.turn = forced
                    arrow_board.ep_square = None
            else:                                       # c) nothing to lean on
                message = "Turn unclear — press My turn, or wait for a move."

        terminal = False
        if arrow_board is not None:
            if not _status_ok(arrow_board):
                who = "White" if arrow_board.turn == chess.WHITE else "Black"
                self.read_rejected.emit(f"Illegal with {who} to move.")
                message, arrow_board = f"Illegal with {who} to move.", None
            elif arrow_board.is_game_over():
                terminal, message, arrow_board = True, "Game over in this position.", None

        declared = self.tracker.result if (self.tracker.result
                                           and board.board_fen() == self.tracker.result_fen) else ""
        if declared:
            terminal, arrow_board = True, None
            message = f"Result: {declared}"
        true_terminal_cp = terminal_cp_white(board) if tr.turn_known else None
        if declared:
            true_terminal_cp = 1000.0 if declared == "1-0" else (-1000.0 if declared == "0-1" else 0.0)
        jobs: List[Job] = []
        depth, mpv = self.depth, int(cfg["multipv"])
        if arrow_board is not None:
            jobs.append(Job(self._seq, arrow_board, "arrows", depth, mpv, arrow_board.epd()))
            if cfg["engine_mode"] == "maia":
                jobs.append(Job(self._seq, arrow_board.copy(stack=False), "maia_eval",
                                MAIA_EVAL_DEPTH, 1, arrow_board.epd()))
        burst = bool(cfg["fast_queue"] and self._shots.pending())
        if burst:                                        # intermediate ply of a fast game: no engine work
            arrow_board, jobs, message = None, [], "Fast play — catching up…"
            self._hold.hold()
        wants_eval = bool(cfg["log_game"]) and tr.turn_known and true_terminal_cp is None and not burst
        bar_eval = bool(cfg["show_eval_bar"]) and tr.turn_known and true_terminal_cp is None
        if not burst and (wants_eval or bar_eval) and (arrow_board is None or arrow_board.epd() != board.epd()):
            jobs.append(Job(self._seq, board.copy(stack=False), "eval", depth, mpv, board.epd()))

        san = ""
        if tr.move is not None and tr.prev_board is not None:
            try:
                san = tr.prev_board.san(tr.move)
            except Exception:
                san = tr.move.uci()
        ev = PositionEvent(
            seq=self._seq, board=board.copy(stack=False), placement=board.board_fen(),
            confidence=self._last_conf, turn_known=tr.turn_known, turn_source=source,
            my_color=my_color, black_bottom=bb, detected_bb=det, orient_conf=self._orient_conf,
            orient_source=("image" if det is not None else "default"),
            move=tr.move, moves_sequence=list(tr.moves_sequence),
            prev_placement=(tr.prev_board.board_fen() if tr.prev_board else None),
            gap=tr.gap, changed=tr.changed, reanalysis=reanalysis,
            wants_arrows=arrow_board is not None, wants_eval=wants_eval,
            message=message, terminal=terminal, terminal_cp=true_terminal_cp, san=san, result=declared)
        self._emit_rec(
            "published",
            tracker_move=(tr.move.uci() if tr.move is not None else ""),
            tracker_gap=bool(tr.gap),
            tracker_source=str(tr.source),
            published={
                "seq": int(ev.seq),
                "placement": str(ev.placement),
                "turn_known": bool(ev.turn_known),
                "turn_source": str(ev.turn_source),
                "move": ev.move.uci() if ev.move is not None else "",
                "gap": bool(ev.gap),
                "changed": bool(ev.changed),
                "wants_arrows": bool(ev.wants_arrows),
                "result": str(ev.result),
            },
        )
        self.position_confirmed.emit(ev)             # UI first, then the engine jobs
        self._deferred_jobs = None
        if not burst:
            self._hold.dirty = False                 # this event carries the engine jobs: nothing left to release
        self.worker.submit(jobs)                     # (burst: empty list = cancel the stale analysis, no new job)

    # ── debug frames ──────────────────────────────────────────────────────────
    def _save_debug_frames(self, sct, bgr, board):
        try:
            os.makedirs(DEBUG_DIR, exist_ok=True)
            stamp = time.strftime("%Y%m%d-%H%M%S") + f"_{int((time.time() % 1) * 1000):03d}"
            rx, ry, rw, rh = self._region_phys
            region = shot_to_bgr(sct.grab({"left": rx, "top": ry, "width": rw, "height": rh}))
            ann = bgr.copy()
            hh, ww = ann.shape[:2]
            for i in range(9):
                cv2.line(ann, (int(i * ww / 8), 0), (int(i * ww / 8), hh), (255, 200, 0), 1)
                cv2.line(ann, (0, int(i * hh / 8)), (ww, int(i * hh / 8)), (255, 200, 0), 1)
            flipped = self._effective_bb()
            for sq in chess.SQUARES:
                f, r = chess.square_file(sq), chess.square_rank(sq)
                col, row = (7 - f, r) if flipped else (f, 7 - r)
                cv2.putText(ann, chess.square_name(sq), (int(col * ww / 8) + 3, int(row * hh / 8) + 12),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 255), 1)
            cv2.putText(ann, board.fen(), (4, hh - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
            cv2.imwrite(os.path.join(DEBUG_DIR, f"{stamp}_region.png"), region)
            cv2.imwrite(os.path.join(DEBUG_DIR, f"{stamp}_board.png"), bgr)
            cv2.imwrite(os.path.join(DEBUG_DIR, f"{stamp}_annot.png"), ann)
            stamps = sorted({os.path.basename(p).split("_")[0] + "_" + os.path.basename(p).split("_")[1]
                             for p in glob.glob(os.path.join(DEBUG_DIR, "*_board.png"))})
            for old in stamps[:-DEBUG_KEEP]:
                for kind in ("region", "board", "annot"):
                    try:
                        os.remove(os.path.join(DEBUG_DIR, f"{old}_{kind}.png"))
                    except OSError:
                        pass
            self._dlog(f"saved debug frames {stamp}")
        except Exception as exc:
            self._dlog(f"debug frame save failed: {exc}")


# ═══════════════════════════════════════════════════════════════════════════════
#  Game log + accuracy
# ═══════════════════════════════════════════════════════════════════════════════
@dataclass
class LoggedMove:
    ply:        int
    color:      bool
    san:        str
    uci:        str
    key_before: str
    key_after:  str
    cp_before:  Optional[float] = None      # White POV
    cp_after:   Optional[float] = None
    acc:        Optional[float] = None
    label:      str = ""
    ep_before:  Optional[float] = None
    ep_after:   Optional[float] = None
    ep_loss:    Optional[float] = None
    tactical_tags: List[str] = field(default_factory=list)
    coach_text: str = ""
    key_moment: bool = False
    phase:      str = ""


@dataclass
class Segment:
    start_fen:  str
    board:      chess.Board
    moves:      List[LoggedMove] = field(default_factory=list)
    gap_before: bool = False


class GameLogger:
    """
    Starts from the CURRENT position, appends one entry per confirmed change that is
    exactly one legal move, marks gaps (never counted for accuracy) by starting a new
    PGN segment.  Evals come from the single per-position analysis.
    """
    def __init__(self):
        self.active = False
        self.armed = False
        self.segments: List[Segment] = []
        self.gaps = 0
        self.evals: Dict[str, float] = {}       # epd -> cp (White POV)
        self.best: Dict[str, str] = {}          # epd -> engine best move (uci)
        self.result = ""                         # declared result, written to the PGN [Result] tag
        self.line_cp: Dict[str, Dict[str, float]] = {}   # epd -> {first move uci: cp (White POV)}, best line first
        self.pv_by_key: Dict[str, List[chess.Move]] = {} # epd -> best principal variation
        self.edepth: Dict[str, int] = {}        # epd -> depth of the stored evaluation
        self.my_color = chess.WHITE
        self.last_saved_moves = -1

    def start(self):
        self.active, self.armed = True, True
        self.result = ""
        self.segments, self.gaps = [], 0
        self.last_saved_moves = -1

    def stop(self):
        self.active = self.armed = False

    @property
    def move_count(self) -> int:
        return sum(len(s.moves) for s in self.segments)

    def _begin(self, board: chess.Board, gap: bool):
        b = board.copy(stack=False)
        self.segments.append(Segment(b.fen(), b, [], gap))

    def opening_name(self) -> str:
        if not self.segments:
            return ""
        seg = self.segments[0]
        if seg.start_fen != chess.STARTING_FEN:
            return ""
        moves = [m.uci for m in seg.moves]
        return identify_opening(moves, standard_start=True)

    def on_position(self, ev: PositionEvent) -> List[str]:
        msgs: List[str] = []
        if not self.active:
            return msgs
        self.my_color = ev.my_color
        if ev.terminal_cp is not None:
            self.evals[ev.board.epd()] = ev.terminal_cp
        if self.armed:
            if not ev.turn_known:
                return msgs
            self._begin(ev.board, False)
            self.armed = False
            msgs.append("Game log started from the current position.")
            return msgs
        if not self.segments:
            self.armed = True
            return msgs
        seg = self.segments[-1]
        if ev.placement == seg.board.board_fen():
            return msgs
        seq: List[chess.Move] = []
        if ev.moves_sequence and ev.prev_placement == seg.board.board_fen():
            seq = list(ev.moves_sequence)
        elif ev.move is not None and ev.prev_placement == seg.board.board_fen():
            seq = [ev.move]
        else:
            recovered = find_transition(seg.board, ev.placement)
            seq = [recovered] if recovered is not None else []
        temp = seg.board.copy(stack=False)
        valid = bool(seq)
        for mv in seq:
            if mv not in temp.legal_moves:
                valid = False
                break
            temp.push(mv)
        if valid and temp.board_fen() == ev.placement:
            for mv in seq:
                color = seg.board.turn
                san = seg.board.san(mv)
                kb = seg.board.epd()
                seg.board.push(mv)
                ka = seg.board.epd()
                seg.moves.append(LoggedMove(len(seg.moves) + 1, color, san, mv.uci(), kb, ka))
                if ev.terminal_cp is not None and ev.board.epd() == ka:
                    self.evals[ka] = ev.terminal_cp
            self.recompute()
        else:
            self.gaps += 1
            msgs.append("Game log: position changed by more than one legal move — gap marked.")
            if ev.turn_known:
                self._begin(ev.board, True)
            else:
                self.armed = True
        return msgs

    def on_result(self, res: AnalysisResult):
        if not self.active or not res.lines:
            return
        d = int(res.depth or 0)
        if d < self.edepth.get(res.key, -1):
            return                                   # never replace a deeper evaluation with a shallower one
        self.edepth[res.key] = d
        cp = res.cp_white
        if cp is not None:
            self.evals[res.key] = cp
        if res.lines[0].moves:
            self.best[res.key] = res.lines[0].moves[0].uci()
            self.pv_by_key[res.key] = list(res.lines[0].moves)
        # candidate lines of THIS search: compared with each other they carry no cross-search noise
        lc: Dict[str, float] = {}
        for ln in res.lines:
            c = score_cp_white(ln.score) if ln.score is not None else None
            if ln.moves and c is not None and ln.moves[0].uci() not in lc:
                lc[ln.moves[0].uci()] = c
        if lc:
            self.line_cp[res.key] = lc
        self.recompute()

    def recompute(self):
        for seg in self.segments:
            played: List[str] = []
            std = seg.start_fen == chess.STARTING_FEN
            previous: Optional[LoggedMove] = None
            for m in seg.moves:
                played.append(m.uci)
                lc = self.line_cp.get(m.key_before)
                in_lines = lc is not None and m.uci in lc
                if in_lines:                         # same search for "best" and "played": no noise
                    vals = list(lc.values())
                    m.cp_before, m.cp_after = vals[0], lc[m.uci]
                else:
                    m.cp_before = self.evals.get(m.key_before)
                    m.cp_after = self.evals.get(m.key_after)
                book = std and is_book_line(played)
                if m.cp_before is None or m.cp_after is None:
                    m.acc, m.label = None, ("book" if book else "")
                    continue
                b = chess.Board()
                b.set_epd(m.key_before)
                m.phase = game_phase(b, m.ply)
                ep_before = expected_points(pov_cp(m.cp_before, m.color))
                ep_after = expected_points(pov_cp(m.cp_after, m.color))
                wb = ep_before * 100.0
                wa = ep_after * 100.0
                ep_loss = max(0.0, ep_before - ep_after)
                loss = ep_loss * 100.0
                m.ep_before, m.ep_after, m.ep_loss = ep_before, ep_after, ep_loss
                m.acc = move_accuracy(ep_before, ep_after)
                m.key_moment = abs(ep_after - ep_before) >= 0.15
                best_uci = self.best.get(m.key_before)
                is_best = best_uci == m.uci or (in_lines and loss <= 0.4)
                sac, gap = False, None
                if in_lines and is_best:
                    vals = [win_pct(pov_cp(v, m.color)) for v in lc.values()]
                    if len(vals) >= 2:
                        gap = vals[0] - vals[1] if lc and next(iter(lc)) == m.uci else None
                    if loss <= 1.0:
                        try:
                            sac = is_sacrifice(b, chess.Move.from_uci(m.uci))
                        except Exception:
                            sac = False
                forced = b.legal_moves.count() == 1
                missed_opportunity = False
                if previous is not None and previous.color != m.color:
                    prev_chance = expected_points(pov_cp(previous.cp_after or 0.0, m.color))
                    missed_opportunity = (
                        previous.label in ("mistake", "blunder")
                        and (prev_chance >= 0.75)
                        and ep_after < 0.55
                    )
                m.label = classify_move_ex(
                    loss, is_best, sacrifice=sac, wb=wb, wa=wa, gap=gap,
                    book=(book and len(played) <= 12), forced=forced,
                    miss=missed_opportunity, ep_loss=ep_loss)
                try:
                    after = b.copy(stack=False)
                    after.push(chess.Move.from_uci(m.uci))
                    m.tactical_tags, m.coach_text = tactical_coach(
                        b, after, chess.Move.from_uci(m.uci),
                        self.pv_by_key.get(m.key_before, []))
                except Exception:
                    m.tactical_tags, m.coach_text = [], ""
                previous = m

    def accuracy_counts(self) -> Tuple[int, int]:
        """Counts of evaluated moves (you, opponent), excluding missing evaluations."""
        you = opp = 0
        for seg in self.segments:
            for m in seg.moves:
                if m.acc is not None:
                    if m.color == self.my_color:
                        you += 1
                    else:
                        opp += 1
        return you, opp


    def accuracy(self) -> Tuple[Optional[float], Optional[float]]:
        """-> (you, opponent), using volatility-weighted accuracy."""
        by = {chess.WHITE: [], chess.BLACK: []}
        for seg in self.segments:
            for m in seg.moves:
                if m.acc is not None:
                    by[m.color].append(m.acc)
        return weighted_accuracy(by[self.my_color]), weighted_accuracy(by[not self.my_color])

    def accuracy_by_phase(self) -> Dict[str, Tuple[Optional[float], Optional[float]]]:
        """-> opening/middlegame/endgame accuracy for (you, opponent)."""
        result: Dict[str, Tuple[Optional[float], Optional[float]]] = {}
        for phase in ("opening", "middlegame", "endgame"):
            by = {chess.WHITE: [], chess.BLACK: []}
            for seg in self.segments:
                for m in seg.moves:
                    if m.phase == phase and m.acc is not None:
                        by[m.color].append(m.acc)
            result[phase] = (
                weighted_accuracy(by[self.my_color]),
                weighted_accuracy(by[not self.my_color]),
            )
        return result

    def last_label(self) -> str:
        for seg in reversed(self.segments):
            for m in reversed(seg.moves):
                if m.label:
                    return m.label
        return ""

    def to_pgn(self) -> str:
        out = []
        now = datetime.now()
        for seg in self.segments:
            if not seg.moves:
                continue
            start = chess.Board(seg.start_fen)
            game = chess.pgn.Game()
            game.setup(start)
            game.headers["Event"]  = "ChessOracle game"
            game.headers["Site"]   = "ChessOracle"
            game.headers["Date"]   = now.strftime("%Y.%m.%d")
            game.headers["Round"]  = "-"
            game.headers["White"]  = "?"
            game.headers["Black"]  = "?"
            game.headers["Result"] = self.result or "*"
            opening = identify_opening([m.uci for m in seg.moves],
                                     standard_start=(seg.start_fen == chess.STARTING_FEN))
            if opening:
                game.headers["Opening"] = opening
            game.headers["SetUp"]  = "1"
            game.headers["FEN"]    = seg.start_fen
            if seg.gap_before:
                game.comment = "Continues after a gap (position changed by more than one move)."
            node = game
            for m in seg.moves:
                node = node.add_variation(chess.Move.from_uci(m.uci))
                bits = [m.uci]
                if m.cp_after is not None:
                    bits.append(f"eval {m.cp_after / 100:+.2f}")
                if m.label:
                    bits.append(m.label)
                if getattr(m, "coach_text", ""):
                    bits.append(m.coach_text)
                node.comment = " ".join(bits)
            out.append(game.accept(chess.pgn.StringExporter(headers=True, variations=True,
                                                            comments=True)))
        return "\n\n".join(out) + ("\n" if out else "")

    def write_pgn(self) -> Optional[str]:
        text = self.to_pgn()
        if not text:
            return None
        os.makedirs(GAMES_DIR, exist_ok=True)
        path = os.path.join(GAMES_DIR, datetime.now().strftime("%Y%m%d-%H%M%S") + ".pgn")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        self.last_saved_moves = self.move_count
        return path

