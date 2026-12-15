"""chesscoach.engine — mechanically split from Chess.py."""

import os
import sys
import sysconfig
import io
import json
import time
import glob
import shutil
import subprocess
import importlib.util
import threading
import urllib.request
import urllib.error
import zipfile
from collections import OrderedDict, deque
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple
import chess
import chess.engine
from PyQt5.QtCore import QThread, QObject, QSettings, pyqtSignal

from .constants import (
    APP_NAME, ORG_NAME, MAX_ANALYSIS_SECONDS, CACHE_SIZE, BACKOFF_BASE, BACKOFF_CAP,
    SUCCESS_RESTORE_AFTER, MINIMAL_DEPTH_CAP, MAIA_ELO_MIN, MAIA_ELO_MAX, ENGINE_TIERS,
    SF_REPO_API, SF_DOWNLOAD_DIR, SF_UPDATE_CHECK_INTERVAL, ENGINE_KINDS, APP_DIR
)
from .config import (
    cfg, file_log, maia_command, EngineSpec, EngineRegistry, engine_registry
)
from .chesslogic import score_cp_white



def find_stockfish(preferred=""):
    """Look for a Stockfish executable: given path, PATH, app folder, cwd, C:\\, home."""
    cands = [preferred] if preferred else []
    w = shutil.which("stockfish")
    if w:
        cands.append(w)
    here = (os.path.dirname(sys.executable) if getattr(sys, "frozen", False)
            else APP_DIR)
    for root in (here, os.getcwd(), "C:\\", os.path.expanduser("~")):
        for pat in ("stockfish*.exe", "stockfish", os.path.join("stockfish*", "stockfish*.exe")):
            cands += sorted(glob.glob(os.path.join(root, pat)))
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return ""


def open_engine(path, threads=None, hash_mb=None):
    """Start Stockfish and apply Threads / Hash (explicit override, else from settings)."""
    eng = chess.engine.SimpleEngine.popen_uci(path)
    try:
        opts = {}
        if "Threads" in eng.options:
            opts["Threads"] = int(cfg["threads"] if threads is None else threads)
        if "Hash" in eng.options:
            opts["Hash"] = int(cfg["hash_mb"] if hash_mb is None else hash_mb)
        if opts:
            eng.configure(opts)
    except Exception as exc:
        file_log(f"Could not apply engine options: {exc}")
    return eng


def tier_limits(tier_index: int) -> Tuple[int, int]:
    """Effective (threads, hash_mb) of a tier: the cap, but never above the configured value."""
    i = max(0, min(int(tier_index), len(ENGINE_TIERS) - 1))
    tcap, hcap, _label = ENGINE_TIERS[i]
    th, hm = int(cfg["threads"]), int(cfg["hash_mb"])
    return (th if tcap is None else min(th, tcap)), (hm if hcap is None else min(hm, hcap))


def open_engine_tier(path, tier_index: int):
    """Open Stockfish clamped to ENGINE_TIERS[tier_index] caps (None = use cfg)."""
    th, hm = tier_limits(tier_index)
    return open_engine(path, th, hm)


def maia_installed() -> bool:
    try:
        return importlib.util.find_spec("maia3") is not None
    except Exception:
        return False


def validate_maia_uci(timeout=20.0, require_ready=False) -> Tuple[bool, str]:
    """Validate Maia's UCI handshake, optionally checking model readiness."""
    cmd = [sys.executable, "-m", "maia3.uci", "--model", "maia3-5m", "--use-uci-history"]
    try:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True, bufsize=1)
        commands = "uci\n" + ("isready\n" if require_ready else "") + "quit\n"
        output, _ = proc.communicate(commands, timeout=float(timeout))
        low = (output or "").lower()
        if "uciok" not in low:
            return False, "Maia installed, but UCI handshake did not return 'uciok'."
        if require_ready and "readyok" not in low:
            return False, "Maia did not become ready after model caching (missing 'readyok')."
        return True, "Maia 3 UCI handshake validated." if not require_ready else "Maia 3 UCI readiness validated."
    except subprocess.TimeoutExpired:
        try:
            proc.kill()
        except Exception:
            pass
        return False, "Maia UCI validation timed out."
    except Exception as exc:
        return False, f"Maia UCI validation failed: {exc}"


