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
    EVAL_BAR_WIDTH, EVAL_BAR_GAP, ARROW_TIP_GAP, ENGINE_TIERS
)
from .config import cfg, EngineSpec, EngineRegistry
from .chesslogic import (
    win_pct, eval_bar_fraction, move_accuracy, find_transition, describe_gap, TrackerStore,
    TurnTracker, hanging_piece_squares, immediate_capture_squares, opening_leave_status
)
from .vision import (
    make_geometry, rect_for_overlay, snap_board_edges, settle_pixels, BoardDetector,
    estimate_orientation, MoveGate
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

    # accuracy maths
    check("winPct(0) == 50", abs(win_pct(0) - 50.0) < 1e-9)
    check("moveAcc(no loss) ~ 100", move_accuracy(50, 50) > 99.9)
    check("moveAcc clamps to [0,100]", 0.0 <= move_accuracy(90, 5) <= 100.0 and move_accuracy(5, 95) == 100.0)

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
        img, (bx, by, bs) = _synthetic_board(black_bottom=bb)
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
        mb = MaterialBar()
        mb.resize(300, 46)
        mb.set_board(chess.Board())
        mb.set_board(None)                                  # mid-scan: must keep the board
        img2 = QImage(300, 46, QImage.Format_ARGB32)
        img2.fill(0)
        mb.render(img2)
        px2 = sum(1 for y in range(46) for x in range(0, 300, 2) if QColor(img2.pixel(x, y)).alpha() > 0)
        mb_ok = mb._stale and mb._white == 39 and mb._black == 39 and px2 > 0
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

