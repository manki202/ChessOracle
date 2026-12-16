"""chesscoach.config — mechanically split from Chess.py."""

import os
import sys
import json
import subprocess
import logging
import logging.handlers
import threading
import traceback
import dataclasses
import hashlib
from dataclasses import dataclass, field
from typing import List, Optional, Tuple
from PyQt5.QtCore import QSettings

from .constants import (
    APP_NAME, ORG_NAME, SIDE_VALUES, LIVE_GAME_MODES, DATA_DIR, LOG_FILE
)



# ─── Persistent settings (QSettings: registry on Windows) ────────────────────
DEFAULTS = {
    "stockfish_path":   "C:\\stockfish.exe",
    "engine_mode":      "stockfish",  # stockfish | maia
    "maia_path":        "maia3-uci",
    "maia_elo":         1500,
    "depth":            15,
    "multipv":          3,
    "min_conf":         70,       # percent
    "debounce":         1,        # identical reads before analysing
    "fast_queue":       True,     # queue a snapshot per detected move in fast games
    "move_gate":        True,     # only read the board once a piece move is CONFIRMED (cursor + piece checks)
    "threads":          1,
    "hash_mb":          64,
    "side":             "auto",   # auto | white | black  (explicit override)
    "arrow_opacity":    80,       # percent
    "show_arrows":      True,
    "show_eval_bar":    True,     # evaluation bar next to the board
    "hover_blur":       False,
    "hover_blur_radius": 7,
    "flash_grid":       False,     # "Grid flash" (position changed)
    "scan_anim":        False,     # "Scan animation" (every scan)
    "highlight_targets": True,
    "show_opponent":    False,    # also show the opponent's best reply
    "engine_name":      "stockfish",  # which EngineRegistry entry is active
    "engine_registry":  "[]",         # JSON list of EngineSpec (managed by EngineRegistry)
    "engine_registry_ver": 0,
    "perf_skip_identical": True,  # [PERF] never re-read a pixel-identical, already accepted frame
    "perf_downscale":   True,     # [PERF] recognise on a 512..720 px copy of the board crop (capture stays full size)
    "perf_log":         False,    # [PERF] timing lines in the log file (one per accepted read / engine result)
    "engine_budget_scale": 1.0,   # speed <-> depth: multiplies the per-candidate search budgets (0.5 .. 2.0)
    "force_orientation": "auto",  # auto | white_bottom | black_bottom (pins the overlay orientation)
    "advanced_open":    False,    # the Advanced drawer is collapsed by default
    "panel_width":      400,      # panel width in px (clamped 320..560)
    "auto_declare_mate": True,    # a checkmate on the board is declared as 1-0 / 0-1 automatically
    "eval_bar_stale_until_confirmed": True,   # the eval bar only moves once a move is confirmed
    "material_load_anim": True,   # material bar fills in on the first scan
    "log_game":         False,
    "acc_after_n":      5,
    "debug":            False,
    "debug_frames":     False,
    "keep_on_top":      True,
    "log_to_file":      True,
    "flip":             False,    # manual override: invert the detected orientation
    "show_log":         False,
    "pos_x":            -99999,
    "pos_y":            -99999,
    "fair_play_ack":    False,
    "clock_top":        "",
    "clock_bottom":     "",
    "clock_turn":       "",
    "live_game_mode":   "full",   # full | warn_only | off (fair-play mode)
    "record_session":   False,    # write frames/events.jsonl/meta.json for replay
    "site_profiles":    True,     # auto-learn & apply per-site gate/settle calibration
    "opening_feedback": True,     # show once when a logged game leaves the opening book
    "syzygy_path":      "",       # optional Syzygy tablebase directory
    "show_threats":     False,    # highlight hanging pieces and immediate captures
    "training_mode":    False,    # hide hints until a move is played or Space reveals them
    "training_stats":   "{}",     # rolling training score (JSON)
    "phantom_guard":    True,
    "eval_smoothing":   True,
    "cfg_ver":          1,
}


# keys edited in the Settings dialog (used by "Reset to defaults")
SETTING_KEYS = ("engine_name", "engine_registry", "engine_registry_ver", "stockfish_path", "engine_mode", "maia_path", "maia_elo", "threads", "hash_mb", "multipv", "side",
                "min_conf", "debounce", "arrow_opacity", "show_arrows", "show_eval_bar",
                "hover_blur", "hover_blur_radius",
                "highlight_targets", "scan_anim", "flash_grid", "show_opponent",
                "live_game_mode", "record_session", "site_profiles",
                "opening_feedback", "syzygy_path", "show_threats", "training_mode", "training_stats",
                "log_game", "acc_after_n", "debug", "debug_frames",
                "keep_on_top", "log_to_file")