def open_engine_maia(path: str, elo: int) -> "chess.engine.SimpleEngine":
    """Start Maia 3 UCI and apply rating options when exposed by the engine."""
    eng = chess.engine.SimpleEngine.popen_uci(maia_command(path))
    try:
        clamped = max(MAIA_ELO_MIN, min(MAIA_ELO_MAX, int(elo)))
        opts = {}
        if "SelfElo" in eng.options:
            opts["SelfElo"] = clamped
        if "OppoElo" in eng.options:
            opts["OppoElo"] = clamped
        if opts:
            eng.configure(opts)
    except Exception as exc:
        file_log(f"Could not apply Maia options: {exc}")
    return eng


def path_is_within(path: str, directory: str) -> bool:
    """Return True only when path resolves inside directory (including the directory itself)."""
    if not path:
        return False
    try:
        pth = os.path.normcase(os.path.realpath(os.path.abspath(path)))
        root = os.path.normcase(os.path.realpath(os.path.abspath(directory)))
        return os.path.commonpath((pth, root)) == root
    except (OSError, ValueError):
        return False


class MaiaInstallerThread(QThread):
    progress = pyqtSignal(str)
    finished_install = pyqtSignal(bool, str)



    def __init__(self, parent=None):
        super().__init__(parent)
        self._process = None
        self._cancel_requested = False

    def cancel(self):
        self._cancel_requested = True
        proc = self._process
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=2.0)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

    def run(self):
        self.progress.emit("Installing Maia 3 runtime with pip…")
        try:
            self._process = subprocess.Popen(
                [sys.executable, "-m", "pip", "install", "--upgrade", "maia3-runtime"],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                bufsize=1, universal_newlines=True)
            if self._process.stdout is not None:
                for line in self._process.stdout:
                    if self._cancel_requested:
                        break
                    line = line.strip()
                    if line:
                        self.progress.emit(line[-220:])
            rc = self._process.wait()
            if self._cancel_requested:
                self.finished_install.emit(False, "Installation cancelled.")
                return
            if rc != 0:
                self.finished_install.emit(False, f"pip exited with code {rc}.")
                return
            if not maia_installed():
                self.finished_install.emit(False, "pip completed, but Maia 3 could not be imported.")
                return
            valid, validation_message = validate_maia_uci(timeout=20.0)
            if not valid:
                self.finished_install.emit(False, validation_message)
                return
            # The UCI handshake does not load weights. Pre-cache the 5M model so
            # the first analysis cannot silently fail during a GUI-triggered download.
            self.progress.emit("Downloading Maia 3 5M model weights…")
            scripts_dir = sysconfig.get_path("scripts") or os.path.dirname(sys.executable)
            candidates = [
                os.path.join(scripts_dir, "maia3-cache.exe"),
                os.path.join(scripts_dir, "maia3-cache"),
                os.path.join(os.path.dirname(sys.executable), "maia3-cache.exe"),
                os.path.join(os.path.dirname(sys.executable), "maia3-cache"),
            ]
            cache_exe = next((c for c in candidates if os.path.isfile(c)), None)
            if not cache_exe:
                cache_exe = shutil.which("maia3-cache")
            if not cache_exe:
                self.finished_install.emit(False, "Maia runtime installed, but maia3-cache was not found in this Python environment.")
                return
            cache = subprocess.Popen(
                [cache_exe, "--model", "maia3-5m"],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                bufsize=1, universal_newlines=True)
            self._process = cache
            if cache.stdout is not None:
                for line in cache.stdout:
                    if self._cancel_requested:
                        break
                    line = line.strip()
                    if line:
                        self.progress.emit(line[-220:])
            rc_cache = cache.wait()
            if self._cancel_requested:
                self.finished_install.emit(False, "Maia model download cancelled.")
                return
            if rc_cache != 0:
                self.finished_install.emit(False, f"Maia runtime installed, but model download/cache failed (exit {rc_cache}). Check network/Hugging Face access.")
                return
            valid_ready, ready_message = validate_maia_uci(timeout=90.0, require_ready=True)
            if not valid_ready:
                self.finished_install.emit(False, f"5M model cached, but Maia readiness test failed: {ready_message}")
                return
            self.finished_install.emit(True, "Maia 3 runtime, 5M model cache, and UCI readiness validated.")
        except Exception as exc:
            self.finished_install.emit(False, f"Maia installation failed: {exc}")
        finally:
            self._process = None


