"""chesscoach.session — record/replay, FrameSource, diagnostics bundle, and game-state persistence."""

import json
import os
import pathlib
import platform
import queue
import re
import sys
import threading
import time
import zipfile
from dataclasses import asdict
from datetime import datetime
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Protocol, Sequence, Tuple

import chess
import cv2
import mss
import numpy as np
from PyQt5.QtCore import PYQT_VERSION_STR, QSettings, QThread

from .constants import (
    APP_NAME, APP_VERSION, DIAGNOSTICS_DIR, LOG_FILE, ORG_NAME, SESSION_FRAME_CAP, SESSIONS_DIR
)
from .config import cfg, file_log
from .chesslogic import board_from_placement, find_transition_sequence
from .vision import BoardGeometry, get_predictor, settle_pixels
from .engine import AnalysisResult, EngineWorker
from .analyzer import AnalyzerThread, GameLogger, LoggedMove, PositionEvent, Segment


class FrameSource(Protocol):
    """Protocol for capturing a physical screen rectangle."""

    def grab(self, rect: Dict[str, int]) -> Any: ...
    def close(self) -> None: ...


class MssFrameSource:
    """Default mss-backed FrameSource."""

    def __init__(self) -> None:
        factory = getattr(mss, "MSS", None) or mss.mss
        self._sct = factory()

    def __enter__(self) -> "MssFrameSource":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()

    def grab(self, rect: Dict[str, int]) -> Any:
        return self._sct.grab(rect)

    def close(self) -> None:
        try:
            self._sct.close()
        except Exception:
            pass


class _BgRaShot:
    """mss ScreenShot-compatible wrapper around a BGR ndarray."""

    def __init__(self, bgr: np.ndarray) -> None:
        h, w = bgr.shape[:2]
        self.width = int(w)
        self.height = int(h)
        bgra = np.empty((h, w, 4), dtype=np.uint8)
        bgra[:, :, :3] = bgr
        bgra[:, :, 3] = 255
        self.bgra = bgra.tobytes()


class ReplayFrameSource:
    """FrameSource backed by recorded BGR frames."""

    def __init__(self, frames: Sequence[np.ndarray]) -> None:
        self._frames = list(frames)
        self._idx = 0

    def __enter__(self) -> "ReplayFrameSource":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()

    def grab(self, rect: Dict[str, int]) -> _BgRaShot:
        if not self._frames:
            raise RuntimeError("ReplayFrameSource has no frames")
        frame = self._frames[min(self._idx, len(self._frames) - 1)]
        self._idx += 1
        return _BgRaShot(frame)

    def close(self) -> None:
        pass


class FrameWriter(QThread):
    """Bounded async PNG writer for session recording (drops oldest/incoming when full, never blocks)."""

    def __init__(self, frames_dir: str, max_frames: int = SESSION_FRAME_CAP,
                 queue_cap: int = 32, max_bytes: int = 1_000_000) -> None:
        super().__init__()
        self.frames_dir = str(frames_dir)
        self.max_frames = max(1, int(max_frames))
        self.max_bytes = int(max_bytes)
        self._q: "queue.Queue[Optional[Tuple[int, np.ndarray]]]" = queue.Queue(maxsize=max(1, int(queue_cap)))
        self._stop = False
        self.dropped = 0
        self.written: List[str] = []

    def enqueue(self, frame_idx: int, bgr: np.ndarray) -> bool:
        if self._stop:
            return False
        try:
            self._q.put_nowait((int(frame_idx), bgr.copy()))
            return True
        except queue.Full:
            self.dropped += 1
            return False

    def cancel(self) -> None:
        self._stop = True
        try:
            self._q.put_nowait(None)
        except queue.Full:
            pass

    def _encode_capped(self, bgr: np.ndarray) -> Optional[bytes]:
        cur = bgr
        for _ in range(5):
            ok, buf = cv2.imencode(".png", cur)
            if not ok:
                return None
            raw = buf.tobytes()
            if len(raw) <= self.max_bytes:
                return raw
            h, w = cur.shape[:2]
            if min(h, w) <= 128:
                return raw
            cur = cv2.resize(cur, (max(1, int(w * 0.7)), max(1, int(h * 0.7))), interpolation=cv2.INTER_AREA)
        return raw

    def run(self) -> None:
        os.makedirs(self.frames_dir, exist_ok=True)
        while True:
            try:
                item = self._q.get(timeout=0.2)
            except queue.Empty:
                if self._stop:
                    break
                continue
            if item is None:
                break
            frame_idx, bgr = item
            raw = self._encode_capped(bgr)
            if raw is None:
                continue
            path = os.path.join(self.frames_dir, f"{frame_idx:05d}.png")
            try:
                with open(path, "wb") as fh:
                    fh.write(raw)
                self.written.append(path)
                while len(self.written) > self.max_frames:
                    old = self.written.pop(0)
                    try:
                        os.remove(old)
                    except OSError:
                        pass
            except OSError:
                pass