class Config:
    def __init__(self):
        self._s = QSettings(ORG_NAME, APP_NAME)
        legacy = QSettings("ChessCoach", "Chess Coach")
        self.v = {}
        for k, d in DEFAULTS.items():
            try:
                if self._s.contains(k):
                    self.v[k] = self._s.value(k, d, type=type(d))
                elif legacy.contains(k):
                    self.v[k] = legacy.value(k, d, type=type(d))
                    self._s.setValue(k, self.v[k])
                else:
                    self.v[k] = d
            except Exception:
                self.v[k] = d
        # v2 migration: "side" used to be forced white/black; it is now Auto by default.
        # v3: stop gameplay-obscuring motion effects and reduce recognition debounce.
        try:
            version = int(self.v["cfg_ver"])
            if version < 2:
                self["side"] = "auto"
                version = 2
            if version < 3:
                self["hover_blur"] = False
                self["scan_anim"] = False
                self["flash_grid"] = False
                self["debounce"] = 1
                self["cfg_ver"] = 3
            if version < 4:
                # engine registry: seed Stockfish + Maia from the existing paths (nothing is lost)
                try:
                    EngineRegistry(QSettings(ORG_NAME, APP_NAME)).seed(
                        str(self.v.get("stockfish_path") or ""), str(self.v.get("maia_path") or ""))
                except Exception:
                    pass
                self._s.sync()
                self["cfg_ver"] = 4
            if version < 5:
                if self.v.get("force_orientation") not in ("auto", "white_bottom", "black_bottom"):
                    self["force_orientation"] = "auto"
                self["panel_width"] = max(320, min(560, int(self.v.get("panel_width") or 400)))
                self["cfg_ver"] = 5
            if version < 6:
                if self.v.get("live_game_mode") not in LIVE_GAME_MODES:
                    self["live_game_mode"] = "full"
                self["record_session"] = bool(self.v.get("record_session", False))
                self["cfg_ver"] = 6
            if version < 7:
                self["site_profiles"] = bool(self.v.get("site_profiles", True))
                self["cfg_ver"] = 7
            if version < 8:
                self["opening_feedback"] = bool(self.v.get("opening_feedback", True))
                self["syzygy_path"] = str(self.v.get("syzygy_path") or "")
                self["show_threats"] = bool(self.v.get("show_threats", False))
                self["training_mode"] = bool(self.v.get("training_mode", False))
                self["training_stats"] = str(self.v.get("training_stats") or "{}")
                self["cfg_ver"] = 8
        except Exception:
            pass
        if self.v.get("side") not in SIDE_VALUES:
            self.v["side"] = "auto"
        if self.v.get("live_game_mode") not in LIVE_GAME_MODES:
            self.v["live_game_mode"] = "full"

    def __getitem__(self, k):
        return self.v[k]

    def __setitem__(self, k, val):
        self.v[k] = val
        self._s.setValue(k, val)

    def sync(self):
        self._s.sync()


cfg = Config()


_file_logger = logging.getLogger("chessoracle")


def setup_file_logging():
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        h = logging.handlers.RotatingFileHandler(
            LOG_FILE, maxBytes=512 * 1024, backupCount=2, encoding="utf-8")
        h.setFormatter(logging.Formatter("%(asctime)s  %(message)s"))
        _file_logger.addHandler(h)
        _file_logger.setLevel(logging.INFO)
    except Exception:
        pass


def file_log(text):
    if cfg["log_to_file"]:
        try:
            _file_logger.info(text)
        except Exception:
            pass


def install_excepthook():
    def hook(exc_type, exc, tb):
        file_log("UNCAUGHT EXCEPTION\n" + "".join(traceback.format_exception(exc_type, exc, tb)))
        sys.__excepthook__(exc_type, exc, tb)
    sys.excepthook = hook


def maia_command(path: str):
    """Resolve the default Maia 3 command to a deterministic Python-module launcher."""
    p = str(path or "maia3-uci").strip()
    aliases = {"maia3-uci": "maia3-5m", "maia3-5m": "maia3-5m",
              "maia3-23m": "maia3-23m", "maia3-79m": "maia3-79m"}
    model = aliases.get(p.lower())
    if model:
        return [sys.executable, "-m", "maia3.uci", "--model", model, "--use-uci-history"]
    return p


@dataclass
class EngineSpec:
    name:        str
    kind:        str                       # stockfish | maia | lc0 | komodo | custom
    path_or_cmd: str = ""
    version:     str = ""
    options:     dict = field(default_factory=dict)
    sha256:      Optional[str] = None

    def resolve_cmd(self) -> List[str]:
        """The argv that starts this engine."""
        if self.kind == "maia":
            cmd = maia_command(self.path_or_cmd)
            return list(cmd) if isinstance(cmd, (list, tuple)) else [str(cmd)]
        cmd = [str(self.path_or_cmd)]
        if self.kind == "lc0" and self.options.get("weights"):
            cmd.append(f"--weights={self.options['weights']}")
        return cmd