def download_stockfish(progress_cb=None, cancel=None, skip_tag: str = "") -> Tuple[bool, str, str, str]:
    """Latest official Stockfish (Windows universal) -> SF_DOWNLOAD_DIR/stockfish.exe via a .part file.
    -> (ok, message, tag, destination). `skip_tag` equal to the latest tag = already up to date (ok, no path)."""
    def cancelled() -> bool:
        return bool(cancel is not None and cancel.is_set())
    req = urllib.request.Request(SF_REPO_API, headers={"User-Agent": "ChessOracle/2.7.5",
                                                       "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=20) as response:
        release = json.loads(response.read().decode("utf-8"))
    tag = str(release.get("tag_name") or "").strip()
    if not tag:
        return False, "No release tag found.", "", ""
    if skip_tag and tag == skip_tag:
        return True, "Stockfish is up to date.", tag, ""
    asset = next((a for a in (release.get("assets") or [])
                  if str(a.get("name", "")).lower().startswith("stockfish-windows")
                  and "universal" in str(a.get("name", "")).lower()), None)
    url = str((asset or {}).get("browser_download_url") or "")
    if not url:
        return False, "No Windows universal asset in the latest release.", tag, ""
    buf = io.BytesIO()
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "ChessOracle/2.7.5"}),
                                timeout=60) as response:
        total = int(response.headers.get("Content-Length") or 0)
        got = 0
        while True:
            if cancelled():
                return False, "Download cancelled.", tag, ""
            chunk = response.read(65536)
            if not chunk:
                break
            buf.write(chunk)
            got += len(chunk)
            if progress_cb is not None and total:
                progress_cb(int(100 * got / total))
    with zipfile.ZipFile(io.BytesIO(buf.getvalue()), "r") as archive:
        names = archive.namelist()
        # Stockfish 19+ names the universal binary stockfish-windows-...-universal.exe; it is stored as stockfish.exe
        member = next((n for n in names if os.path.basename(n).lower().startswith("stockfish-windows")
                       and "universal" in os.path.basename(n).lower()
                       and os.path.basename(n).lower().endswith(".exe")), None)
        if member is None:
            member = next((n for n in names if os.path.basename(n).lower() == "stockfish.exe"), None)
        if member is None:
            return False, "No executable in the downloaded archive.", tag, ""
        executable = archive.read(member)
    os.makedirs(SF_DOWNLOAD_DIR, exist_ok=True)
    destination = os.path.join(SF_DOWNLOAD_DIR, "stockfish.exe")
    temporary = destination + ".part"
    with open(temporary, "wb") as handle:
        handle.write(executable)
    os.replace(temporary, destination)
    return True, f"Stockfish {tag} downloaded.", tag, destination


class EngineDownloadThread(QThread):
    """Background job for the engine dialog: kind 'stockfish' downloads the latest release, 'verify' runs the
    UCI handshake (and stores the binary's sha256) for a picked / downloaded engine. cancel() stops it."""
    progress = pyqtSignal(int)
    log_line = pyqtSignal(str)
    done     = pyqtSignal(bool, str, object)          # ok, message, EngineSpec | None

    def __init__(self, job: str, spec: Optional[EngineSpec] = None, require_ready: bool = False, parent=None):
        super().__init__(parent)
        self._job, self._spec, self._ready = job, spec, require_ready
        self._cancel = threading.Event()

    def cancel(self) -> None:
        self._cancel.set()

    def run(self) -> None:
        try:
            if self._job == "stockfish":
                self.log_line.emit("Fetching the latest Stockfish release…")
                ok, msg, tag, dest = download_stockfish(self.progress.emit, self._cancel)
                if not ok or self._cancel.is_set():
                    self.done.emit(False, msg, None)
                    return
                spec = EngineSpec("stockfish", "stockfish", dest, tag)
                self.log_line.emit(msg + " Verifying…")
                ok, msg = EngineRegistry.verify(spec, timeout=20.0)
                if ok:
                    spec.sha256 = EngineRegistry.sha256_of(dest)
                self.done.emit(ok, msg, spec if ok else None)
            else:
                spec = self._spec
                self.log_line.emit(f"Verifying {spec.name}…")
                ok, msg = EngineRegistry.verify(spec, timeout=25.0, require_ready=self._ready)
                if ok and spec.kind != "maia" and os.path.isfile(spec.path_or_cmd) and not spec.sha256:
                    spec.sha256 = EngineRegistry.sha256_of(spec.path_or_cmd)
                self.done.emit(ok, msg, spec if ok else None)
        except Exception as exc:
            self.done.emit(False, f"{type(exc).__name__}: {exc}", None)


