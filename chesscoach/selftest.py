"""chesscoach.selftest — mechanically split from Chess.py."""

import os
import io
import time
import math
import tempfile
import threading
import zipfile
from types import SimpleNamespace
from typing import Tuple
import numpy as np
import cv2
import chess
import chess.engine
import chess.pgn
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QImage

from .constants import (
    SHOT_POLL, SHOT_QUEUE_MAX, SHOT_LAG, SHOT_BACKOFF_MAX, SHOT_BACKOFF_SECS, GAP_RESET_LIMIT,
    EVAL_BAR_WIDTH, EVAL_BAR_GAP, ARROW_TIP_GAP, ENGINE_TIERS, SF_DOWNLOAD_DIR
)
from .config import cfg, EngineSpec, EngineRegistry
from .chesslogic import (
    win_pct, eval_bar_fraction, move_accuracy, find_transition, describe_gap, TrackerStore,
    TurnTracker, hanging_piece_squares, immediate_capture_squares, opening_leave_status,
    expected_points, weighted_accuracy, game_phase, classify_move_ex
)
from .vision import (
    make_geometry, rect_for_overlay, snap_board_edges, settle_pixels, BoardDetector,
    estimate_orientation, MoveGate, get_predictor
)
from .engine import tier_limits, Job, analysis_cache_key, EngineWorker
from .analyzer import (
    PositionEvent, PollBackoff, EngineHold, ShotQueue, replay_snapshots, AnalyzerThread, GameLogger
)
from .session import (
    SessionRecorder, ReplayFrameSource, replay_session, export_diagnostics_bundle,
    save_game_state, restore_game_state
)
from .widgets import EvalBar, material_anim_state, MaterialBar
from .overlays import arrow_geometry, eval_bar_rect
from .training import TrainingStats
from .tablebase import TablebaseProbe
from .review import critical_moments, annotated_pgn
from .stability import EvalFilter, stability_checks