class EngineRegistry:
    """The engines the user can pick, persisted as a JSON list in QSettings["engine_registry"].
    Pure Python (no Qt objects) - `store` only needs value()/setValue()/sync(), so tests use a fake."""
    KEY, VER_KEY, VERSION = "engine_registry", "engine_registry_ver", 1

    def __init__(self, store=None):
        self._store = store if store is not None else QSettings(ORG_NAME, APP_NAME)
        self._lock = threading.Lock()

    # persistence -------------------------------------------------------------
    def list(self) -> List[EngineSpec]:
        try:
            raw = json.loads(str(self._store.value(self.KEY, "[]") or "[]"))
        except Exception:
            raw = []
        out = []
        for d in raw if isinstance(raw, list) else []:
            try:
                out.append(EngineSpec(str(d["name"]), str(d.get("kind", "custom")), str(d.get("path_or_cmd", "")),
                                      str(d.get("version", "")), dict(d.get("options") or {}),
                                      d.get("sha256") or None))
            except Exception:
                continue
        return out

    def _save(self, specs: List[EngineSpec]) -> None:
        self._store.setValue(self.KEY, json.dumps([dataclasses.asdict(x) for x in specs]))
        self._store.sync()

    def get(self, name: str) -> Optional[EngineSpec]:
        return next((x for x in self.list() if x.name == name), None)

    def add(self, spec: EngineSpec) -> None:
        with self._lock:
            specs = [x for x in self.list() if x.name != spec.name]
            specs.append(spec)
            self._save(specs)

    def remove(self, name: str) -> bool:
        with self._lock:
            specs = self.list()
            kept = [x for x in specs if x.name != name]
            if len(kept) != len(specs):
                self._save(kept)
            return len(kept) != len(specs)

    def update_path(self, name: str, path: str, version: str = "", sha256: Optional[str] = None) -> None:
        spec = self.get(name)
        if spec is not None:
            spec.path_or_cmd, spec.version = path, version or spec.version
            spec.sha256 = sha256 if sha256 is not None else spec.sha256
            self.add(spec)

    def set_default(self, name: str) -> bool:
        spec = self.get(name)
        if spec is None:
            return False
        cfg["engine_name"] = name
        return True

    def path_of(self, kind: str = "stockfish") -> str:
        """Configured binary of the first engine of this kind (falls back to the plain cfg path)."""
        spec = next((x for x in self.list() if x.kind == kind), None)
        if spec is not None and spec.path_or_cmd:
            return spec.path_or_cmd
        return str(cfg["stockfish_path"] or "") if kind == "stockfish" else ""

    # first run: keep the paths the user already has --------------------------
    def seed(self, stockfish_path: str, maia_path: str) -> bool:
        """Seed Stockfish + Maia from the old settings ONCE. Returns True when something was seeded."""
        with self._lock:
            try:
                done = int(self._store.value(self.VER_KEY, 0) or 0) >= self.VERSION
            except Exception:
                done = False
            if done:
                return False
            specs = self.list()
            names = {x.name for x in specs}
            if "stockfish" not in names:
                specs.append(EngineSpec("stockfish", "stockfish", str(stockfish_path or "")))
            if "maia" not in names:
                specs.append(EngineSpec("maia", "maia", str(maia_path or "maia3-5m")))
            self._save(specs)
            self._store.setValue(self.VER_KEY, self.VERSION)
            self._store.sync()
            return True

    # verification --------------------------------------------------------------
    @staticmethod
    def sha256_of(path: str) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()

    @staticmethod
    def verify(spec: EngineSpec, timeout: float = 20.0, require_ready: bool = False,
               popen=None) -> Tuple[bool, str]:
        """UCI handshake ('uci' -> 'uciok', and 'isready' -> 'readyok' when required). Same Popen shape as
        validate_maia_uci; the child is always killed, so a broken binary never leaks a process."""
        popen = popen or subprocess.Popen
        proc = None
        try:
            proc = popen(spec.resolve_cmd(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, bufsize=1)
            commands = "uci\n" + ("isready\n" if require_ready else "") + "quit\n"
            output, _ = proc.communicate(commands, timeout=float(timeout))
            low = (output or "").lower()
            if "uciok" not in low:
                return False, f"{spec.name}: no 'uciok' after 'uci' - not a UCI engine (or it failed to start)."
            if require_ready and "readyok" not in low:
                hint = " Lc0 needs a network file (--weights)." if spec.kind == "lc0" else ""
                return False, f"{spec.name}: UCI ok but not ready (no 'readyok').{hint}"
            note = ""
            if spec.sha256 and spec.kind != "maia" and os.path.isfile(spec.path_or_cmd):
                try:
                    if EngineRegistry.sha256_of(spec.path_or_cmd) != spec.sha256:
                        note = " WARNING: the binary changed since it was registered."
                except OSError:
                    pass
            return True, f"{spec.name}: UCI handshake ok (uciok" + (", readyok" if require_ready else "") + ")." + note
        except subprocess.TimeoutExpired:
            return False, f"{spec.name}: UCI handshake timed out."
        except Exception as exc:
            return False, f"{spec.name}: could not start ({exc})."
        finally:
            if proc is not None:
                try:
                    if proc.poll() is None:
                        proc.kill()
                except Exception:
                    pass


engine_registry = EngineRegistry()