class StockfishUpdater(QObject):
    """Background checker/downloader for the native Windows universal Stockfish release."""
    log_message = pyqtSignal(str)
    installed = pyqtSignal(str)
    state_changed = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()
        self._stop_event = threading.Event()
        self._wake_event = threading.Event()
        self._thread = None
        self._skip_logged = False

    def start(self):
        if self._thread is not None and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run, daemon=True, name="stockfish-updater")
        self._thread.start()

    def check_now(self):
        self._wake_event.set()

    def stop(self):
        self._stop_event.set()
        self._wake_event.set()

    @staticmethod
    def current_state():
        st = QSettings(ORG_NAME, APP_NAME)
        tag = str(st.value("stockfish_tag", "") or "")
        path = engine_registry.path_of("stockfish")
        return tag, path

    def _run(self):
        while not self._stop_event.is_set():
            self._check_once()
            tag, path = self.current_state()
            self.state_changed.emit(tag, path)
            self._wake_event.wait(SF_UPDATE_CHECK_INTERVAL)
            self._wake_event.clear()

    def _check_once(self):
        if sys.platform != "win32":
            return
        configured_path = engine_registry.path_of("stockfish").strip()
        if configured_path and not path_is_within(configured_path, SF_DOWNLOAD_DIR):
            if not self._skip_logged:
                self._skip_logged = True
                self.log_message.emit("Stockfish auto-update skipped: a custom binary path is configured.")
            return
        try:
            settings = QSettings(ORG_NAME, APP_NAME)
            ok, _msg, tag, destination = download_stockfish(
                cancel=self._stop_event, skip_tag=str(settings.value("stockfish_tag", "") or ""))
            if not ok or not destination:
                return
            settings.setValue("stockfish_tag", tag)
            settings.setValue("stockfish_path", destination)
            settings.sync()
            engine_registry.update_path("stockfish", destination, tag)
            self.log_message.emit(
                f"Stockfish updated to {tag}. Restart the engine manually to use the new binary.")
            self.installed.emit(destination)
            self.state_changed.emit(tag, destination)
        except (urllib.error.HTTPError, urllib.error.URLError):
            return
        except Exception:
            # Background update failures must never interrupt the chess UI.
            return


class Backoff:
    """1 s, 2 s, 4 s ... capped.  fail() tells the caller whether to REPORT (first failure only)."""
    def __init__(self, base=BACKOFF_BASE, cap=BACKOFF_CAP):
        self.base, self.cap, self.count = base, cap, 0

    def fail(self) -> Tuple[bool, float]:
        first = self.count == 0
        delay = min(self.cap, self.base * (2 ** self.count))
        self.count += 1
        return first, delay

    def ok(self):
        self.count = 0


@dataclass
class Job:
    seq:     int
    board:   chess.Board
    purpose: str            # "arrows" | "eval" | "maia_eval"
    depth:   int
    multipv: int
    key:     str            # board.epd()


def analysis_cache_key(engine_mode: str, job: Job) -> tuple:
    """Cache identity includes engine mode and job purpose, not just board/depth."""
    return (str(engine_mode), str(job.purpose), job.key, int(job.depth), int(job.multipv))


@dataclass
class EngineLine:
    multipv: int
    depth:   int
    score:   Optional[chess.engine.PovScore]
    moves:   List[chess.Move]


@dataclass
class AnalysisResult:
    seq:     int
    purpose: str
    board:   chess.Board
    key:     str
    depth:   int
    lines:   List[EngineLine]
    elapsed: float
    cached:  bool = False
    partial: bool = False          # progressive result: more candidate lines are still being searched

    @property
    def cp_white(self) -> Optional[float]:
        return score_cp_white(self.lines[0].score) if self.lines else None


def _engine_lines(infos) -> List[EngineLine]:
    """Raw candidate infos -> EngineLines ordered by multipv (same shape the final result uses)."""
    return [EngineLine(int(i.get("multipv", 1)), int(i.get("depth", 0) or 0), i.get("score"), list(i["pv"]))
            for i in sorted((i for i in (infos or []) if i.get("pv")), key=lambda i: i.get("multipv", 1))]


def terminal_cp_white(b: chess.Board) -> Optional[float]:
    if not b.is_game_over():
        return None
    if b.is_checkmate():
        return -1000.0 if b.turn == chess.WHITE else 1000.0
    return 0.0