class SessionRecorder:
    """Records read frames, pipeline events, and metadata to DATA_DIR/sessions/<timestamp>/."""

    def __init__(self, session_dir: Optional[str] = None, max_frames: int = SESSION_FRAME_CAP) -> None:
        if session_dir is None:
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            session_dir = os.path.join(SESSIONS_DIR, stamp)
        self.session_dir = str(session_dir)
        self.frames_dir = os.path.join(self.session_dir, "frames")
        self.events_path = os.path.join(self.session_dir, "events.jsonl")
        self.meta_path = os.path.join(self.session_dir, "meta.json")
        self.max_frames = int(max_frames)
        self._lock = threading.Lock()
        self._writer: Optional[FrameWriter] = None
        self._meta_written = False
        self.active = False

    def start(self, geom: Optional[BoardGeometry] = None) -> None:
        os.makedirs(self.frames_dir, exist_ok=True)
        if self._writer is None:
            self._writer = FrameWriter(self.frames_dir, max_frames=self.max_frames)
            self._writer.start()
        self.active = True
        self.write_meta(geom)

    def write_meta(self, geom: Optional[BoardGeometry] = None) -> None:
        if not self.active:
            return
        meta = {
            "app_version": APP_VERSION,
            "platform": platform.platform(),
            "python": sys.version.split()[0],
            "created": datetime.now().isoformat(timespec="seconds"),
            "cfg": scrub_home_paths(dict(cfg.v)),
            "geometry": (
                {
                    "logical": list(geom.logical),
                    "physical": list(geom.physical),
                    "square_logical": float(geom.square_logical),
                    "square_physical": float(geom.square_physical),
                    "dpr": float(geom.dpr),
                    "method": str(geom.method),
                    "score": float(geom.score),
                }
                if geom is not None
                else None
            ),
        }
        with self._lock:
            with open(self.meta_path, "w", encoding="utf-8") as fh:
                json.dump(meta, fh, indent=2)
            self._meta_written = True

    def record_frame(self, frame_idx: int, bgr: np.ndarray) -> None:
        if not self.active or self._writer is None:
            return
        self._writer.enqueue(frame_idx, bgr)

    def record_event(self, payload: Dict[str, Any]) -> None:
        if not self.active:
            return
        os.makedirs(self.session_dir, exist_ok=True)
        rec = {"ts": time.time(), **payload}
        with self._lock:
            with open(self.events_path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")

    def record_engine_result(self, res: AnalysisResult) -> None:
        if not self.active:
            return
        top = res.lines[0] if res.lines else None
        self.record_event({
            "kind": "engine_result",
            "seq": int(res.seq),
            "purpose": str(res.purpose),
            "key": str(res.key),
            "depth": int(res.depth),
            "elapsed": round(float(res.elapsed), 4),
            "cached": bool(res.cached),
            "top_move": top.moves[0].uci() if (top and top.moves) else "",
            "cp_white": res.cp_white,
        })

    def stop(self) -> None:
        self.active = False
        w, self._writer = self._writer, None
        if w is not None:
            w.cancel()
            w.wait(3000)
            if w.dropped:
                file_log(f"Session recorder dropped {w.dropped} frame(s) due to full writer queue.")


def _event_summary(ev: PositionEvent) -> Dict[str, Any]:
    return {
        "seq": int(ev.seq),
        "placement": str(ev.placement),
        "turn_known": bool(ev.turn_known),
        "turn_source": str(ev.turn_source),
        "move": ev.move.uci() if ev.move is not None else "",
        "gap": bool(ev.gap),
        "changed": bool(ev.changed),
        "wants_arrows": bool(ev.wants_arrows),
        "result": str(ev.result),
    }


class _ReplayStubPredictor:
    """Returns recorded (fen, confidence) per frame index for deterministic headless replay."""

    def __init__(self, frame_records: Sequence[Dict[str, Any]]) -> None:
        self._by_idx: Dict[int, Dict[str, Any]] = {}
        self._seq: List[Dict[str, Any]] = []
        for rec in frame_records:
            fidx = rec.get("frame_idx")
            if fidx is not None:
                self._by_idx[int(fidx)] = rec
            self._seq.append(rec)
        self._pos = 0

    def predict_for(self, frame_idx: int) -> SimpleNamespace:
        rec = self._by_idx.get(int(frame_idx))
        if rec is None:
            rec = self._seq[min(self._pos, len(self._seq) - 1)]
        self._pos += 1
        return SimpleNamespace(
            fen=str(rec.get("fen", "")),
            confidence=float(rec.get("confidence", 0.0)),
        )

    def predict(self, _pil_image) -> SimpleNamespace:
        rec = self._seq[min(self._pos, len(self._seq) - 1)]
        self._pos += 1
        return SimpleNamespace(
            fen=str(rec.get("fen", "")),
            confidence=float(rec.get("confidence", 0.0)),
        )


class _NoopWorker:
    """Minimal EngineWorker stand-in for --no-engine headless replay."""

    def __init__(self) -> None:
        self.submitted: List[List[Any]] = []

    def submit(self, jobs) -> None:
        self.submitted.append(list(jobs))

    def stop(self) -> None:
        pass


def replay_session(
    session_dir: str,
    no_engine: bool = True,
    expect_path: Optional[str] = None,
    live_predictor: bool = False,
) -> Tuple[int, List[str]]:
    """Headlessly replay a recorded session through AnalyzerThread._recognise_and_confirm -> _confirm -> _publish."""
    sdir = pathlib.Path(session_dir)
    meta_p = sdir / "meta.json"
    ev_p = pathlib.Path(expect_path) if expect_path else (sdir / "events.jsonl")
    frames_dir = sdir / "frames"

    if not ev_p.exists():
        return 1, [f"Replay error: events file not found: {ev_p}"]

    meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
    recorded_raw = [json.loads(line) for line in ev_p.read_text(encoding="utf-8").splitlines() if line.strip()]
    frame_events = [r for r in recorded_raw if r.get("kind") in (None, "frame")]
    expected_published = [r["published"] for r in frame_events if r.get("published") is not None]

    frame_paths = sorted(frames_dir.glob("*.png"))
    if not frame_paths:
        return 1, [f"Replay error: no frames found in {frames_dir}"]

    frames: List[Tuple[int, np.ndarray]] = []
    for p in frame_paths:
        img = cv2.imread(str(p), cv2.IMREAD_COLOR)
        if img is None:
            return 1, [f"Replay error: failed to read frame {p}"]
        try:
            idx = int(p.stem)
        except ValueError:
            idx = len(frames) + 1
        frames.append((idx, img))

    geom_d = meta.get("geometry") or {}
    dpr = float(geom_d.get("dpr", 1.0) or 1.0)
    logical = tuple(geom_d.get("logical") or (0, 0, 640, 640))
    physical = tuple(geom_d.get("physical") or (0, 0, 640, 640))
    geom = BoardGeometry(
        logical=logical,
        physical=physical,
        square_logical=float(geom_d.get("square_logical", logical[2] / 8.0)),
        square_physical=float(geom_d.get("square_physical", physical[2] / 8.0)),
        dpr=dpr,
        method=str(geom_d.get("method", "replay")),
        timestamp=time.time(),
        score=float(geom_d.get("score", 1.0)),
    )

    worker: Any = _NoopWorker()
    engine = None
    if not no_engine:
        sf_path = str(cfg["stockfish_path"] or "")
        if sf_path and os.path.isfile(sf_path):
            try:
                from .engine import open_engine_tier
            except ImportError:
                open_engine_tier = globals()["open_engine_tier"]
            engine = open_engine_tier(sf_path, 0)
            worker = EngineWorker(engine)
            worker.start()

    predictor: Any = get_predictor() if live_predictor else _ReplayStubPredictor(frame_events)
    rfs = ReplayFrameSource([bgr for _idx, bgr in frames])

    replayed_published: List[Dict[str, Any]] = []
    replayed_logs: List[str] = []

    class _HeadlessPredAdapter:
        def __init__(self, inner) -> None:
            self._inner = inner
            self.cur_idx = 0

        def predict(self, pil_img):
            if hasattr(self._inner, "predict_for"):
                return self._inner.predict_for(self.cur_idx)
            return self._inner.predict(pil_img)

    pred_adapter = _HeadlessPredAdapter(predictor)
    th = AnalyzerThread(logical, dpr, worker, frame_source_factory=lambda: rfs, predictor_override=pred_adapter)
    th._geom = geom
    th._stored = None
    th.position_confirmed.connect(lambda ev: replayed_published.append(_event_summary(ev)))
    th.log_message.connect(lambda msg: replayed_logs.append(msg))

    try:
        for fidx, bgr in frames:
            pred_adapter.cur_idx = fidx
            small = settle_pixels(bgr)
            t = time.perf_counter()
            th._recognise_and_confirm(rfs, pred_adapter, bgr, small, 1.0, t, t, t, float(fidx), queued=False)
    finally:
        if hasattr(worker, "stop"):
            worker.stop()
        if isinstance(worker, EngineWorker):
            worker.wait(2000)
        if engine is not None:
            try:
                engine.quit()
            except Exception:
                pass

    # Compare replayed published events vs expected
    diffs: List[str] = []
    if len(replayed_published) != len(expected_published):
        diffs.append(
            f"Published event count mismatch: replayed {len(replayed_published)} vs expected {len(expected_published)}"
        )
    for i, (rep, exp) in enumerate(zip(replayed_published, expected_published)):
        for field_name in ("placement", "turn_known", "turn_source", "move", "gap", "wants_arrows", "result"):
            if rep.get(field_name) != exp.get(field_name):
                diffs.append(
                    f"Event #{i} {field_name} changed: expected {exp.get(field_name)!r}, got {rep.get(field_name)!r}"
                )

    lines = [
        f"Replayed {len(frames)} frame(s), {len(replayed_published)} published event(s) (expected {len(expected_published)})."
    ]
    if diffs:
        lines.extend(diffs)
        return 1, lines
    lines.append("Replay parity OK (0 differences).")
    return 0, lines


def _home_variants() -> List[str]:
    home = os.path.expanduser("~")
    if not home or home == "~":
        return []
    variants = {
        home,
        os.path.abspath(home),
        home.replace("\\", "/"),
        home.replace("/", "\\"),
    }
    return sorted((v for v in variants if len(v) > 2), key=len, reverse=True)


def scrub_home_paths(obj: Any) -> Any:
    """Recursively replace home-directory paths with '~' and redact secret-looking keys."""
    variants = _home_variants()

    def scrub_str(s: str) -> str:
        out = s
        for hv in variants:
            if sys.platform == "win32":
                out = re.sub(re.escape(hv), "~", out, flags=re.IGNORECASE)
            else:
                out = out.replace(hv, "~")
        return out

    if isinstance(obj, str):
        return scrub_str(obj)
    if isinstance(obj, dict):
        cleaned: Dict[str, Any] = {}
        for k, v in obj.items():
            kl = str(k).lower()
            if any(tok in kl for tok in ("secret", "password", "token", "api_key")):
                cleaned[str(k)] = "<redacted>"
            else:
                cleaned[str(k)] = scrub_home_paths(v)
        return cleaned
    if isinstance(obj, (list, tuple)):
        return [scrub_home_paths(x) for x in obj]
    return obj


def _latest_session_dir() -> Optional[str]:
    if not os.path.isdir(SESSIONS_DIR):
        return None
    dirs = sorted(
        (os.path.join(SESSIONS_DIR, d) for d in os.listdir(SESSIONS_DIR)),
        key=lambda p: os.path.getmtime(p),
    )
    return dirs[-1] if dirs else None


def export_diagnostics_bundle(
    output_dir: Optional[str] = None,
    session_dir: Optional[str] = None,
    log_file: Optional[str] = None,
    store: Any = None,
) -> str:
    """Write a scrubbed diagnostics zip to DATA_DIR/diagnostics/ and return its path."""
    dest_dir = str(output_dir or DIAGNOSTICS_DIR)
    os.makedirs(dest_dir, exist_ok=True)
    zip_path = os.path.join(dest_dir, f"chessoracle-diag-{datetime.now().strftime('%Y%m%d-%H%M%S')}.zip")

    qstore = store if store is not None else QSettings(ORG_NAME, APP_NAME)
    log_src = str(log_file or LOG_FILE)
    log_lines: List[str] = []
    if os.path.isfile(log_src):
        try:
            with open(log_src, "r", encoding="utf-8", errors="replace") as fh:
                log_lines = fh.read().splitlines()[-2000:]
        except OSError:
            pass
    scrubbed_logs = [scrub_home_paths(l) for l in log_lines]
    perf_lines = [l for l in scrubbed_logs if "[PERF]" in l]

    versions = {
        "app_name": APP_NAME,
        "app_version": APP_VERSION,
        "os": platform.platform(),
        "python": sys.version,
        "qt": PYQT_VERSION_STR,
        "python_chess": getattr(chess, "__version__", "unknown"),
    }

    tracker_raw = qstore.value("tracker_state", "")
    registry_raw = qstore.value("engine_registry", "[]")
    try:
        tracker_obj = json.loads(str(tracker_raw)) if tracker_raw else {}
    except Exception:
        tracker_obj = {"raw": str(tracker_raw)}
    try:
        registry_obj = json.loads(str(registry_raw)) if registry_raw else []
    except Exception:
        registry_obj = []

    readme = (
        f"{APP_NAME} {APP_VERSION} Diagnostics Bundle\n"
        "Home directory paths have been replaced with '~'. No engine binaries are included.\n"
        "Files: versions.json, config.json, tracker_state.json, engine_registry.json,\n"
        "chessoracle.log (last 2000 lines), perf.log, and up to 10 recent recorded frames.\n"
    )

    sdir = session_dir or _latest_session_dir()
    frame_files: List[pathlib.Path] = []
    if sdir and os.path.isdir(os.path.join(sdir, "frames")):
        frame_files = sorted(pathlib.Path(os.path.join(sdir, "frames")).glob("*.png"))[-10:]

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("README.txt", readme)
        zf.writestr("versions.json", json.dumps(scrub_home_paths(versions), indent=2))
        zf.writestr("config.json", json.dumps(scrub_home_paths(dict(cfg.v)), indent=2))
        zf.writestr("tracker_state.json", json.dumps(scrub_home_paths(tracker_obj), indent=2))
        zf.writestr("engine_registry.json", json.dumps(scrub_home_paths(registry_obj), indent=2))
        zf.writestr("chessoracle.log", "\n".join(scrubbed_logs))
        zf.writestr("perf.log", "\n".join(perf_lines))
        for fp in frame_files:
            zf.write(fp, arcname=f"frames/{fp.name}")

    return zip_path


def save_game_state(logger: GameLogger, store: Any = None) -> None:
    """Persist GameLogger state as JSON in QSettings['game_state']."""
    st = store if store is not None else QSettings(ORG_NAME, APP_NAME)
    if logger.move_count == 0 and not logger.result:
        st.setValue("game_state", "")
        st.sync()
        return
    segs = []
    for seg in logger.segments:
        segs.append({
            "start_fen": seg.start_fen,
            "gap_before": bool(seg.gap_before),
            "moves": [asdict(m) for m in seg.moves],
        })
    last_placement = logger.segments[-1].board.board_fen() if logger.segments else ""
    payload = {
        "version": 1,
        "my_color": "w" if logger.my_color == chess.WHITE else "b",
        "result": str(logger.result or ""),
        "gaps": int(logger.gaps),
        "evals": dict(logger.evals),
        "best": dict(logger.best),
        "line_cp": dict(logger.line_cp),
        "edepth": dict(logger.edepth),
        "segments": segs,
        "last_placement": last_placement,
    }
    st.setValue("game_state", json.dumps(payload))
    st.sync()


def restore_game_state(logger: GameLogger, placement: str, store: Any = None) -> Optional[int]:
    """Restore GameLogger from QSettings['game_state'] if placement matches or is <=3 legal plies ahead."""
    st = store if store is not None else QSettings(ORG_NAME, APP_NAME)
    raw = str(st.value("game_state", "") or "")
    if not raw:
        return None
    try:
        data = json.loads(raw)
        if not isinstance(data, dict) or not data.get("segments"):
            return None
        segs_data = data["segments"]
        built_segs: List[Segment] = []
        for sd in segs_data:
            b = chess.Board(sd["start_fen"])
            moves: List[LoggedMove] = []
            for md in sd.get("moves", []):
                mv = chess.Move.from_uci(md["uci"])
                if mv not in b.legal_moves:
                    return None
                b.push(mv)
                moves.append(LoggedMove(
                    ply=int(md["ply"]),
                    color=bool(md["color"]),
                    san=str(md["san"]),
                    uci=str(md["uci"]),
                    key_before=str(md["key_before"]),
                    key_after=str(md["key_after"]),
                    cp_before=md.get("cp_before"),
                    cp_after=md.get("cp_after"),
                    acc=md.get("acc"),
                    label=str(md.get("label", "")),
                ))
            built_segs.append(Segment(sd["start_fen"], b, moves, bool(sd.get("gap_before", False))))

        last_seg = built_segs[-1]
        cur_p = last_seg.board.board_fen()
        extra_moves: List[chess.Move] = []
        if cur_p != placement:
            seq = None
            for mp in (1, 2, 3):
                seq = find_transition_sequence(
                    last_seg.board, placement, max_plies=mp, node_cap=5000, time_cap_s=0.1
                )
                if seq:
                    break
            if not seq:
                return None
            extra_moves = seq

        logger.active = True
        logger.armed = False
        logger.my_color = chess.WHITE if data.get("my_color", "w") == "w" else chess.BLACK
        logger.result = str(data.get("result", ""))
        logger.gaps = int(data.get("gaps", 0))
        logger.evals = {str(k): float(v) for k, v in (data.get("evals") or {}).items()}
        logger.best = {str(k): str(v) for k, v in (data.get("best") or {}).items()}
        logger.line_cp = {str(k): {str(mk): float(mv) for mk, mv in md.items()}
                          for k, md in (data.get("line_cp") or {}).items()}
        logger.edepth = {str(k): int(v) for k, v in (data.get("edepth") or {}).items()}
        logger.segments = built_segs

        for mv in extra_moves:
            color = last_seg.board.turn
            san = last_seg.board.san(mv)
            kb = last_seg.board.epd()
            last_seg.board.push(mv)
            ka = last_seg.board.epd()
            last_seg.moves.append(LoggedMove(len(last_seg.moves) + 1, color, san, mv.uci(), kb, ka))

        logger.recompute()
        logger.last_saved_moves = logger.move_count
        return logger.move_count
    except Exception:
        return None


def replay_cli(argv: Sequence[str]) -> int:
    """CLI handler for `--replay <session_dir> [--no-engine] [--expect events.jsonl] [--live-predictor]`."""
    args = list(argv)
    try:
        idx = args.index("--replay")
        session_dir = args[idx + 1]
    except (ValueError, IndexError):
        print("Usage: python Chess.py --replay <session_dir> [--no-engine] [--expect events.jsonl] [--live-predictor]",
              file=sys.stderr)
        return 2
    no_engine = "--no-engine" in args
    live_predictor = "--live-predictor" in args
    expect_path = None
    if "--expect" in args:
        ei = args.index("--expect")
        if ei + 1 < len(args):
            expect_path = args[ei + 1]
    rc, lines = replay_session(session_dir, no_engine=no_engine, expect_path=expect_path, live_predictor=live_predictor)
    for l in lines:
        print(l)
    return rc