# ═══════════════════════════════════════════════════════════════════════════════
#  Cheap self-checks   (python Chess.py --selftest)
# ═══════════════════════════════════════════════════════════════════════════════
def _synthetic_board(size=640, margin=47, black_bottom=False) -> Tuple[np.ndarray, Tuple[int, int, int]]:
    """Light/dark squares + a few pieces, surrounded by a busy background and coordinate text."""
    canvas = np.full((size + 2 * margin + 31, size + 2 * margin + 17, 3), (38, 36, 34), np.uint8)
    cv2.putText(canvas, "a b c d e f g h", (margin, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
    sq = size // 8
    side = sq * 8
    x0, y0 = margin, margin + 5
    light, dark = (181, 217, 240), (99, 136, 181)        # BGR
    for r in range(8):
        for c in range(8):
            col = light if (r + c) % 2 == 0 else dark
            cv2.rectangle(canvas, (x0 + c * sq, y0 + r * sq), (x0 + (c + 1) * sq - 1, y0 + (r + 1) * sq - 1),
                          col, -1)
    start = chess.Board()
    for sqi in chess.SQUARES:
        pc = start.piece_at(sqi)
        if not pc:
            continue
        f, rk = chess.square_file(sqi), chess.square_rank(sqi)
        col, row = (7 - f, rk) if black_bottom else (f, 7 - rk)
        cx, cy = x0 + col * sq + sq // 2, y0 + row * sq + sq // 2
        fill = (245, 245, 245) if pc.color == chess.WHITE else (35, 35, 35)
        edge = (30, 30, 30) if pc.color == chess.WHITE else (220, 220, 220)
        cv2.circle(canvas, (cx, cy), int(sq * 0.30), fill, -1)
        cv2.circle(canvas, (cx, cy), int(sq * 0.30), edge, 2)
    return canvas, (x0, y0, side)


def run_self_checks() -> int:
    ok = True

    def check(name, cond):
        nonlocal ok
        print(("PASS  " if cond else "FAIL  ") + name)
        ok = ok and bool(cond)

    for stability_name, stability_ok, _detail in stability_checks():
        check(stability_name, stability_ok)

    try:
        prediction = get_predictor().predict(np.zeros((512, 512, 3), dtype=np.uint8))
        vision_ok = bool(prediction.fen) and len(prediction.squares) == 64
    except Exception as exc:
        vision_ok = False
        vision_error = f" ({type(exc).__name__}: {exc})"
    else:
        vision_error = ""
    check(f"vision model initializes and predicts a board{vision_error}", vision_ok)

    # accuracy maths
    check("winPct(0) == 50", abs(win_pct(0) - 50.0) < 1e-9)
    check("moveAcc(no loss) ~ 100", move_accuracy(50, 50) > 99.9)
    check("moveAcc clamps to [0,100]", 0.0 <= move_accuracy(90, 5) <= 100.0 and move_accuracy(5, 95) == 100.0)
    check("EP logistic center and bounds", abs(expected_points(0.0) - 0.5) < 1e-9
          and 0.0 <= expected_points(-1000.0) <= 0.5
          and 0.5 <= expected_points(1000.0) <= 1.0)
    check("EP accuracy classifier thresholds",
          classify_move_ex(0.4, True, wb=50.0, wa=50.0) == "best"
          and classify_move_ex(6.0, False, wb=70.0, wa=64.0) == "inaccuracy"
          and classify_move_ex(21.0, False, wb=70.0, wa=49.0) == "blunder")
    check("weighted accuracy and phase",
          weighted_accuracy([100.0, 80.0, 60.0]) is not None
          and game_phase(chess.Board(), 4) == "opening"
          and game_phase(chess.Board.empty(), 40) == "endgame")

    # turn inference: e2e4 -> Black to move, no forcing
    tr = TurnTracker()
    r0 = tr.update(chess.STARTING_BOARD_FEN)
    check("start position: White to move (start)", r0.turn_known and r0.board.turn == chess.WHITE)
    b = chess.Board(); b.push_san("e4")
    r1 = tr.update(b.board_fen())
    check("after e2e4: Black to move (history)",
          r1.turn_known and r1.source == "history" and r1.board.turn == chess.BLACK
          and r1.move == chess.Move.from_uci("e2e4"))
    # castling / en passant / promotion transitions
    cb = chess.Board("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
    cb2 = cb.copy(); cb2.push_san("O-O")
    check("castling transition found", find_transition(cb, cb2.board_fen()) == chess.Move.from_uci("e1g1"))
    eb = chess.Board("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1"); eb2 = eb.copy(); eb2.push_san("exd6")
    check("en-passant transition found", find_transition(eb, eb2.board_fen()) == chess.Move.from_uci("e5d6"))
    pb = chess.Board("4k3/P7/8/8/8/8/8/4K3 w - - 0 1"); pb2 = pb.copy(); pb2.push_san("a8=N")
    check("promotion transition found", find_transition(pb, pb2.board_fen()) == chess.Move.from_uci("a7a8n"))
    # unknown turn mid-game, resolved by the next move or by the manual "My turn"
    mid = chess.Board("rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 1 2")
    tu = TurnTracker(); ru = tu.update(mid.board_fen())
    check("mid-game placement without proof: turn from legality only", ru.source in ("legality", "unknown"))
    tm = TurnTracker(); tm.update(mid.board_fen())
    if not tm.turn_known:
        check("manual set_turn makes the turn known", tm.set_turn(chess.BLACK)
              and tm.turn_known and tm.source == "manual" and tm.board.turn == chess.BLACK)
        mid2 = mid.copy(); mid2.push_san("Nc6")
        rm = tm.update(mid2.board_fen())
        check("after manual turn, next move is tracked (history)",
              rm.source == "history" and rm.board.turn == chess.WHITE
              and rm.move == chess.Move.from_uci("b8c6"))
    check("set_turn before any position is refused", TurnTracker().set_turn(chess.WHITE) is False)

    # knight L arrows: arrowhead on destination, both orientations
    unit = 100.0
    for flipped in (False, True):
        def centre(sq):
            f, rk = chess.square_file(sq), chess.square_rank(sq)
            col, row = (7 - f, rk) if flipped else (f, 7 - rk)
            return ((col + 0.5) * unit, (row + 0.5) * unit)
        A, B = centre(chess.G1), centre(chess.F3)
        poly, ctrl = arrow_geometry(A, B, unit, True)
        tip = ctrl[-1]
        d = math.hypot(tip[0] - B[0], tip[1] - B[1])
        check(f"knight g1f3 L-arrow tip on f3 (flipped={flipped})",
              len(ctrl) == 4 and abs(d - ARROW_TIP_GAP * unit) < 1e-6 and len(poly) == 9)
        _p, c2 = arrow_geometry(A, centre(chess.G2), unit, False)
        check(f"straight arrow keeps 3 control points (flipped={flipped})", len(c2) == 3)

    # board detection inside a loose selection
    for bb in (False, True):
        img, (bx, by, bs) = _synthetic_board(size=256, black_bottom=bb)
        res = BoardDetector.detect(img)
        final_box = snap_board_edges(img, (res.x, res.y, res.s)) if res is not None else None
        good = final_box is not None and abs(final_box[0] - bx) <= 2 and abs(final_box[1] - by) <= 2 and abs(final_box[2] - bs) <= 3
        check(f"detects and edge-snaps the exact 8x8 board in a loose crop (black_bottom={bb})"
              + ("" if final_box is None else f"  got {final_box} want {(bx, by, bs)}"), good)
        if final_box is not None:
            fx, fy, fs = final_box
            crop = np.ascontiguousarray(img[fy:fy + fs, fx:fx + fs])
            ob, conf = estimate_orientation(crop, chess.Board())
            check(f"orientation from image (black_bottom={bb}) conf={conf:.2f}", ob == bb)
    check("no board in plain noise", BoardDetector.detect(
        np.random.RandomState(1).randint(0, 255, (400, 400, 3)).astype(np.uint8)) is None)

    # persistent, gap-tolerant turn tracking
    tg = TurnTracker()
    r = tg.update(chess.STARTING_BOARD_FEN)
    check("tracker baseline: start position, turn known (source start)",
          r.turn_known and r.source == "start")
    gb, steps_ok = chess.Board(), True
    for san in ("e4", "e5", "Nf3"):
        gb.push_san(san)
        r = tg.update(gb.board_fen())
        steps_ok = steps_ok and r.turn_known and r.source == "history" and not r.gap
    check("start -> e4 -> e5 -> Nf3: turn_known and source 'history' every step", steps_ok)
    t2 = TurnTracker(); t2.update(chess.STARTING_BOARD_FEN)
    e4 = chess.Board(); e4.push_san("e4")
    r1 = t2.update(e4.board_fen())
    junk = "rnbqkbnr/pppppppp/8/8/3PP3/8/PPP2PPP/RNBQKBNR"          # two white moves at once
    rg = t2.update(junk)
    check("garbage placement -> gap=True, turn_known preserved, baseline kept",
          rg.gap and rg.turn_known == r1.turn_known and rg.source == r1.source
          and t2.board.board_fen() == e4.board_fen() and t2.gap_count == 1)
    for _ in range(GAP_RESET_LIMIT - 2):
        t2.update(junk)
    rg3 = t2.update(junk)
    check(f"{GAP_RESET_LIMIT} consecutive gaps restart the baseline",
          rg3.gap and t2.gap_count == 0 and t2.board.board_fen() == junk)
    st = TrackerStore("8/8/8/8/8/8/8/8", chess.BLACK, "history", 7, 1.5)
    check("TrackerStore JSON round trip", TrackerStore.loads(st.dumps()) == st)

    # Geometry: preserve exact detector physical rect through fractional-DPI conversion.
    geo = make_geometry((100, 50, 1000, 800), (123, 77, 511), 1.25, "test")
    check("geometry keeps exact physical detection rect", geo.physical == (223, 127, 511, 511))
    check("overlay rect remains square after logical mapping", rect_for_overlay(geo)[2] == rect_for_overlay(geo)[3])

    # evaluation bar
    check("eval_bar_fraction(0) == 0.5", eval_bar_fraction(0) == 0.5)
    check("eval_bar_fraction(+1000) == 1.0", eval_bar_fraction(1000) == 1.0)
    check("eval_bar_fraction(-1000) == 0.0", eval_bar_fraction(-1000) == 0.0)
    check("eval bar rect: flush left / right, same height as the board",
          eval_bar_rect((100, 50, 400, 400), "left") == (100 - EVAL_BAR_GAP - EVAL_BAR_WIDTH, 50, EVAL_BAR_WIDTH, 400)
          and eval_bar_rect((100, 50, 400, 400), "right") == (500 + EVAL_BAR_GAP, 50, EVAL_BAR_WIDTH, 400))

    # engine tiers
    check("engine tiers: tier 0 uses the configured values",
          tier_limits(0) == (int(cfg["threads"]), int(cfg["hash_mb"])))
    check("engine tiers never exceed their caps",
          all(tier_limits(i)[0] <= (ENGINE_TIERS[i][0] or 10 ** 6)
              and tier_limits(i)[1] <= (ENGINE_TIERS[i][1] or 10 ** 6)
              for i in range(len(ENGINE_TIERS))))
    cache_job = Job(1, chess.Board(), "arrows", 15, 3, chess.Board().epd())
    check("analysis cache separates engine modes",
          analysis_cache_key("stockfish", cache_job) != analysis_cache_key("maia", cache_job))
    cache_eval_job = Job(1, chess.Board(), "eval", 15, 3, chess.Board().epd())
    check("analysis cache separates job purposes",
          analysis_cache_key("stockfish", cache_job) != analysis_cache_key("stockfish", cache_eval_job))

    # game log -> PGN round trip
    lg = GameLogger(); lg.start()
    trk, board = TurnTracker(), chess.Board()
    seq = 0
    def feed(placement, tr=None):
        nonlocal seq
        seq += 1
        t = trk.update(placement)
        ev = PositionEvent(seq=seq, board=t.board, placement=t.board.board_fen(), turn_known=t.turn_known,
                           move=t.move, prev_placement=(t.prev_board.board_fen() if t.prev_board else None),
                           gap=t.gap, changed=t.changed)
        lg.on_position(ev)
    feed(board.board_fen())
    for san in ("e4", "e5", "Nf3", "Nc6", "Bb5", "a6"):
        board.push_san(san)
        feed(board.board_fen())
    lg.recompute()
    check("6 moves logged", lg.move_count == 6)
    pgn = lg.to_pgn()
    g = chess.pgn.read_game(io.StringIO(pgn))
    check("PGN loads and replays to the same final position",
          g is not None and g.end().board().epd() == board.epd())


    # ── fast-play snapshot queue (headless) ─────────────────────────────────────
    seqb = chess.Board()
    plies = [seqb.board_fen()]
    for san in ("e4", "e5", "Nf3", "Nc6", "Bb5"):
        seqb.push_san(san)
        plies.append(seqb.board_fen())
    q = ShotQueue()
    for i, pl in enumerate(plies[1:]):
        q.push(1.0 + i * 0.05, pl)                       # `bgr` slot carries the placement in this test
    trk = TurnTracker()
    trk.update(plies[0])
    res = replay_snapshots(q, lambda sn: sn.bgr, trk, plies[0], 0.0)
    check("queue_order: 5 plies replayed in order, tracker ends on the final position",
          len(res) == 5 and [r.move.uci() for r in res] == ["e2e4", "e7e5", "g1f3", "b8c6", "f1b5"]
          and trk.board.board_fen() == plies[-1] and q.stats["replayed"] == 5)

    q = ShotQueue()
    q.push(1.0, plies[1]); q.push(1.1, plies[1])
    trk = TurnTracker(); trk.update(plies[0])
    res = replay_snapshots(q, lambda sn: sn.bgr, trk, plies[0], 0.0)
    check("queue_skip_identical: the second identical snapshot is skipped",
          len(res) == 1 and q.stats["skipped"] == 1)

    hold, submitted, q = EngineHold(), [], ShotQueue()
    q.push(time.monotonic(), "a"); q.push(time.monotonic(), "b"); q.push(time.monotonic(), "c")
    while q.pending():                                    # burst: every replayed ply holds, nothing is submitted
        q.pop(); hold.hold()
    early = hold.release(q.pending(), 0.0)               # drained but not idle yet
    late = hold.release(q.pending(), SHOT_LAG + 0.01)     # idle -> exactly one release
    again = hold.release(q.pending(), SHOT_LAG + 0.5)
    if late:
        submitted.append("job-for-newest")
    check("queue_hold_engine: no job during the burst, exactly one after it drains",
          (not early) and late and (not again) and submitted == ["job-for-newest"])

    class _HandCursor:                                    # primary button held on the board
        available = True
        def read(self):
            return (20, 20, True)
    base_img, _ = _synthetic_board(320, 20)
    gate = MoveGate(_HandCursor())
    small0 = settle_pixels(base_img)
    gate.set_baseline(small0, base_img)
    moved_img = base_img.copy()
    sq = 40
    cv2.rectangle(moved_img, (20 + 4 * sq, 25 + 4 * sq), (20 + 5 * sq, 25 + 5 * sq), (10, 10, 10), -1)
    cv2.rectangle(moved_img, (20 + 4 * sq, 25 + 6 * sq), (20 + 5 * sq, 25 + 7 * sq), (240, 240, 240), -1)
    gv = gate.check(settle_pixels(moved_img), moved_img, (0, 0, base_img.shape[1], base_img.shape[0]),
                    time.monotonic())
    q = ShotQueue()
    if gv.go:
        q.push(time.monotonic(), moved_img)
    check("gate_hand_no_queue: a piece in hand (hard hold) queues nothing", (not gv.go) and gv.hard and len(q) == 0)

    q = ShotQueue()
    first_ts = 100.0
    dropped_flags = [q.push(first_ts + i, i) for i in range(SHOT_QUEUE_MAX + 1)]
    bo = PollBackoff()
    bo.overflow(50.0)
    slowed = bo.poll(50.5)
    restored = bo.poll(50.0 + SHOT_BACKOFF_SECS + 0.1)
    check("overflow_backoff: oldest dropped, polling slowed (<= x3) then restored",
          dropped_flags[-1] and len(q) == SHOT_QUEUE_MAX and q.pop().ts == first_ts + 1
          and q.stats["dropped"] == 1 and SHOT_POLL < slowed <= SHOT_POLL * SHOT_BACKOFF_MAX
          and abs(restored - SHOT_POLL) < 1e-9)


    # ── gap diagnosis / result declaration / material animation (headless) ───────
    tk = TurnTracker()
    jb = chess.Board()
    tk.update(jb.board_fen())
    jb.push_san("e4")
    tk.update(jb.board_fen())
    jitter = chess.Board(jb.board_fen()); jitter.remove_piece_at(chess.A7)       # one pawn "missing" for a frame
    rj = tk.update(jitter.board_fen())
    gap_lines = describe_gap(tk.board, jitter.board_fen())
    jb.push_san("e5")
    rk = tk.update(jb.board_fen())
    check("gap_jitter_pawn: one jittery frame is a held gap, the next real move is tracked, no reset",
          rj.gap and tk.gap_count == 0 and (not rk.gap) and rk.move == chess.Move.from_uci("e7e5")
          and tk.board.board_fen() == jb.board_fen()
          and "a7 (p) -> (empty)" in gap_lines[0] and "nearest legal" in gap_lines[1])
    fm = chess.Board()
    for san in ("f3", "e5", "g4", "Qh4#"):
        fm.push_san(san)
    ft = TurnTracker(); ft.update(fm.board_fen())
    ok_bad, msg_bad = ft.declare_terminal("1-0")
    ok_good, _m = ft.declare_terminal("0-1")
    check("declare_terminal: 1-0 rejected on a Black mate, 0-1 accepted, turn no longer known",
          (not ok_bad) and "Not checkmate" in msg_bad and ok_good and ft.result == "0-1"
          and not ft.turn_known and ft.clear_override() and ft.result == "")
    check("material anim: final state equals the static bar", all(
        abs(material_anim_state(1.0, w, b)["white_w"] - (w / float(w + b))) < 1e-9
        and abs(material_anim_state(1.0, w, b)["black_w"] - (b / float(w + b))) < 1e-9
        and abs(material_anim_state(1.0, w, b)["value"] - (w - b)) < 1e-9
        for w, b in ((39, 39), (30, 12), (1, 0))) and material_anim_state(0.0, 39, 39)["white_w"] == 0.0)


    # ── engine registry (stubbed process, fake settings store) ──────────────────
    class _Store:
        def __init__(self, d=None): self.d = dict(d or {})
        def value(self, k, default=None, **_kw): return self.d.get(k, default)
        def setValue(self, k, v): self.d[k] = v
        def sync(self): pass

    class _Proc:
        def __init__(self, out): self._out, self.killed = out, False
        def communicate(self, _inp, timeout=None): return self._out, None
        def poll(self): return None if not self.killed else 0
        def kill(self): self.killed = True

    spec = EngineSpec("stub", "custom", "stub.exe")
    ok1, _m1 = EngineRegistry.verify(spec, popen=lambda *a, **k: _Proc("id name X\nuciok\n"))
    ok2, _m2 = EngineRegistry.verify(spec, popen=lambda *a, **k: _Proc("garbage\n"))
    ok3, _m3 = EngineRegistry.verify(spec, require_ready=True, popen=lambda *a, **k: _Proc("uciok\n"))
    ok4, _m4 = EngineRegistry.verify(spec, require_ready=True, popen=lambda *a, **k: _Proc("uciok\nreadyok\n"))
    check("engine_registry_handshake: uciok -> ok, none -> fail, readyok required when asked",
          ok1 and (not ok2) and (not ok3) and ok4)
    st = _Store()
    reg = EngineRegistry(st)
    first = reg.seed("C:/sf/stockfish.exe", "maia3-5m")
    second = reg.seed("C:/other.exe", "x")
    names = {x.name: x.path_or_cmd for x in reg.list()}
    check("engine_registry_migration: old paths seeded once, never overwritten",
          first and (not second) and names == {"stockfish": "C:/sf/stockfish.exe", "maia": "maia3-5m"}
          and reg.remove("maia") and reg.get("maia") is None)


    # ── bars never blank during a scan (offscreen Qt; skipped when Qt cannot start headless) ──
    try:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        _app = QApplication.instance() or QApplication([])
        eb = EvalBar()
        eb.resize(14, 300)
        eb.set_score(150, None, chess.WHITE)
        eb.mark_stale("scan")
        eb._stale_a = 0.5                                   # (the fade normally gets there on its timer)
        img = QImage(14, 300, QImage.Format_ARGB32)
        img.fill(0)
        eb.render(img)
        px = sum(1 for y in range(0, 300, 3) for x in range(14) if QColor(img.pixel(x, y)).alpha() > 0)
        eb_ok = px / float(100 * 14) >= 0.30 and eb._cp == 150.0 and eb._label_text() == "+1.5"
        eb.mark_fresh()
        eb.set_score(150, None, chess.WHITE)
        eb.mark_stale()
        stale_requested = eb._stale_flag.pending() and not eb._stale
        stale_started = eb._stale_flag._t
        stale_waits = (stale_started is not None
                       and not eb._stale_flag.poll(stale_started + 0.34) and not eb._stale)
        eb.set_score(150, None, chess.WHITE)
        stale_cancelled = (not eb._stale and not eb._stale_flag.pending()
                           and eb._cp == 150.0 and eb._label_text() == "+1.5")
        mb = MaterialBar()
        mb.resize(300, 46)
        mb.set_board(chess.Board())
        mb.set_board(None)                                  # mid-scan: must keep the board
        img2 = QImage(300, 46, QImage.Format_ARGB32)
        img2.fill(0)
        mb.render(img2)
        px2 = sum(1 for y in range(46) for x in range(0, 300, 2) if QColor(img2.pixel(x, y)).alpha() > 0)
        mb_ok = mb._stale and mb._white == 39 and mb._black == 39 and px2 > 0
        check("evalbar_delayed_stale: delay holds stale state; fresh score cancels it without blanking",
              stale_requested and stale_waits and stale_cancelled)
        check("bars_no_blank_on_stale: eval bar and material bar keep fill, score and counts", eb_ok and mb_ok)
    except Exception as exc:
        print(f"SKIP  bars_no_blank_on_stale (Qt headless unavailable: {exc})")

    # ── Batch 1.1: record & replay roundtrip ──────────────────────────────────
    with tempfile.TemporaryDirectory() as tmpdir:
        seq_sans = ["e4", "e5", "Nf3", "Nc6", "Bb5"]
        b_seq = chess.Board()
        fens = [b_seq.fen()]
        for san in seq_sans:
            b_seq.push_san(san)
            fens.append(b_seq.fen())
        frames = [np.full((64, 64, 3), 40 + i * 10, np.uint8) for i in range(len(fens))]
        rec = SessionRecorder(session_dir=tmpdir, max_frames=100)
        geom = make_geometry((0, 0, 64, 64), (0, 0, 64), 1.0, "selftest", 1.0)
        rec.start(geom)

        class _NoopW:
            def submit(self, _jobs): pass
            def stop(self): pass

        class _SeqPred:
            def __init__(self, items): self._items, self._i = list(items), 0
            def predict(self, _img):
                fn = self._items[min(self._i, len(self._items) - 1)]
                self._i += 1
                return SimpleNamespace(fen=fn, confidence=0.95)

        rfs = ReplayFrameSource(frames)
        th = AnalyzerThread((0, 0, 64, 64), 1.0, _NoopW(), frame_source_factory=lambda: rfs, recorder=rec)
        th._geom = geom
        th._stored = None
        pred = _SeqPred(fens)
        for idx_f, bgr in enumerate(frames):
            t_now = time.perf_counter()
            th._recognise_and_confirm(rfs, pred, bgr, settle_pixels(bgr), 1.0, t_now, t_now, t_now, float(idx_f + 1))
        rec.stop()
        rc, rep_lines = replay_session(tmpdir, no_engine=True)
        check("test_replay_roundtrip: 6 recorded frames replay with 0 diffs",
              rc == 0 and any("6 frame(s)" in l for l in rep_lines))

    # ── Stability integration: pixel vetting, frozen reads, and paced gaps ───
    old_phantom_guard = cfg.v.get("phantom_guard")
    old_force_orientation = cfg.v.get("force_orientation")
    old_auto_mate = cfg.v.get("auto_declare_mate")
    cfg.v["phantom_guard"] = True
    cfg.v["force_orientation"] = "white_bottom"
    cfg.v["auto_declare_mate"] = True
    try:
        def _small_frame():
            return np.full((32, 32, 3), 80, np.uint8)

        def _move_pixels(frame):
            moved_frame = frame.copy()
            for rank, file in ((1, 4), (3, 4)):
                row = 7 - rank
                moved_frame[row * 4:(row + 1) * 4, file * 4:(file + 1) * 4, :] = 160
            return moved_frame

        def _new_analyzer(geom):
            thread = AnalyzerThread((0, 0, 64, 64), 1.0, _NoopW())
            thread._geom = geom
            thread._stored = None
            thread._update_orientation = lambda _est: None
            thread._save_tracker = lambda: None
            return thread

        board_image, (board_x, board_y, board_size) = _synthetic_board(size=256)
        still_base = np.ascontiguousarray(
            board_image[board_y:board_y + board_size, board_x:board_x + board_size])
        still_small = settle_pixels(still_base)
        stability_geom = make_geometry((0, 0, 256, 256), (0, 0, 256), 1.0, "stability", 1.0)
        still_start = chess.Board()
        still_ghost = still_start.copy()
        still_ghost.remove_piece_at(chess.H2)
        still_ghost.set_piece_at(chess.H3, chess.Piece(chess.ROOK, chess.WHITE))
        still_pred = _SeqPred([still_start.fen(), still_ghost.fen()])
        still_thread = _new_analyzer(stability_geom)
        still_published = []
        still_thread.position_confirmed.connect(still_published.append, Qt.DirectConnection)
        tick = time.perf_counter()
        still_thread._recognise_and_confirm(None, still_pred, still_base, still_small, 1.0,
                                            tick, tick, tick, 1.0)
        for read_idx in range(40):
            tick = time.perf_counter()
            still_thread._recognise_and_confirm(None, still_pred, still_base, still_small, 1.0,
                                                tick, tick, tick, float(read_idx + 2))
        check("phantom_still_frame: 40 hallucinated reads do not publish or restart history",
              len(still_published) == 1 and still_pred._i == 41
              and still_thread.tracker.board.board_fen() == chess.STARTING_BOARD_FEN
              and still_thread.tracker.gap_count == 0)

        def _textured_board(board, flat_squares=()):
            image = np.full((128, 128, 3), 100, np.uint8)
            yy, xx = np.indices((16, 16))
            for square in chess.SQUARES:
                row, col = 7 - chess.square_rank(square), chess.square_file(square)
                block = image[row * 16:(row + 1) * 16, col * 16:(col + 1) * 16]
                if square in flat_squares:
                    block[:] = 175
                elif board.piece_at(square):
                    low, high = (170, 250) if board.piece_at(square).color else (5, 85)
                    pattern = np.where((xx + yy) % 2, high, low).astype(np.uint8)
                    block[:] = pattern[:, :, None]
            return image

        flat_base = chess.Board("r3k2r/pp1p1ppp/8/2p5/3P4/8/PP1NPPPP/R3K2R b KQkq - 0 1")
        flat_after = flat_base.copy()
        flat_after.push_san("cxd4")
        flat_ghost = flat_after.copy()
        flat_ghost.set_piece_at(chess.C5, chess.Piece(chess.ROOK, chess.WHITE))
        flat_image = _textured_board(flat_after, {chess.C5})
        flat_small_ref = np.full((32, 32, 3), 80, np.uint8)
        flat_small_read = flat_small_ref.copy()
        for square in (chess.C5, chess.D4):
            row, col = 7 - chess.square_rank(square), chess.square_file(square)
            flat_small_read[row * 4:(row + 1) * 4, col * 4:(col + 1) * 4, :] = 160
        flat_thread = _new_analyzer(make_geometry((0, 0, 128, 128), (0, 0, 128), 1.0, "flat-rook", 1.0))
        flat_thread.tracker.board = flat_base.copy(stack=False)
        flat_thread.tracker.turn_known = True
        flat_thread.tracker.source = "history"
        flat_thread._last_valid_fen = flat_base.board_fen()
        flat_thread._vet_ref = flat_small_ref
        flat_thread._ref_bb = False
        flat_logs = []
        flat_thread.log_message.connect(flat_logs.append, Qt.DirectConnection)
        vetted_flat = flat_thread._vet_placement(flat_ghost.board_fen(), flat_small_read, flat_image)
        flat_thread._confirm(None, vetted_flat, 0.95, flat_image)
        check("phantom_flat_rook: tinted empty c5 is removed while textured d4 pawn is tracked",
              vetted_flat == flat_after.board_fen()
              and flat_thread.tracker.board.board_fen() == flat_after.board_fen()
              and flat_thread.tracker.board.piece_at(chess.C5) is None
              and flat_thread.tracker.board.piece_at(chess.D4) == chess.Piece(chess.PAWN, chess.BLACK)
              and flat_thread.tracker.gap_count == 0
              and any("[PHANTOM]" in line and "flat" in line for line in flat_logs)
              and not any("[GAP]" in line for line in flat_logs))

        move_base = _small_frame()
        move_pixels = _move_pixels(move_base)
        ghost_read = still_start.copy()
        ghost_read.push_san("e4")
        ghost_read.remove_piece_at(chess.A2)
        ghost_read.set_piece_at(chess.A3, chess.Piece(chess.KNIGHT, chess.WHITE))
        move_pred = _SeqPred([still_start.fen(), ghost_read.fen()])
        small_geom = make_geometry((0, 0, 64, 64), (0, 0, 64), 1.0, "stability-small", 1.0)
        move_thread = _new_analyzer(small_geom)
        move_published = []
        move_thread.position_confirmed.connect(move_published.append, Qt.DirectConnection)
        tick = time.perf_counter()
        move_thread._recognise_and_confirm(None, move_pred, move_base, move_base.copy(), 1.0,
                                           tick, tick, tick, 1.0)
        tick = time.perf_counter()
        move_thread._recognise_and_confirm(None, move_pred, move_pixels, move_pixels.copy(), 1.0,
                                           tick, tick, tick, 2.0)
        expected_move = still_start.copy()
        expected_move.push_san("e4")
        check("phantom_real_move_with_ghost: e2e4 is accepted and unsupported a2/a3 changes removed",
              len(move_published) == 2 and move_thread.tracker.board.board_fen() == expected_move.board_fen()
              and move_thread.tracker.board.piece_at(chess.A3) is None
              and move_thread._phantom.merged == 1)

        gap_thread = _new_analyzer(small_geom)
        gap_start = chess.Board()
        gap_thread.tracker.update(gap_start.board_fen())
        gap_thread._last_valid_fen = gap_start.board_fen()
        gap_thread._repair_noisy_read = lambda *_args: None
        gap_thread._gap_pacer.reset()
        gap_read = gap_start.copy()
        gap_read.push_san("e4")
        gap_read.push_san("e5")
        fake_now = [10.0]
        original_monotonic = time.monotonic
        try:
            time.monotonic = lambda: fake_now[0]
            for gap_idx in range(21):
                fake_now[0] = 10.0 + gap_idx * 0.1
                gap_thread._confirm(None, gap_read.board_fen(), 0.95, still_base)
        finally:
            time.monotonic = original_monotonic
        check("phantom_held_real_move: repeated unexplained read counts one gap per 0.75 seconds",
              gap_thread.tracker.gap_count == 3 and gap_thread._gap_pacer.held == 18
              and gap_thread._phantom.paced == 18)

        before_mate = chess.Board()
        for san in ("f3", "e5", "g4"):
            before_mate.push_san(san)
        mate_board = before_mate.copy()
        mate_board.push_san("Qh4#")
        mate_thread = _new_analyzer(small_geom)
        mate_thread.tracker.board = before_mate.copy(stack=False)
        mate_thread.tracker.turn_known = True
        mate_thread.tracker.source = "history"
        mate_thread._last_valid_fen = before_mate.board_fen()
        mate_thread._repair_noisy_read = lambda *_args: None
        mate_thread._profile_learner.on_confirmed_move = lambda *_args: None
        mate_logs, mate_toasts, mate_events = [], [], []
        mate_thread.log_message.connect(mate_logs.append, Qt.DirectConnection)
        mate_thread.toast.connect(mate_toasts.append, Qt.DirectConnection)
        mate_thread.position_confirmed.connect(mate_events.append, Qt.DirectConnection)
        fake_now = [20.0]
        original_monotonic = time.monotonic
        try:
            time.monotonic = lambda: fake_now[0]
            mate_thread._confirm(None, mate_board.board_fen(), 0.95, move_base)
            mate_thread._maybe_declare_mate(20.5)
            fake_now[0] = 20.5
            mate_thread._confirm(None, before_mate.board_fen(), 0.95, move_base)
            mate_thread._maybe_declare_mate(20.5)
            replaced_mate_held = (not mate_thread._mate_hold.armed()
                                  and mate_thread._pending_result is None)

            fake_now[0] = 21.0
            mate_thread._confirm(None, mate_board.board_fen(), 0.95, move_base)
            mate_thread._maybe_declare_mate(21.99)
            stable_mate_waited = mate_thread._pending_result is None
            mate_thread._maybe_declare_mate(22.01)
            mate_thread._maybe_declare_mate(22.02)
        finally:
            time.monotonic = original_monotonic
        mate_thread._apply_pending_result()
        mate_thread._publish(mate_thread._cur_tr, reanalysis=True)
        check("mate_hold: replacement at 0.5s cancels; same mate stable 1s declares once via result path",
              replaced_mate_held and stable_mate_waited
              and mate_thread.tracker.result == "0-1" and mate_thread._pending_result is None
              and sum("result declared 0-1" in line for line in mate_logs) == 1
              and mate_toasts.count("Result 0-1") == 1
              and sum(getattr(event, "result", "") == "0-1" for event in mate_events) == 1)
    finally:
        if old_phantom_guard is None:
            cfg.v.pop("phantom_guard", None)
        else:
            cfg.v["phantom_guard"] = old_phantom_guard
        if old_force_orientation is None:
            cfg.v.pop("force_orientation", None)
        else:
            cfg.v["force_orientation"] = old_force_orientation
        if old_auto_mate is None:
            cfg.v.pop("auto_declare_mate", None)
        else:
            cfg.v["auto_declare_mate"] = old_auto_mate

    # ── Eval panel gate: jittery progressive results should touch the bar sparingly ──
    try:
        from .panel import ControlPanel
    except ImportError:
        ControlPanel = globals()["ControlPanel"]
    old_eval_smoothing = cfg.v.get("eval_smoothing")
    cfg.v["eval_smoothing"] = True
    try:
        class _RecordingEvalBar:
            def __init__(self): self.scores = []
            def set_score(self, cp, mate, turn): self.scores.append((cp, mate, turn))

        filtered = EvalFilter()
        filtered.begin(1, time.monotonic())
        recording_bar = _RecordingEvalBar()
        panel_stub = SimpleNamespace(_eval_filter=filtered, eval_bar=recording_bar)
        eval_board = chess.Board()
        for depth in range(1, 21):
            result = SimpleNamespace(seq=1, cp_white=100.0 + (1 if depth % 2 else -1),
                                     board=eval_board, depth=depth, partial=True)
            ControlPanel._eval_apply(panel_stub, result, None)
        final_result = SimpleNamespace(seq=1, cp_white=112.0, board=eval_board, depth=20, partial=False)
        ControlPanel._eval_apply(panel_stub, final_result, None)
        check("evalfilter_panel: depth 1-20 jitter plus final score applies at most three bar updates",
              len(recording_bar.scores) <= 3 and len(recording_bar.scores) >= 1)
    finally:
        if old_eval_smoothing is None:
            cfg.v.pop("eval_smoothing", None)
        else:
            cfg.v["eval_smoothing"] = old_eval_smoothing

    # ── First-run Stockfish download activates only when no engine is running ──
    try:
        from . import panel as panel_module
    except ImportError:
        panel_module = SimpleNamespace(**globals())

    class _EngineConfig:
        def __init__(self, path, mode="stockfish"):
            self.values = {"stockfish_path": path, "engine_mode": mode}
        def __getitem__(self, key): return self.values[key]
        def __setitem__(self, key, value): self.values[key] = value
        def sync(self): pass

    class _StockfishUpdatePanel:
        def __init__(self, engine=None):
            self.engine = engine
            self.reload_count = 0
            self.toasts = []
        def _reload_engine(self):
            self.reload_count += 1
            self.engine = object()
        def show_toast(self, message): self.toasts.append(message)

    previous_panel_cfg = panel_module.cfg
    standalone_panel_cfg = (panel_module is not globals().get("__this_panel_module__", None)
                            and panel_module.__class__.__name__ == "SimpleNamespace")
    try:
        download_path = os.path.join(SF_DOWNLOAD_DIR, "stockfish.exe")
        panel_module.cfg = _EngineConfig("")
        if standalone_panel_cfg:
            globals()["cfg"] = panel_module.cfg
        first_run_panel = _StockfishUpdatePanel()
        ControlPanel._on_stockfish_updated(first_run_panel, download_path)
        activated = (first_run_panel.reload_count == 1
                     and panel_module.cfg["stockfish_path"] == download_path
                     and first_run_panel.toasts == ["Stockfish installed and ready."])

        panel_module.cfg = _EngineConfig(os.path.join(SF_DOWNLOAD_DIR, "stockfish.exe"))
        if standalone_panel_cfg:
            globals()["cfg"] = panel_module.cfg
        active_engine = object()
        running_panel = _StockfishUpdatePanel(active_engine)
        ControlPanel._on_stockfish_updated(running_panel, download_path)
        preserved = running_panel.engine is active_engine and running_panel.reload_count == 0

        panel_module.cfg = _EngineConfig("C:\\custom\\stockfish.exe")
        if standalone_panel_cfg:
            globals()["cfg"] = panel_module.cfg
        custom_panel = _StockfishUpdatePanel()
        ControlPanel._on_stockfish_updated(custom_panel, download_path)
        custom_preserved = (panel_module.cfg["stockfish_path"] == "C:\\custom\\stockfish.exe"
                            and custom_panel.reload_count == 0)
    finally:
        panel_module.cfg = previous_panel_cfg
        if standalone_panel_cfg:
            globals()["cfg"] = previous_panel_cfg
    check("first_run_engine: downloaded Stockfish activates if missing, preserves running/custom engines",
          activated and preserved and custom_preserved)

    # ── Batch 1.2: diagnostics bundle has expected members & no home paths ────
    with tempfile.TemporaryDirectory() as tmpdir:
        fake_log = os.path.join(tmpdir, "chessoracle.log")
        home_dir = os.path.expanduser("~")
        with open(fake_log, "w", encoding="utf-8") as fh:
            fh.write(f"2026-01-01 00:00:00  started in {home_dir}\\Desktop\n")
            fh.write("2026-01-01 00:00:01  [PERF] recognition 12 ms (512x512)\n")
        zpath = export_diagnostics_bundle(
            output_dir=tmpdir,
            log_file=fake_log,
            store=_Store({"tracker_state": "{}", "engine_registry": "[]"}),
        )
        with zipfile.ZipFile(zpath, "r") as zf:
            names_z = set(zf.namelist())
            needed_z = {"README.txt", "versions.json", "config.json", "tracker_state.json",
                        "engine_registry.json", "chessoracle.log", "perf.log"}
            no_home = True
            if home_dir and len(home_dir) > 2:
                for zn in needed_z:
                    body_z = zf.read(zn).decode("utf-8", errors="replace")
                    if home_dir.lower() in body_z.lower():
                        no_home = False
        check("test_diagnostics_bundle: expected members present and home dir scrubbed",
              needed_z.issubset(names_z) and no_home)

    # ── Batch 1.3: engine watchdog restarts once and re-submits once ──────────
    restarts = [0]
    done_ev = threading.Event()
    wd_logs = []
    wd_results = []

    class _StallAnalysis:
        def __init__(self, stall: bool):
            self._stall = stall
            self._stopped = threading.Event()
            self.multipv = []
            self.info = {}
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def stop(self): self._stopped.set()
        def __iter__(self):
            if self._stall:
                self._stopped.wait(2.0)
                raise chess.engine.EngineTerminatedError("killed by watchdog")
            mv = chess.Move.from_uci("e2e4")
            sc = chess.engine.PovScore(chess.engine.Cp(30), chess.WHITE)
            info = {"multipv": 1, "depth": 10, "score": sc, "pv": [mv]}
            self.multipv = [info]
            self.info = info
            yield info

    class _StubEng:
        def __init__(self, stall: bool):
            self._stall = stall
            self.killed = False
            self.calls = 0
        def analysis(self, *_a, **_k):
            self.calls += 1
            return _StallAnalysis(self._stall)
        def kill(self): self.killed = True
        def quit(self): pass
        def close(self): pass

    def _mk_healthy(_tier):
        restarts[0] += 1
        return _StubEng(stall=False)

    stalled_eng = _StubEng(stall=True)
    ew = EngineWorker(stalled_eng, watchdog_timeout=0.12, restart_factory=_mk_healthy)
    ew.log_message.connect(lambda m: wd_logs.append(m), Qt.DirectConnection)
    ew.result_ready.connect(lambda r: (wd_results.append(r), done_ev.set()), Qt.DirectConnection)
    ew.start()
    b_wd = chess.Board()
    ew.submit([Job(1, b_wd, "arrows", 12, 1, b_wd.epd())])
    done_ev.wait(4.0)
    ew.stop()
    ew.wait(3000)
    check("test_engine_watchdog: stalled stub restarted once and job re-submitted once",
          stalled_eng.killed and restarts[0] == 1 and len(wd_results) == 1
          and any("[ENGINE] watchdog restarted" in m for m in wd_logs))

    # ── Batch 1.4: save -> fresh logger -> restore, reject mismatch ───────────
    gl_src = GameLogger()
    gl_src.start()
    b_gs = chess.Board()
    gl_src.on_position(PositionEvent(1, b_gs.copy(), b_gs.board_fen(), turn_known=True, changed=True))
    for uci_s in ("e2e4", "e7e5", "g1f3"):
        prev_p = b_gs.board_fen()
        mv_gs = chess.Move.from_uci(uci_s)
        b_gs.push(mv_gs)
        gl_src.on_position(PositionEvent(2, b_gs.copy(), b_gs.board_fen(), turn_known=True,
                                         move=mv_gs, prev_placement=prev_p, changed=True))
    gs_store = _Store()
    save_game_state(gl_src, store=gs_store)
    gl_exact = GameLogger()
    n_exact = restore_game_state(gl_exact, b_gs.board_fen(), store=gs_store)
    b_ahead = b_gs.copy()
    b_ahead.push(chess.Move.from_uci("b8c6"))
    gl_ahead = GameLogger()
    n_ahead = restore_game_state(gl_ahead, b_ahead.board_fen(), store=gs_store)
    gl_bad = GameLogger()
    n_bad = restore_game_state(gl_bad, chess.STARTING_BOARD_FEN, store=gs_store)
    check("test_game_state_restore: restores exact & +1 ply, rejects mismatch",
          n_exact == 3 and n_ahead == 4 and n_bad is None and gl_bad.move_count == 0)

    # ── Batch 3: annotated PGN / critical-moment helpers ───────────────────
    review_logger = GameLogger()
    review_logger.start()
    rb = chess.Board()
    review_logger.on_position(PositionEvent(1, rb.copy(), rb.board_fen(), turn_known=True, changed=True))
    rp = rb.board_fen()
    rb.push_san("e4")
    review_logger.on_position(PositionEvent(2, rb.copy(), rb.board_fen(), turn_known=True,
                                             move=chess.Move.from_uci("e2e4"), prev_placement=rp, changed=True))
    review_pgn = annotated_pgn(review_logger)
    review_game = chess.pgn.read_game(io.StringIO(review_pgn))
    synthetic_moves = [
        SimpleNamespace(cp_before=100.0, cp_after=-400.0, label="mistake", san="Qh5"),
        SimpleNamespace(cp_before=300.0, cp_after=280.0, label="great", san="Nf3"),
    ]
    ranked = critical_moments(synthetic_moves, 2)
    check("test_review_roundtrip: annotated PGN parses and critical moments rank swings",
          review_game is not None and review_game.headers["Result"] == "*" and len(ranked) == 2
          and ranked[0][1].label == "mistake")

    # ── Batch 4: opening / threats / missing tablebase files ────────────────
    leave = opening_leave_status(["e2e4", "e7e5", "g1f3", "g8f6", "f1c4"],
                                 standard_start=True)
    threat_board = chess.Board.empty()
    threat_board.set_piece_at(chess.E1, chess.Piece(chess.KING, chess.WHITE))
    threat_board.set_piece_at(chess.E8, chess.Piece(chess.KING, chess.BLACK))
    threat_board.set_piece_at(chess.F3, chess.Piece(chess.KNIGHT, chess.WHITE))
    threat_board.set_piece_at(chess.G4, chess.Piece(chess.PAWN, chess.BLACK))
    hanging = hanging_piece_squares(threat_board, chess.WHITE)
    captures = immediate_capture_squares(threat_board, chess.BLACK, 3)
    probe = TablebaseProbe(os.path.join(tempfile.gettempdir(), "missing-syzygy-selftest"))
    check("test_opening_threat_tablebase: opening leaves once, hanging pieces found, probe skips cleanly",
          leave is not None and chess.F3 in hanging and isinstance(captures, list)
          and probe.probe(threat_board) is None)

    # ── Batch 5: training reveal and score bookkeeping ────────────────────
    training = TrainingStats()
    training.record_peek()
    training.record_move("brilliant", 95.0)
    training.record_move("blunder", 20.0)
    training_json = training.serialize()
    training_loaded = TrainingStats.from_json(training_json)
    check("test_training_bookkeeping: peek and move/streak stats round-trip",
          training_loaded.peeks == 1 and training_loaded.moves == 2
          and training_loaded.best_streak == 1 and training_loaded.streak == 0)

    print("ALL OK" if ok else "SOME CHECKS FAILED")
    return 0 if ok else 1