# ═══════════════════════════════════════════════════════════════════════════════
#  Engine worker — ONE analysis per position, cancellable, LRU cache
# ═══════════════════════════════════════════════════════════════════════════════
def _kill_engine_proc(eng) -> None:
    """Best-effort immediate termination of a hung or dead engine handle."""
    if eng is None:
        return
    try:
        tr = getattr(eng, "transport", None)
        if tr is not None:
            tr.kill()
    except Exception:
        pass
    for attr in ("kill", "close", "quit"):
        fn = getattr(eng, attr, None)
        if callable(fn):
            try:
                fn()
            except Exception:
                pass


class _EngineWatchdogThread(QThread):
    """Sleeps until an active engine search exceeds its no-info timeout (zero ticks when idle)."""

    def __init__(self, owner: "EngineWorker"):
        super().__init__()
        self._owner = owner
        self._stop = False

    def cancel(self) -> None:
        self._stop = True
        self._owner._wd_wake.set()

    def run(self) -> None:
        owner = self._owner
        while not self._stop and owner.running:
            with owner._lock:
                active = owner._search_active
                last_t = owner._last_info_t
                timeout = owner._watchdog_timeout
                eng = owner._search_engine
            if not active:
                owner._wd_wake.wait()
                owner._wd_wake.clear()
                continue
            rem = timeout - (time.monotonic() - last_t)
            if rem > 0:
                owner._wd_wake.wait(rem)
                owner._wd_wake.clear()
                continue
            owner._on_watchdog_timeout(eng)


class EngineWorker(QThread):
    result_ready     = pyqtSignal(object)
    busy_changed     = pyqtSignal(bool)
    log_message      = pyqtSignal(str)
    toast_message    = pyqtSignal(str)
    failed           = pyqtSignal(str)
    engine_restarted = pyqtSignal(object)

    def __init__(self, engine, tier: int = 0, watchdog_timeout: Optional[float] = None,
                 restart_factory=None):
        super().__init__()
        self.engine  = engine
        self._tier   = max(0, min(int(tier), len(ENGINE_TIERS) - 1))
        self._success_count = 0
        self._tier_bumped_for_epoch = -1     # at most one downgrade per retry burst
        self._minimal_logged = False
        self.running = True
        self._lock   = threading.Lock()
        self._wake   = threading.Event()
        self._jobs: List[Job] = []
        self._epoch  = 0
        self._an     = None
        self._cache: "OrderedDict[tuple, List[EngineLine]]" = OrderedDict()
        self._aux_engine = None                 # persistent Stockfish score engine for Maia mode
        self._aux_path = None
        self._backoff = Backoff()
        self._watchdog_timeout = (float(watchdog_timeout) if watchdog_timeout is not None
                                  else max(MAX_ANALYSIS_SECONDS * 3.0, 10.0))
        self._restart_factory = restart_factory
        self._wd_wake = threading.Event()
        self._search_active = False
        self._search_engine = None
        self._last_info_t = 0.0
        self._wd_tripped = False
        self._wd_restarts: deque = deque()
        self._wd_retried_keys: deque = deque(maxlen=64)
        self._watchdog = _EngineWatchdogThread(self)

    # thread-safe API --------------------------------------------------------
    def submit(self, jobs: Sequence[Job]):
        """Replace pending work; a running analysis of an older position is cancelled."""
        with self._lock:
            self._jobs = list(jobs)
            self._epoch += 1
            an = self._an
        if an is not None:
            try:
                an.stop()
            except Exception:
                pass
        self._wake.set()

    def stop(self):
        self.running = False
        self.submit([])
        self._watchdog.cancel()

    def _on_watchdog_timeout(self, eng) -> None:
        with self._lock:
            if not self._search_active or self._search_engine is not eng:
                return
            self._wd_tripped = True
            self._search_active = False
            an = self._an
        if an is not None:
            try:
                an.stop()
            except Exception:
                pass
        _kill_engine_proc(eng)

    # thread body ------------------------------------------------------------
    def run(self):
        self._watchdog.start()
        try:
            while self.running:
                self._wake.wait(0.25)
                while self.running:
                    with self._lock:
                        if not self._jobs:
                            self._wake.clear()
                            break
                        job = self._jobs.pop(0)
                        epoch = self._epoch
                    try:
                        self._process(job, epoch)
                    except Exception as exc:
                        self.log_message.emit(f"Engine worker error: {exc}")
                        self._retry(job, epoch, f"Engine error: {exc}")
        finally:
            self._watchdog.cancel()
            self._watchdog.wait(2000)
            aux, self._aux_engine = self._aux_engine, None
            self._aux_path = None
            if aux is not None:
                try:
                    aux.quit()
                except Exception:
                    try:
                        aux.close()
                    except Exception:
                        pass

    def _stale(self, epoch: int) -> bool:
        return (not self.running) or epoch != self._epoch

    def _process(self, job: Job, epoch: int):
        # Cache by engine mode AND analysis purpose; Stockfish, Maia, and auxiliary
        # evaluations must never reuse one another's move lines.
        ck = analysis_cache_key(cfg["engine_mode"], job)
        hit = self._cache.get(ck)
        if hit is not None:
            self._cache.move_to_end(ck)
            self.result_ready.emit(AnalysisResult(job.seq, job.purpose, job.board, job.key,
                                                  job.depth, hit, 0.0, True))
            return

        maia_eval = cfg["engine_mode"] == "maia" and job.purpose == "maia_eval"
        analysis_engine = self.engine
        if maia_eval:
            # Reuse a single auxiliary Stockfish process for Maia's centipawn bar.
            # Starting/closing it on every position was a major avoidable latency spike.
            path = str(cfg["stockfish_path"] or "")
            if self._aux_engine is None or self._aux_path != path:
                old_aux, self._aux_engine = self._aux_engine, None
                if old_aux is not None:
                    try:
                        old_aux.quit()
                    except Exception:
                        pass
                try:
                    self._aux_engine = open_engine_tier(path, 0)
                    self._aux_path = path
                except Exception as exc:
                    self._aux_path = None
                    self._retry(job, epoch, f"Stockfish eval engine unavailable: {exc}", oom=False)
                    return
            analysis_engine = self._aux_engine
        elif self.engine is None and not self._restart(epoch, downgrade=True):
            self._retry(job, epoch, "Engine restart failed; retrying.", oom=False)
            return
        else:
            analysis_engine = self.engine

        depth = job.depth
        if not maia_eval and cfg["engine_mode"] != "maia" and self._tier >= len(ENGINE_TIERS) - 1:
            depth = min(depth, MINIMAL_DEPTH_CAP)       # minimal engine must still answer in time
        if cfg["engine_mode"] != "maia":
            self._tier_bumped_for_epoch = -1            # this engine gets a fresh chance
        infos, terminated, got_info = [], False, False
        t0 = time.perf_counter()
        self.busy_changed.emit(True)
        try:
            # Candidate 1 is always the unrestricted Stockfish best move. Then
            # search candidate 2 and 3 separately, excluding earlier root moves.
            # Short time budgets keep live overlay updates responsive on low-end CPUs.
            _bs = max(0.5, min(2.0, float(cfg["engine_budget_scale"])))
            candidate_budgets = tuple(b * _bs for b in (0.45, 0.18, 0.18))
            excluded_root_moves = []
            legal_root_moves = list(job.board.legal_moves)
            target_count = (max(1, min(3, int(job.multipv))) if job.purpose == "arrows" else 1)
            for candidate_idx in range(target_count):
                if self._stale(epoch) or not legal_root_moves:
                    break
                roots = legal_root_moves if candidate_idx == 0 else [
                    mv for mv in legal_root_moves if mv not in excluded_root_moves]
                if not roots:
                    break
                limit = chess.engine.Limit(time=candidate_budgets[candidate_idx])
                with self._lock:
                    self._wd_tripped = False
                    self._search_engine = analysis_engine
                    self._last_info_t = time.monotonic()
                    self._search_active = True
                self._wd_wake.set()
                try:
                    with analysis_engine.analysis(job.board, limit, multipv=1, root_moves=roots) as an:
                        with self._lock:
                            self._an = an
                            cancelled = self._stale(epoch)
                        stopped = False
                        if cancelled:
                            an.stop()
                            stopped = True
                        for _info in an:
                            got_info = True
                            with self._lock:
                                self._last_info_t = time.monotonic()
                            if not stopped and self._stale(epoch):
                                an.stop()
                                stopped = True
                        candidate_info = (next((i for i in an.multipv if i.get("pv")), None)
                                         or (an.info if isinstance(an.info, dict) and an.info.get("pv") else None))
                        if candidate_info and candidate_info.get("pv"):
                            pv = list(candidate_info["pv"])
                            root_move = pv[0]
                            excluded_root_moves.append(root_move)
                            infos.append({"multipv": candidate_idx + 1,
                                         "depth": candidate_info.get("depth", 0),
                                         "score": candidate_info.get("score"),
                                         "pv": pv})
                finally:
                    with self._lock:
                        self._search_active = False
                        self._search_engine = None
                    self._wd_wake.set()
                if self._stale(epoch):
                    break
                # Progressive result: show line 1 (then 1+2) as soon as it is known instead of
                # waiting for all candidates, so a quick move never leaves the panel empty.
                # Search order, budgets, root-move exclusion and the final emit/cache are unchanged.
                if job.purpose == "arrows" and infos and candidate_idx < target_count - 1:
                    self.result_ready.emit(AnalysisResult(
                        job.seq, job.purpose, job.board, job.key, depth, _engine_lines(infos),
                        time.perf_counter() - t0, False, True))
        except chess.engine.EngineTerminatedError as exc:
            terminated = True
            rc = self._exit_code() if not maia_eval else None
            engine_label = "Stockfish" if maia_eval or cfg["engine_mode"] != "maia" else "Maia"
            self.log_message.emit(f"{engine_label} terminated: {exc}"
                                  f"{'' if rc is None else f' (exit code {rc})'}; restarting.")
        except Exception as exc:
            if self._backoff.count == 0:
                self.log_message.emit(f"Engine error: {exc}")
            infos = None                                # EngineError etc.: transient, never downgrades
        finally:
            with self._lock:
                self._an = None
            self.busy_changed.emit(False)

        with self._lock:
            wd_tripped = self._wd_tripped
            self._wd_tripped = False

        if wd_tripped:
            _kill_engine_proc(analysis_engine)
            now = time.monotonic()
            while self._wd_restarts and now - self._wd_restarts[0] > 60.0:
                self._wd_restarts.popleft()
            if len(self._wd_restarts) >= 3:
                self.engine = None
                with self._lock:
                    self._jobs.clear()
                self.log_message.emit("[ENGINE] watchdog restart limit reached (3/min); engine stopped.")
                self.failed.emit("Engine stopped after repeated hangs.")
                self.toast_message.emit("Engine stopped after repeated hangs.")
                return
            self._wd_restarts.append(now)
            if maia_eval:
                failed_aux, self._aux_engine = self._aux_engine, None
                self._aux_path = None
                _kill_engine_proc(failed_aux)
            elif self.running:
                self._restart(epoch, downgrade=False)
            self.log_message.emit("[ENGINE] watchdog restarted")
            self.toast_message.emit("Engine watchdog restarted")
            if self._stale(epoch):
                return
            jkey = (job.seq, job.purpose)
            with self._lock:
                if self.running and epoch == self._epoch:
                    if self._jobs:
                        self._jobs = [self._jobs[-1]]
                        self._wake.set()
                    elif jkey not in self._wd_retried_keys:
                        self._wd_retried_keys.append(jkey)
                        self._jobs.insert(0, job)
                        self._wake.set()
            return

        if terminated:
            oom = not got_info                          # died before a single info line: OOM-style
            if maia_eval:
                failed_aux, self._aux_engine = self._aux_engine, None
                self._aux_path = None
                if failed_aux is not None:
                    try:
                        failed_aux.quit()
                    except Exception:
                        pass
            if self.running and not maia_eval:
                self._restart(epoch, downgrade=(oom and cfg["engine_mode"] != "maia"))
            if self._stale(epoch):
                return
            # Maia restarts the same configured model; Maia and auxiliary eval jobs never tier down.
            self._retry(job, epoch, "Engine terminated; restarted.",
                        oom=(oom and not maia_eval and cfg["engine_mode"] != "maia"))
            return
        if self._stale(epoch):
            return                                     # superseded: drop silently
        lines: List[EngineLine] = []
        for info in sorted((i for i in (infos or []) if i.get("pv")),
                           key=lambda i: i.get("multipv", 1)):
            lines.append(EngineLine(int(info.get("multipv", 1)), int(info.get("depth", 0) or 0),
                                    info.get("score"), list(info["pv"])))
        if not lines:
            self._retry(job, epoch, "Engine analysis failed; retrying.")
            return
        self._backoff.ok()
        if depth == job.depth:                         # never cache a depth-capped result
            self._cache[ck] = lines
            while len(self._cache) > CACHE_SIZE:
                self._cache.popitem(last=False)
        self.result_ready.emit(AnalysisResult(job.seq, job.purpose, job.board, job.key, depth,
                                              lines, time.perf_counter() - t0, False))
        if cfg["engine_mode"] != "maia":
            self._after_success()

    def _retry(self, job: Job, epoch: int, message: str, oom: bool = False):
        first, delay = self._backoff.fail()
        if first:                                      # report ONCE, then stay quiet
            self.failed.emit(message)
            self.log_message.emit(message)
        bumped = oom and cfg["engine_mode"] != "maia" and self._bump_tier(epoch)
        end = time.monotonic() + delay
        while self.running and time.monotonic() < end and epoch == self._epoch:
            self.msleep(50)
        if bumped and self.running and epoch == self._epoch:
            self._restart(epoch)                       # retried job runs on the smaller engine
        with self._lock:
            if self.running and epoch == self._epoch:
                self._jobs.insert(0, job)
                self._wake.set()

    # engine tiers ------------------------------------------------------------
    def _bump_tier(self, epoch: int) -> bool:
        """One tier down (at most once per burst).  True when the tier really changed."""
        if self._tier_bumped_for_epoch == epoch:
            return False
        self._tier_bumped_for_epoch = epoch
        nxt = min(self._tier + 1, len(ENGINE_TIERS) - 1)
        if nxt == self._tier:
            return False
        self._tier, self._success_count = nxt, 0
        th, hm = tier_limits(nxt)
        self.log_message.emit(f"Stockfish failed; downgrading to tier "
                              f"'{ENGINE_TIERS[nxt][2]}' (threads={th}, hash={hm}MB).")
        if nxt == len(ENGINE_TIERS) - 1 and not self._minimal_logged:
            self._minimal_logged = True
            self.log_message.emit(f"Minimal engine tier: analysis depth capped at {MINIMAL_DEPTH_CAP}.")
        return True

    def _after_success(self):
        if self._tier == 0:
            self._success_count = 0
            return
        self._success_count += 1
        if self._success_count >= SUCCESS_RESTORE_AFTER:
            self._success_count = 0
            self._restore_tier()

    def _restore_tier(self):
        """Engine is idle after a good analysis: try one tier up (never jump straight to 0)."""
        if cfg["engine_mode"] == "maia":
            return
        target = self._tier - 1
        prev, self.engine = self.engine, None
        if prev is not None:
            try:
                prev.quit()
            except Exception:
                pass
        try:
            self.engine = open_engine_tier(cfg["stockfish_path"], target)
        except Exception as exc:
            file_log(f"Engine tier restore failed: {exc}")
            try:                                       # fall back to the tier that worked
                self.engine = open_engine_tier(cfg["stockfish_path"], self._tier)
                self.engine_restarted.emit(self.engine)
            except Exception:
                self.engine = None                     # _process() will reopen (and downgrade)
            return
        self._tier = target
        if target < len(ENGINE_TIERS) - 1:
            self._minimal_logged = False
        th, hm = tier_limits(target)
        self.engine_restarted.emit(self.engine)
        self.log_message.emit(f"Stockfish stable; restored tier '{ENGINE_TIERS[target][2]}' "
                              f"(threads={th}, hash={hm}MB).")

    def _exit_code(self):
        """Exit code of the dead engine process, if python-chess exposes it."""
        try:
            tr = getattr(self.engine, "transport", None)
            return None if tr is None else tr.get_returncode()
        except Exception:
            return None

    def _restart(self, epoch: Optional[int] = None, downgrade: bool = False) -> bool:
        prev, self.engine = self.engine, None
        if prev is not None:
            try:
                prev.quit()
            except Exception:
                pass
        if downgrade and cfg["engine_mode"] != "maia":
            self._bump_tier(self._epoch if epoch is None else epoch)
        try:
            if self._restart_factory is not None:
                self.engine = self._restart_factory(self._tier)
            elif cfg["engine_mode"] == "maia":
                self.engine = open_engine_maia(cfg["maia_path"], int(cfg["maia_elo"]))
            else:
                self.engine = open_engine_tier(cfg["stockfish_path"], self._tier)
        except Exception as exc:
            self._tier_bumped_for_epoch = -1           # the next attempt may downgrade further
            if self._backoff.count == 0:
                label = "Maia" if cfg["engine_mode"] == "maia" else "Stockfish"
                self.log_message.emit(f"{label} restart failed: {exc}")
            return False
        self.engine_restarted.emit(self.engine)
        if cfg["engine_mode"] == "maia":
            self.log_message.emit("Maia restarted.")
        else:
            self.log_message.emit("Stockfish restarted."
                                  if self._tier == 0 else
                                  f"Stockfish restarted (tier '{ENGINE_TIERS[self._tier][2]}').")
        return True

