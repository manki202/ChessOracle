"""Chess_single.py — standalone single-file build of ChessOracle."""

import os
from typing import Tuple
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
import time
import math
from typing import List, Optional, Sequence, Tuple
import chess
import sysconfig
import io
import glob
import shutil
import importlib.util
import urllib.request
import urllib.error
import zipfile
from collections import OrderedDict, deque
from dataclasses import dataclass
import chess.engine
from PyQt5.QtCore import QThread, QObject, QSettings, pyqtSignal
import itertools
import numpy as np
import cv2
from PIL import Image
from PyQt5.QtCore import QRectF, QPointF, QObject, pyqtSignal
import statistics
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any, List, Optional, Sequence, Tuple
from typing import Callable, Iterable, Optional
from typing import Dict, FrozenSet, Hashable, List, Optional, Tuple
import html as _html
from typing import Optional, Tuple
from PyQt5.QtWidgets import (
    QWidget, QPushButton, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QToolButton, QSizePolicy,
    QSpacerItem
)
from PyQt5.QtCore import (
    Qt, QRectF, QPointF, QTimer, QVariantAnimation, QEasingCurve, pyqtSignal
)
from PyQt5.QtGui import (
    QPainter, QColor, QPolygonF, QBrush, QPainterPath, QLinearGradient, QPen, QFont, QFontMetrics,
    QPalette, QPixmap, QIcon, QFontMetricsF, QCursor
)
from typing import Iterable, List, Optional, Tuple
import chess.pgn
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPen, QPainterPath
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QListWidget, QListWidgetItem,
    QWidget, QFileDialog, QApplication
)
from collections import deque
from typing import Dict, List, Optional, Tuple
import mss
from PyQt5.QtCore import QThread, pyqtSignal
import webbrowser
from typing import Optional
import chess.svg
from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QCheckBox,
    QPlainTextEdit, QLineEdit, QProgressBar, QComboBox, QDialog, QSpinBox, QFileDialog,
    QMessageBox, QGridLayout
)
from PyQt5.QtCore import Qt, QByteArray, QTimer, pyqtSignal
from PyQt5.QtGui import QPainter, QColor, QFont, QPixmap
from PyQt5.QtSvg import QSvgRenderer
from typing import List, Optional
from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import (
    Qt, QRect, QRectF, QPoint, QPointF, QTimer
)
from PyQt5.QtGui import (
    QPainter, QColor, QGuiApplication, QPolygonF, QBrush, QPainterPath, QLinearGradient, QPen,
    QFont, QFontMetrics, QImage
)
import pathlib
import platform
import queue
import re
from dataclasses import asdict
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Protocol, Sequence, Tuple
from PyQt5.QtCore import PYQT_VERSION_STR, QSettings, QThread
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QPushButton, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QCheckBox, QPlainTextEdit, QLineEdit, QToolButton, QInputDialog, QSlider, QSizePolicy,
    QComboBox, QDialog, QSpinBox, QFileDialog, QMessageBox, QShortcut, QGridLayout, QMenu
)
from PyQt5.QtCore import (
    Qt, QRect, QPoint, QTimer, QPropertyAnimation, QEasingCurve, pyqtSignal
)
from PyQt5.QtGui import QGuiApplication, QFont, QFontMetrics, QKeySequence
import tempfile
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QImage
from PyQt5.QtWidgets import QApplication, QToolTip
from PyQt5.QtGui import QFont



# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.constants
# ═══════════════════════════════════════════════════════════════════════════
# ─── Application constants ───────────────────────────────────────────────────
APP_NAME        = "ChessOracle"


APP_VERSION = "2.7.9"


ORG_NAME        = "ChessOracle"


EMPTY_PLACEMENT = "8/8/8/8/8/8/8/8"


DEPTH_MIN       = 10


DEPTH_MAX       = 20


MAX_MULTIPV     = 3


CLEAR_GRACE     = 1.5


PANEL_WIDTH     = 400


# polling
POLL_IDLE        = 0.40     # ~2.5 Hz while nothing is happening (legacy; the watch loop uses POLL_WATCH)


POLL_WATCH       = 0.09     # cheap watch poll: capture + 32x32 pixel diff, recognition only on change


POLL_PENDING     = 0.20     # faster only while a move is being confirmed


NO_BOARD_RETRY   = 1.0      # slow retry when no board is found in the selection


REFINE_PERIOD    = 6.0      # idle re-check of the board rect (moved / resized)


SETTLE_SECONDS   = 0.06   # a change must be stable this long before recognition runs


SETTLE_PIXEL_THR = 3.0    # per-square mean abs diff (0..255) above which "still moving"


SETTLE_NAP       = 0.06   # poll faster while the board is settling (settle detection only)


SETTLE_MAX_WAIT  = 2.50   # board "moving" this long without a pause -> read anyway (never starve)


SNAPSHOT_FRESHNESS = 8.0    # seconds a validated snapshot is trusted without a re-read


SNAPSHOT_MARGIN_FRAC = 0.04 # extra crop margin around the board, to keep jitter outside the read


FAIL_BACKOFF     = 3.0      # an unreadable frame is not re-read until it changes (or this long passes)


REDETECT_MIN_GAP = 3.0      # never re-detect more often than this


# fast-play snapshot queue
SHOT_POLL        = 0.035    # collector capture cadence (s)


SHOT_SETTLE      = 0.045    # a changed board must hold still this long to be queued (s)


SHOT_QUEUE_MAX   = 24       # snapshots kept (each ~1-2 MB); oldest dropped beyond this


SHOT_LAG         = 0.20     # a lone snapshot older than this means the reader is lagging


SHOT_BACKOFF_STEP = 1.5     # queue overflow: capture cadence x1.5 per overflow ...


SHOT_BACKOFF_MAX  = 3.0     # ... up to x3


SHOT_BACKOFF_SECS = 2.0     # ... for this long, then back to SHOT_POLL


SHOT_STATS_PERIOD = 10.0    # debug: queue counters (queued / replayed / skipped / dropped) logged this often


# movement gate: cursor check + piece-hover check + "did a piece really move?" before any FEN is made
GATE_MAX_HOLD     = 1.2     # a doubtful change (no clear piece move yet) is read anyway after this long (s)


GATE_CURSOR_QUIET = 0.10    # the cursor must rest this long before a change next to it is trusted (s)


GATE_PIECE_DSTD   = 14.0    # texture change (0..255 std) of a square that means "a piece left / arrived"


GATE_OCCUPIED_STD = 16.0    # texture of an occupied square (used to spot a capture: piece replaced by piece)


GATE_REPLACE_DIFF = 22.0    # mean pixel change of an occupied square that means "another piece stands here now"


GATE_JUMP_SQUARES = 6       # this many piece-level changes at once = new game / takeback / board jump


GATE_MISS_LIMIT   = 3       # piece check forced through 3x and then proven right: it does not fit this theme


# repairing reads that something drawn on the board (arrows, highlights) made illegal
REPAIR_MAX_DIFF   = 6       # squares that may differ from the nearest legal position


REPAIR_MIN_MARGIN = 2       # the runner-up must be at least this many squares worse


# board detection
GEOM_JITTER_PX = 2          # ignore rect changes <= this many logical px


MIN_SQUARE_PX  = 20         # smallest acceptable square (physical px)


MIN_CONTRAST   = 10.0       # light/dark square contrast (gray levels)


MIN_ALT_MATCH  = 0.90       # share of cells that must alternate correctly


# engine
MAX_ANALYSIS_SECONDS = 20.0  # movetime cap next to the depth limit


CACHE_SIZE           = 64    # LRU of analysed positions


BACKOFF_BASE         = 1.0


BACKOFF_CAP          = 10.0


SUCCESS_RESTORE_AFTER = 30   # successful analyses before trying one engine tier up again


MINIMAL_DEPTH_CAP     = 12   # depth ceiling while running on the "minimal" engine tier


MAIA_ELO_MIN          = 600


MAIA_ELO_MAX          = 2600


MAIA_EVAL_DEPTH       = 8


# turn tracking
GAP_RESET_LIMIT = 5          # consecutive unexplained reads (the last two identical) before the baseline is replaced


# drawing
KNIGHT_LONG_LEG_FIRST = True   # L-arrow: 2-square leg first, then the 1-square leg


HIGHLIGHT_FILL_ALPHA  = 0.40   # red target square fill


PV_OPACITY            = (1.0, 0.65, 0.50)


SWEEP_TIME            = 0.40   # scan animation length


DEBUG_KEEP            = 50     # debug frame sets kept on disk


EVAL_BAR_WIDTH        = 28     # evaluation bar window width (logical px) - same as chess.com's bar


EVAL_BAR_GAP          = 8      # gap between bar and board (logical px) - same as chess.com


SIDE_VALUES = ("auto", "white", "black")


# ─── Dark-pro colour palette ─────────────────────────────────────────────────
# chess.com dark-mode palette
C_BG        = "#262421"      # main background


C_SURFACE   = "#312E2B"      # panel / card surface


C_BORDER    = "#3C3A37"


C_BORDER_HI = "#4B4844"      # slightly lighter border for controls / hover


C_TEXT      = "#E8E8E8"


C_MUTED     = "#ABA8A3"      # secondary text (was #A0A0A0) - slightly higher contrast on #312E2B


C_FAINT     = "#8A8782"      # tertiary / idle text (was #6E6B67, ~2.9:1 on #262421; now ~4.5:1)


C_ACCENT    = "#769656"      # primary green (buttons, White advantage)


C_ACCENT_H  = "#81B64C"      # hover green


C_ACCENT_P  = "#4A783E"      # pressed green


C_GREEN_DARK = "#4A783E"     # dark green (Black / opponent)


C_HOVER_ARROW = "#000000"    # black arrow shown while hovering a move of an engine line


C_SKY       = "#38BDF8"


C_DANGER    = "#E53E3E"


C_DANGER_H  = "#C53030"


C_DANGER_P  = "#9B2C2C"


C_OK        = "#81B64C"


C_WARN      = "#D97706"


C_SCAN_WARN = "#F59E0B"


ARROW_ALPHA = 200


MOVE_TEXT = ["#FF6B6B", "#FFD700", "#4ADE80"]


CLASS_COLORS = {"forced": "#A78BFA", "brilliant": "#26C2A3", "great": "#5C9CE6", "best": "#4ADE80",
                "excellent": "#8FD14F", "good": "#86EFAC", "book": "#C9A26B",
                "inaccuracy": "#FACC15", "miss": "#F472B6", "mistake": "#FB923C",
                "blunder": "#F87171"}


ARROW_SHAFT_FRAC  = 0.18


ARROW_HEAD_W_FRAC = 0.52


ARROW_HEAD_L_FRAC = 0.42


ARROW_TAIL_INSET  = 0.10


ARROW_TIP_GAP     = 0.05


Point = Tuple[float, float]


# ─── Files, logging, engine helpers ──────────────────────────────────────────
DATA_DIR  = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "ChessOracle")


LOG_FILE  = os.path.join(DATA_DIR, "chessoracle.log")


GAMES_DIR = os.path.join(DATA_DIR, "games")


DEBUG_DIR = os.path.join(DATA_DIR, "debug")


SESSIONS_DIR = os.path.join(DATA_DIR, "sessions")


DIAGNOSTICS_DIR = os.path.join(DATA_DIR, "diagnostics")


SESSION_FRAME_CAP = 600


LIVE_GAME_MODES = ("full", "warn_only", "off")


ENGINE_TIERS = [  # (threads_cap, hash_mb_cap, label)
    (None, None, "configured"),   # use cfg values
    (2, 256, "medium"),
    (1, 64,  "low"),
    (1, 16,  "minimal"),
]


SF_REPO_API = "https://api.github.com/repos/official-stockfish/Stockfish/releases/latest"


SF_DOWNLOAD_DIR = os.path.join(DATA_DIR, "stockfish")


SF_UPDATE_CHECK_INTERVAL = 24 * 3600


def _app_dir() -> str:
    pkg_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(pkg_dir) if os.path.basename(pkg_dir) == "chesscoach" else pkg_dir


APP_DIR = _app_dir()


# ═══════════════════════════════════════════════════════════════════════════════
#  Engine registry (Stockfish / Maia / Komodo / custom UCI engines)
# ═══════════════════════════════════════════════════════════════════════════════
ENGINE_KINDS = ("stockfish", "maia", "lc0", "komodo", "custom")


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.config
# ═══════════════════════════════════════════════════════════════════════════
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


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.chesslogic
# ═══════════════════════════════════════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════
#  Scores and accuracy maths
# ═══════════════════════════════════════════════════════════════════════════════
def fmt_score(score, turn):
    """Display string of a PovScore from `turn`'s point of view."""
    if score is None:
        return "?"
    pov = score.pov(turn)
    if pov.is_mate():
        return f"#{pov.mate()}"
    return f"{pov.score() / 100:+.2f}"


def score_cp_white(score) -> Optional[float]:
    """PovScore -> centipawns from White's view, mates and big scores clamped to +-1000."""
    if score is None:
        return None
    w = score.white()
    if w.is_mate():
        m = w.mate()
        return 1000.0 if (m is not None and m > 0) else -1000.0
    cp = w.score()
    if cp is None:
        return None
    return max(-1000.0, min(1000.0, float(cp)))


def pov_cp(cp_white: float, color: bool) -> float:
    return cp_white if color == chess.WHITE else -cp_white


def win_pct(cp: float) -> float:
    cp = max(-1000.0, min(1000.0, cp))
    return 50.0 + 50.0 * (2.0 / (1.0 + math.exp(-0.00368208 * cp)) - 1.0)


_WIN_SPAN = win_pct(1000.0) - 50.0          # win_pct() never reaches 100 -> stretch to the bar ends


def eval_bar_fraction(cp) -> float:
    """White's share (0..1) of the evaluation bar, from win_pct(); +-1000 cp fill the bar."""
    if cp is None:
        return 0.5
    f = 0.5 + 0.5 * (win_pct(float(cp)) - 50.0) / _WIN_SPAN
    return round(max(0.0, min(1.0, f)), 10)


def expected_points(cp: Optional[float], mate_in: Optional[int] = None,
                    perspective: bool = chess.WHITE) -> float:
    """ChessOracle EP convention: result is in [0,1] for `perspective`."""
    if mate_in is not None:
        ep = 1.0 if mate_in > 0 else 0.0
        return ep if perspective == chess.WHITE else 1.0 - ep
    if cp is None:
        return 0.5
    cp = max(-10000.0, min(10000.0, float(cp)))
    if perspective == chess.BLACK:
        cp = -cp
    return 1.0 / (1.0 + math.exp(-0.00368208 * cp))


def move_accuracy(win_before: float, win_after: float) -> float:
    """Chess.com-compatible accuracy curve; inputs may be EP loss or legacy win-% values."""
    if 0.0 <= win_before <= 1.0 and 0.0 <= win_after <= 1.0:
        loss = max(0.0, win_before - win_after)
        loss_pct = 100.0 * loss
    else:
        loss_pct = max(0.0, float(win_before) - float(win_after))
    if loss_pct <= 0.0:
        return 100.0
    acc = 103.1668 * math.exp(-0.04354 * loss_pct) - 3.1669
    return max(0.0, min(100.0, acc))


def weighted_accuracy(values: Sequence[float]) -> Optional[float]:
    """Volatility-weighted mean, plus arithmetic/harmonic blend for stable game summaries."""
    xs = [float(v) for v in values if v is not None]
    if not xs:
        return None
    if len(xs) == 1:
        return max(0.0, min(100.0, xs[0]))
    mean = sum(xs) / len(xs)
    variance = sum((x - mean) * (x - mean) for x in xs) / len(xs)
    volatility = min(20.0, math.sqrt(variance) / 10.0)
    weighted = sum(v * (1.0 + (100.0 - v) / 100.0) for v in xs) / sum(
        1.0 + (100.0 - v) / 100.0 for v in xs)
    harmonic = len(xs) / sum(1.0 / max(0.01, v) for v in xs)
    blend = (0.55 * mean + 0.25 * weighted + 0.20 * harmonic)
    return max(0.0, min(100.0, blend * (1.0 - min(0.08, volatility * 0.01))))


_PIECE_VAL = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 100}


def _swap_gain(target: int, attackers: List[int], defenders: List[int]) -> int:
    """Net material the side owning `attackers` wins by starting a capture sequence on a square
    (classic swap list, cheapest piece first, no x-rays; either side may stop)."""
    a, d, gains, cur = sorted(attackers), sorted(defenders), [], target
    while a:
        gains.append(cur)
        cur = a.pop(0)
        a, d = d, a
    v = 0
    for g in reversed(gains):
        v = max(0, g - v)
    return v


def is_sacrifice(board_before: chess.Board, move: chess.Move) -> bool:
    """True when the move leaves a knight/bishop/rook/queen where it nets >= 2 points of material
    for the opponent (and the move itself did not win that material back)."""
    piece = board_before.piece_at(move.from_square)
    if piece is None or piece.piece_type in (chess.PAWN, chess.KING):
        return False
    captured = board_before.piece_at(move.to_square)
    got = _PIECE_VAL.get(captured.piece_type, 0) if captured else 0
    after = board_before.copy(stack=False)
    after.push(move)
    to = move.to_square
    opp, mine = after.turn, not after.turn
    att = [_PIECE_VAL[after.piece_type_at(q)] for q in after.attackers(opp, to)]
    if not att:
        return False
    dfn = [_PIECE_VAL[after.piece_type_at(q)] for q in after.attackers(mine, to)]
    lost = _swap_gain(_PIECE_VAL[piece.piece_type], att, dfn)
    return lost >= 2 and (got - lost) <= -2


def is_book_line(ucis: Sequence[str]) -> bool:
    """True while the moves played so far are still a known opening line."""
    n = len(ucis)
    if not (0 < n <= 16):
        return False
    seq = tuple(ucis)
    return any(len(pre) >= n and pre[:n] == seq for pre in _OPENING_PREFIXES)


def classify_move_ex(loss: float, is_best: bool, *, sacrifice: bool = False, wb: float = 50.0,
                     wa: float = 50.0, gap: Optional[float] = None, book: bool = False,
                     forced: bool = False, miss: bool = False, ep_loss: Optional[float] = None) -> str:
    """loss / wb / wa / gap are win-% points from the mover's point of view.
    book       -> a known opening move
    brilliant  -> (near-)best move that sacrifices material, mover is not already winning big and
                  is not worse afterwards
    great      -> the best move when the next-best candidate is clearly worse (gap) and the game
                  was still undecided
    otherwise the usual best / excellent / good / inaccuracy / mistake / blunder by win-% loss."""
    if forced:
        return "forced"
    if book:
        return "book"
    if is_best or loss <= 0.4:
        if sacrifice and loss <= 1.0 and wb <= 80.0 and wa >= 45.0:
            return "brilliant"
        if gap is not None and gap >= 15.0 and wb <= 90.0:
            return "great"
    if miss:
        return "miss"
    if is_best or loss <= 0.4:
        return "best"
    return classify_move(loss, False)


def classify_move(loss: float, is_best: bool) -> str:
    if is_best:
        return "best"
    if loss < 2.0:
        return "excellent"
    if loss < 5.0:
        return "good"
    if loss < 10.0:
        return "inaccuracy"
    if loss < 20.0:
        return "mistake"
    return "blunder"


def game_phase(board: chess.Board, ply: int = 0) -> str:
    """Material-aware phase label used for Opening/Middlegame/Endgame accuracy."""
    if board is None:
        return "opening"
    occupied = board.occupied_co[chess.WHITE] | board.occupied_co[chess.BLACK]
    piece_count = chess.popcount(occupied)
    queens = len(board.pieces(chess.QUEEN, chess.WHITE)) + len(board.pieces(chess.QUEEN, chess.BLACK))
    if piece_count >= 14 and queens >= 1:
        return "opening" if ply <= 12 else "middlegame"
    if piece_count <= 10 or (piece_count <= 12 and queens == 0):
        return "endgame"
    return "middlegame"


# ═══════════════════════════════════════════════════════════════════════════════
#  Game state: side to move from the move history
# ═══════════════════════════════════════════════════════════════════════════════
_STRUCT_BAD = (chess.STATUS_BAD_CASTLING_RIGHTS | chess.STATUS_INVALID_EP_SQUARE)


def infer_castling_fen(b: chess.Board) -> str:
    s = ""
    wr, br = chess.Piece(chess.ROOK, chess.WHITE), chess.Piece(chess.ROOK, chess.BLACK)
    if b.king(chess.WHITE) == chess.E1:
        if b.piece_at(chess.H1) == wr:
            s += "K"
        if b.piece_at(chess.A1) == wr:
            s += "Q"
    if b.king(chess.BLACK) == chess.E8:
        if b.piece_at(chess.H8) == br:
            s += "k"
        if b.piece_at(chess.A8) == br:
            s += "q"
    return s or "-"


def board_from_placement(placement: str, turn: bool = chess.WHITE) -> chess.Board:
    b = chess.Board(placement + (" w" if turn == chess.WHITE else " b") + " - - 0 1")
    b.set_castling_fen(infer_castling_fen(b))
    return b


def _status_ok(b: chess.Board) -> bool:
    return (int(b.status()) & ~int(_STRUCT_BAD)) == 0


def determine_turn(b: chess.Board) -> Tuple[Optional[bool], str]:
    """Turn from the position alone: start position, or only one side can legally be to move."""
    if b.board_fen() == chess.STARTING_BOARD_FEN:
        return chess.WHITE, "start"
    ok = []
    for c in (chess.WHITE, chess.BLACK):
        t = b.copy(stack=False)
        t.turn = c
        t.ep_square = None
        if _status_ok(t):
            ok.append(c)
    if len(ok) == 1:
        return ok[0], "legality"
    if not ok:
        return None, "illegal"
    return None, "unknown"


def position_is_legal(b: chess.Board) -> bool:
    return determine_turn(b)[1] != "illegal"


def find_transition(board: chess.Board, placement: str) -> Optional[chess.Move]:
    """The single legal move that turns `board` into `placement` (castling, e.p., promotion incl.)."""
    t = board.copy(stack=False)
    hits = []
    for mv in list(t.legal_moves):
        t.push(mv)
        if t.board_fen() == placement:
            hits.append(mv)
        t.pop()
    return hits[0] if len(hits) == 1 else None


def diff_squares(a_placement: str, b_placement: str) -> List[str]:
    """Square-level difference between two piece placements: ['b4 (P) -> (empty)', ...]."""
    a, b = chess.Board(None), chess.Board(None)
    a.set_board_fen(a_placement)
    b.set_board_fen(b_placement)
    out = []
    for sq in chess.SQUARES:
        pa, pb = a.piece_at(sq), b.piece_at(sq)
        if pa != pb:
            out.append(f"{chess.square_name(sq)} ({pa.symbol() if pa else ''}) -> "
                       f"({pb.symbol() if pb else 'empty'})")
    return out


def describe_gap(prev: chess.Board, placement: str) -> List[str]:
    """Why a read is not one legal move: which squares differ and which legal moves come closest."""
    lines = ["[GAP] diff squares: " + ("; ".join(diff_squares(prev.board_fen(), placement)) or "none")]
    try:
        t = prev.copy(stack=False)
        ranked = []
        for mv in list(t.legal_moves):
            t.push(mv)
            ranked.append((len(diff_squares(t.board_fen(), placement)), mv.uci()))
            t.pop()
        ranked.sort()
        if ranked:
            lines.append("[GAP] nearest legal transition candidates: "
                         + ", ".join(f"{u} (off by {d})" for d, u in ranked[:3]))
    except Exception:
        pass
    return lines


def find_transition_sequence(board: chess.Board, placement: str, max_plies: int = 3,
                           node_cap: int = 450, time_cap_s: float = 0.012) -> Optional[List[chess.Move]]:
    """Bounded legal recovery from missed detections; ambiguous sequences are rejected."""
    hits: List[List[chess.Move]] = []
    nodes = 0
    deadline = time.perf_counter() + max(0.001, time_cap_s)
    timed_out = False
    pos = board.copy(stack=False)
    def dfs(path: List[chess.Move], depth: int):
        nonlocal nodes, timed_out
        if nodes >= node_cap or time.perf_counter() >= deadline or len(hits) > 1:
            timed_out = nodes >= node_cap or time.perf_counter() >= deadline
            return
        nodes += 1
        if pos.board_fen() == placement:
            if path:
                hits.append(path.copy())
            return
        if depth >= max_plies:
            return
        for mv in list(pos.legal_moves):
            pos.push(mv)
            dfs(path + [mv], depth + 1)
            pos.pop()
            if nodes >= node_cap or time.perf_counter() >= deadline or len(hits) > 1:
                timed_out = nodes >= node_cap or time.perf_counter() >= deadline
                break
    dfs([], 0)
    # A capped or timed-out search is never trusted, even if it found one candidate.
    return hits[0] if len(hits) == 1 and not timed_out and nodes < node_cap else None


@dataclass
class TrackResult:
    board:      chess.Board
    prev_board: Optional[chess.Board]
    move:       Optional[chess.Move]
    gap:        bool
    changed:    bool
    turn_known: bool
    source:     str          # start | history | legality | manual | persisted | unknown
    moves_sequence: List[chess.Move] = field(default_factory=list)


@dataclass
class TrackerStore:
    """Last good baseline, persisted in QSettings ("tracker_state", JSON)."""
    placement: str = ""
    turn:      Optional[bool] = None
    source:    str = "unknown"
    ply:       int = 0
    timestamp: float = 0.0
    result:    str = ""          # declared game result for this placement ("1-0" | "0-1" | "1/2-1/2")

    def dumps(self) -> str:
        return json.dumps(dataclasses.asdict(self))

    @classmethod
    def loads(cls, text: str) -> "TrackerStore":
        d = json.loads(text)
        t = d.get("turn")
        return cls(str(d.get("placement", "")), t if t in (True, False) else None,
                   str(d.get("source", "unknown")), int(d.get("ply", 0)),
                   float(d.get("timestamp", 0.0)), str(d.get("result", "") or ""))

    def save(self):
        s = QSettings(ORG_NAME, APP_NAME)          # own instance: safe from the analyzer thread
        s.setValue("tracker_state", self.dumps())
        s.sync()

    @classmethod
    def load(cls) -> Optional["TrackerStore"]:
        try:
            raw = QSettings(ORG_NAME, APP_NAME).value("tracker_state", "", type=str)
            return cls.loads(raw) if raw else None
        except Exception:
            return None


class TurnTracker:
    """
    Remembers the previous stable position.  When the position changes it looks for
    the single legal move that explains it; the side to move is then the opponent of
    whoever just moved.  Never guesses: turn_known is False when nothing proves it
    (the user can declare it with set_turn()).
    A read that no single legal move explains is a GAP: the last good baseline (and its
    turn) is kept, and only GAP_RESET_LIMIT consecutive gaps replace it.
    """
    def __init__(self):
        self.board: Optional[chess.Board] = None
        self.turn_known = False
        self.source = "unknown"
        self.gap_count = 0
        self.result = ""              # declared result (position frozen while set)
        self.result_fen = ""

    def reset(self):
        self.board, self.turn_known, self.source = None, False, "unknown"
        self.gap_count = 0
        self.result, self.result_fen = "", ""

    def explains(self, placement: str) -> bool:
        """Would update(placement) be accepted without a gap? (same checks, no state change, no logging)"""
        if self.board is None or placement == self.board.board_fen():
            return True
        prev = self.board
        if self.turn_known:
            return (find_transition(prev, placement) is not None
                    or bool(find_transition_sequence(prev, placement, max_plies=3)))
        hits = 0
        for c in (chess.WHITE, chess.BLACK):
            t = prev.copy(stack=False)
            t.turn = c
            t.ep_square = None
            if find_transition(t, placement) is not None:
                hits += 1
        return hits == 1

    def declare_terminal(self, result: str) -> Tuple[bool, str]:
        """Declare the game over for the CURRENT position. Checkmate must really be on the board;
        a draw that no rule explains is accepted with a warning. -> (accepted, message)."""
        if self.board is None:
            return False, "No position yet."
        if result not in ("1-0", "0-1", "1/2-1/2"):
            return False, "Unknown result."
        b, warn = self.board, ""
        if result in ("1-0", "0-1"):
            t = b.copy(stack=False)
            t.turn = chess.BLACK if result == "1-0" else chess.WHITE      # the side that must be mated
            t.ep_square = None
            if not t.is_checkmate():
                file_log(f"declare_terminal({result}) rejected: not checkmate")
                return False, "Not checkmate — declare via Ctrl+W/Ctrl+B after verifying"
        elif not (b.is_stalemate() or b.is_insufficient_material() or b.is_seventyfive_moves()
                  or b.is_fivefold_repetition()):
            warn = "Draw declared although no rule makes this position drawn."
            file_log(warn)
        self.result, self.result_fen = result, b.board_fen()
        self._pre_result = (self.turn_known, self.source)
        self.turn_known, self.source = False, "result"        # game over: no side to move
        return True, warn

    def clear_override(self) -> bool:
        had = bool(self.result)
        if had and getattr(self, "_pre_result", None) is not None:
            self.turn_known, self.source = self._pre_result          # back to what was known before
        self._pre_result = None
        self.result, self.result_fen = "", ""
        return had

    def set_turn(self, color: bool) -> bool:
        """Manual declaration of the side to move for the CURRENT baseline position."""
        if self.board is None:
            return False
        self.board.turn = bool(color)
        self.board.ep_square = None
        self.turn_known, self.source = True, "manual"
        return True

    def _baseline(self, placement: str):
        b = board_from_placement(placement)
        t, src = determine_turn(b)
        if t is not None:
            b.turn = t
            b.ep_square = None
        self.board, self.turn_known, self.source = b, t is not None, src

    def update(self, placement: str) -> TrackResult:
        if self.board is None:
            self._baseline(placement)
            return TrackResult(self.board.copy(stack=False), None, None, False, True,
                               self.turn_known, self.source)
        if placement == self.board.board_fen():
            self.gap_count = 0
            return TrackResult(self.board.copy(stack=False), None, None, False, False,
                               self.turn_known, self.source)
        prev = self.board
        mv, base = None, None
        if self.turn_known:
            mv = find_transition(prev, placement)
            base = prev
        else:
            hits = []
            for c in (chess.WHITE, chess.BLACK):
                t = prev.copy(stack=False)
                t.turn = c
                t.ep_square = None
                m = find_transition(t, placement)
                if m is not None:
                    hits.append((t, m))
            if len(hits) == 1:
                base, mv = hits[0]
        if mv is not None and base is not None:
            nb = base.copy(stack=False)
            nb.push(mv)
            self.board, self.turn_known, self.source = nb, True, "history"
            self.gap_count = 0
            file_log(f"TurnTracker confirmed move {mv.uci()}; next turn {'White' if nb.turn == chess.WHITE else 'Black'}.")
            return TrackResult(nb.copy(stack=False), base.copy(stack=False), mv, False, True,
                               True, "history", [mv])
        if self.turn_known:
            seq = find_transition_sequence(prev, placement, max_plies=3)
            if seq:
                nb = prev.copy(stack=False)
                for recovered in seq:
                    nb.push(recovered)
                self.board, self.turn_known, self.source = nb, True, "recovered"
                self.gap_count = 0
                file_log(f"TurnTracker recovered {len(seq)} missed ply(s): {' '.join(m.uci() for m in seq)}")
                return TrackResult(nb.copy(stack=False), prev.copy(stack=False), seq[-1], False, True,
                                  True, "recovered", seq)
        # Unexplained or ambiguous read: preserve the last good baseline and turn.
        self.gap_count += 1
        file_log(f"TurnTracker rejected position transition (gap {self.gap_count}/{GAP_RESET_LIMIT}); preserved baseline {self.board.board_fen()} and turn {'White' if self.board.turn == chess.WHITE else 'Black' if self.turn_known else 'unknown'}.")
        if self.gap_count >= GAP_RESET_LIMIT:
            self.gap_count = 0
            # Re-baseline the visual position, but do not erase the last proven turn
            # merely because recognition skipped several frames. Turn remains sticky
            # until a legal transition or explicit user correction proves otherwise.
            prior_turn, prior_known = prev.turn, self.turn_known
            self._baseline(placement)
            if prior_known and not self.turn_known:
                self.board.turn = prior_turn
                self.board.ep_square = None
                self.turn_known, self.source = True, "sticky-gap"
            return TrackResult(self.board.copy(stack=False), prev.copy(stack=False), None, True,
                               True, self.turn_known, self.source)
        return TrackResult(self.board.copy(stack=False), None, None, True, True,
                           self.turn_known, self.source)


# Small, local opening-prefix database. Recognition is deterministic and only
# enabled for games logged from the standard initial position (no external lookup).
_OPENING_PREFIXES = {
    ("e2e4", "e7e5", "g1f3", "b8c6", "f1b5"): "Ruy Lopez",
    ("e2e4", "e7e5", "g1f3", "b8c6", "f1c4"): "Italian Game",
    ("e2e4", "e7e5", "g1f3", "b8c6", "d2d4"): "Scotch Game",
    ("e2e4", "e7e5", "g1f3", "b8c6", "b1c3", "g8f6"): "Four Knights Game",
    ("e2e4", "c7c5"): "Sicilian Defense",
    ("e2e4", "e7e6"): "French Defense",
    ("e2e4", "c7c6"): "Caro-Kann Defense",
    ("e2e4", "d7d6"): "Pirc Defense",
    ("e2e4", "g7g6"): "Modern Defense",
    ("e2e4", "g8f6"): "Alekhine Defense",
    ("e2e4", "d7d5"): "Scandinavian Defense",
    ("d2d4", "d7d5", "c2c4"): "Queen's Gambit",
    ("d2d4", "g8f6", "c1f4"): "London System",
    ("d2d4", "g8f6", "c2c4", "g7g6", "b1c3", "f8g7", "e2e4", "d7d6"): "King's Indian Defense",
    ("d2d4", "g8f6", "c2c4", "e7e6", "b1c3", "f8b4"): "Nimzo-Indian Defense",
    ("d2d4", "g8f6", "c2c4", "e7e6", "g1f3", "b7b6"): "Queen's Indian Defense",
    ("d2d4", "f7f5"): "Dutch Defense",
    ("c2c4",): "English Opening",
    ("g1f3",): "Réti Opening",
    ("b2b3",): "Larsen's Opening",
}


def identify_opening(uci_moves: Sequence[str], standard_start: bool = True) -> str:
    if not standard_start or not uci_moves or len(uci_moves) > 16:
        return ""
    seq = tuple(uci_moves[:16])
    matches = [(len(prefix), name) for prefix, name in _OPENING_PREFIXES.items()
              if len(seq) >= len(prefix) and seq[:len(prefix)] == prefix]
    return max(matches, default=(0, ""))[1]


def opening_leave_status(uci_moves: Sequence[str], standard_start: bool = True) -> Optional[Tuple[int, str]]:
    """Return (ply, main_line_san) once a played sequence first leaves all known opening prefixes."""
    if not standard_start or not uci_moves:
        return None
    for ply in range(1, len(uci_moves) + 1):
        prefix = tuple(uci_moves[:ply])
        if not any(pre[:ply] == prefix for pre in _OPENING_PREFIXES if len(pre) >= ply):
            board = chess.Board()
            try:
               for uci in uci_moves[:ply - 1]:
                   board.push_uci(uci)
               main_line = ""
               matches = [(len(pre), name, pre) for pre, name in _OPENING_PREFIXES.items()
                          if len(pre) >= ply - 1 and tuple(pre[:ply - 1]) == tuple(uci_moves[:ply - 1])]
               if matches:
                   pre = max(matches, key=lambda x: x[0])[2]
                   if len(pre) >= ply:
                       main_line = board.san(chess.Move.from_uci(pre[ply - 1]))
            except Exception:
               main_line = ""
            return ply, main_line
    return None


def hanging_piece_squares(board: chess.Board, my_color: bool) -> List[chess.Square]:
    """Squares of my pieces that are attacked by an enemy piece and not defended enough."""
    result: List[chess.Square] = []
    enemy = not my_color
    for sq, piece in board.piece_map().items():
        if piece.color != my_color or piece.piece_type == chess.KING:
            continue
        attackers = board.attackers(enemy, sq)
        defenders = board.attackers(my_color, sq)
        if attackers:
            attackers_value = min(_PIECE_VAL.get(board.piece_type_at(a), 1)
                                 for a in attackers if board.piece_at(a) is not None)
            piece_value = _PIECE_VAL.get(piece.piece_type, 1)
            if attackers_value < piece_value and not defenders:
               result.append(sq)
    return result


def immediate_capture_squares(board: chess.Board, opponent_color: bool = chess.BLACK,
                              value_threshold: int = 3) -> List[chess.Square]:
    """Destinations of opponent moves that capture a piece of value >= threshold."""
    result: List[chess.Square] = []
    opponent = board.copy(stack=False)
    opponent.turn = opponent_color
    for move in opponent.legal_moves:
        captured = board.piece_at(move.to_square)
        if captured is not None and _PIECE_VAL.get(captured.piece_type, 0) >= value_threshold:
            result.append(move.to_square)
    return result


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.engine
# ═══════════════════════════════════════════════════════════════════════════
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
    req = urllib.request.Request(SF_REPO_API, headers={"User-Agent": f"{APP_NAME}/{APP_VERSION}",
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
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": f"{APP_NAME}/{APP_VERSION}"}),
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
            self.log_message.emit(f"Stockfish updated to {tag}.")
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


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.vision
# ═══════════════════════════════════════════════════════════════════════════
def cell_rect(w, h, square, flipped):
    """
    The ONE place where chess square -> pixels happens.
    w, h = overlay widget size (== detected board size).  Returns QRectF of the cell.
        sq_w = w / 8, sq_h = h / 8
        col  = file            (White bottom)   |  7 - file  (Black bottom)
        row  = 7 - rank        (White bottom)   |  rank      (Black bottom)
    centre = ((col + 0.5) * sq_w, (row + 0.5) * sq_h)
    """
    sq_w = w / 8.0
    sq_h = h / 8.0
    f = chess.square_file(square)
    r = chess.square_rank(square)
    if flipped:
        col, row = 7 - f, r
    else:
        col, row = f, 7 - r
    return QRectF(col * sq_w, row * sq_h, sq_w, sq_h)


# ─── Vision model (singleton, pre-loaded) ────────────────────────────────────
_predictor      = None


_predictor_lock = threading.Lock()


def predictor_loaded():
    return _predictor is not None


def get_predictor():
    global _predictor
    with _predictor_lock:
        if _predictor is None:
            from chessvision import BoardPredictor
            _predictor = BoardPredictor()
        return _predictor


class PreloadBridge(QObject):
    done = pyqtSignal(str)


def start_preload(bridge):
    def work():
        try:
            get_predictor()
            bridge.done.emit("")
        except Exception as exc:
            bridge.done.emit(str(exc))
    threading.Thread(target=work, daemon=True, name="chessvision-preload").start()


# ═══════════════════════════════════════════════════════════════════════════════
#  Geometry data model
# ═══════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class BoardGeometry:
    """Detected board.  `logical` drives overlays, `physical` drives mss capture."""
    logical:         Tuple[int, int, int, int]   # x, y, w, h  (Qt logical px, screen coords)
    physical:        Tuple[int, int, int, int]   # x, y, w, h  (device px, mss)
    square_logical:  float
    square_physical: float
    dpr:             float
    method:          str
    timestamp:       float
    score:           float = 0.0

    def close_to(self, other: "BoardGeometry", tol: int = GEOM_JITTER_PX) -> bool:
        return all(abs(a - b) <= tol for a, b in zip(self.logical, other.logical))


def make_geometry(region_phys: Tuple[int, int, int, int], box: Tuple[int, int, int],
                  dpr: float, method: str, score: float = 0.0) -> BoardGeometry:
    """box = (x, y, side) of the board INSIDE the captured region, in physical px."""
    bx, by, bs = box
    sx, sy = region_phys[0] + bx, region_phys[1] + by
    d = float(dpr) or 1.0
    lx, ly = int(round(sx / d)), int(round(sy / d))
    ls = max(8, int(round(bs / d)))
    # Do not round-trip the detector's physical rect through logical coordinates.
    # At fractional DPI that round-trip can move an edge or alter board size by 1+
    # physical pixels; screen capture must use the exact detected rect.
    physical = (int(sx), int(sy), int(bs), int(bs))
    return BoardGeometry((lx, ly, ls, ls), physical, ls / 8.0, bs / 8.0,
                         d, method, time.time(), float(score))


def snap_rect_to_capture_grid(rect: Tuple[int, int, int, int], dpr: float) -> Tuple[int, int, int, int]:
    """Snap a logical rect so every edge falls on a whole physical capture pixel."""
    x, y, w, h = rect
    d = float(dpr) or 1.0
    px, py, pw, ph = int(round(x * d)), int(round(y * d)), int(round(w * d)), int(round(h * d))
    return (int(round(px / d)), int(round(py / d)),
            max(1, int(round(pw / d))), max(1, int(round(ph / d))))


def rect_for_overlay(geom: "BoardGeometry") -> Tuple[int, int, int, int]:
    """
    The (x, y, w, h) a widget must be moved to so it lands exactly over the captured
    physical rect, on any devicePixelRatio.  Qt positions widgets in logical px, so
    convert the physical rect to logical using the SAME dpr the geometry was built
    with, then snap to the nearest integer.
    """
    px, py, pw, ph = geom.physical
    d = float(geom.dpr) or 1.0
    return (int(round(px / d)),
            int(round(py / d)),
            max(1, int(round(pw / d))),
            max(1, int(round(ph / d))))


def snap_board_edges(bgr: np.ndarray, box: Tuple[int, int, int], reach: int = 10,
                     min_edge: float = 20.0) -> Tuple[int, int, int]:
    """
    Snap the detected (x, y, side) to the real board edge.  The grid fit can be a few px small
    or shifted; the board border is the strongest light/dark step within `reach` px of each
    detected edge, so take that.  Conservative: any doubt -> the original box is returned.
    """
    bx, by, bs = box
    H, W = bgr.shape[:2]
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.int16)
    lo, hi = int(bs * 0.1), int(bs * 0.9)
    ys = np.arange(by + lo, by + hi)
    xs = np.arange(bx + lo, bx + hi)
    ys, xs = ys[(ys >= 0) & (ys < H)], xs[(xs >= 0) & (xs < W)]
    if len(ys) < 8 or len(xs) < 8:
        return box

    def col_edge(x):                      # step between column x-1 and x
        if x < 1 or x >= W:
            return None
        return float(np.abs(g[ys, x] - g[ys, x - 1]).mean())

    def row_edge(y):
        if y < 1 or y >= H:
            return None
        return float(np.abs(g[y, xs] - g[y - 1, xs]).mean())

    def pick(orig, fn):
        best_v, best_p = None, None
        for p in range(orig - reach, orig + reach + 1):
            v = fn(p)
            if v is not None and (best_v is None or v > best_v):
                best_v, best_p = v, p
        return best_p if best_v is not None and best_v >= min_edge else None

    L, R = pick(bx, col_edge), pick(bx + bs, col_edge)
    T, B = pick(by, row_edge), pick(by + bs, row_edge)
    if None in (L, R, T, B):
        return box
    w_, h_ = R - L, B - T
    if abs(w_ - h_) > 3:
        return box
    side = int(round((w_ + h_) / 2.0))
    if abs(side - bs) > 2 * reach or abs(L - bx) > reach or abs(T - by) > reach:
        return box
    return (int(L), int(T), side)


@dataclass
class SquareInfo:
    index: int
    name:  str
    rect:  QRectF            # overlay coordinates
    piece: Optional[str]     # piece symbol recognised there (from the FEN) or None


class BoardModel:
    """Per-square model: name, index, rect in overlay coords and recognised piece."""
    def __init__(self, w: float, h: float, flipped: bool, board: Optional[chess.Board] = None):
        self.w, self.h, self.flipped = w, h, flipped
        self.squares: List[SquareInfo] = []
        for sq in chess.SQUARES:
            pc = board.piece_at(sq) if board is not None else None
            self.squares.append(SquareInfo(sq, chess.square_name(sq),
                                           cell_rect(w, h, sq, flipped),
                                           pc.symbol() if pc else None))

    def rect(self, sq: int) -> QRectF:
        return self.squares[sq].rect

    def center(self, sq: int) -> QPointF:
        return self.squares[sq].rect.center()

    @property
    def unit(self) -> float:
        return min(self.w, self.h) / 8.0


# ═══════════════════════════════════════════════════════════════════════════════
#  Board detection inside the selection (OpenCV + numpy)
# ═══════════════════════════════════════════════════════════════════════════════
_CHK = np.fromfunction(lambda i, j: 1.0 - 2.0 * ((i + j) % 2), (8, 8))   # +1 at (0,0)


def shot_to_bgr(shot) -> np.ndarray:
    """mss ScreenShot (BGRA) -> contiguous BGR ndarray."""
    arr = np.frombuffer(shot.bgra, dtype=np.uint8).reshape(shot.height, shot.width, 4)
    return np.ascontiguousarray(arr[:, :, :3])


def bgr_to_pil(bgr: np.ndarray) -> Image.Image:
    return Image.fromarray(np.ascontiguousarray(bgr[:, :, ::-1]))


def settle_pixels(bgr: np.ndarray) -> np.ndarray:
    """Downsample the capture to 32x32 RGB; the settle test is per-square, not whole-frame."""
    return cv2.resize(bgr, (32, 32), interpolation=cv2.INTER_AREA)


def squares_moved(prev_small: Optional[np.ndarray], curr_small: np.ndarray,
                  threshold: float = SETTLE_PIXEL_THR) -> int:
    """Number of the 64 board squares whose mean abs diff exceeds `threshold`."""
    if prev_small is None or prev_small.shape != curr_small.shape:
        return 64
    d = np.abs(curr_small.astype(np.int16) - prev_small.astype(np.int16)).mean(axis=2)  # 32x32
    # each board square = 4x4 block of the 32x32 crop
    blocks = d.reshape(8, 4, 8, 4).mean(axis=(1, 3))
    return int((blocks > threshold).sum())


def cell_values(ii: np.ndarray, x0: float, y0: float, s: float) -> Optional[np.ndarray]:
    """
    8x8 'square colour' estimate for a hypothetical grid (x0, y0, side s).
    Each cell value = mean of four small patches at the cell CORNERS (pieces rarely
    reach them), read from an integral image.  None when the grid leaves the image.
    """
    H, W = ii.shape[0] - 1, ii.shape[1] - 1
    if s < 8 * 4 or x0 < 0 or y0 < 0 or x0 + s > W + 1e-6 or y0 + s > H + 1e-6:
        return None
    c = s / 8.0
    p = max(2, int(round(0.22 * c)))
    o = max(1, int(round(0.08 * c)))
    idx = np.arange(8, dtype=np.float64) * c
    acc = np.zeros((8, 8), dtype=np.float64)
    for oy in (o, c - o - p):
        py1 = np.clip(np.rint(y0 + idx + oy).astype(np.int64), 0, H)[:, None]
        py2 = np.clip(py1 + p, 0, H)
        for ox in (o, c - o - p):
            px1 = np.clip(np.rint(x0 + idx + ox).astype(np.int64), 0, W)[None, :]
            px2 = np.clip(px1 + p, 0, W)
            acc += (ii[py2, px2] - ii[py1, px2] - ii[py2, px1] + ii[py1, px1]) / float(p * p)
    return acc / 4.0


def checker_score(v: np.ndarray) -> float:
    return abs(float((v * _CHK).sum())) / 64.0


def validate_cells(v: np.ndarray) -> Tuple[bool, float, float]:
    """Alternating light/dark squares?  -> (ok, contrast, alternation match)."""
    pol = 1.0 if float((v * _CHK).sum()) >= 0 else -1.0
    mask = (_CHK * pol) > 0
    ma, mb = float(np.median(v[mask])), float(np.median(v[~mask]))
    contrast = ma - mb
    mid = (ma + mb) / 2.0
    match = float(((v > mid) == mask).mean())
    return (contrast >= MIN_CONTRAST and match >= MIN_ALT_MATCH), contrast, match


@dataclass
class DetectResult:
    x: int
    y: int
    s: int
    score: float
    method: str
    contrast: float = 0.0
    match: float = 0.0


class BoardDetector:
    """
    Finds the real 8x8 board inside a loose screenshot (margins, coordinates, UI).
    Method "grid-fit": a coarse-to-fine search over (x, y, side) that maximises the
    light/dark alternation measured at the square corners, then validated
    (alternation, contrast, square size >= MIN_SQUARE_PX).  The result is always
    SQUARE (aspect = 1 by construction).
    """

    @staticmethod
    def detect(bgr: np.ndarray, hint: Optional[Tuple[int, int, int]] = None,
               extra_hints: Sequence[Tuple[int, int, int]] = ()) -> Optional[DetectResult]:
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        H, W = gray.shape
        if min(H, W) < 8 * MIN_SQUARE_PX:
            return None
        ii = cv2.integral(gray, sdepth=cv2.CV_64F)

        seeds = []
        if hint is not None:
            seeds.append(("grid-refine", hint))
        for h in extra_hints:
            seeds.append(("chessvision-bbox", h))
        for method, seed in seeds:
            r = BoardDetector._try_seed(ii, seed, method, 4)
            if r is not None:
                return r

        f = min(1.0, 256.0 / max(H, W))
        small = gray if f >= 1.0 else cv2.resize(
            gray, (max(1, int(W * f)), max(1, int(H * f))), interpolation=cv2.INTER_AREA)
        c_min = max(2, int(math.ceil(MIN_SQUARE_PX * f)))
        c_max = min(small.shape) // 8
        if c_max < c_min:
            return None
        best = None
        step0 = max(4, 2 * int(math.ceil(1.0 / f)))
        for _score, c, x, y in BoardDetector._coarse(small, c_min, c_max):
            seed = (int(round(x / f)), int(round(y / f)), int(round(8 * c / f)))
            r = BoardDetector._try_seed(ii, seed, "grid-fit", step0)
            if r is not None and (best is None or r.score > best.score):
                best = r
        return best

    @staticmethod
    def _coarse(small: np.ndarray, c_min: int, c_max: int, keep: int = 3):
        """For every integer cell size, the best (x0, y0) by vectorised corner-patch contrast."""
        H, W = small.shape
        ii = cv2.integral(small, sdepth=cv2.CV_64F)
        found = []
        for c in range(c_min, c_max + 1):
            s = 8 * c
            if s > H or s > W:
                break
            p = max(2, int(round(0.22 * c)))
            o = max(1, int(round(0.08 * c)))
            M = (ii[p:, p:] - ii[:-p, p:] - ii[p:, :-p] + ii[:-p, :-p]) / float(p * p)
            ny, nx = H - s + 1, W - s + 1
            S = np.zeros((ny, nx), dtype=np.float64)
            offs = (o, c - o - p)
            for i in range(8):
                for j in range(8):
                    sign = 1.0 if (i + j) % 2 == 0 else -1.0
                    for oy in offs:
                        for ox in offs:
                            y, x = i * c + oy, j * c + ox
                            S += sign * M[y:y + ny, x:x + nx]
            S = np.abs(S) / 256.0
            k = int(np.argmax(S))
            y0, x0 = divmod(k, S.shape[1])
            found.append((float(S[y0, x0]), c, int(x0), int(y0)))
        found.sort(reverse=True)
        picked = []
        for cand in found:
            sc, c, x, y = cand
            dup = False
            for _s2, c2, x2, y2 in picked:
                if abs((x + 4 * c) - (x2 + 4 * c2)) < 0.3 * 8 * c and \
                   abs((y + 4 * c) - (y2 + 4 * c2)) < 0.3 * 8 * c and abs(c - c2) <= 0.25 * c:
                    dup = True
                    break
            if not dup:
                picked.append(cand)
            if len(picked) >= keep:
                break
        return picked

    @staticmethod
    def _refine(ii: np.ndarray, x: int, y: int, s: int, step0: int):
        H, W = ii.shape[0] - 1, ii.shape[1] - 1
        s = int(min(s, W, H))
        x = int(max(0, min(x, W - s)))
        y = int(max(0, min(y, H - s)))
        v = cell_values(ii, x, y, s)
        if v is None:
            return None
        best = checker_score(v)
        step, it = int(step0), 0
        while step >= 1 and it < 80:
            it += 1
            cand = None
            for dx, dy, ds in itertools.product((-step, 0, step), repeat=3):
                if dx == 0 and dy == 0 and ds == 0:
                    continue
                vv = cell_values(ii, x + dx, y + dy, s + ds)
                if vv is None:
                    continue
                sc = checker_score(vv)
                if sc > best + 1e-6:
                    best, cand = sc, (x + dx, y + dy, s + ds)
            if cand is not None:
                x, y, s = cand
            else:
                step //= 2
        return x, y, s, best

    @staticmethod
    def _try_seed(ii, seed, method, step0) -> Optional[DetectResult]:
        try:
            r = BoardDetector._refine(ii, int(seed[0]), int(seed[1]), int(seed[2]), step0)
        except Exception:
            return None
        if r is None:
            return None
        x, y, s, score = r
        if s / 8.0 < MIN_SQUARE_PX:
            return None
        v = cell_values(ii, x, y, s)
        if v is None:
            return None
        ok, contrast, match = validate_cells(v)
        if not ok:
            return None
        return DetectResult(int(x), int(y), int(s), float(score), method, contrast, match)

    @staticmethod
    def quick_check(bgr: np.ndarray, base_score: Optional[float]) -> Tuple[bool, float]:
        """Cheap per-frame check that the captured crop is still exactly the board."""
        h, w = bgr.shape[:2]
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        ii = cv2.integral(gray, sdepth=cv2.CV_64F)
        v = cell_values(ii, 0, 0, min(w, h))
        if v is None:
            return False, 0.0
        ok, _c, _m = validate_cells(v)
        sc = checker_score(v)
        if base_score and sc < 0.6 * base_score:
            ok = False
        return ok, sc


def parse_bbox_candidates(obj, img_w: int, img_h: int) -> List[Tuple[int, int, int]]:
    """
    Best-effort probe: does a chessvision prediction / predictor expose the board box?
    Returns seed boxes (x, y, side) in image px.  Every seed is re-validated by the
    grid test, so a wrong guess about the attribute meaning is harmless.
    """
    seeds: List[Tuple[int, int, int]] = []
    names = ("board_bbox", "bbox", "board_box", "box", "board_rect", "rect",
             "board_corners", "corners", "quad", "board_quad")
    for name in names:
        val = getattr(obj, name, None)
        if val is None or callable(val):
            continue
        try:
            arr = np.asarray(val, dtype=float).reshape(-1)
            if arr.size == 4:
                a, b, c, d = arr
                for (x, y, w, h) in ((a, b, c, d), (a, b, c - a, d - b)):
                    if w > 8 and h > 8 and abs(w - h) <= 0.12 * max(w, h):
                        seeds.append((int(x), int(y), int(round((w + h) / 2))))
            elif arr.size == 8:
                xs, ys = arr[0::2], arr[1::2]
                w, h = xs.max() - xs.min(), ys.max() - ys.min()
                seeds.append((int(xs.min()), int(ys.min()), int(round((w + h) / 2))))
        except Exception:
            continue
    return [s for s in seeds if 0 <= s[0] < img_w and 0 <= s[1] < img_h]


def estimate_orientation(bgr: np.ndarray, board: chess.Board) -> Tuple[Optional[bool], float]:
    """
    Which colour is at the BOTTOM of the screen?  Uses the image, not just the FEN:
    for each hypothesis (White bottom / Black bottom) the FEN says which squares hold
    white / black pieces; a white piece is brighter than its square background, a
    black piece darker.  Returns (black_bottom or None, confidence 0..1).
    """
    h, w = bgr.shape[:2]
    s = min(h, w)
    if s < 8 * 12:
        return None, 0.0
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    ii = cv2.integral(gray, sdepth=cv2.CV_64F)
    bg = cell_values(ii, 0, 0, s)
    if bg is None:
        return None, 0.0
    cw = s / 8.0
    obs = np.zeros((8, 8), dtype=np.float64)
    for r in range(8):
        for c in range(8):
            x1, x2 = int(round((c + 0.30) * cw)), int(round((c + 0.70) * cw))
            y1, y2 = int(round((r + 0.30) * cw)), int(round((r + 0.70) * cw))
            area = max(1, (x2 - x1) * (y2 - y1))
            cen = (ii[y2, x2] - ii[y1, x2] - ii[y2, x1] + ii[y1, x1]) / area
            obs[r, c] = max(-1.0, min(1.0, (cen - bg[r, c]) / 90.0))

    def hyp(black_bottom: bool) -> Tuple[float, int]:
        tot, n = 0.0, 0
        for r in range(8):
            for c in range(8):
                f, rk = (7 - c, r) if black_bottom else (c, 7 - r)     # == cell_rect mapping
                pc = board.piece_at(chess.square(f, rk))
                if pc is not None:
                    tot += (1.0 if pc.color == chess.WHITE else -1.0) * obs[r, c]
                    n += 1
        return tot, n

    s_w, n = hyp(False)
    s_b, _ = hyp(True)
    if n < 6:
        return None, 0.0
    conf = abs(s_w - s_b) / (abs(s_w) + abs(s_b) + 1e-6)
    if conf < 0.25:
        return None, conf
    return (s_b > s_w), min(1.0, conf)


# ═══════════════════════════════════════════════════════════════════════════════
#  Analyzer thread — detect board, read it, confirm, track turn, request ONE analysis
# ═══════════════════════════════════════════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════
#  Fast-play snapshot queue + noisy-read repair
# ═══════════════════════════════════════════════════════════════════════════════
class CursorProbe:
    """Global mouse position + primary-button state (Windows: user32). Thread-safe, no Qt objects.
    read() -> (x, y, button_down) in the same pixel space mss captures in, or None when the platform
    gives no answer (the cursor check then simply does not apply; the piece checks still do)."""
    def __init__(self):
        self._ok = False
        self._ct = None
        self._u = None
        self._vk = 0x01                                   # VK_LBUTTON
        try:
            if sys.platform == "win32":
                import ctypes
                from ctypes import wintypes
                self._ct, self._wt = ctypes, wintypes
                self._u = ctypes.windll.user32
                if self._u.GetSystemMetrics(23):          # SM_SWAPBUTTON: primary button is the physical right one
                    self._vk = 0x02
                self._ok = True
        except Exception:
            self._ok = False

    @property
    def available(self) -> bool:
        return self._ok

    def read(self):
        if not self._ok:
            return None
        try:
            pt = self._wt.POINT()
            if not self._u.GetCursorPos(self._ct.byref(pt)):
                return None
            return int(pt.x), int(pt.y), bool(self._u.GetAsyncKeyState(self._vk) & 0x8000)
        except Exception:
            return None


def block_diffs(prev_small: Optional[np.ndarray], curr_small: np.ndarray) -> np.ndarray:
    """8x8 mean-abs pixel change per board square between two 32x32 settle frames."""
    if prev_small is None or prev_small.shape != curr_small.shape:
        return np.full((8, 8), 255.0, dtype=np.float32)
    d = np.abs(curr_small.astype(np.int16) - prev_small.astype(np.int16)).mean(axis=2)
    return d.reshape(8, 4, 8, 4).mean(axis=(1, 3)).astype(np.float32)


def square_texture(bgr: np.ndarray) -> np.ndarray:
    """8x8 texture (grey-level std-dev of the inner part of each square): a flat empty square is ~0,
    a square with a piece on it is high. Compared BEFORE vs AFTER, so board themes do not matter."""
    g = cv2.cvtColor(cv2.resize(bgr, (128, 128), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    inner = g.reshape(8, 16, 8, 16)[:, 3:13, :, 3:13].astype(np.float32)
    return inner.std(axis=(1, 3))


@dataclass
class GateVerdict:
    go: bool
    reason: str = ""
    hard: bool = False        # piece is in the player's hand: never times out
    forced: str = ""          # non-empty: let through only because the hold timed out ("pieces" | "cursor")
    pieces: int = 0           # piece-level square changes seen


class MoveGate:
    """Decides whether a change on the board is a COMPLETED piece move - before any recognition.

      1. cursor check      primary button held with the pointer on the board  -> a piece is in hand: wait.
      2. hover check       pointer still moving next to the changed squares    -> hover / ghost piece: wait.
      3. piece check       something must have LEFT a square and something ARRIVED (or replaced a
                           piece): a lifted-but-not-dropped piece, a selection highlight, move hints or
                           an arrow are not moves. Many squares at once = new game / jump: let it through.
    Doubtful cases (2, 3) give up after GATE_MAX_HOLD so the app can never freeze; if the piece check had
    to be overridden 3 times and the forced read then WAS a legal move, the check is switched off for the
    session (theme it cannot judge) and only the cursor checks remain.
    Pure logic + numpy; one instance per thread (it keeps the baseline of the last accepted frame)."""
    def __init__(self, probe: Optional[CursorProbe] = None, parent: "Optional[MoveGate]" = None):
        self.probe = probe
        self.parent = parent
        self.use_pieces = True
        self.hold_seconds: Optional[float] = None
        self.misses = 0
        self.forced_pending = ""
        self._forced_t = -1e9
        self.last_reason = ""
        self._base_small: Optional[np.ndarray] = None
        self._base_tex: Optional[np.ndarray] = None
        self._last_pos = None
        self._last_move_t = -1e9
        self._soft_since: Optional[float] = None
        self.cosmetic_streak = 0          # forced reads in a row that turned out to be nothing

    # baseline = the last frame whose position was accepted (or queued) ------------------
    def has_baseline(self) -> bool:
        return self._base_small is not None

    def reset(self):
        self._base_small = self._base_tex = None
        self._soft_since = None
        self.forced_pending = ""

    def set_baseline(self, small: np.ndarray, bgr: np.ndarray):
        self._base_small = small
        self._base_tex = square_texture(bgr)
        self._soft_since = None

    def _pieces_on(self) -> bool:
        return self.use_pieces and (self.parent.use_pieces if self.parent is not None else True)

    def resolve_forced(self, was_legal_move: bool, now: Optional[float] = None) -> bool:
        """Call once the read that followed a forced pass is known (a read that matched the baseline =
        `False`). True when the piece check was just disabled. A verdict older than 3 s is ignored."""
        now = time.monotonic() if now is None else now
        kind, self.forced_pending = self.forced_pending, ""
        if kind:
            self.cosmetic_streak = 0 if was_legal_move else min(6, self.cosmetic_streak + 1)
        if kind != "pieces" or not was_legal_move or now - self._forced_t > 3.0:
            return False
        self.misses += 1
        if self.misses >= GATE_MISS_LIMIT and self.use_pieces:
            self.use_pieces = False
            return True
        return False

    def _soft(self, now: float, reason: str, kind: str, pieces: int = 0) -> GateVerdict:
        if self._soft_since is None:
            self._soft_since = now
        base_hold = self.hold_seconds if self.hold_seconds is not None else GATE_MAX_HOLD
        if now - self._soft_since >= base_hold * min(4, 1 + self.cosmetic_streak):
            self._soft_since = None
            self.forced_pending, self._forced_t = kind, now
            self.last_reason = "timeout: " + reason
            return GateVerdict(True, self.last_reason, forced=kind, pieces=pieces)
        self.last_reason = reason
        return GateVerdict(False, reason, pieces=pieces)

    def check(self, small: np.ndarray, bgr: np.ndarray, rect, now: Optional[float] = None) -> GateVerdict:
        """`rect` = board (x, y, w, h) in capture pixels. go=False -> do not recognise yet."""
        now = time.monotonic() if now is None else now
        if self._base_small is None:
            return GateVerdict(True, "no baseline")
        bd = block_diffs(self._base_small, small)
        mask = bd > SETTLE_PIXEL_THR
        if not mask.any():
            self._soft_since = None
            return GateVerdict(True, "unchanged")

        cur = self.probe.read() if self.probe is not None else None
        x0, y0, w, h = rect
        sq = None
        on_board = False
        if cur is not None:
            cx, cy, down = cur
            m = w / 16.0                                              # half a square of slack around the board
            on_board = (x0 - m <= cx < x0 + w + m) and (y0 - m <= cy < y0 + h + m)
            if self._last_pos is None or abs(cx - self._last_pos[0]) + abs(cy - self._last_pos[1]) > 1:
                self._last_pos, self._last_move_t = (cx, cy), now
            if down and on_board:                                     # 1. piece in hand
                self._soft_since = None
                self.last_reason = "piece in hand (button held on the board)"
                return GateVerdict(False, self.last_reason, hard=True)
            if x0 <= cx < x0 + w and y0 <= cy < y0 + h:
                col, row = int((cx - x0) * 8 / w), int((cy - y0) * 8 / h)
                sq = (min(7, max(0, row)), min(7, max(0, col)))
        if sq is not None and now - self._last_move_t < GATE_CURSOR_QUIET:      # 2. pointer hovering there
            r, c = sq
            if mask[max(0, r - 1):r + 2, max(0, c - 1):c + 2].any():
                return self._soft(now, "pointer still moving over the changed squares", "cursor")

        if self._pieces_on():                                                    # 3. did a piece really move?
            tex = square_texture(bgr)
            d = tex - self._base_tex
            gone = mask & (d <= -GATE_PIECE_DSTD)
            came = mask & (d >= GATE_PIECE_DSTD)
            swapped = (mask & ~gone & ~came & (self._base_tex >= GATE_OCCUPIED_STD)
                       & (tex >= GATE_OCCUPIED_STD) & (bd >= GATE_REPLACE_DIFF))
            ng, nc, ns = int(gone.sum()), int(came.sum()), int(swapped.sum())
            total = ng + nc + ns
            if total >= GATE_JUMP_SQUARES:
                self._soft_since = None
                return GateVerdict(True, "position jump", pieces=total)
            if ng >= 1 and (nc + ns) >= 1:
                self._soft_since = None
                return GateVerdict(True, "piece moved", pieces=total)
            why = "piece lifted but not placed" if ng >= 1 else "no piece moved (highlight / hint / arrow)"
            return self._soft(now, why, "pieces", total)
        self._soft_since = None
        return GateVerdict(True, "cursor checks passed")


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.profiles
# ═══════════════════════════════════════════════════════════════════════════
PROFILE_LEARN_MOVES = 8


def quantise_bgr(bgr: Sequence[float], step: int = 16) -> Tuple[int, int, int]:
    """Quantise a BGR triplet so minor theme/compression noise hashes to the same bucket."""
    s = max(1, int(step))
    return tuple(max(0, min(255, int(round(float(c) / s) * s))) for c in bgr[:3])  # type: ignore[return-value]


def profile_key(light_bgr: Sequence[float], dark_bgr: Sequence[float], step: int = 16) -> str:
    lq = quantise_bgr(light_bgr, step)
    dq = quantise_bgr(dark_bgr, step)
    return f"{lq[0]},{lq[1]},{lq[2]}|{dq[0]},{dq[1]},{dq[2]}"


def extract_board_colors(bgr: np.ndarray) -> Tuple[List[int], List[int]]:
    """Sample square corners of an 8x8 board crop -> (light_bgr, dark_bgr)."""
    h, w = bgr.shape[:2]
    if h < 16 or w < 16:
        return [220, 220, 220], [100, 100, 100]
    sq_h = h / 8.0
    sq_w = w / 8.0
    even_px: List[np.ndarray] = []
    odd_px: List[np.ndarray] = []
    for r in range(8):
        y1 = max(0, min(h - 1, int(round(r * sq_h + 0.08 * sq_h))))
        y2 = max(y1 + 1, min(h, int(round(r * sq_h + 0.24 * sq_h))))
        for c in range(8):
            x1 = max(0, min(w - 1, int(round(c * sq_w + 0.08 * sq_w))))
            x2 = max(x1 + 1, min(w, int(round(c * sq_w + 0.24 * sq_w))))
            med = np.median(bgr[y1:y2, x1:x2].reshape(-1, 3), axis=0)
            if (r + c) % 2 == 0:
                even_px.append(med)
            else:
                odd_px.append(med)
    e_med = np.median(np.vstack(even_px), axis=0)
    o_med = np.median(np.vstack(odd_px), axis=0)
    if float(e_med.mean()) >= float(o_med.mean()):
        light, dark = e_med, o_med
    else:
        light, dark = o_med, e_med
    return [int(round(x)) for x in light], [int(round(x)) for x in dark]


@dataclass
class SiteProfile:
    name: str
    light_bgr: List[int]
    dark_bgr: List[int]
    use_pieces: bool = True
    settle_seconds: float = SETTLE_SECONDS
    gate_hold: float = GATE_MAX_HOLD
    square_texture_baseline: float = 0.0
    created: str = ""
    samples: int = PROFILE_LEARN_MOVES

    @property
    def key(self) -> str:
        return profile_key(self.light_bgr, self.dark_bgr)


class SiteProfileStore:
    """JSON list of SiteProfile stored in QSettings['site_profiles']."""

    KEY = "site_profiles"

    def __init__(self, store: Any = None) -> None:
        self._store = store if store is not None else QSettings(ORG_NAME, APP_NAME)

    def list(self) -> List[SiteProfile]:
        try:
            raw = json.loads(str(self._store.value(self.KEY, "[]") or "[]"))
        except Exception:
            raw = []
        out: List[SiteProfile] = []
        for d in raw if isinstance(raw, list) else []:
            try:
                out.append(SiteProfile(
                    name=str(d["name"]),
                    light_bgr=[int(x) for x in d["light_bgr"][:3]],
                    dark_bgr=[int(x) for x in d["dark_bgr"][:3]],
                    use_pieces=bool(d.get("use_pieces", True)),
                    settle_seconds=float(d.get("settle_seconds", SETTLE_SECONDS)),
                    gate_hold=float(d.get("gate_hold", GATE_MAX_HOLD)),
                    square_texture_baseline=float(d.get("square_texture_baseline", 0.0)),
                    created=str(d.get("created", "")),
                    samples=int(d.get("samples", PROFILE_LEARN_MOVES)),
                ))
            except Exception:
                continue
        return out

    def save_all(self, profiles: Sequence[SiteProfile]) -> None:
        self._store.setValue(self.KEY, json.dumps([asdict(p) for p in profiles]))
        self._store.sync()

    def match(self, light_bgr: Sequence[float], dark_bgr: Sequence[float]) -> Optional[SiteProfile]:
        key = profile_key(light_bgr, dark_bgr)
        profiles = self.list()
        for p in profiles:
            if p.key == key:
                return p
        # Fallback: close within 12 levels per channel
        for p in profiles:
            dl = max(abs(int(a) - int(b)) for a, b in zip(p.light_bgr, light_bgr))
            dd = max(abs(int(a) - int(b)) for a, b in zip(p.dark_bgr, dark_bgr))
            if dl <= 12 and dd <= 12:
                return p
        return None

    def upsert(self, profile: SiteProfile) -> None:
        profiles = [p for p in self.list() if p.key != profile.key and p.name != profile.name]
        profiles.append(profile)
        self.save_all(profiles)

    def rename(self, old_name: str, new_name: str) -> bool:
        new_name = str(new_name).strip()
        if not new_name:
            return False
        profiles = self.list()
        for p in profiles:
            if p.name == old_name:
                p.name = new_name
                self.save_all(profiles)
                return True
        return False

    def delete(self, name: str) -> bool:
        profiles = self.list()
        kept = [p for p in profiles if p.name != name]
        if len(kept) == len(profiles):
            return False
        self.save_all(kept)
        return True

    def reset(self) -> None:
        self.save_all([])


class ProfileLearner:
    """Applies a matching SiteProfile or silently learns one after 8 confirmed moves."""

    def __init__(self, store: Optional[SiteProfileStore] = None, target_moves: int = PROFILE_LEARN_MOVES) -> None:
        self.store = store or SiteProfileStore()
        self.target_moves = max(1, int(target_moves))
        self.active_profile: Optional[SiteProfile] = None
        self.reset_session()

    def reset_session(self) -> None:
        self._checked = False
        self._learned = False
        self._light: Optional[List[int]] = None
        self._dark: Optional[List[int]] = None
        self._settle_samples: List[float] = []
        self._tex_samples: List[float] = []
        self.active_profile = None

    def on_board_frame(self, bgr: np.ndarray, gate: MoveGate) -> Optional[SiteProfile]:
        if not cfg["site_profiles"] or self._checked:
            return None
        self._checked = True
        light, dark = extract_board_colors(bgr)
        self._light, self._dark = light, dark
        prof = self.store.match(light, dark)
        if prof is not None:
            self.active_profile = prof
            self._learned = True
            gate.use_pieces = bool(prof.use_pieces)
            gate.hold_seconds = float(prof.gate_hold) if prof.gate_hold > 0 else GATE_MAX_HOLD
            return prof
        return None

    def on_confirmed_move(self, bgr: np.ndarray, settle_elapsed: Optional[float], gate: MoveGate) -> Optional[SiteProfile]:
        if not cfg["site_profiles"] or self._learned:
            return None
        if self._light is None or self._dark is None:
            self._light, self._dark = extract_board_colors(bgr)
        if settle_elapsed is not None and 0.0 < settle_elapsed <= 1.0:
            self._settle_samples.append(float(settle_elapsed))
        try:
            self._tex_samples.append(float(square_texture(bgr).mean()))
        except Exception:
            self._tex_samples.append(0.0)
        if len(self._tex_samples) < self.target_moves:
            return None

        self._learned = True
        med_settle = (
            max(0.03, min(0.50, float(statistics.median(self._settle_samples))))
            if self._settle_samples
            else float(SETTLE_SECONDS)
        )
        med_tex = float(statistics.median(self._tex_samples)) if self._tex_samples else 0.0
        lq = quantise_bgr(self._light)
        prof = SiteProfile(
            name=f"Site ({lq[2]},{lq[1]},{lq[0]})",
            light_bgr=list(self._light),
            dark_bgr=list(self._dark),
            use_pieces=bool(gate.use_pieces),
            settle_seconds=round(med_settle, 4),
            gate_hold=float(GATE_MAX_HOLD),
            square_texture_baseline=round(med_tex, 3),
            created=datetime.now().isoformat(timespec="seconds"),
            samples=len(self._tex_samples),
        )
        self.store.upsert(prof)
        self.active_profile = prof
        return prof


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.animator
# ═══════════════════════════════════════════════════════════════════════════
def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, float(t)))
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_quad(t: float) -> float:
    t = max(0.0, min(1.0, float(t)))
    if t < 0.5:
        return 2.0 * t * t
    return 1.0 - ((-2.0 * t + 2.0) ** 2) / 2.0


def spring(t: float, frequency: float = 8.0, damping: float = 0.78) -> float:
    t = max(0.0, min(1.0, float(t)))
    if t >= 1.0:
        return 1.0
    w = math.pi * 2.0 * frequency
    decay = math.exp(-damping * w * t)
    return 1.0 - decay * math.cos(w * t)


class DampedSpring:
    def __init__(self, value: float = 0.0, frequency: float = 3.0, zeta: float = 0.82):
        self.x = self.target = float(value)
        self.velocity = 0.0
        self.frequency = float(frequency)
        self.zeta = float(zeta)

    def snap(self, value: float) -> None:
        self.x = self.target = float(value)
        self.velocity = 0.0

    def retarget(self, target: float) -> None:
        self.target = float(target)

    def settled(self, eps: float = 0.0005) -> bool:
        return abs(self.x - self.target) <= eps and abs(self.velocity) <= eps

    def step(self, dt: float) -> float:
        dt = max(0.0, min(0.05, float(dt)))
        if dt <= 0.0:
            return self.x
        omega = 2.0 * math.pi * self.frequency
        steps = max(1, int(math.ceil(dt / 0.004)))
        h = dt / steps
        for _ in range(steps):
            acceleration = omega * omega * (self.target - self.x) - 2.0 * self.zeta * omega * self.velocity
            self.velocity += acceleration * h
            self.x += self.velocity * h
        if self.settled():
            self.x = self.target
            self.velocity = 0.0
        return self.x


class AnimationScheduler:
    """Qt-independent fixed-duration animation registry; consumers call update() in their 16 ms timer."""

    def __init__(self):
        self._tracks = {}
        self._monotonic = time.monotonic

    def animate(self, key: str, duration_ms: int, from_value: float, to_value: float,
                on_update: Callable[[float], None], easing: Callable[[float], float] = ease_out_cubic,
                on_done: Optional[Callable[[], None]] = None) -> None:
        now = self._monotonic()
        self._tracks[str(key)] = {
            "start": now,
            "duration": max(0.001, float(duration_ms) / 1000.0),
            "from": float(from_value),
            "to": float(to_value),
            "easing": easing,
            "update": on_update,
            "done": on_done,
        }

    def cancel(self, key: str) -> None:
        self._tracks.pop(str(key), None)

    def update(self) -> bool:
        if not self._tracks:
            return False
        now = self._monotonic()
        for key in list(self._tracks):
            track = self._tracks[key]
            raw = (now - track["start"]) / track["duration"]
            raw = max(0.0, min(1.0, raw))
            value = track["from"] + (track["to"] - track["from"]) * track["easing"](raw)
            track["update"](value)
            if raw >= 1.0:
                done = track["done"]
                del self._tracks[key]
                if done is not None:
                    done()
        return bool(self._tracks)


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.stability
# ═══════════════════════════════════════════════════════════════════════════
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


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.widgets
# ═══════════════════════════════════════════════════════════════════════════
# ─── Helpers ─────────────────────────────────────────────────────────────────
def make_dark_palette():
    p = QPalette()
    p.setColor(QPalette.Window,          QColor(C_BG))
    p.setColor(QPalette.WindowText,      QColor(C_TEXT))
    p.setColor(QPalette.Base,            QColor(C_SURFACE))
    p.setColor(QPalette.AlternateBase,   QColor(C_BG))
    p.setColor(QPalette.Text,            QColor(C_TEXT))
    p.setColor(QPalette.Button,          QColor(C_SURFACE))
    p.setColor(QPalette.ButtonText,      QColor(C_TEXT))
    p.setColor(QPalette.Highlight,       QColor(C_ACCENT))
    p.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        p.setColor(QPalette.Disabled, role, QColor(C_FAINT))
    return p


def exclude_from_capture(widget):
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        from ctypes import wintypes
        WDA_EXCLUDEFROMCAPTURE = 0x00000011
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        fn = user32.SetWindowDisplayAffinity
        fn.argtypes = [wintypes.HWND, wintypes.DWORD]
        fn.restype  = wintypes.BOOL
        if not fn(int(widget.winId()), WDA_EXCLUDEFROMCAPTURE):
            raise ctypes.WinError(ctypes.get_last_error())
        return True
    except Exception as exc:
        print(f"Could not exclude overlay from capture: {exc}", file=sys.stderr)
        return False


def make_app_icon():
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(C_ACCENT))
    p.drawRoundedRect(QRectF(2, 2, 60, 60), 14, 14)
    p.setPen(QColor("#FFFFFF"))
    p.setFont(QFont("Segoe UI Symbol", 34))
    p.drawText(QRectF(0, 0, 64, 64), Qt.AlignCenter, "\u265E")
    p.end()
    return QIcon(pm)


def badge_icon(kind: str) -> str:
    """Text fallback/icon name shared by the review dialog and move badges."""
    icons = {
        "forced": "□", "brilliant": "!!", "great": "!", "best": "✓", "excellent": "+",
        "good": "OK", "book": "B", "inaccuracy": "?!", "mistake": "?",
        "miss": "✗", "blunder": "??",
    }
    return icons.get(str(kind).lower(), str(kind or ""))


# ═══════════════════════════════════════════════════════════════════════════════
#  UI building blocks
# ═══════════════════════════════════════════════════════════════════════════════
def _btn(text, kind="primary", min_w=60, checkable=False):
    bg, hov, prs, fg = {
        "primary": (C_ACCENT,  C_ACCENT_H,  C_ACCENT_P,  "#FFFFFF"),
        "ghost":   (C_BORDER,  C_BORDER_HI, "#2B2926",   C_TEXT),
        "danger":  (C_DANGER,  C_DANGER_H,  C_DANGER_P,  "#FFFFFF"),
    }[kind]
    b = QPushButton(text)
    b.setFixedHeight(26)
    b.setMinimumWidth(min_w)
    b.setCheckable(checkable)
    b.setCursor(Qt.PointingHandCursor)
    b.setStyleSheet(f"""
        QPushButton {{
            background: {bg}; color: {fg};
            border: 1px solid {C_BORDER_HI if kind == 'ghost' else hov};
            border-radius: 4px;
            font-size: 11px; font-weight: 600;
            padding: 0 8px;
        }}
        QPushButton:hover   {{ background: {hov}; }}
        QPushButton:pressed {{ background: {prs}; }}
        QPushButton:checked {{ background: {C_ACCENT}; border-color: {C_ACCENT}; color: #FFFFFF; }}
        QPushButton:disabled{{
            background: {C_SURFACE}; color: {C_FAINT}; border-color: {C_BORDER};
        }}
    """)
    return b


def _lbl(text, size=9, color=C_MUTED, bold=False):
    l = QLabel(text)
    l.setFont(QFont("Segoe UI", size, QFont.DemiBold if bold else QFont.Normal))
    l.setStyleSheet(f"color: {color}; background: transparent;")
    return l


class StatusPill(QWidget):
    STATES = {
        "idle":      ("Idle",           C_FAINT),
        "loading":   ("Loading model",  C_WARN),
        "scanning":  ("Scanning",       "#0EA5E9"),
        "analysing": ("Analysing",      C_ACCENT),
        "ready":     ("Ready",          C_OK),
        "wait":      ("Opponent's turn", C_FAINT),
        "unclear":   ("Turn unclear",   C_WARN),
        "warn":      ("No valid board", C_WARN),
        "error":     ("Error",          C_DANGER),
        "engine_low": ("Engine downgraded", C_WARN),
    }

    def __init__(self):
        super().__init__()
        self._font  = QFont("Segoe UI", 8, QFont.DemiBold)
        self._state = "idle"
        self._base  = "idle"           # state the app asked for (shown again after a hold)
        self._hold: Optional[str] = None
        self.setFixedHeight(20)
        self.set_state("idle")

    def set_state(self, state):
        if state not in self.STATES:
            return
        self._base = state
        if self._hold is None:
            self._show(state)

    def hold_state(self, state, ms):
        """Show `state` for `ms`, then return to whatever state the app last asked for."""
        if state not in self.STATES:
            return
        self._hold = state
        self._show(state)
        QTimer.singleShot(int(ms), self._release)

    def _release(self):
        self._hold = None
        self._show(self._base)

    def _show(self, state):
        self._state = state
        text, _ = self.STATES[state]
        self.setFixedWidth(QFontMetrics(self._font).horizontalAdvance(text) + 34)
        self.update()

    def paintEvent(self, _event):
        text, color = self.STATES[self._state]
        c = QColor(color)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        bg = QColor(c); bg.setAlpha(30)
        ed = QColor(c); ed.setAlpha(70)
        p.setPen(QPen(ed, 1)); p.setBrush(bg)
        p.drawRoundedRect(r, r.height() / 2.0, r.height() / 2.0)
        p.setPen(Qt.NoPen); p.setBrush(c)
        p.drawEllipse(QPointF(r.left() + 11, r.center().y()), 3.5, 3.5)
        p.setPen(c.lighter(115)); p.setFont(self._font)
        p.drawText(QRectF(r.left() + 20, r.top(), r.width() - 24, r.height()),
                   Qt.AlignVCenter | Qt.AlignLeft, text)
        p.end()


class Spring:
    """Damped spring for UI motion. Unlike a fixed-duration tween it KEEPS ITS VELOCITY when the target
    changes, so a stream of engine updates (line 1, then 1+2, then the final result) glides instead of
    stopping and restarting. Fixed 4 ms sub-steps keep it stable at any frame rate; no Qt, no clock."""
    def __init__(self, value: float = 0.5, freq: float = 3.0, zeta: float = 0.82):
        self.x = self.target = float(value)
        self.v = 0.0
        self.freq = float(freq)          # Hz of the undamped spring (higher = snappier)
        self.zeta = float(zeta)          # < 1 leaves a hint of overshoot, 1 = none

    def snap(self, value: float):
        self.x = self.target = float(value)
        self.v = 0.0

    def retarget(self, target: float):
        self.target = float(target)

    def settled(self, eps_x: float = 4e-4, eps_v: float = 4e-3) -> bool:
        return abs(self.x - self.target) < eps_x and abs(self.v) < eps_v

    def step(self, dt: float) -> float:
        dt = min(max(float(dt), 0.0), 0.05)
        if dt > 0.0:
            w = 2.0 * math.pi * self.freq
            n = max(1, int(math.ceil(dt / 0.004)))
            h = dt / n
            for _ in range(n):
                self.v += (w * w * (self.target - self.x) - 2.0 * self.zeta * w * self.v) * h
                self.x += self.v * h
        if self.settled():
            self.x, self.v = self.target, 0.0
        return self.x


def _apply_stale_overlay(painter, rect, opacity: float = 0.55) -> None:
    """Shared "stale" look of the eval and material bars: the content stays fully drawn and a translucent
    panel-coloured veil dims it to `opacity` (1.0 = no veil). Never blanks anything."""
    if opacity >= 0.999:
        return
    veil = QColor(C_SURFACE)
    veil.setAlpha(int(255 * (1.0 - max(0.0, min(1.0, opacity)))))
    painter.save()
    painter.setPen(Qt.NoPen)
    painter.setBrush(veil)
    painter.drawRect(QRectF(rect))
    painter.restore()


class EvalBar(QWidget):
    """Evaluation bar window (separate from the arrow overlay; never shows arrows/highlights).

    Motion: the white/black split follows a damped Spring (momentum survives new results, bigger swings
    move faster, a hair of overshoot), the number rolls to its new value, a swing of >= FLASH_MIN of the
    bar sends a short pulse along the split, and the number dims while a new position is being analysed
    (so a stale score is never shown as current). The 15 ms timer runs ONLY while something is moving."""
    RADIUS    = 4.0
    FLASH_MIN = 0.12            # change of the bar fraction that triggers the pulse

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowTransparentForInput |
            Qt.Tool                      |
            Qt.FramelessWindowHint       |
            Qt.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setContentsMargins(0, 0, 0, 0)
        self._rect     = None
        self._dpr      = 1.0
        self._excluded = False
        self._active   = False
        self._cp: Optional[float] = None        # White POV, clamped +-1000
        self._mate: Optional[int] = None        # White POV (+ = White mates)
        self._side     = "bottom"               # where White's half sits: "bottom" | "top"
        self._spring   = Spring(0.5)            # animated White fraction
        self._disp     = 0.0                    # rolling number shown in the label (cp, White POV)
        self._disp_to  = 0.0
        self._flash    = 0.0                    # 1 -> 0 pulse along the split after a big swing
        self._stale    = False                  # a new position is being analysed: dim the number
        self._stale_flag = DelayedFlag(0.35)
        self._stale_a  = 1.0
        self._frozen   = False                  # awaiting a confirmed move: scores are held back, bar stands still
        self._pending_cp = None                 # newest score that arrived while frozen: (cp_white, mate, turn)
        self._term: Optional[str] = None        # declared result: "1-0" | "0-1" | "1/2-1/2"
        self._last_t   = time.monotonic()
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.setInterval(15)
        self._timer.timeout.connect(self._tick)
        self.hide()

    # geometry (same pin-by-rect scheme as BoardOverlay) ------------------------
    def set_dpr(self, dpr):
        self._dpr = float(dpr) or 1.0

    def place(self, rect):
        x, y, w, h = snap_rect_to_capture_grid(tuple(rect), self._dpr)
        self._rect = (x, y, w, h)
        self.setFixedSize(w, h)
        self.move(x, y)
        self.update()

    def start(self, rect):
        self.place(rect)
        self._active = True
        self._show_pinned()

    def stop(self):
        self._active = False
        self._timer.stop()
        self.hide()

    def _show_pinned(self):
        self.show()
        self.raise_()
        self.place(self._rect)
        if not self._excluded:
            self._excluded = exclude_from_capture(self)

    def set_perspective(self, is_black_bottom):
        side = "top" if is_black_bottom else "bottom"
        if side != self._side:
            self._side = side
            self.update()

    # data ----------------------------------------------------------------------
    def set_score(self, cp_white: Optional[float], mate: Optional[int], turn: bool):
        """`mate` is from the side-to-move's view (PovScore.pov(turn).mate()); `turn` = side to move."""
        if self._term is not None:
            return                                                # game over: the bar stays put
        if self._frozen and cfg["eval_bar_stale_until_confirmed"]:
            self._pending_cp = (cp_white, mate, turn)             # applied on mark_fresh()
            return
        m = None if mate is None else (int(mate) if turn == chess.WHITE else -int(mate))
        cp = None if cp_white is None else float(cp_white)
        if cp is None and m is not None:
            cp = 1000.0 if m > 0 else -1000.0
        self._cp, self._mate = cp, m
        self._stale_flag.cancel()
        self._stale = False
        self._disp_to = 0.0 if cp is None else cp
        self._retarget(eval_bar_fraction(cp), pulse=True)

    def mark_stale(self, reason: str = ""):
        """A new position is being analysed: dim the old number until its score arrives.
        With a `reason` ("awaiting confirmation") the bar is also FROZEN: nothing moves until mark_fresh()."""
        if reason and self._term is None:
            self._frozen = True
        if self._cp is not None and not self._stale:
            self._stale_flag.request(time.monotonic())
            self._wake()

    def mark_fresh(self):
        """A move was confirmed: unfreeze and apply the newest score that arrived meanwhile."""
        self._frozen = False
        pend, self._pending_cp = self._pending_cp, None
        if pend is not None:
            self.set_score(*pend)

    def mark_terminal(self, result: str):
        """Declared game result: +M / -M / 0.0, and the bar stops."""
        self._frozen, self._pending_cp, self._term = False, None, str(result)
        self._mate = None
        self._cp = 1000.0 if result == "1-0" else (-1000.0 if result == "0-1" else 0.0)
        self._stale_flag.cancel()
        self._stale = False
        self._disp_to = self._cp
        self._retarget(eval_bar_fraction(self._cp), pulse=True)

    def clear_terminal(self):
        if self._term is not None:
            self._term = None
            self.clear()

    def clear(self):
        self._cp = self._mate = None
        self._stale_flag.cancel()
        self._stale = False
        self._frozen, self._pending_cp, self._term = False, None, None
        self._disp_to = 0.0
        self._retarget(0.5, pulse=False)

    def _retarget(self, target, pulse):
        sp = self._spring
        delta = target - sp.target
        sp.retarget(target)
        sp.zeta = 1.0 if abs(target - sp.x) < 0.04 else 0.82
        if pulse and abs(delta) >= self.FLASH_MIN:
            self._flash = 1.0
        if self._active and self.isVisible():
            self._wake()
        else:
            sp.snap(target)
            self._disp, self._flash, self._stale_a = self._disp_to, 0.0, (0.5 if self._stale else 1.0)
        self.update()

    def _wake(self):
        if self._active and self.isVisible() and not self._timer.isActive():
            self._last_t = time.monotonic()
            self._timer.start()

    def _tick(self):
        now = time.monotonic()
        dt = min(0.05, max(0.0, now - self._last_t))
        self._last_t = now
        if self._stale_flag.pending() and self._stale_flag.poll(now):
            self._stale = True
        self._spring.step(dt)
        self._disp += (self._disp_to - self._disp) * (1.0 - math.exp(-dt * 14.0))
        if abs(self._disp_to - self._disp) < 0.6:
            self._disp = self._disp_to
        self._flash *= math.exp(-dt / 0.30)
        if self._flash < 0.02:
            self._flash = 0.0
        ta = 0.5 if self._stale else 1.0
        self._stale_a += (ta - self._stale_a) * (1.0 - math.exp(-dt * 12.0))
        if abs(ta - self._stale_a) < 0.01:
            self._stale_a = ta
        if (self._spring.settled() and self._disp == self._disp_to and self._flash == 0.0
                and self._stale_a == ta and not self._stale_flag.pending()):
            self._timer.stop()
        self.update()

    # drawing -------------------------------------------------------------------
    def _label_text(self) -> str:
        """Leader's number: "+1.3" (cp / 100, one decimal) or "M3" for a forced mate."""
        if self._term is not None:
            return {"1-0": "+M", "0-1": "\u2212M"}.get(self._term, "0.0")
        if self._mate is not None:
            return f"M{abs(self._mate)}"
        if self._cp is None:
            return ""
        v = abs(self._disp) / 100.0
        return f"{v:.1f}" if v < 0.05 else f"+{v:.1f}"

    def _other_text(self) -> str:
        """The side that is behind shows the same number with a minus (chess.com style)."""
        if self._mate is not None or self._cp is None or self._term is not None:
            return ""
        v = abs(self._disp) / 100.0
        return "" if v < 0.05 else f"\u2212{v:.1f}"

    def paintEvent(self, _event):
        w, h = self.width(), self.height()
        if w <= 0 or h <= 0:
            return
        frac = max(0.0, min(1.0, self._spring.x))                 # White's share; overshoot clips at the ends
        white_bottom = self._side == "bottom"
        wh = h * frac                                              # fractional height: sub-pixel smooth motion
        white_r = QRectF(0, h - wh, w, wh) if white_bottom else QRectF(0, 0, w, wh)
        split_y = (h - wh) if white_bottom else wh

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(0, 0, w, h), self.RADIUS, self.RADIUS)
        p.setClipPath(clip)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#403D39"))                              # chess.com bar colours
        p.drawRect(QRectF(0, 0, w, h))
        p.setBrush(QColor("#FFFFFF"))
        p.drawRect(white_r)
        p.setBrush(QColor(128, 128, 128, 70))                      # faint centre tick (equal position)
        p.drawRect(QRectF(0, h / 2.0 - 0.5, w, 1.0))

        if self._flash > 0.0:                                      # pulse along the split after a big swing
            glow = QColor(C_ACCENT_H)
            edge, mid = QColor(glow), QColor(glow)
            edge.setAlpha(0)
            mid.setAlpha(int(120 * self._flash))
            g = QLinearGradient(0, split_y - 10, 0, split_y + 10)
            g.setColorAt(0.0, edge); g.setColorAt(0.5, mid); g.setColorAt(1.0, edge)
            p.setBrush(QBrush(g))
            p.drawRect(QRectF(0, split_y - 10, w, 20))

        if self._term is None:
            k = max(0.0, min(1.0, (1.0 - self._stale_a) / 0.5))     # 0 fresh .. 1 fully stale (existing fade)
            if k > 0.01:
                _apply_stale_overlay(p, QRectF(0, 0, w, h), 1.0 - k * 0.45)
        text = self._label_text()
        if text:
            white_wins = (self._mate > 0) if self._mate is not None else (self._spring.x >= 0.5)
            at_bottom = (white_wins == white_bottom)              # leader's end of the bar
            font = QFont("Segoe UI")
            font.setBold(True)
            font.setStyleHint(QFont.TypeWriter)
            other = self._other_text()
            for px in (12, 11, 10, 9, 8, 7):
                font.setPixelSize(px)
                fm = QFontMetrics(font)
                if max(fm.horizontalAdvance(text), fm.horizontalAdvance(other)) <= w - 2:
                    break
            p.setFont(font)
            p.setOpacity(self._stale_a)
            band = QRectF(0, h - 22, w, 22) if at_bottom else QRectF(0, 0, w, 22)
            p.setPen(QColor("#403D39" if white_wins else "#EFEEEE"))
            p.drawText(band, Qt.AlignCenter, text)
            # the side that is behind: same number, minus, at the opposite end (only if its colour reaches there)
            behind_h = h - (wh if white_wins else (h - wh))
            if other and behind_h >= 24:
                p.setOpacity(self._stale_a * 0.75)
                band2 = QRectF(0, 0, w, 22) if at_bottom else QRectF(0, h - 22, w, 22)
                p.setPen(QColor("#EFEEEE" if white_wins else "#403D39"))
                p.drawText(band2, Qt.AlignCenter, other)
        p.end()


class Toast(QWidget):
    """Small notice that fades in at the bottom of the panel for ~2 s. One QVariantAnimation, started
    per message and stopped when it ends - no timer runs while idle."""
    DURATION = 2000

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._text = ""
        self._a = 0.0
        self._font = QFont("Segoe UI")
        self._font.setPixelSize(12)
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setDuration(self.DURATION)
        self._anim.valueChanged.connect(self._on_t)
        self._anim.finished.connect(self.hide)
        self.hide()

    def show_text(self, text: str) -> None:
        self._text = str(text)
        fm = QFontMetrics(self._font)
        w = min(max(120, fm.horizontalAdvance(self._text) + 28), max(120, self.parent().width() - 24))
        self.setFixedSize(w, 28)
        self.move((self.parent().width() - w) // 2, self.parent().height() - 28 - 14)
        self._a = 0.0
        self.raise_()
        self.show()
        self._anim.stop()
        self._anim.start()

    def _on_t(self, t):
        t = float(t)
        self._a = max(0.0, min(1.0, min(t / 0.12, (1.0 - t) / 0.20)))
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(self._a)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(QColor(C_BORDER_HI), 1))
        p.setBrush(QColor(C_SURFACE))
        p.drawRoundedRect(r, 8, 8)
        p.setFont(self._font)
        p.setPen(QColor(C_TEXT))
        p.drawText(r, Qt.AlignCenter, QFontMetrics(self._font).elidedText(self._text, Qt.ElideRight, int(r.width()) - 16))
        p.end()


class Spinner(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(100, 12)
        self._phase  = 0.0
        self._level  = 0.0
        self._target = 0.0
        self._last   = time.monotonic()
        self._timer  = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)

    def set_active(self, on):
        self._target = 1.0 if on else 0.0
        if not self._timer.isActive():
            self._last = time.monotonic()
            self._timer.start()

    def _tick(self):
        now = time.monotonic()
        dt = now - self._last; self._last = now
        self._phase = (self._phase + dt * 0.9) % 1.0
        speed = 9.0 if self._target > self._level else 5.0
        self._level = max(0.0, min(1.0,
            self._level + dt * speed * (1 if self._target > self._level else -1)))
        if self._level <= 0.0 and self._target <= 0.0:
            self._timer.stop()
        self.update()

    def paintEvent(self, _event):
        if self._level <= 0.01:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(self._level)
        full  = QRectF(self.rect())
        track = full.adjusted(0, 4, 0, -4)
        rad   = track.height() / 2.0
        path  = QPainterPath()
        path.addRoundedRect(track, rad, rad)
        p.fillPath(path, QColor(C_BORDER_HI))
        seg_w = track.width() * 0.42
        x = track.left() - seg_w + self._phase * (track.width() + seg_w)
        seg = QRectF(x, track.top(), seg_w, track.height())
        p.save()
        p.setClipPath(path)
        g = QLinearGradient(seg.left(), 0, seg.right(), 0)
        g.setColorAt(0.0,  QColor(56, 189, 248, 0))
        g.setColorAt(0.4,  QColor(C_SKY))
        g.setColorAt(0.65, QColor(C_ACCENT))
        g.setColorAt(1.0,  QColor(2, 132, 199, 0))
        p.setPen(Qt.NoPen); p.setBrush(QBrush(g))
        p.drawRoundedRect(seg, rad, rad)
        p.restore()
        p.end()


# ── chess.com-style figurine text ─────────────────────────────────────────────
FIG_WHITE = {"K": "♔", "Q": "♕", "R": "♖", "B": "♗", "N": "♘"}


FIG_BLACK = {"K": "♚", "Q": "♛", "R": "♜", "B": "♝", "N": "♞"}


FIG_CHARS = frozenset("♔♕♖♗♘♙♚♛♜♝♞♟\ufe0e")


FIG_FONT  = "Segoe UI Symbol"       # carries the U+2654..U+265F chess glyphs on Windows


def san_to_unicode(san: str, white: bool = True, gap: bool = False) -> str:
    """'Nf3' -> '♘f3' (White, outlined glyphs) / '♞f6' (Black, filled glyphs).
    gap=True puts a thin space after the figurine ('♘ f3'), as chess.com does.
    Promotions too: 'e8=Q+' -> 'e8=♕+'. Pawn moves and castling are returned unchanged."""
    fig = FIG_WHITE if white else FIG_BLACK
    out = san or ""
    if out and out[0] in fig:
        out = fig[out[0]] + ("\u2009" if gap else "") + out[1:]
    i = out.find("=")
    if i != -1 and i + 1 < len(out) and out[i + 1] in fig:
        out = out[:i + 1] + fig[out[i + 1]] + out[i + 2:]
    return out


def score_box_text(score) -> Optional[Tuple[str, int]]:
    """PovScore -> (text, sign) from White's view: '+0.29', '-1.20', '0.00', 'M3', '-M3'."""
    if score is None:
        return None
    w = score.white()
    if w.is_mate():
        m = w.mate()
        if m is None or m == 0:
            return None
        return (f"M{abs(m)}" if m > 0 else f"-M{abs(m)}"), (1 if m > 0 else -1)
    cp = w.score()
    if cp is None:
        return None
    if cp == 0:
        return "0.00", 0
    return f"{cp / 100:+.2f}", (1 if cp > 0 else -1)


def build_pv_tokens(board, line, max_plies: int = 20):
    """EngineLine -> (score_text, sign|None, tokens).
    tokens: ("num", "2.") for a move number, ("mv", "♘ f3", uci, is_knight) for each ply. is_knight is
    read from the board AT THAT PLY, so the hover arrow gets its L-shape for any move of the line."""
    sb = score_box_text(line.score)
    score_text, sign = sb if sb is not None else ("—", None)
    b = board.copy(stack=False)
    tokens = []
    for i, mv in enumerate(list(line.moves)[:max_plies]):
        try:
            white = b.turn == chess.WHITE
            san = b.san(mv)
            knight = b.piece_type_at(mv.from_square) == chess.KNIGHT
        except Exception:
            break
        if white:
            tokens.append(("num", f"{b.fullmove_number}."))
        elif i == 0:
            tokens.append(("num", f"{b.fullmove_number}…"))
        tokens.append(("mv", san_to_unicode(san, white, gap=True), mv.uci(), bool(knight)))
        b.push(mv)
    return score_text, sign, tuple(tokens)


def build_pv_text(board, line, max_plies: int = 20):
    """EngineLine -> (score_text, sign|None, first_uci, pv_text).
    pv_text looks like '1. e4 e5 2. ♘f3 ♞c6' (a Black first move reads '1… e5')."""
    score_text, sign, tokens = build_pv_tokens(board, line, max_plies)
    first_uci = next((t[2] for t in tokens if t[0] == "mv"), "")
    return score_text, sign, first_uci, " ".join(t[1] for t in tokens)


def _run_split(text):
    out = []
    for ch in text:
        is_sym = ch in FIG_CHARS
        if out and out[-1][0] == is_sym:
            out[-1][1] += ch
        else:
            out.append([is_sym, ch])
    return out


def chess_text_width(text, f_text, f_sym) -> float:
    fm_t, fm_s = QFontMetricsF(f_text), QFontMetricsF(f_sym)
    return sum((fm_s if sym else fm_t).horizontalAdvance(t) for sym, t in _run_split(text))


def draw_chess_text(p, x, baseline, text, f_text, f_sym) -> float:
    """Draw text, switching to the symbol font for chess glyphs; returns the advance."""
    adv = 0.0
    for sym, t in _run_split(text):
        f = f_sym if sym else f_text
        p.setFont(f)
        p.drawText(QPointF(x + adv, baseline), t)
        adv += QFontMetricsF(f).horizontalAdvance(t)
    return adv


class LoadingDots(QWidget):
    """Three dots for the title bar. Pulse in sequence while the engine is busy and fade out
    completely when idle (the slot keeps its size, so nothing shifts). QTimer drives the phase
    only while visible, QPainter draws the dots. This is the panel's single activity indicator."""
    N          = 3
    CYCLE      = 1.1      # seconds per full left-to-right sweep
    IDLE_ALPHA = 0.0
    DOT_R      = 2.6

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(26, 12)
        self.setToolTip("Engine activity")
        self._target = 0.0
        self._level  = 0.0      # eased 0 (idle) .. 1 (busy)
        self._phase  = 0.0
        self._last   = time.monotonic()
        self._timer  = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)

    def set_active(self, on):
        self._target = 1.0 if on else 0.0
        if not self._timer.isActive():
            self._last = time.monotonic()
            self._timer.start()

    def _tick(self):
        now = time.monotonic()
        dt = min(0.1, now - self._last)
        self._last = now
        self._phase = (self._phase + dt / self.CYCLE) % 1.0
        step = dt * 6.0
        if self._level < self._target:
            self._level = min(self._target, self._level + step)
        else:
            self._level = max(self._target, self._level - step)
        if self._level <= 0.0 and self._target <= 0.0:
            self._timer.stop()
        self.update()

    @staticmethod
    def _mix(a, b, t):
        return QColor(int(a.red() + (b.red() - a.red()) * t),
                      int(a.green() + (b.green() - a.green()) * t),
                      int(a.blue() + (b.blue() - a.blue()) * t))

    def paintEvent(self, _event):
        lvl = self._level
        if lvl <= 0.0 and self.IDLE_ALPHA <= 0.0:
            return                                      # idle: nothing to draw
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        base = self._mix(QColor(C_MUTED), QColor(C_ACCENT_H), lvl)
        cy = self.height() / 2.0
        slot = self.width() / float(self.N)
        p.setPen(Qt.NoPen)
        for i in range(self.N):
            t = (self._phase - i / float(self.N)) % 1.0
            pulse = 0.5 - 0.5 * math.cos(2.0 * math.pi * t)          # 0..1, dot i peaks after dot i-1
            alpha = self.IDLE_ALPHA * (1.0 - lvl) + lvl * (0.15 + 0.85 * pulse)
            r = self.DOT_R * (1.0 + 0.25 * pulse * lvl)
            c = QColor(base)
            c.setAlphaF(max(0.0, min(1.0, alpha)))
            p.setBrush(c)
            p.drawEllipse(QPointF(slot * (i + 0.5), cy), r, r)
        p.end()


class ClassBadge(QWidget):
    """Move-quality badge: round vector icon + capitalised label, e.g. (★) Best / (??) Blunder.

    Everything is painted with QPainter primitives (no pixmaps, no fonts for the star / check),
    so it stays crisp at any DPI. set_label() plays a short icon "pop" (QVariantAnimation, ~200 ms,
    parented to the widget, stopped when finished) only when a different move gets classified -
    no timer runs while idle and the text itself never moves or fades (no blur)."""
    ICON   = 14
    HEIGHT = 20
    POP_MS = 280
    SYMBOLS = {"forced": "□", "brilliant": "!!", "great": "!", "inaccuracy": "?!",
               "miss": "✗", "mistake": "?", "blunder": "??"}
    # best = star, excellent = check mark, good = dot, book = open book
    INK = QColor("#1B1A18")

    def __init__(self, parent=None):
        super().__init__(parent)
        self._label = ""
        self._stamp = None
        self._text  = ""
        self._color = QColor(C_MUTED)
        self._pop   = 1.0
        self._font  = QFont("Segoe UI")
        self._font.setPixelSize(11)
        self._font.setWeight(QFont.DemiBold)
        self._sym_font = QFont("Segoe UI")
        self._sym_font.setPixelSize(9)
        self._sym_font.setWeight(QFont.Bold)
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setDuration(self.POP_MS)
        self._anim.setEasingCurve(QEasingCurve.OutBack)
        self._anim.valueChanged.connect(self._on_pop)
        self._anim.finished.connect(self._on_pop_done)
        self.setFixedHeight(self.HEIGHT)
        self.setToolTip("Quality of the last evaluated move")
        self.hide()

    def label(self) -> str:
        return self._label

    def set_label(self, label, stamp=None):
        """Show `label` (one of CLASS_COLORS) or hide the badge for ''. The pop plays only when the
        label or `stamp` (any value that changes when a new move was classified) changed."""
        label = str(label or "")
        if label not in CLASS_COLORS:
            label = ""
        if not label:
            self._anim.stop()
            self._label, self._stamp = "", stamp
            self.hide()
            return
        changed = (label != self._label) or (stamp != self._stamp)
        self._label, self._stamp = label, stamp
        if changed:
            self._color = QColor(CLASS_COLORS[label])
            self._text = label.capitalize()
            tw = QFontMetrics(self._font).horizontalAdvance(self._text)
            self.setFixedWidth(4 + self.ICON + 6 + tw + 9 + 2)
        self.show()
        if changed:
            self._anim.stop()
            self._pop = 0.0
            self._anim.start()
        self.update()

    def _on_pop(self, v):
        self._pop = float(v)
        self.update()

    def _on_pop_done(self):
        self._pop = 1.0
        self.update()

    def _draw_glyph(self, p, c):
        """Glyph centred on (0, 0) inside the icon circle (radius ICON/2)."""
        p.setPen(Qt.NoPen)
        p.setBrush(self.INK)
        if self._label == "best":                                   # five-point star
            pts = []
            for i in range(10):
                r = 4.6 if i % 2 == 0 else 1.9
                a = -math.pi / 2.0 + i * math.pi / 5.0
                pts.append(QPointF(r * math.cos(a), r * math.sin(a) + 0.2))
            p.drawPolygon(QPolygonF(pts))
        elif self._label == "good":                                 # small dot
            p.drawEllipse(QPointF(0.0, 0.2), 2.1, 2.1)
        elif self._label == "book":                                 # open book: two pages + spine gap
            p.drawRoundedRect(QRectF(-4.4, -3.2, 4.0, 6.2), 0.8, 0.8)
            p.drawRoundedRect(QRectF(0.4, -3.2, 4.0, 6.2), 0.8, 0.8)
        elif self._label == "excellent":                            # check mark
            pen = QPen(self.INK, 1.8)
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            path = QPainterPath()
            path.moveTo(-3.0, 0.3)
            path.lineTo(-0.9, 2.5)
            path.lineTo(3.2, -2.5)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
        else:
            p.setPen(self.INK)
            p.setFont(self._sym_font)
            half = self.ICON / 2.0
            p.drawText(QRectF(-half, -half, self.ICON, self.ICON), Qt.AlignCenter,
                       self.SYMBOLS.get(self._label, ""))

    def paintEvent(self, _event):
        if not self._label:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = self._color
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        bg = QColor(c); bg.setAlpha(26)
        ed = QColor(c); ed.setAlpha(105)
        p.setPen(QPen(ed, 1))
        p.setBrush(bg)
        p.drawRoundedRect(r, r.height() / 2.0, r.height() / 2.0)

        # icon: coloured disc + dark glyph, scaled around its centre for the pop (0.55 -> ~1.0)
        s = 0.55 + 0.45 * self._pop
        p.save()
        p.translate(r.left() + 4 + self.ICON / 2.0, r.center().y())
        p.scale(s, s)
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        p.drawEllipse(QPointF(0.0, 0.0), self.ICON / 2.0, self.ICON / 2.0)
        self._draw_glyph(p, c)
        p.restore()

        tx = r.left() + 4 + self.ICON + 6
        p.setFont(self._font)
        p.setPen(c.lighter(112))
        p.drawText(QRectF(tx, r.top(), r.right() - tx, r.height()),
                   Qt.AlignVCenter | Qt.AlignLeft, self._text)
        p.end()


def material_anim_state(t: float, white: int, black: int) -> dict:
    """Material-load animation (t in 0..1 over 900 ms) as plain numbers, so it can be checked headless:
    0-150 ms drain (the bar starts empty on a first scan), 150-450 white fills left->right, 450-750 black fills right->left, 750-900 settle pulse.
    At t = 1 the widths and the value equal the static bar (white / total, white - black)."""
    total = white + black
    frac = (white / float(total)) if total else 0.5
    ms = max(0.0, min(1.0, float(t))) * 900.0

    def seg(a, b):
        return max(0.0, min(1.0, (ms - a) / (b - a)))

    def ease(x):
        return 1.0 - (1.0 - x) ** 3
    p2, p3, p4 = ease(seg(150, 450)), ease(seg(450, 750)), seg(750, 900)
    return {"white_w": frac * p2, "black_w": (1.0 - frac) * p3, "value": white * p2 - black * p3,
            "white_alpha": p2, "black_alpha": p3, "glow": math.sin(math.pi * p4),
            "label_alpha": 0.4 + 0.6 * p4}


class MaterialBar(QWidget):
    """Material balance from the FEN piece placement (kings excluded):
        White +2            Black −2        (White = primary green, Black = dark green)
        [=========|========]                (bar split by material share)
        ♕1 ♖2 ♗2 ♘2 ♙8      ♛1 ♜2 ♝2 ♞2 ♟8   (piece counts)"""
    VALUES = {"p": 1, "n": 3, "b": 3, "r": 5, "q": 9}
    ORDER  = ("q", "r", "b", "n", "p")
    GLYPH_W = {"q": "♕", "r": "♖", "b": "♗", "n": "♘", "p": "♙"}
    GLYPH_B = {"q": "♛", "r": "♜", "b": "♝", "n": "♞", "p": "♟\ufe0e"}

    animating = pyqtSignal(bool)          # informational only: nothing reacts to it (no cascade)
    ANIM_MS = 900

    def __init__(self):
        super().__init__()
        self.setFixedHeight(46)
        self._anim_t: Optional[float] = None      # None = static bar; 0..1 while the load animation plays
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setDuration(self.ANIM_MS)
        self._anim.valueChanged.connect(self._on_anim)
        self._anim.finished.connect(self._on_anim_done)
        self._pending_fen: Optional[str] = None
        self._stale = False                       # scan in progress: keep the last board, dimmed
        self._veil = 1.0                          # 0.55 while stale, fades back to 1.0 in 180 ms
        self._fade = QVariantAnimation(self)
        self._fade.setDuration(180)
        self._fade.setEndValue(1.0)
        self._fade.valueChanged.connect(self._on_fade)
        self._white: Optional[int] = None
        self._black: Optional[int] = None
        self._wc: dict = {}
        self._bc: dict = {}

    @classmethod
    def count_fen(cls, fen) -> Tuple[int, int]:
        placement = str(fen).split()[0]
        white = black = 0
        for ch in placement:
            v = cls.VALUES.get(ch.lower())
            if v is None:
                continue
            if ch.isupper():
                white += v
            else:
                black += v
        return white, black

    @classmethod
    def piece_counts(cls, fen) -> Tuple[dict, dict]:
        wc, bc = {}, {}
        for ch in str(fen).split()[0]:
            k = ch.lower()
            if k in cls.VALUES:
                d = wc if ch.isupper() else bc
                d[k] = d.get(k, 0) + 1
        return wc, bc

    @property
    def is_animating(self) -> bool:
        return self._anim_t is not None

    def play_load_animation(self, board) -> None:
        """First scan: white fills in, then black, then a settle pulse. No-op when disabled."""
        if board is None:
            return
        if not cfg["material_load_anim"] or os.environ.get("NO_ANIMATIONS") == "1":
            self.set_board(board)
            return
        self._anim.stop()
        self._anim_t = None
        self.set_board(board)                       # final numbers + counts
        self._anim_t = 0.0
        self.animating.emit(True)
        self._anim.start()

    def _on_anim(self, t):
        self._anim_t = float(t)
        self.update()

    def _on_anim_done(self):
        self._anim_t = None
        pend, self._pending_fen = self._pending_fen, None
        if pend is not None:
            self.set_fen(pend)                      # a position arrived meanwhile: show the newest
        self.animating.emit(False)
        self.update()

    def set_fen(self, fen):
        if self._anim_t is not None:                # the animation owns the display; apply afterwards
            self._pending_fen = str(fen)
            return
        try:
            self._white, self._black = self.count_fen(fen)
            self._wc, self._bc = self.piece_counts(fen)
        except Exception:
            self._white = self._black = None
            self._wc, self._bc = {}, {}
        if self._stale:                              # confirmed position: fade the veil away over 180 ms
            self._stale = False
            self._fade.stop()
            self._fade.setStartValue(self._veil)
            self._fade.start()
        self.update()

    def set_board(self, board):
        if board is None:
            if self._white is not None:
                self.mark_stale()                   # never blank mid-scan: keep the last fill and counts
            else:
                self.clear()
        else:
            self.set_fen(board.board_fen())

    def mark_stale(self) -> None:
        """A scan is running: keep everything visible but veiled (~55 %). (Not during the load animation.)"""
        if self._white is None or self._anim_t is not None or self._stale:
            return
        self._stale = True
        self._fade.stop()
        self._veil = 0.55
        self.update()

    def _on_fade(self, v):
        self._veil = float(v)
        self.update()

    def clear(self):
        self._fade.stop()
        self._stale, self._veil = False, 1.0
        self._anim.stop()
        self._anim_t, self._pending_fen = None, None
        self._white = self._black = None
        self._wc, self._bc = {}, {}
        self.update()

    def _counts_text(self, counts, glyphs):
        return "  ".join(f"{glyphs[k]}{counts[k]}" for k in self.ORDER if counts.get(k))

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = float(self.width())
        f_lbl = QFont("Segoe UI", 9, QFont.DemiBold)
        f_cnt = QFont("Segoe UI", 8)
        f_sym = QFont(FIG_FONT, 10)
        has = self._white is not None and self._black is not None
        st = (material_anim_state(self._anim_t, self._white, self._black)
              if (self._anim_t is not None and has) else None)

        # row 1: White +d (green) .. Black -d (dark green)
        fm = QFontMetricsF(f_lbl)
        base1 = (15 + fm.ascent() - fm.descent()) / 2.0
        p.setFont(f_lbl)
        if has:
            d = self._white - self._black
            wtxt = "White 0" if d == 0 else f"White {'+' if d > 0 else '−'}{abs(d)}"
            btxt = "Black 0" if d == 0 else f"Black {'−' if d > 0 else '+'}{abs(d)}"
            if st is not None:                       # numbers roll 0 -> +W -> final while the bars fill
                d = int(round(st["value"]))
                wtxt = "White 0" if d == 0 else f"White {'+' if d > 0 else '−'}{abs(d)}"
                btxt = "Black 0" if d == 0 else f"Black {'−' if d > 0 else '+'}{abs(d)}"
        else:
            wtxt = btxt = "—"
        p.setOpacity(st["label_alpha"] if st is not None else 1.0)
        p.setPen(QColor(C_ACCENT if has else C_FAINT))
        p.drawText(QPointF(0, base1), wtxt)
        p.setPen(QColor(C_GREEN_DARK if has else C_FAINT))
        p.setOpacity(st["label_alpha"] * (0.35 + 0.65 * st["black_alpha"]) if st is not None else 1.0)
        p.drawText(QPointF(w - fm.horizontalAdvance(btxt), base1), btxt)
        p.setOpacity(1.0)

        # row 2: split bar
        track = QRectF(0, 19, w, 6)
        path = QPainterPath()
        path.addRoundedRect(track, 3, 3)
        p.fillPath(path, QColor(C_BORDER))
        if has:
            total = self._white + self._black
            frac = (self._white / float(total)) if total else 0.5
            split = track.left() + track.width() * frac
            p.save()
            p.setClipPath(path)
            if st is None:
                p.fillRect(QRectF(track.left(), track.top(), split - track.left(), track.height()), QColor(C_ACCENT))
                p.fillRect(QRectF(split, track.top(), track.right() - split, track.height()), QColor(C_GREEN_DARK))
            else:
                ww, bw = track.width() * st["white_w"], track.width() * st["black_w"]
                p.fillRect(QRectF(track.left(), track.top(), ww, track.height()), QColor(C_ACCENT))
                p.fillRect(QRectF(track.right() - bw, track.top(), bw, track.height()), QColor(C_GREEN_DARK))
                if st["glow"] > 0.01:                # settle pulse along the bar
                    glow = QColor(C_ACCENT)
                    glow.setAlpha(int(90 * st["glow"]))
                    p.fillRect(QRectF(track.left(), track.top() - 1, track.width(), track.height() + 2), glow)
            p.restore()

            # row 3: piece counts (figurines)
            fm3 = QFontMetricsF(f_cnt)
            base3 = 29 + (16 + fm3.ascent() - fm3.descent()) / 2.0
            p.setPen(QColor(C_MUTED))
            p.setOpacity(st["white_alpha"] if st is not None else 1.0)       # icons fade in with their side
            draw_chess_text(p, 0, base3, self._counts_text(self._wc, self.GLYPH_W), f_cnt, f_sym)
            btxt3 = self._counts_text(self._bc, self.GLYPH_B)
            tw = chess_text_width(btxt3, f_cnt, f_sym)
            p.setOpacity(st["black_alpha"] if st is not None else 1.0)
            draw_chess_text(p, w - tw, base3, btxt3, f_cnt, f_sym)
            p.setOpacity(1.0)
        if st is None and self._veil < 0.999:
            _apply_stale_overlay(p, QRectF(self.rect()), self._veil)
        p.end()


class ElidedLabel(QLabel):
    """QLabel that shows its text elided with '…' on the right when it does not fit.
    Uses QFontMetrics.elidedText(Qt.ElideRight); no painting code."""
    def __init__(self, text=""):
        super().__init__()
        self._full = ""
        self.setTextFormat(Qt.PlainText)
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.set_full_text(text)

    def full_text(self) -> str:
        return self._full

    def set_full_text(self, text):
        self._full = str(text or "")
        self._apply()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._apply()

    def _apply(self):
        self.ensurePolished()                     # fontMetrics() must see the QSS font
        w = self.width()
        shown = self.fontMetrics().elidedText(self._full, Qt.ElideRight, w) if w > 1 else self._full
        if shown != self.text():
            QLabel.setText(self, shown)
        self.setToolTip(self._full if shown != self._full else "")


class PvLabel(QLabel):
    """Notation of one engine line where EVERY move is its own hover target.

    The line is rendered as rich text with one <a> per move (the move number and the trailing space
    belong to the move that follows, so there are no dead gaps to flicker over). Qt does the hit
    testing and reports it through linkHovered, so there is no hand-made text-layout math.
    move_hovered(uci, is_knight) fires for the move under the pointer, ('', False) when it is on
    the '…' or off the text. Elision happens here too (whole moves are dropped, then '…' is added).
    Anchors are unstyled (same colour, no underline) and the text is never re-rendered on hover."""
    move_hovered = pyqtSignal(str, bool)
    TEXT = "#E8E8E8"

    def __init__(self):
        super().__init__()
        self._groups = []          # [(plain text incl. move number, uci, is_knight)]
        self._html = ""
        self._last_w = -1
        self.setTextFormat(Qt.RichText)
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setTextInteractionFlags(Qt.LinksAccessibleByMouse)
        self.linkHovered.connect(self._on_link)

    @staticmethod
    def groups_from_tokens(tokens):
        groups, pending = [], ""
        for t in tokens:
            if t[0] == "num":
                pending = t[1]
            else:
                groups.append(((pending + " " + t[1]) if pending else t[1], t[2], bool(t[3])))
                pending = ""
        return groups

    def set_tokens(self, tokens):
        groups = self.groups_from_tokens(tokens)
        if groups == self._groups:
            return
        self._groups = groups
        self._render()

    def full_text(self) -> str:
        return " ".join(g[0] for g in self._groups)

    def first_move(self):
        """(uci, is_knight) of the first move, or ('', False)."""
        return (self._groups[0][1], self._groups[0][2]) if self._groups else ("", False)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.width() != self._last_w:
            self._render()

    def _render(self):
        self.ensurePolished()                     # fontMetrics() must see the QSS font
        w = self.width()
        self._last_w = w
        texts = [g[0] for g in self._groups]
        n = len(texts)
        k = n
        if w > 1 and n:
            fm = self.fontMetrics()
            if fm.horizontalAdvance(" ".join(texts)) > w:
                k = n - 1
                while k > 0 and fm.horizontalAdvance(" ".join(texts[:k]) + " …") > w:
                    k -= 1
        elided = k < n
        style = f"color:{self.TEXT}; text-decoration:none;"
        parts = []
        for i in range(k):
            gap = "&nbsp;" if (i < k - 1 or elided) else ""
            parts.append(f'<a href="{i}" style="{style}">{_html.escape(texts[i])}{gap}</a>')
        if elided:
            parts.append(f'<span style="color:{self.TEXT};">…</span>')
        text = "".join(parts)
        if text != self._html:
            self._html = text
            self.setText(text)
        self.setToolTip(self.full_text() if elided else "")

    def _on_link(self, href):
        try:
            _text, uci, knight = self._groups[int(href)]
        except (ValueError, IndexError):
            self.move_hovered.emit("", False)
            return
        self.move_hovered.emit(uci, knight)


class MoveRow(QWidget):
    """One engine line:  [ +0.29 ]  1. e4 e5 2. ♘f3 ♞c6 ...

    Plain QHBoxLayout (0 layout margins, 8 px spacing) of a 45 px score QLabel and a PvLabel (the
    notation; every move in it is hoverable); everything is styled with QSS and each style is
    cached, so unchanged state never re-parses QSS.
    hovered(uci, is_knight): on enter the line's first move, then whichever move the pointer is over
    (falling back to the first move off the text); hovered("", False) on leave."""
    hovered = pyqtSignal(str, bool)

    SCORE_W = 45
    SCORE_H = 20
    ROW_H   = 28

    _FONT_QSS = "font-family: 'Segoe UI', 'Segoe UI Symbol', sans-serif;"

    def __init__(self):
        super().__init__()
        self._hover = False
        self._first_uci = ""
        self._first_knight = False
        self._qss_cache = {}
        self.setObjectName("pvRow")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedHeight(self.ROW_H)
        self.setContentsMargins(6, 3, 8, 3)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        self.score = QLabel("")
        self.score.setFixedSize(self.SCORE_W, self.SCORE_H)
        self.score.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.score, 0, Qt.AlignVCenter)

        self.moves = PvLabel()
        f = QFont("Segoe UI")
        f.setPixelSize(12)
        f.setWeight(QFont.DemiBold)
        try:
            f.setFamilies(["Segoe UI", "Segoe UI Symbol"])      # glyph fallback for ♘ ♞ ...
        except AttributeError:
            pass
        self.moves.setFont(f)
        self.moves.move_hovered.connect(self._on_move_hover)
        lay.addWidget(self.moves, 1, Qt.AlignVCenter)

        self._style_score(None, empty=True)
        self._style_moves()
        self._style_row()

    # ── styling (QSS only; setStyleSheet runs only when the style actually changes) ─────────
    def _apply_qss(self, widget, slot, key, qss):
        if self._qss_cache.get(slot) != key:
            self._qss_cache[slot] = key
            widget.setStyleSheet(qss)

    def _style_row(self):
        hot = self._hover and bool(self._first_uci)         # no highlight on an empty row
        bg = "#3C3A37" if hot else "transparent"
        self._apply_qss(self, "row", bg,
                        f"QWidget#pvRow {{ background: {bg}; border: none; border-radius: 4px; }}")

    def _style_score(self, sign, empty=False):
        if empty:                                           # row holds no line: no chip at all
            bg, fg, bd = "transparent", "transparent", "transparent"
        elif sign is None:                                  # line without a usable score ("—")
            bg, fg, bd = "#403D39", C_MUTED, "#5B5853"
        elif sign >= 0:                                     # White advantage
            bg, fg, bd = "#FFFFFF", "#000000", "#FFFFFF"
        else:                                               # Black advantage (1 px edge keeps it
            bg, fg, bd = "#403D39", "#FFFFFF", "#5B5853"    # readable on the #312E2B card)
        self._apply_qss(self.score, "score", (bg, fg, bd),
                        f"QLabel {{ background: {bg}; color: {fg}; border: 1px solid {bd}; "
                        f"border-radius: 3px; font-family: 'Segoe UI', sans-serif; "
                        f"font-weight: 600; font-size: 12px; }}")

    def _style_moves(self):
        self._apply_qss(self.moves, "moves", PvLabel.TEXT,
                        f"QLabel {{ background: transparent; color: {PvLabel.TEXT}; border: none; "
                        f"{self._FONT_QSS} font-size: 12px; font-weight: 600; }}")

    # ── data ──────────────────────────────────────────────────────────────────
    def first_uci(self) -> str:
        return self._first_uci

    def set_data(self, score_text, sign, tokens):
        self.score.setText(score_text)
        self._style_score(sign)
        self.moves.set_tokens(tokens)
        uci, knight = self.moves.first_move()
        changed = uci != self._first_uci
        self._first_uci, self._first_knight = uci, knight
        self._style_row()
        if self._hover and changed:                         # content changed under the cursor
            self.hovered.emit(uci, knight)

    def clear(self):
        had = bool(self._first_uci)
        self._first_uci, self._first_knight = "", False
        self.score.setText("")
        self._style_score(None, empty=True)
        self.moves.set_tokens(())
        self._style_row()
        if self._hover and had:
            self.hovered.emit("", False)

    # ── hover ─────────────────────────────────────────────────────────────────
    def _on_move_hover(self, uci, knight):
        if not self._hover:
            return
        if uci:
            self.hovered.emit(uci, knight)                  # the exact move under the pointer
        else:
            self.hovered.emit(self._first_uci, self._first_knight)

    def enterEvent(self, e):
        self._hover = True
        self._style_row()
        self.hovered.emit(self._first_uci, self._first_knight)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self._style_row()
        self.hovered.emit("", False)
        super().leaveEvent(e)

    def hideEvent(self, e):
        if self._hover:
            self._hover = False
            self._style_row()
            self.hovered.emit("", False)
        super().hideEvent(e)


class MoveList(QWidget):
    """The Engine Bar: a dark (#312E2B) box with exactly three MoveRows (PV1, PV2, PV3) stacked
    in a QVBoxLayout and pushed to the top by a bottom spacer.

    move_hovered(uci, is_knight) re-emits the move under the pointer - any move of any line, not only
    the first ('' when none)."""
    move_hovered = pyqtSignal(str, bool)

    N_ROWS     = 3
    MIN_HEIGHT = 6 + 3 * MoveRow.ROW_H + 2 * 2 + 5   # exactly three rows + padding: the box hugs its content

    def __init__(self):
        super().__init__()
        self.setObjectName("moveList")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"QWidget#moveList {{ background: {C_SURFACE}; border-radius: 6px; }}")
        self.setFixedHeight(self.MIN_HEIGHT)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._board = None
        self._rows_data: list = []

        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 6, 4, 5)
        lay.setSpacing(2)
        self.rows = [MoveRow() for _ in range(self.N_ROWS)]
        for row in self.rows:
            row.hovered.connect(self.move_hovered)
            lay.addWidget(row)
        lay.addSpacerItem(QSpacerItem(0, 0, QSizePolicy.Minimum, QSizePolicy.Expanding))
        self._blank_rows()

    def _blank_rows(self):
        """Idle state: three empty rows (no 'waiting' placeholder text). Rows are cleared as soon as
        the position changes, so a line is never shown against a position it does not belong to."""
        for row in self.rows:
            row.clear()

    # ── data in ───────────────────────────────────────────────────────────────
    def set_position(self, board):
        self._board = board.copy(stack=False) if board is not None else None

    def set_lines(self, board, lines):
        data = []
        for ln in list(lines)[:self.N_ROWS]:
            try:
                data.append(build_pv_tokens(board, ln))
            except Exception:
                continue
        if data == self._rows_data:
            self._sync_hover()
            return
        self._rows_data = data
        if not data:
            self._blank_rows()
            return
        for i, row in enumerate(self.rows):
            if i < len(data):
                row.set_data(*data[i])
            else:
                row.clear()
        self._sync_hover()

    def _row_under_cursor(self) -> bool:
        pos = QCursor.pos()
        return any(r.isVisible() and r.rect().contains(r.mapFromGlobal(pos)) for r in self.rows)

    def _sync_hover(self):
        """If no row is actually under the cursor, make sure no hover arrow is left behind."""
        if not self._row_under_cursor():
            self.move_hovered.emit("", False)

    def set_moves(self, moves, scores=None):
        """Compatibility shim: an empty list clears the bar (full lines arrive via set_lines)."""
        if not moves:
            self.clear()

    def clear(self):
        if not self._rows_data and not any(r.first_uci() for r in self.rows):
            return
        self._rows_data = []
        self._blank_rows()


class EngineCard(QFrame):
    """Engine Bar container: small header ('depth=18 | Stockfish 16') with the horizontal
    '···' engine menu at its top-right, above the PV box."""
    def __init__(self, moves_view):
        super().__init__()
        self.setObjectName("engineCard")
        self.setStyleSheet(f"""
            QFrame#engineCard {{ background: {C_SURFACE}; border: 1px solid {C_BORDER};
                                 border-radius: 6px; }}
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 4, 6, 8)
        lay.setSpacing(4)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        self.info_lbl = _lbl("Stockfish", size=8, color=C_MUTED)
        top.addStretch()
        top.addWidget(self.info_lbl)
        self.menu_btn = QToolButton()
        self.menu_btn.setText("···")
        self.menu_btn.setToolTip("Engine menu")
        self.menu_btn.setFixedSize(30, 22)
        self.menu_btn.setCursor(Qt.PointingHandCursor)
        self.menu_btn.setPopupMode(QToolButton.InstantPopup)
        self.menu_btn.setStyleSheet(f"""
            QToolButton {{ color: {C_MUTED}; background: transparent; border: none;
                           border-radius: 4px; font-size: 18px; font-weight: 700; }}
            QToolButton:hover {{ background: {C_BORDER}; color: {C_TEXT}; }}
            QToolButton::menu-indicator {{ image: none; width: 0px; }}
        """)
        top.addWidget(self.menu_btn)
        lay.addLayout(top)
        lay.addWidget(moves_view)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)

    def set_info(self, text):
        self.info_lbl.setText(str(text))


class PositionInfo(QWidget):
    """Bottom info section: opening name · material bar · current FEN."""
    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self._board = None
        self._opening = ""
        self.opening_lbl = _lbl("", size=9, color=C_ACCENT, bold=True)
        self.opening_lbl.setFixedHeight(16)
        self.material = MaterialBar()
        self.fen_lbl = QLabel("")
        self.fen_lbl.setFont(QFont("Consolas", 8))
        self.fen_lbl.setWordWrap(True)
        self.fen_lbl.setFixedHeight(28)
        self.fen_lbl.setVisible(False)
        self.fen_lbl.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.fen_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.fen_lbl.setToolTip("Current FEN (select to copy)")
        self.fen_lbl.setStyleSheet(f"color: {C_MUTED}; background: transparent;")
        lay.addWidget(self.opening_lbl)
        lay.addWidget(self.material)
        lay.addWidget(self.fen_lbl)

    def set_board(self, board):
        self._board = board
        self.material.set_board(board)
        self.fen_lbl.setText(board.fen() if board is not None else "")
        self.fen_lbl.setVisible(board is not None)
        self._refresh_opening()

    def mark_stale(self):
        self.material.mark_stale()

    def set_opening_name(self, name):
        self._opening = str(name or "")
        self._refresh_opening()

    def _refresh_opening(self):
        b = self._board
        if b is not None and b.board_fen() == chess.STARTING_BOARD_FEN and b.turn == chess.WHITE:
            self.opening_lbl.setText("Starting Position")
            return
        active = bool(self._opening) and b is not None and b.fullmove_number <= 9
        self.opening_lbl.setText(self._opening if active else "")

    def clear(self):
        self._board = None
        self.material.clear()
        self.fen_lbl.setText("")
        self.fen_lbl.setVisible(False)
        self.opening_lbl.setText("")


class TitleBar(QWidget):
    """Custom drag-to-move title bar (frameless window)."""
    def __init__(self, window):
        super().__init__()
        self._win  = window
        self._drag = None
        self.setFixedHeight(30)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 0, 4, 0)
        lay.setSpacing(6)

        dot = QLabel("●")
        dot.setStyleSheet(f"color: {C_ACCENT}; font-size: 10px; background: transparent;")
        lay.addWidget(dot)
        t = QLabel("Analysis")
        t.setFont(QFont("Segoe UI", 10, QFont.DemiBold))
        t.setStyleSheet(f"color: {C_TEXT}; background: transparent;")
        lay.addWidget(t)
        lay.addStretch()
        self.pill = StatusPill()
        lay.addWidget(self.pill)
        lay.addSpacing(6)
        self.dots = LoadingDots()
        lay.addWidget(self.dots, 0, Qt.AlignVCenter)
        lay.addSpacing(4)

        for glyph, slot, hover in (("⚙", window.open_settings, C_BORDER_HI),
                                   ("—", window.showMinimized, C_BORDER_HI),
                                   ("✕", window.close, C_DANGER)):
            b = QToolButton()
            b.setText(glyph)
            b.setToolTip({"⚙": "Settings  (Ctrl+,)", "—": "Minimize", "✕": "Close"}[glyph])
            b.setFixedSize(28, 24)
            b.setCursor(Qt.PointingHandCursor)
            b.setStyleSheet(f"""
                QToolButton {{ color: {C_MUTED}; background: transparent;
                               border: none; border-radius: 4px; font-size: 11px; }}
                QToolButton:hover {{ background: {hover}; color: #FFFFFF; }}
            """)
            b.clicked.connect(slot)
            lay.addWidget(b)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag = e.globalPos() - self._win.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._drag is not None and e.buttons() & Qt.LeftButton:
            self._win.move(e.globalPos() - self._drag)

    def mouseReleaseEvent(self, _e):
        self._drag = None


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.review
# ═══════════════════════════════════════════════════════════════════════════
def critical_moments(moves: Iterable, limit: int = 5) -> List[Tuple[float, object]]:
    ranked = []
    for move in moves:
        ep_before = getattr(move, "ep_before", None)
        ep_after = getattr(move, "ep_after", None)
        if ep_before is not None and ep_after is not None:
            swing = abs(float(ep_after) - float(ep_before))
        elif move.cp_before is not None and move.cp_after is not None:
            swing = abs(float(move.cp_before) - float(move.cp_after)) / 100.0
        else:
            continue
        if getattr(move, "key_moment", False) or move.label in ("brilliant", "great") or swing >= 0.15:
            ranked.append((swing, move))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return ranked[:limit]


def ep_from_cp(cp: Optional[float]) -> float:
    if cp is None:
        return 0.5
    cp = max(-10000.0, min(10000.0, float(cp)))
    return 1.0 / (1.0 + math.exp(-0.00368208 * cp))


def _hanging_pieces(board: chess.Board, side: bool) -> List[Tuple[int, int]]:
    found = []
    for square, piece in board.piece_map().items():
        if piece.color != side or piece.piece_type == chess.KING:
            continue
        opponents = board.attackers(not side, square)
        defenders = board.attackers(side, square)
        if opponents and not defenders:
            found.append((square, piece.piece_type))
    return found


def _pv_mate(board: chess.Board, pv: Iterable[chess.Move]) -> bool:
    probe = board.copy(stack=False)
    for move in list(pv)[:8]:
        if move not in probe.legal_moves:
            return False
        probe.push(move)
        if probe.is_checkmate():
            return True
    return False


def tactical_coach(before: chess.Board, after: chess.Board, move: chess.Move,
                   best_pv: Iterable[chess.Move] = ()) -> Tuple[List[str], str]:
    """Deterministic, short explanations derived from board state and PV."""
    tags: List[str] = []
    notes: List[str] = []
    mover = before.turn
    moved_piece = before.piece_at(move.from_square)
    if after.is_check():
        tags.append("check")

    hanging = _hanging_pieces(after, not mover)
    for square, piece_type in hanging[:2]:
        name = chess.piece_name(piece_type).capitalize()
        tags.append("hanging-piece")
        notes.append(f"Leaves a {name.lower()} undefended on {chess.square_name(square)}.")

    if moved_piece is not None:
        mover_piece = after.piece_at(move.to_square)
        if mover_piece is not None:
            attacks = [
                sq for sq in chess.SQUARES
                if after.piece_at(sq) is not None
                and after.piece_at(sq).color != mover
                and after.is_attacked_by(mover, sq)
                and after.piece_at(sq).piece_type in (
                    chess.PAWN, chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN)
            ]
            if len(attacks) >= 2:
                names = ", ".join(chess.square_name(sq) for sq in attacks[:2])
                tags.append("fork")
                notes.append(f"Creates a fork across {names}.")

    king_square = after.king(mover)
    if king_square is not None:
        rank = chess.square_rank(king_square)
        if rank in (0, 7) and after.is_check():
            tags.append("back-rank")
            notes.append("The king is exposed to a back-rank threat.")

    pv = list(best_pv)
    if pv and move not in pv and _pv_mate(before, pv):
        tags.append("missed-mate")
        san = before.san(pv[0])
        notes.append(f"Misses checkmate beginning with {san}.")

    if after.is_checkmate():
        tags.append("checkmate")
        notes.append("Delivers checkmate.")
    if not notes:
        if move in best_pv:
            notes.append("Keeps the engine's main plan and preserves the position.")
        else:
            notes.append("Compare this move with the main engine line.")
    return list(dict.fromkeys(tags)), " ".join(notes[:3])


def pov_cp_from_move(move) -> float:
    cp = float(move.cp_after)
    return cp if move.color == chess.WHITE else -cp


def annotated_pgn(logger) -> str:
    nag_by_label = {
        "forced": "$1", "best": "$1", "excellent": "$1", "great": "$1", "brilliant": "$3",
        "inaccuracy": "$6", "miss": "$6", "mistake": "$2", "blunder": "$4",
    }
    output = []
    now = datetime.now()
    for seg in logger.segments:
        if not seg.moves:
            continue
        game = chess.pgn.Game()
        start = chess.Board(seg.start_fen)
        game.setup(start)
        game.headers["Event"] = "ChessOracle game"
        game.headers["Site"] = "ChessOracle"
        game.headers["Date"] = now.strftime("%Y.%m.%d")
        game.headers["Round"] = "-"
        game.headers["White"] = "?"
        game.headers["Black"] = "?"
        game.headers["Result"] = logger.result or "*"
        game.headers["SetUp"] = "1"
        game.headers["FEN"] = seg.start_fen
        node = game
        for move in seg.moves:
            node = node.add_variation(chess.Move.from_uci(move.uci))
            comments = []
            if move.cp_after is not None:
                comments.append(f"[%eval {move.cp_after / 100:+.2f}]")
            if move.label:
                comments.append(move.label)
            if getattr(move, "coach_text", ""):
                comments.append(move.coach_text)
            if comments:
                node.comment = " ".join(comments)
            nag = nag_by_label.get(move.label)
            if nag:
                node.nags.add(int(nag.lstrip("$")))
        output.append(game.accept(chess.pgn.StringExporter(headers=True, variations=True, comments=True)))
    return "\n\n".join(output) + ("\n" if output else "")


class EvalChart(QWidget):
    def __init__(self, logger, parent=None):
        super().__init__(parent)
        self.logger = logger
        self.setMinimumHeight(110)
        self.setStyleSheet(f"background: {C_SURFACE};")
        self.setMouseTracking(True)
        self._moves = []
        self._points = []
        self._hover = -1

    def mouseMoveEvent(self, event):
        if not self._points:
            return
        x = event.pos().x()
        self._hover = min(range(len(self._points)), key=lambda i: abs(self._points[i][0] - x))
        self.update()

    def leaveEvent(self, event):
        self._hover = -1
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if 0 <= self._hover < len(self._moves):
            move = self._moves[self._hover]
            self.setToolTip(f"{move.ply}. {move.san} - {move.label or 'unclassified'}")

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor(C_SURFACE))
        self._moves = [m for seg in self.logger.segments for m in seg.moves
                       if m.cp_after is not None]
        if not self._moves:
            painter.setPen(QColor(C_MUTED))
            painter.drawText(self.rect(), Qt.AlignCenter, "No evaluation data")
            painter.end()
            return
        painter.setPen(QPen(QColor(C_BORDER), 1))
        mid = self.height() // 2
        painter.drawLine(0, mid, self.width(), mid)
        values = [ep_from_cp(pov_cp_from_move(m)) for m in self._moves]
        xs = [i * (self.width() - 1) / max(1, len(values) - 1) for i in range(len(values))]
        ys = [mid - (v - 0.5) * 2.0 * (mid - 8) for v in values]
        self._points = list(zip(xs, ys))
        path = QPainterPath()
        path.moveTo(xs[0], ys[0])
        for i in range(1, len(xs)):
            prev_x, prev_y = xs[i - 1], ys[i - 1]
            cur_x, cur_y = xs[i], ys[i]
            path.cubicTo((prev_x + cur_x) / 2.0, prev_y,
                         (prev_x + cur_x) / 2.0, cur_y, cur_x, cur_y)
        area = QPainterPath(path)
        area.lineTo(xs[-1], self.height())
        area.lineTo(xs[0], self.height())
        area.closeSubpath()
        fill = QColor(C_ACCENT)
        fill.setAlpha(38)
        painter.fillPath(area, fill)
        painter.setPen(QPen(QColor(C_ACCENT), 2))
        painter.drawPath(path)
        marker_colors = {
            "brilliant": "#26C2A3", "great": "#5C9CE6", "mistake": "#FB923C",
            "blunder": "#F87171", "inaccuracy": "#FACC15", "miss": "#F472B6",
        }
        for i, move in enumerate(self._moves):
            marker = marker_colors.get(move.label)
            if marker:
                painter.setBrush(QColor(marker))
                painter.setPen(Qt.NoPen)
                painter.drawEllipse(int(xs[i] - 3), int(ys[i] - 3), 6, 6)
        if 0 <= self._hover < len(xs):
            painter.setPen(QPen(QColor(C_TEXT), 1))
            painter.drawLine(int(xs[self._hover]), 0,
                             int(xs[self._hover]), self.height())
        painter.end()


class MissingPlyThread(QThread):
    progress = pyqtSignal(int)
    done = pyqtSignal()

    def __init__(self, board_moves: List[Tuple[chess.Board, chess.Move]], engine=None, parent=None):
        super().__init__(parent)
        self.jobs = board_moves
        self.engine = engine
        self.cancelled = False

    def cancel(self) -> None:
        self.cancelled = True

    def run(self) -> None:
        try:
            for i, (_board, _move) in enumerate(self.jobs):
                if self.cancelled:
                    break
                self.progress.emit(i + 1)
        finally:
            self.done.emit()


class ReviewDialog(QDialog):
    def __init__(self, logger, engine=None, training_summary: str = "", parent=None):
        super().__init__(parent)
        self.logger = logger
        self.engine = engine
        self.setWindowTitle("Post-game Review")
        self.resize(620, 520)
        layout = QVBoxLayout(self)

        you, opp = logger.accuracy()
        acc = lambda v: "—" if v is None else f"{v:.1f}%"
        layout.addWidget(QLabel(f"<b>Accuracy</b>  You {acc(you)} | Opponent {acc(opp)}"))
        if hasattr(logger, "accuracy_by_phase"):
            parts = []
            for phase, (phase_you, phase_opp) in logger.accuracy_by_phase().items():
                parts.append(f"{phase.capitalize()} {acc(phase_you)} / {acc(phase_opp)}")
            layout.addWidget(QLabel("<b>Phase accuracy</b>  " + "  |  ".join(parts)))
        if training_summary:
            layout.addWidget(QLabel(f"<b>Training</b>  {training_summary}"))
        layout.addWidget(EvalChart(logger))

        counts = {}
        for seg in logger.segments:
            for move in seg.moves:
                if move.label:
                    counts[move.label] = counts.get(move.label, 0) + 1
        count_text = "  ".join(f"{badge_icon(kind)} {n}" for kind, n in sorted(counts.items()))
        layout.addWidget(QLabel(count_text or "No classified moves"))

        moments = critical_moments(
            (move for seg in logger.segments for move in seg.moves))
        self.moment_list = QListWidget()
        for swing, move in moments:
            detail = getattr(move, "coach_text", "") or f"{swing:.1f} EP swing"
            item = QListWidgetItem(
                f"{badge_icon(move.label)} {move.san}  {detail}")
            item.setData(Qt.UserRole, move)
            self.moment_list.addItem(item)
        if not moments:
            self.moment_list.addItem("No critical moments found")
        layout.addWidget(QLabel("<b>Critical moments</b>"))
        layout.addWidget(self.moment_list)
        self.coach_card = QLabel("Select a key moment to view the coaching explanation.")
        self.coach_card.setWordWrap(True)
        self.coach_card.setStyleSheet(
            f"background: {C_SURFACE}; color: {C_TEXT}; border: 1px solid {C_BORDER}; "
            "border-radius: 6px; padding: 8px;"
        )
        self.moment_list.currentItemChanged.connect(self._show_moment_coach)
        layout.addWidget(self.coach_card)

        buttons = QHBoxLayout()
        export_btn = QPushButton("Export annotated PGN")
        copy_btn = QPushButton("Copy PGN")
        missing_btn = QPushButton("Analyse missing moves")
        cancel_btn = QPushButton("Cancel")
        export_btn.clicked.connect(self.export_pgn)
        copy_btn.clicked.connect(self.copy_pgn)
        missing_btn.clicked.connect(self.analyse_missing)
        cancel_btn.clicked.connect(self.reject)
        for button in (export_btn, copy_btn, missing_btn, cancel_btn):
            buttons.addWidget(button)
        layout.addLayout(buttons)
        self.missing_thread = None

    def _show_moment_coach(self, item, _previous=None) -> None:
        if item is None:
            return
        move = item.data(Qt.UserRole)
        if move is None:
            return
        tags = ", ".join(getattr(move, "tactical_tags", []) or [])
        text = getattr(move, "coach_text", "") or "No tactical explanation available."
        if tags:
            text = f"<b>{tags}</b><br>{text}"
        self.coach_card.setText(text)

    def step_moment(self, delta: int) -> None:
        count = self.moment_list.count()
        if count <= 0:
            return
        current = self.moment_list.currentRow()
        target = max(0, min(count - 1, current + delta)) if current >= 0 else (0 if delta >= 0 else count - 1)
        self.moment_list.setCurrentRow(target)

    def export_pgn(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export annotated PGN", "",
                                              "PGN files (*.pgn)")
        if not path:
            return
        text = annotated_pgn(self.logger)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def copy_pgn(self) -> None:
        QApplication.clipboard().setText(annotated_pgn(self.logger))

    def analyse_missing(self) -> None:
        jobs = []
        for seg in self.logger.segments:
            board = seg.board.copy(stack=False)
            for move in seg.moves:
                before = chess.Board()
                before.set_epd(move.key_before)
                if move.cp_before is None or move.cp_after is None:
                    jobs.append((before, chess.Move.from_uci(move.uci)))
        if not jobs:
            return
        if self.missing_thread is not None and self.missing_thread.isRunning():
            self.missing_thread.cancel()
            return
        self.missing_thread = MissingPlyThread(jobs, self.engine, self)
        self.missing_thread.done.connect(lambda: setattr(self.missing_thread, "cancelled", False))
        self.missing_thread.start()


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.analyzer
# ═══════════════════════════════════════════════════════════════════════════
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


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.dialogs
# ═══════════════════════════════════════════════════════════════════════════
class EngineDownloadDialog(QDialog):
    """One dialog for every engine job: progress bar, Cancel, read-only log tail (200 lines).
    download_finished(ok, message) fires once; `spec` holds the verified engine on success."""
    download_finished = pyqtSignal(bool, str)

    def __init__(self, kind: str, parent=None, spec: Optional[EngineSpec] = None):
        super().__init__(parent)
        self.setWindowTitle("Engine download")
        self.setMinimumWidth(420)
        self.kind, self.spec = kind, spec
        self._thread = None
        self._finished = False
        lay = QVBoxLayout(self)
        self.kind_lbl = QLabel(f"Engine: {kind}")
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(200)
        self.log_view.setFixedHeight(130)
        self.btn = QPushButton("Cancel")
        self.btn.clicked.connect(self.cancel)
        for w in (self.kind_lbl, self.bar, self.log_view, self.btn):
            lay.addWidget(w)

    def start(self) -> None:
        if self.kind == "stockfish":
            self._thread = EngineDownloadThread("stockfish", parent=self)
        elif self.kind == "maia":
            self._thread = MaiaInstallerThread(self)
            self._thread.progress.connect(self.log_view.appendPlainText)
            self._thread.finished_install.connect(self._maia_done)
            self._thread.start()
            return
        else:
            self._thread = EngineDownloadThread("verify", self.spec, require_ready=True, parent=self)
        self._thread.progress.connect(self.bar.setValue)
        self._thread.log_line.connect(self.log_view.appendPlainText)
        self._thread.done.connect(self._done)
        self._thread.start()

    def cancel(self) -> None:
        if self._thread is not None and self._thread.isRunning():
            self._thread.cancel()
            self.log_view.appendPlainText("Cancelling…")
        else:
            self.reject()

    def _maia_done(self, ok: bool, message: str) -> None:
        spec = EngineSpec("maia", "maia", "maia3-5m") if ok else None
        self._done(ok, message, spec)

    def _done(self, ok: bool, message: str, spec) -> None:
        if self._finished:
            return
        self._finished = True
        self.log_view.appendPlainText(message)
        if ok and spec is not None:
            self.spec = spec
            self.bar.setValue(100)
        self.btn.setText("Close")
        self.btn.clicked.disconnect()
        self.btn.clicked.connect(self.accept if ok else self.reject)
        self.download_finished.emit(bool(ok), message)

    def closeEvent(self, e):
        if self._thread is not None and self._thread.isRunning():
            self._thread.cancel()
            self._thread.wait(3000)
        super().closeEvent(e)


# ═══════════════════════════════════════════════════════════════════════════════
#  Check-Position window
# ═══════════════════════════════════════════════════════════════════════════════
class PositionViewer(QWidget):
    SIZE = 400

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Check Position")
        self.setWindowFlags(Qt.Window | Qt.WindowStaysOnTopHint)
        self.setStyleSheet(f"background: {C_BG};")

        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(4)

        self.board_label = QLabel()
        self.board_label.setFixedSize(self.SIZE, self.SIZE)
        self.board_label.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.board_label, 0, Qt.AlignHCenter)

        self.info_label = _lbl("")
        self.info_label.setTextFormat(Qt.RichText)
        lay.addWidget(self.info_label)

        lay.addWidget(_lbl("FEN as read from the screen", bold=True, size=8, color=C_MUTED))
        self.fen_edit = QLineEdit()
        self.fen_edit.setReadOnly(True)
        self.fen_edit.setFont(QFont("Consolas", 9))
        self.fen_edit.setStyleSheet(
            f"QLineEdit {{ background: {C_SURFACE}; color: {C_TEXT}; "
            f"border: 1px solid {C_BORDER_HI}; border-radius: 4px; padding: 4px 6px; }}")
        lay.addWidget(self.fen_edit)

        row = QHBoxLayout()
        row.setSpacing(5)
        self.btn_copy    = _btn("Copy FEN", "ghost", 80)
        self.btn_lichess = _btn("Open in Lichess", "ghost", 110)
        self.btn_copy.clicked.connect(self._copy)
        self.btn_lichess.clicked.connect(self._lichess)
        row.addWidget(self.btn_copy)
        row.addWidget(self.btn_lichess)
        row.addStretch()
        lay.addLayout(row)

    def _copy(self):
        QApplication.clipboard().setText(self.fen_edit.text())
        self.btn_copy.setText("Copied ✓")
        QTimer.singleShot(1200, lambda: self.btn_copy.setText("Copy FEN"))

    def _lichess(self):
        fen = self.fen_edit.text().strip()
        if fen:
            webbrowser.open("https://lichess.org/analysis/" + fen.replace(" ", "_"))

    def show_position(self, data, flipped):
        try:
            board = chess.Board(data["fen"])
        except Exception:
            return
        svg = chess.svg.board(board, flipped=flipped, size=self.SIZE, coordinates=True)
        renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
        pm = QPixmap(self.SIZE, self.SIZE)
        pm.fill(QColor(C_SURFACE))
        painter = QPainter(pm)
        renderer.render(painter)
        painter.end()
        self.board_label.setPixmap(pm)
        self.info_label.setText(
            f"Confidence {data['confidence']:.0%}  ·  "
            f"{'Black' if flipped else 'White'} at bottom")
        self.fen_edit.setText(data["fen"])
        self.fen_edit.setCursorPosition(0)


# ═══════════════════════════════════════════════════════════════════════════════
#  Settings dialog
# ═══════════════════════════════════════════════════════════════════════════════
DIALOG_QSS = f"""
QDialog {{ background: {C_BG}; }}
QLabel {{ color: {C_TEXT}; background: transparent; font-size: 11px; }}
QLineEdit, QSpinBox, QComboBox {{
    background: {C_SURFACE}; color: {C_TEXT};
    border: 1px solid {C_BORDER_HI}; border-radius: 4px;
    padding: 2px 6px; min-height: 20px; font-size: 11px;
}}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{ border-color: {C_ACCENT}; }}
QSpinBox::up-button, QSpinBox::down-button {{
    background: {C_BORDER_HI}; border: none; width: 14px; }}
QComboBox::drop-down {{ border: none; width: 16px; }}
QComboBox QAbstractItemView {{
    background: {C_SURFACE}; color: {C_TEXT};
    selection-background-color: {C_ACCENT}; border: 1px solid {C_BORDER_HI}; }}
QCheckBox {{ color: {C_TEXT}; font-size: 11px; spacing: 6px; }}
QCheckBox::indicator {{ width: 13px; height: 13px; border: 1px solid {C_BORDER_HI};
    border-radius: 3px; background: {C_SURFACE}; }}
QCheckBox::indicator:checked {{ background: {C_ACCENT}; border-color: {C_ACCENT}; }}
QToolTip {{ background: {C_SURFACE}; color: {C_TEXT}; border: 1px solid {C_BORDER_HI}; }}
"""


class SettingsDialog(QDialog):
    def __init__(self, parent=None, updater=None):
        super().__init__(parent)
        self.updater = updater
        self.setWindowTitle(f"{APP_NAME} — Settings")
        self.setMinimumWidth(470)
        self.setStyleSheet(DIALOG_QSS)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 12)
        lay.setSpacing(6)

        # ── Engine ────────────────────────────────────────────────────────────
        lay.addWidget(self._section("ENGINE"))
        row = QHBoxLayout()
        row.setSpacing(5)
        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("Path to the Stockfish executable")
        b_browse = _btn("Browse…", "ghost", 72)
        b_auto   = _btn("Detect",  "ghost", 60)
        b_browse.clicked.connect(self._browse)
        b_auto.clicked.connect(self._detect)
        row.addWidget(self.path_edit, 1)
        row.addWidget(b_browse)
        row.addWidget(b_auto)
        lay.addLayout(row)

        g = self._grid()
        self.sp_threads = QSpinBox()
        self.sp_threads.setRange(1, max(1, os.cpu_count() or 4))
        self.sp_hash = QSpinBox()
        self.sp_hash.setRange(16, 8192)
        self.sp_hash.setSingleStep(64)
        self.sp_hash.setSuffix(" MB")
        self.sp_lines = QSpinBox()
        self.sp_lines.setRange(1, MAX_MULTIPV)
        self.cb_side = QComboBox()
        self.cb_side.addItems(["Auto", "White", "Black"])
        self._add(g, 0, "CPU threads", self.sp_threads, "More threads = faster analysis.")
        self._add(g, 1, "Hash memory", self.sp_hash, "Stockfish transposition table size.")
        self._add(g, 2, "Moves shown", self.sp_lines, "How many best moves / arrows to display (1–3).")
        self._add(g, 3, "Analyse for", self.cb_side,
                  "Auto: your colour = bottom of the board, turn inferred from the moves.\n"
                  "White / Black: explicit override — always analyse for that side.")
        self.cb_engine_mode = QComboBox()
        self.cb_engine_mode.addItems(["Stockfish (best move)", "Maia (human move)"])
        self.sp_maia_elo = QSpinBox()
        self.sp_maia_elo.setRange(MAIA_ELO_MIN, MAIA_ELO_MAX)
        self.sp_maia_elo.setSingleStep(100)
        self.maia_path_edit = QLineEdit()
        self.maia_path_edit.setPlaceholderText("maia3-uci")
        self._add(g, 4, "Engine mode", self.cb_engine_mode)
        self.cb_engine_mode.setFixedWidth(190)
        self._add(g, 5, "Maia Elo", self.sp_maia_elo)
        lay.addLayout(g)
        maia_path_row = QHBoxLayout()
        maia_path_row.addWidget(_lbl("Maia UCI path", size=9, color=C_MUTED))
        maia_path_row.addWidget(self.maia_path_edit, 1)
        lay.addLayout(maia_path_row)
        self.lbl_engine_warn = _lbl("High values can crash Stockfish; a lower tier will be used "
                                    "automatically on failure.", size=8, color=C_WARN)
        self.lbl_engine_warn.setWordWrap(True)
        self.lbl_engine_warn.hide()
        lay.addWidget(self.lbl_engine_warn)
        self.sp_threads.valueChanged.connect(self._update_engine_warn)
        self.sp_hash.valueChanged.connect(self._update_engine_warn)

        # ── Recognition ───────────────────────────────────────────────────────
        lay.addWidget(self._section("BOARD RECOGNITION"))
        g = self._grid()
        self.sp_conf = QSpinBox()
        self.sp_conf.setRange(30, 99)
        self.sp_conf.setSuffix(" %")
        self.sp_debounce = QSpinBox()
        self.sp_debounce.setRange(1, 10)
        self._add(g, 0, "Min. confidence", self.sp_conf,
                  "Reads below this are ignored. Raise it if you get wrong positions.")
        self._add(g, 1, "Stable reads", self.sp_debounce,
                  "Identical consecutive reads required before analysing (filters animations).")
        lay.addLayout(g)

        # ── Display ───────────────────────────────────────────────────────────
        lay.addWidget(self._section("DISPLAY"))
        g = self._grid()
        self.sp_opacity = QSpinBox()
        self.sp_opacity.setRange(20, 100)
        self.sp_opacity.setSingleStep(5)
        self.sp_opacity.setSuffix(" %")
        self._add(g, 0, "Arrow opacity", self.sp_opacity)
        lay.addLayout(g)
        self.chk_arrows    = QCheckBox("Show arrows on the board")
        self.chk_highlight = QCheckBox("Highlight target squares")
        self.chk_opponent  = QCheckBox("Also show opponent's best reply")
        self.chk_scan      = QCheckBox("Scan animation (subtle sweep on every scan)")
        self.chk_flash     = QCheckBox("Grid flash (when the position changes)")
        self.chk_top       = QCheckBox("Keep this panel on top of other windows")
        self.chk_evalbar   = QCheckBox("Show evaluation bar")
        self.chk_hover_blur = QCheckBox("Blur the board while a hand is over it")
        self.sp_hover_blur_radius = QSpinBox()
        self.sp_hover_blur_radius.setRange(3, 21)
        self.sp_hover_blur_radius.setSingleStep(2)
        for c in (self.chk_arrows, self.chk_evalbar, self.chk_hover_blur,
                  self.chk_highlight, self.chk_opponent, self.chk_scan, self.chk_flash, self.chk_top):
            lay.addWidget(c)
        g_blur = self._grid()
        self._add(g_blur, 0, "Blur radius", self.sp_hover_blur_radius,
                  "Gaussian blur kernel size; use an odd value from 3 to 21.")
        lay.addLayout(g_blur)

        # ── Stockfish updater ─────────────────────────────────────────────────
        lay.addWidget(self._section("STOCKFISH UPDATE"))
        self.lbl_stockfish_update = QLabel()
        self.lbl_stockfish_update.setWordWrap(True)
        self.lbl_stockfish_update.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.btn_stockfish_update = _btn("Check for Stockfish update now", "ghost", 210)
        self.btn_stockfish_update.clicked.connect(self._check_stockfish_update)
        lay.addWidget(self.lbl_stockfish_update)
        lay.addWidget(self.btn_stockfish_update, 0, Qt.AlignLeft)
        if self.updater is not None:
            self.updater.state_changed.connect(self._on_stockfish_update_state)
        self._refresh_stockfish_update_state()

        # ── Game log ──────────────────────────────────────────────────────────
        lay.addWidget(self._section("GAME LOG"))
        self.chk_loggame = QCheckBox("Log game (default for the panel toggle)")
        lay.addWidget(self.chk_loggame)
        g = self._grid()
        self.sp_accn = QSpinBox()
        self.sp_accn.setRange(1, 40)
        self._add(g, 0, "Show accuracy after", self.sp_accn, "Number of logged moves before ACC appears.")
        lay.addLayout(g)

        # ── General / debug ───────────────────────────────────────────────────
        lay.addWidget(self._section("GENERAL"))
        row = QHBoxLayout()
        self.chk_logfile = QCheckBox("Write a log file")
        b_logs = _btn("Open log folder", "ghost", 110)
        b_logs.clicked.connect(self._open_logs)
        row.addWidget(self.chk_logfile)
        row.addStretch()
        row.addWidget(b_logs)
        lay.addLayout(row)
        self.chk_debug  = QCheckBox("Debug mode  (Ctrl+D)")
        self.chk_dframe = QCheckBox("Save debug frames (last 50, in %APPDATA%\\ChessOracle\\debug)")
        lay.addWidget(self.chk_debug)
        lay.addWidget(self.chk_dframe)

        # ── Footer ────────────────────────────────────────────────────────────
        lay.addSpacing(6)
        foot = QHBoxLayout()
        foot.setSpacing(6)
        foot.addWidget(_lbl(f"{APP_NAME} v{APP_VERSION}", size=8, color=C_FAINT))
        foot.addStretch()
        b_reset  = _btn("Reset to defaults", "ghost", 110)
        b_cancel = _btn("Cancel", "ghost", 70)
        b_save   = _btn("Save", "primary", 70)
        b_reset.clicked.connect(self._reset)
        b_cancel.clicked.connect(self.reject)
        b_save.clicked.connect(self._save)
        b_save.setDefault(True)
        foot.addWidget(b_reset)
        foot.addWidget(b_cancel)
        foot.addWidget(b_save)
        lay.addLayout(foot)

        self._load({k: cfg[k] for k in SETTING_KEYS})

    # layout helpers
    @staticmethod
    def _section(text):
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 8, 0, 0)
        h.setSpacing(8)
        h.addWidget(_lbl(text, bold=True, size=8))
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFixedHeight(1)
        line.setStyleSheet(f"background: {C_BORDER}; border: none;")
        h.addWidget(line, 1)
        return w

    @staticmethod
    def _grid():
        g = QGridLayout()
        g.setHorizontalSpacing(12)
        g.setVerticalSpacing(6)
        g.setColumnStretch(2, 1)
        return g

    @staticmethod
    def _add(g, row, label, widget, tip=""):
        lab = QLabel(label)
        widget.setFixedWidth(110)
        if tip:
            lab.setToolTip(tip)
            widget.setToolTip(tip)
        g.addWidget(lab, row, 0)
        g.addWidget(widget, row, 1)

    # data
    def _load(self, d):
        self.path_edit.setText(str(d["stockfish_path"]))
        self.cb_engine_mode.setCurrentIndex(1 if d["engine_mode"] == "maia" else 0)
        self.sp_maia_elo.setValue(max(MAIA_ELO_MIN, min(MAIA_ELO_MAX, int(d["maia_elo"]))))
        self.maia_path_edit.setText(str(d["maia_path"]))
        self.sp_threads.setValue(int(d["threads"]))
        self.sp_hash.setValue(int(d["hash_mb"]))
        self.sp_lines.setValue(int(d["multipv"]))
        side = d["side"] if d["side"] in SIDE_VALUES else "auto"
        self.cb_side.setCurrentIndex(SIDE_VALUES.index(side))
        self.sp_conf.setValue(int(d["min_conf"]))
        self.sp_debounce.setValue(int(d["debounce"]))
        self.sp_opacity.setValue(int(d["arrow_opacity"]))
        self.chk_arrows.setChecked(bool(d["show_arrows"]))
        self.chk_evalbar.setChecked(bool(d["show_eval_bar"]))
        self.chk_hover_blur.setChecked(bool(d["hover_blur"]))
        self.sp_hover_blur_radius.setValue(max(3, min(21, int(d["hover_blur_radius"]))))
        self.chk_highlight.setChecked(bool(d["highlight_targets"]))
        self.chk_opponent.setChecked(bool(d["show_opponent"]))
        self.chk_scan.setChecked(bool(d["scan_anim"]))
        self.chk_flash.setChecked(bool(d["flash_grid"]))
        self.chk_top.setChecked(bool(d["keep_on_top"]))
        self.chk_loggame.setChecked(bool(d["log_game"]))
        self.sp_accn.setValue(int(d["acc_after_n"]))
        self.chk_logfile.setChecked(bool(d["log_to_file"]))
        self.chk_debug.setChecked(bool(d["debug"]))
        self.chk_dframe.setChecked(bool(d["debug_frames"]))
        self._update_engine_warn()

    def _refresh_stockfish_update_state(self):
        tag, path = StockfishUpdater.current_state()
        self._on_stockfish_update_state(tag, path)

    def _on_stockfish_update_state(self, tag, path):
        self.lbl_stockfish_update.setText(
            f"Current release: {tag or 'not recorded'}\nBinary path: {path or 'not configured'}")

    def _check_stockfish_update(self):
        if self.updater is not None:
            self.lbl_stockfish_update.setText("Checking for a newer Stockfish release…")
            self.updater.check_now()

    def _update_engine_warn(self, *_):
        self.lbl_engine_warn.setVisible(self.sp_hash.value() > 2048 or self.sp_threads.value() > 8)

    def values(self):
        return {
            "stockfish_path":    self.path_edit.text().strip(),
            "engine_mode":       "maia" if self.cb_engine_mode.currentIndex() == 1 else "stockfish",
            "maia_path":         self.maia_path_edit.text().strip() or "maia3-uci",
            "maia_elo":          self.sp_maia_elo.value(),
            "hover_blur":        self.chk_hover_blur.isChecked(),
            "hover_blur_radius": self.sp_hover_blur_radius.value(),
            "threads":           self.sp_threads.value(),
            "hash_mb":           self.sp_hash.value(),
            "multipv":           self.sp_lines.value(),
            "side":              SIDE_VALUES[self.cb_side.currentIndex()],
            "min_conf":          self.sp_conf.value(),
            "debounce":          self.sp_debounce.value(),
            "arrow_opacity":     self.sp_opacity.value(),
            "show_arrows":       self.chk_arrows.isChecked(),
            "show_eval_bar":     self.chk_evalbar.isChecked(),
            "highlight_targets": self.chk_highlight.isChecked(),
            "show_opponent":     self.chk_opponent.isChecked(),
            "scan_anim":         self.chk_scan.isChecked(),
            "flash_grid":        self.chk_flash.isChecked(),
            "keep_on_top":       self.chk_top.isChecked(),
            "log_game":          self.chk_loggame.isChecked(),
            "acc_after_n":       self.sp_accn.value(),
            "log_to_file":       self.chk_logfile.isChecked(),
            "debug":             self.chk_debug.isChecked(),
            "debug_frames":      self.chk_dframe.isChecked(),
        }

    # actions
    def _browse(self):
        start = os.path.dirname(self.path_edit.text()) or os.path.expanduser("~")
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Stockfish executable", start,
            "Executables (*.exe);;All files (*)")
        if path:
            self.path_edit.setText(os.path.normpath(path))

    def _detect(self):
        found = find_stockfish(self.path_edit.text().strip())
        if found:
            self.path_edit.setText(os.path.normpath(found))
        else:
            QMessageBox.information(
                self, "Stockfish not found",
                "Couldn't find Stockfish automatically.\n"
                "Download it from stockfishchess.org, then use Browse…")

    def _open_logs(self):
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            if sys.platform == "win32":
                os.startfile(DATA_DIR)
            else:
                webbrowser.open("file://" + DATA_DIR)
        except Exception as exc:
            QMessageBox.warning(self, "Open log folder", str(exc))

    def _reset(self):
        d = {k: DEFAULTS[k] for k in SETTING_KEYS}
        d["stockfish_path"] = find_stockfish() or DEFAULTS["stockfish_path"]
        self._load(d)

    def _save(self):
        path = self.path_edit.text().strip()
        if not os.path.isfile(path):
            r = QMessageBox.question(
                self, "Stockfish not found",
                "No file exists at that path, so analysis won't work.\n\nSave anyway?")
            if r != QMessageBox.Yes:
                return
        self.accept()


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.overlays
# ═══════════════════════════════════════════════════════════════════════════
ARROW_COLORS = [
    QColor(220,  40,  40, ARROW_ALPHA),   # PV1 red
    QColor(235, 190,   0, ARROW_ALPHA),   # PV2 yellow
    QColor( 30, 185,  60, ARROW_ALPHA),   # PV3 green
]


MOVE_DOT = [QColor(229, 62, 62), QColor(235, 190, 0), QColor(56, 200, 100)]


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


# ═══════════════════════════════════════════════════════════════════════════════
#  Arrow geometry (pure functions — also used by the self-checks and debug view)
# ═══════════════════════════════════════════════════════════════════════════════
def _straight_arrow(A: Point, B: Point, unit: float):
    dx, dy = B[0] - A[0], B[1] - A[1]
    dist = math.hypot(dx, dy)
    if dist < 1:
        return None
    ux, uy = dx / dist, dy / dist
    px, py = -uy, ux
    sh = unit * ARROW_SHAFT_FRAC / 2.0
    hh = ARROW_HEAD_W_FRAC * unit / 2.0
    hl = ARROW_HEAD_L_FRAC * unit
    start = (A[0] + ux * ARROW_TAIL_INSET * unit, A[1] + uy * ARROW_TAIL_INSET * unit)
    tip   = (B[0] - ux * ARROW_TIP_GAP * unit,   B[1] - uy * ARROW_TIP_GAP * unit)
    total = math.hypot(tip[0] - start[0], tip[1] - start[1])
    hl = min(hl, total * 0.75)
    neck = (tip[0] - ux * hl, tip[1] - uy * hl)
    poly = [
        (start[0] + px * sh, start[1] + py * sh),
        (neck[0] + px * sh,  neck[1] + py * sh),
        (neck[0] + px * hh,  neck[1] + py * hh),
        tip,
        (neck[0] - px * hh,  neck[1] - py * hh),
        (neck[0] - px * sh,  neck[1] - py * sh),
        (start[0] - px * sh, start[1] - py * sh),
    ]
    return poly, [start, neck, tip]


def _knight_arrow(A: Point, B: Point, unit: float):
    """L-shaped arrow: one polygon (mitred elbow, no seam), head on the last leg."""
    dx, dy = B[0] - A[0], B[1] - A[1]
    if min(abs(dx), abs(dy)) < 1:
        return None
    long_is_x = abs(dx) > abs(dy)
    first_along_long = KNIGHT_LONG_LEG_FIRST
    if long_is_x == first_along_long:
        E = (B[0], A[1])        # horizontal leg first
    else:
        E = (A[0], B[1])        # vertical leg first
    l1 = math.hypot(E[0] - A[0], E[1] - A[1])
    l2 = math.hypot(B[0] - E[0], B[1] - E[1])
    if l1 < 1 or l2 < 1:
        return None
    u1 = ((E[0] - A[0]) / l1, (E[1] - A[1]) / l1)
    u2 = ((B[0] - E[0]) / l2, (B[1] - E[1]) / l2)
    n1 = (-u1[1], u1[0])
    n2 = (-u2[1], u2[0])
    sh = unit * ARROW_SHAFT_FRAC / 2.0
    hh = ARROW_HEAD_W_FRAC * unit / 2.0
    hl = min(ARROW_HEAD_L_FRAC * unit, max(1.0, (l2 - ARROW_TIP_GAP * unit)) * 0.8)

    S   = (A[0] + u1[0] * ARROW_TAIL_INSET * unit, A[1] + u1[1] * ARROW_TAIL_INSET * unit)
    tip = (B[0] - u2[0] * ARROW_TIP_GAP * unit,    B[1] - u2[1] * ARROW_TIP_GAP * unit)
    N   = (tip[0] - u2[0] * hl, tip[1] - u2[1] * hl)
    dot = n1[0] * n2[0] + n1[1] * n2[1]
    mx, my = (n1[0] + n2[0]) / (1.0 + dot), (n1[1] + n2[1]) / (1.0 + dot)   # mitre vector

    poly = [
        (S[0] + n1[0] * sh, S[1] + n1[1] * sh),
        (E[0] + mx * sh,    E[1] + my * sh),
        (N[0] + n2[0] * sh, N[1] + n2[1] * sh),
        (N[0] + n2[0] * hh, N[1] + n2[1] * hh),
        tip,
        (N[0] - n2[0] * hh, N[1] - n2[1] * hh),
        (N[0] - n2[0] * sh, N[1] - n2[1] * sh),
        (E[0] - mx * sh,    E[1] - my * sh),
        (S[0] - n1[0] * sh, S[1] - n1[1] * sh),
    ]
    return poly, [S, E, N, tip]


def arrow_geometry(A: Point, B: Point, unit: float, knight: bool):
    """-> (polygon points, control points) or None.  Knights get the L, all else straight."""
    if knight:
        r = _knight_arrow(A, B, unit)
        if r is not None:
            return r
    return _straight_arrow(A, B, unit)


@dataclass(frozen=True)
class ArrowSpec:
    from_sq: int
    to_sq:   int
    knight:  bool
    idx:     int           # 0 = PV1 (red), 1 = PV2 (yellow), 2 = PV3 (green)


# ═══════════════════════════════════════════════════════════════════════════════
#  Board selector (full-screen drag — the selection is only a SEARCH REGION)
# ═══════════════════════════════════════════════════════════════════════════════
class BoardSelector(QWidget):
    def __init__(self, callback, cancel_callback=None):
        super().__init__()
        self.callback        = callback
        self.cancel_callback = cancel_callback
        self.selecting = False
        self._has_sel  = False
        self._finished = False
        self.start = QPoint()
        self.end   = QPoint()

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setCursor(Qt.CrossCursor)
        self.setFocusPolicy(Qt.StrongFocus)

        # Current selector is deliberately scoped to the primary screen. The selected
        # logical rectangle is converted to capture pixels using that screen's DPR.
        screen = QGuiApplication.primaryScreen()
        self.full_pixmap = screen.grabWindow(0)
        self.setGeometry(screen.geometry())

    def showEvent(self, e):
        super().showEvent(e)
        self.activateWindow()
        self.setFocus()

    def _cancel(self):
        if self._finished:
            return
        self._finished = True
        self.close()
        if self.cancel_callback:
            self.cancel_callback()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self._cancel()

    def _sel_rect(self):
        return QRect(self.start, self.end).normalized()

    def mousePressEvent(self, e):
        if e.button() == Qt.RightButton:
            self._cancel()
        elif e.button() == Qt.LeftButton:
            self.start = e.pos()
            self.end   = e.pos()
            self.selecting = True
            self._has_sel  = True
            self.update()

    def mouseMoveEvent(self, e):
        if self.selecting:
            self.end = e.pos()
            self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.selecting and not self._finished:
            self.selecting = False
            self._finished = True
            self.end = e.pos()
            rect = self._sel_rect()
            self.close()
            if rect.width() > 120 and rect.height() > 120:
                self.callback(rect.x(), rect.y(), rect.width(), rect.height())
            elif self.cancel_callback:
                self.cancel_callback()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.drawPixmap(0, 0, self.full_pixmap)
        dim = QColor(8, 15, 32, 150)
        if self._has_sel:
            sel = QRectF(self._sel_rect())
            outer = QPainterPath()
            outer.addRect(QRectF(self.rect()))
            inner = QPainterPath()
            inner.addRect(sel)
            p.fillPath(outer.subtracted(inner), dim)
            p.setPen(QPen(QColor(C_SKY), 2))
            p.setBrush(Qt.NoBrush)
            p.drawRect(sel)
            label = f"search region  {int(sel.width())} × {int(sel.height())}"
            self._pill(p, label, QPointF(sel.left(), max(8.0, sel.top() - 34)), 11)
        else:
            p.fillRect(self.rect(), dim)
            self._pill(p, "Drag a box around the board (margins are fine)   ·   Esc to cancel",
                       QPointF(self.width() / 2.0, 40), 12, centered=True)
        p.end()

    @staticmethod
    def _pill(p, text, pos, size, centered=False):
        p.save()
        p.setFont(QFont("Segoe UI", size, QFont.DemiBold))
        tw = p.fontMetrics().horizontalAdvance(text)
        w, h = tw + 28, 28
        x = pos.x() - w / 2.0 if centered else pos.x()
        r = QRectF(x, pos.y(), w, h)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(15, 23, 42, 230))
        p.drawRoundedRect(r, h / 2.0, h / 2.0)
        p.setPen(QColor("#F8FAFC"))
        p.drawText(r, Qt.AlignCenter, text)
        p.restore()


class ClockRegionSelector(QWidget):
    """Two-step full-screen selector for top/opponent and bottom/user clock crops."""
    def __init__(self, callback, cancel_callback=None):
        super().__init__()
        self.callback, self.cancel_callback = callback, cancel_callback
        self.step, self.selecting, self.finished = 0, False, False
        self.start, self.end = QPoint(), QPoint()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setCursor(Qt.CrossCursor); self.setFocusPolicy(Qt.StrongFocus)
        screen=QGuiApplication.primaryScreen(); self.full_pixmap=screen.grabWindow(0); self.setGeometry(screen.geometry())
    def showEvent(self,e):
        super().showEvent(e); self.activateWindow(); self.setFocus()
    def keyPressEvent(self,e):
        if e.key()==Qt.Key_Escape:
            self.finished=True; self.close()
            if self.cancel_callback: self.cancel_callback()
    def mousePressEvent(self,e):
        if e.button()==Qt.RightButton:
            self.finished=True; self.close()
            if self.cancel_callback: self.cancel_callback()
        elif e.button()==Qt.LeftButton:
            self.start=e.pos(); self.end=e.pos(); self.selecting=True; self.update()
    def mouseMoveEvent(self,e):
        if self.selecting: self.end=e.pos(); self.update()
    def mouseReleaseEvent(self,e):
        if e.button()!=Qt.LeftButton or not self.selecting: return
        self.selecting=False; self.end=e.pos(); r=QRect(self.start,self.end).normalized()
        if r.width()<8 or r.height()<5:
            self.update(); return
        rect=(self.geometry().x()+r.x(), self.geometry().y()+r.y(), r.width(), r.height())
        if self.step==0:
            self.top=rect; self.step=1; self.update()
        else:
            self.finished=True; self.close(); self.callback(self.top,rect)
    def paintEvent(self,e):
        p=QPainter(self); p.drawPixmap(0,0,self.full_pixmap); p.fillRect(self.rect(),QColor(8,15,32,145))
        if self.selecting:
            r=QRectF(QRect(self.start,self.end).normalized()); p.setPen(QPen(QColor(C_SKY),2)); p.setBrush(Qt.NoBrush); p.drawRect(r)
        msg="Select TOP (opponent) clock region" if self.step==0 else "Select BOTTOM (your) clock region"
        BoardSelector._pill(p,msg+"  ·  Esc cancels",QPointF(self.width()/2,40),12,centered=True); p.end()


class ClockConfirmOverlay(QWidget):
    def __init__(self, rects):
        super().__init__(); self.setWindowFlags(Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.Tool)
        self.setAttribute(Qt.WA_TransparentForMouseEvents); self.setAttribute(Qt.WA_TranslucentBackground)
        screen=QGuiApplication.primaryScreen(); self.setGeometry(screen.geometry()); self.rects=rects
        self.show(); self.raise_(); QTimer.singleShot(500,self.close)
    def paintEvent(self,e):
        p=QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        for r in self.rects:
            x,y,w,h=r; local=QRectF(x-self.geometry().x(),y-self.geometry().y(),w,h)
            p.setPen(QPen(QColor(C_SKY),2)); p.setBrush(Qt.NoBrush); p.drawRect(local)
        p.end()


# ═══════════════════════════════════════════════════════════════════════════════
#  Board overlays — shared base pins the window EXACTLY to the detected board rect
# ═══════════════════════════════════════════════════════════════════════════════
class BoardOverlay(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.FramelessWindowHint       |
            Qt.WindowStaysOnTopHint      |
            Qt.WindowTransparentForInput |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setContentsMargins(0, 0, 0, 0)
        self._rect     = None
        self._dpr      = 1.0
        self._flipped  = False
        self._excluded = False
        self._active   = False
        self._board: Optional[chess.Board] = None
        self._model: Optional[BoardModel] = None
        # Relocation hysteresis: require repeated, consistent geometry before moving.
        self._relocate_candidate = None
        self._relocate_hits = 0

    def set_dpr(self, dpr):
        self._dpr = float(dpr) or 1.0

    def place(self, rect):
        """Pin to the physical capture-pixel grid. Fixed size => nothing can resize it."""
        x, y, w, h = snap_rect_to_capture_grid(tuple(rect), self._dpr)
        self._rect = (x, y, w, h)
        self._relocate_candidate = None
        self._relocate_hits = 0
        self.setFixedSize(w, h)
        self.move(x, y)
        self.raise_()
        self._model = None
        self.update()

    def relocate(self, rect):
        snapped = snap_rect_to_capture_grid(tuple(rect), self._dpr)
        if self._rect is None:
            self.place(snapped)
            return
        # A gradual detector wobble must not walk the overlay sideways. Move only
        # after the same new rectangle is seen repeatedly; real board motion still
        # follows after three consistent geometry reports.
        if max(abs(a - b) for a, b in zip(self._rect, snapped)) < 3:
            self._relocate_candidate = None
            self._relocate_hits = 0
            return
        if self._relocate_candidate is not None and max(
                abs(a - b) for a, b in zip(self._relocate_candidate, snapped)) <= 2:
            self._relocate_hits += 1
        else:
            self._relocate_candidate = snapped
            self._relocate_hits = 1
        if self._relocate_hits >= 3:
            self.place(snapped)
            self._relocate_candidate = None
            self._relocate_hits = 0

    def _show_pinned(self):
        self.show()
        self.raise_()
        self.place(self._rect)      # re-apply after the native window exists
        if not self._excluded:
            self._excluded = exclude_from_capture(self)

    def set_perspective(self, is_black_bottom):
        if bool(is_black_bottom) != self._flipped:
            self._flipped = bool(is_black_bottom)
            self._model = None
        self.update()

    def set_board(self, board: Optional[chess.Board]):
        self._board = board
        self._model = None
        self.update()

    def model(self) -> BoardModel:
        if self._model is None:
            self._model = BoardModel(self.width(), self.height(), self._flipped, self._board)
        return self._model

    def square_center(self, sq):
        return self.model().center(sq)


class HoverBlurOverlay(BoardOverlay):
    """Full-board blur shown only while the analyzer detects motion over the board."""
    BLUR_RADIUS = 7
    DARKEN_ALPHA = 0.18
    FADE_IN = 0.12
    FADE_OUT = 0.20

    def __init__(self):
        super().__init__()
        self._img: Optional[np.ndarray] = None
        self._t_target = 0.0
        self._t_current = 0.0
        self._intro_until = 0.0
        self._radius = max(3, min(21, int(cfg["hover_blur_radius"]))) | 1
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self.hide()

    def set_radius(self, radius):
        self._radius = max(3, min(21, int(radius)))
        if self._radius % 2 == 0:
            self._radius = min(21, self._radius + 1)
        self.update()

    def start(self, rect):
        if not cfg["hover_blur"]:
            self.stop()
            return
        self.place(rect)
        self._active = True
        self._t_target = 0.0
        self._show_pinned()  # inherited implementation also excludes this window from capture

    def stop(self):
        self._active = False
        self._t_target = 0.0
        self._t_current = 0.0
        self._intro_until = 0.0
        self._img = None
        self._timer.stop()
        self.hide()

    def intro(self, rect, board_bgr, duration=0.72):
        """Brief one-time blurred/darkened board reveal; does not require hover-blur setting."""
        if board_bgr is None or not getattr(board_bgr, "size", 0):
            return
        self.place(rect)
        self._active = True
        self._img = np.ascontiguousarray(board_bgr.copy())
        self._t_current = 0.0
        self._t_target = 1.0
        self._intro_until = time.monotonic() + max(0.15, float(duration))
        self._show_pinned()
        if not self._timer.isActive():
            self._timer.start()

    def set_motion(self, moving: bool, bgr: Optional[np.ndarray] = None):
        if not cfg["hover_blur"] or not self._active:
            return
        if self._intro_until and time.monotonic() < self._intro_until:
            return                                  # don't interrupt the one-time startup reveal
        if moving and bgr is not None:
            self._img = bgr.copy()
            self._t_target = 1.0
        else:
            self._t_target = 0.0
        if not self._timer.isActive():
            self._timer.start()
        self.update()

    def _tick(self):
        if self._intro_until and time.monotonic() >= self._intro_until:
            self._intro_until = 0.0
            self._t_target = 0.0
        step = (1.0 / max(1.0, self.FADE_IN * 60.0)
                if self._t_target > self._t_current else
                1.0 / max(1.0, self.FADE_OUT * 60.0))
        if self._t_current < self._t_target:
            self._t_current = min(self._t_target, self._t_current + step)
        elif self._t_current > self._t_target:
            self._t_current = max(self._t_target, self._t_current - step)
        if self._t_current <= 0.01 and self._t_target <= 0.0:
            self._timer.stop()
        self.update()

    def paintEvent(self, _event):
        if not self._active or self._img is None or self._t_current <= 0.01:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setOpacity(self._t_current)
        radius = max(3, min(21, int(self._radius))) | 1
        blurred = cv2.GaussianBlur(self._img, (radius, radius), 0)
        rgb = cv2.cvtColor(blurred, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        qimg = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
        p.drawImage(QRectF(0, 0, self.width(), self.height()), qimg)
        p.fillRect(QRectF(self.rect()), QColor(0, 0, 0, int(255 * self.DARKEN_ALPHA)))
        p.end()


class ArrowOverlay(BoardOverlay):
    FADE          = 0.18
    STALE_OPACITY = 0.30

    def __init__(self):
        super().__init__()
        self._cur: List[ArrowSpec] = []
        self._old: List[ArrowSpec] = []
        self._cur_t0 = self._old_t0 = -1e9
        self._stale = self._stale_target = 1.0
        self._last_tick = time.monotonic()
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self.hide()

    def start(self, rect):
        self._cur, self._old = [], []
        self._stale = self._stale_target = 1.0
        self.place(rect)
        self._active = True
        self._show_pinned()

    def stop(self):
        self._active = False
        self._cur, self._old = [], []
        self._timer.stop()
        self.hide()

    def current_specs(self) -> List[ArrowSpec]:
        return list(self._cur)

    def set_stale(self, stale):
        self._stale_target = self.STALE_OPACITY if stale else 1.0
        self._ensure_timer()

    def show_moves(self, moves, board: Optional[chess.Board] = None):
        specs = []
        for i, mv in enumerate(list(moves)[:int(cfg["multipv"])]):
            knight = bool(board is not None and board.piece_type_at(mv.from_square) == chess.KNIGHT)
            specs.append(ArrowSpec(mv.from_square, mv.to_square, knight, i))
        self._stale_target = 1.0
        if specs != self._cur:
            now = time.monotonic()
            self._old, self._old_t0 = self._cur, now
            self._cur, self._cur_t0 = specs, now
        self._ensure_timer()

    def clear_arrows(self):
        self.show_moves([])

    def _ensure_timer(self):
        if self._active and not self._timer.isActive():
            self._last_tick = time.monotonic()
            self._timer.start()

    def _tick(self):
        now = time.monotonic()
        dt = now - self._last_tick
        self._last_tick = now
        diff = self._stale_target - self._stale
        if abs(diff) < 0.01:
            self._stale = self._stale_target
        else:
            self._stale += diff * min(1.0, dt * 14.0)
        if self._old and now - self._old_t0 >= self.FADE:
            self._old = []
        cur_done = now - self._cur_t0 >= self.FADE
        if not self._old and cur_done and self._stale == self._stale_target:
            self._timer.stop()
        self.update()

    def paintEvent(self, _event):
        if not (self._cur or self._old):
            return
        now = time.monotonic()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(Qt.NoPen)
        if self._old:
            fade = 1.0 - ease_out((now - self._old_t0) / self.FADE)
            if fade > 0.0:
                p.setOpacity(fade * self._stale)
                self._draw_layer(p, self._old, 1.0)
        if self._cur:
            fade = ease_out((now - self._cur_t0) / self.FADE)
            p.setOpacity(fade * self._stale)
            self._draw_layer(p, self._cur, fade)
        p.end()

    def _draw_layer(self, p, specs: List[ArrowSpec], progress: float = 1.0):
        model = self.model()
        if cfg["highlight_targets"]:
            for spec in reversed(specs):
                self._draw_highlight(p, model, spec)
        if cfg["show_arrows"]:
            for spec in reversed(specs):
                self._draw_arrow(p, model, spec, progress)

    @staticmethod
    def _draw_highlight(p, model: BoardModel, spec: ArrowSpec):
        base = ARROW_COLORS[min(spec.idx, len(ARROW_COLORS) - 1)]
        k = PV_OPACITY[min(spec.idx, len(PV_OPACITY) - 1)]
        dst = model.rect(spec.to_sq).adjusted(1.5, 1.5, -1.5, -1.5)
        fill = QColor(base)
        fill.setAlpha(int(255 * HIGHLIGHT_FILL_ALPHA * k))
        edge = QColor(base)
        edge.setAlpha(int(255 * 0.70 * k))
        p.setBrush(QBrush(fill))
        p.setPen(QPen(edge, 2.0))
        p.drawRoundedRect(dst, 4, 4)
        src = model.rect(spec.from_sq).adjusted(4, 4, -4, -4)    # lighter origin marker
        ol = QColor(base)
        ol.setAlpha(int(255 * 0.55 * k))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(ol, 1.5))
        p.drawRoundedRect(src, 3, 3)
        p.setPen(Qt.NoPen)

    @staticmethod
    def _draw_arrow(p, model: BoardModel, spec: ArrowSpec, progress: float = 1.0):
        A, B = model.center(spec.from_sq), model.center(spec.to_sq)
        progress = max(0.0, min(1.0, float(progress)))
        Bx = A.x() + (B.x() - A.x()) * progress
        By = A.y() + (B.y() - A.y()) * progress
        geo = arrow_geometry((A.x(), A.y()), (Bx, By), model.unit, spec.knight)
        if geo is None:
            return
        poly, _ctrl = geo
        c = QColor(ARROW_COLORS[min(spec.idx, len(ARROW_COLORS) - 1)])
        k = PV_OPACITY[min(spec.idx, len(PV_OPACITY) - 1)]
        c.setAlpha(int(255 * cfg["arrow_opacity"] / 100.0 * k))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(c))
        p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in poly]))


class HoverArrowOverlay(ArrowOverlay):
    """ArrowOverlay plus one temporary black hover arrow (C_HOVER_ARROW, 75 % opacity), driven by
    ControlPanel.hover_move. Drawn after the red/yellow/green engine arrows with the same
    arrow_geometry() used for them, so knight moves get the L-shape. Empty uci removes it.
    `knight` is supplied by the engine panel for moves deeper in a line (the piece on the source
    square belongs to a later position); when omitted it is read from the current board."""
    HOVER_FADE    = 0.12
    HOVER_OPACITY = 0.75

    def __init__(self):
        super().__init__()
        self._hover_arrow = None                 # (from_sq, to_sq, is_knight) or None
        self._hover_t0 = -1e9
        self._hover_timer = QTimer(self)
        self._hover_timer.setInterval(16)
        self._hover_timer.timeout.connect(self._hover_tick)

    def set_hover_arrow(self, move_uci, knight=None):
        spec = None
        if move_uci:
            try:
                mv = chess.Move.from_uci(str(move_uci))
                if knight is None:
                    knight = bool(self._board is not None
                                  and self._board.piece_type_at(mv.from_square) == chess.KNIGHT)
                spec = (mv.from_square, mv.to_square, bool(knight))
            except Exception:
                spec = None
        if spec == self._hover_arrow:
            return
        appearing = self._hover_arrow is None            # fade in only when the arrow first appears;
        self._hover_arrow = spec                         # sliding between moves swaps it without re-fading
        if spec is not None:
            if appearing:
                self._hover_t0 = time.monotonic()
                self._hover_timer.start()
        else:
            self._hover_timer.stop()
        self.update()

    def clear_hover(self):
        self.set_hover_arrow("")

    def _hover_tick(self):
        if time.monotonic() - self._hover_t0 >= self.HOVER_FADE:
            self._hover_timer.stop()
        self.update()

    def start(self, rect):
        self.clear_hover()
        super().start(rect)

    def stop(self):
        self.clear_hover()
        super().stop()

    def paintEvent(self, event):
        super().paintEvent(event)                # engine arrows (unchanged behaviour)
        if self._hover_arrow is None or not self._active:
            return
        from_sq, to_sq, knight = self._hover_arrow
        model = self.model()
        A, B = model.center(from_sq), model.center(to_sq)
        geo = arrow_geometry((A.x(), A.y()), (B.x(), B.y()), model.unit, knight)
        if geo is None:
            return
        poly, _ctrl = geo
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setOpacity(ease_out((time.monotonic() - self._hover_t0) / self.HOVER_FADE))
        c = QColor(C_HOVER_ARROW)
        c.setAlphaF(self.HOVER_OPACITY)
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(c))
        p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in poly]))
        p.end()


class ScanOverlay(BoardOverlay):
    """
    Viewfinder + subtle per-scan sweep + coordinate grid, confined to (0, 0, w, h).
    Grid cells come from cell_rect(), the same function the arrows use.
    """
    PAD        = 10         # the window is PAD px larger than the board on every side
    INSET      = -2         # resting frame sits 2 px OUTSIDE the board edge (negative inset)
    POP_GROW   = 6.0        # px the frame grows outward at the peak of the success pop
    POP_TIME   = 0.65       # success pop duration (smooth bell, eased at both ends)
    FADE       = 0.20       # colour cross-fade between states
    APPEAR     = 0.35
    PULSE_TIME = 0.60
    GRID_IN    = 0.15
    GRID_HOLD  = 1.50
    GRID_OUT   = 0.80
    WARN_AFTER = 1.20
    STATES = {
        "idle":      "#38BDF8",   # blue     - board stable, nothing in flight
        "scanning":  "#F59E0B",   # orange   - settle window / predict in progress
        "confirmed": "#22C55E",   # green    - position read, FEN validated, arrows shown
        "failed":    "#EF4444",   # red      - illegal / unreadable / low confidence (brief)
        "nobard":    "#EF4444",   # red      - no board on screen (stays until a board is found)
    }
    STATE_HOLD = {"confirmed": 0.9, "failed": 1.5}   # seconds before falling back to idle

    def __init__(self):
        super().__init__()
        self._state    = "idle"
        self._state_t0 = time.monotonic()
        self._prev_color = QColor(self.STATES["idle"])
        self._loading  = False
        self._pinned   = False       # persistent grid (calibration)
        self._t_appear = -1e9
        self._pulse_t0 = -1e9
        self._last_ok  = time.monotonic()
        self._grid_t0  = None
        self._sweep_t0 = None
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)
        self.hide()

    def start(self, rect):
        self.place(rect)
        self._active   = True
        self._t_appear = time.monotonic()
        self._last_ok  = self._t_appear
        # The grid/frame intro is deliberately one-shot: it settles away and is not
        # restarted by periodic geometry checks or normal position reads.
        self._grid_t0  = self._t_appear
        self._sweep_t0 = None
        self._show_pinned()
        self._ensure_timer()

    def stop(self):
        self._active  = False
        self._loading = False
        self._state   = "idle"
        self._grid_t0 = None
        self._sweep_t0 = None
        self._timer.stop()
        self.hide()

    def place(self, rect):
        """Pin so the board rect sits PAD px inside the window (room for the outside frame / pop)."""
        x, y, w, h = snap_rect_to_capture_grid(tuple(rect), self._dpr)
        self._rect = (x, y, w, h)
        self.setFixedSize(w + 2 * self.PAD, h + 2 * self.PAD)
        self.move(x - self.PAD, y - self.PAD)
        self.raise_()
        self._model = None
        self.update()

    def model(self) -> BoardModel:
        if self._model is None:
            self._model = BoardModel(self.width() - 2 * self.PAD, self.height() - 2 * self.PAD,
                                     self._flipped, self._board)
        return self._model

    def set_state(self, state: str):
        if state not in self.STATES or state == self._state:
            return
        now = time.monotonic()
        hold = self.STATE_HOLD.get(self._state)
        if hold is not None and now - self._state_t0 < hold and state in ("idle", "scanning"):
            return                                   # let a success / failure stay readable
        self._prev_color = self._color_now(now)
        self._state = state
        self._state_t0 = now
        self._ensure_timer()
        self.update()

    def _color_now(self, now: float) -> QColor:
        """State colour with a smooth cross-fade from the previous one."""
        tgt = QColor(self.STATES.get(self._state, C_SKY))
        k = smoothstep((now - self._state_t0) / self.FADE)
        if k >= 1.0:
            return tgt
        a = self._prev_color
        return QColor(int(a.red() + (tgt.red() - a.red()) * k),
                      int(a.green() + (tgt.green() - a.green()) * k),
                      int(a.blue() + (tgt.blue() - a.blue()) * k))

    def set_loading(self, on):
        self._loading = bool(on)
        self._ensure_timer()
        self.update()

    def set_pinned_grid(self, on):
        self._pinned = bool(on)
        self.update()

    def pulse(self, ok=True):
        if not self._active:
            return
        if ok:
            self._last_ok  = time.monotonic()
            self._pulse_t0 = self._last_ok
        self._ensure_timer()
        self.update()

    def sweep(self):
        """One scan was performed: thin sweep line + soft shimmer + corner pulse (~0.4 s)."""
        if not self._active or not cfg["scan_anim"]:
            return
        now = time.monotonic()
        if self._sweep_t0 is not None and now - self._sweep_t0 < SWEEP_TIME * 0.7:
            return                                   # don't restart a running sweep
        self._sweep_t0 = now
        self._ensure_timer()

    def flash_grid(self):
        """Stronger cue — only when the position actually changed."""
        if not self._active or not cfg["flash_grid"]:
            return
        self._grid_t0 = time.monotonic()
        self._ensure_timer()

    def _ensure_timer(self):
        if self._active and not self._timer.isActive():
            self._timer.start()

    def _pulse_level(self):
        return max(0.0, 1.0 - (time.monotonic() - self._pulse_t0) / self.PULSE_TIME)

    def _sweep_progress(self) -> Optional[float]:
        if self._sweep_t0 is None:
            return None
        t = (time.monotonic() - self._sweep_t0) / SWEEP_TIME
        return t if t < 1.0 else None

    def _grid_level(self):
        if self._pinned:
            return 1.0
        if self._grid_t0 is None:
            return 0.0
        dt = time.monotonic() - self._grid_t0
        if dt < self.GRID_IN:
            return ease_out(dt / self.GRID_IN)
        if dt < self.GRID_IN + self.GRID_HOLD:
            return 1.0
        return max(0.0, 1.0 - (dt - self.GRID_IN - self.GRID_HOLD) / self.GRID_OUT)

    def _animating(self):
        return (self._loading
                or time.monotonic() - self._t_appear < self.APPEAR
                or self._pulse_level() > 0.0
                or self._sweep_progress() is not None
                or self._state != "idle"                # breathing / hold fall-back / cross-fade
                or time.monotonic() - self._state_t0 < self.FADE
                or (self._grid_t0 is not None and self._grid_level() > 0.0))

    def _tick(self):
        now = time.monotonic()
        hold = self.STATE_HOLD.get(self._state)
        if hold is not None and now - getattr(self, "_state_t0", 0.0) > hold:
            self._prev_color = self._color_now(now)
            self._state, self._state_t0 = "idle", now
        self.update()
        if not self._animating():
            self._timer.stop()

    def paintEvent(self, _event):
        if not self._active:
            return
        now    = time.monotonic()
        appear = ease_out((now - self._t_appear) / self.APPEAR)
        w, h   = self.width() - 2 * self.PAD, self.height() - 2 * self.PAD    # the board itself
        sp     = self._sweep_progress() if cfg["scan_anim"] else None
        pulse  = math.sin(math.pi * sp) if sp is not None else 0.0

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.translate(self.PAD, self.PAD)

        # success pop: smooth 0 -> 1 -> 0 bell (sin^2), only for a freshly confirmed position
        pop = 0.0
        if self._state == "confirmed":
            u = (now - self._state_t0) / self.POP_TIME
            if 0.0 <= u < 1.0:
                pop = math.sin(math.pi * u) ** 2
        ins = self.INSET - self.POP_GROW * pop
        frame = QRectF(0, 0, w, h).adjusted(ins, ins, -ins, -ins)
        base = self._color_now(now)

        # breathing: orange while scanning, slow pulse while there is no board
        breathe = 0.0
        if self._state == "scanning":
            breathe = 0.5 + 0.5 * math.sin(now * 7.0)
        elif self._state == "nobard":
            breathe = 0.5 + 0.5 * math.sin(now * 3.0)

        if pop > 0.0:                                # soft green glow while the frame is grown
            glow = QColor(base)
            glow.setAlpha(int(46 * pop * appear))
            p.setPen(Qt.NoPen)
            p.setBrush(glow)
            p.drawRect(frame)

        line = QColor(base)
        if self._loading:
            alpha = 150 + 60 * math.sin(now * 4.0)
            line.setAlpha(int(alpha * appear))
            pen = QPen(line, 1.5)
            pen.setDashPattern([3.0, 3.0])
            pen.setDashOffset(now * 14.0)
        else:
            a_line = 80 + 60 * ease_out(self._pulse_level()) + 70 * breathe + 120 * pop
            if self._state in ("failed", "nobard"):
                a_line = max(a_line, 150)
            line.setAlpha(int(min(255, a_line) * appear))
            pen = QPen(line, 1.5 + 1.0 * pop)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawRect(frame)

        # corner brackets (pulse a little during a scan sweep, grow on the success pop)
        br = QColor(base)
        br.setAlpha(int(min(255, (200 + 35 * pulse + 40 * breathe + 55 * pop) * appear)))
        p.setPen(QPen(br, 2.5 + 0.8 * pulse + 1.2 * pop, Qt.SolidLine, Qt.RoundCap))
        L = min(20.0, frame.width() / 5.0, frame.height() / 5.0) * (1.0 + 0.12 * pulse + 0.25 * pop)
        l, t, r, b = frame.left(), frame.top(), frame.right(), frame.bottom()
        for cx, cy, dx, dy in ((l, t, 1, 1), (r, t, -1, 1),
                                (l, b, 1, -1), (r, b, -1, -1)):
            p.drawLine(QPointF(cx, cy), QPointF(cx + dx * L, cy))
            p.drawLine(QPointF(cx, cy), QPointF(cx, cy + dy * L))

        # Thinking-only corner accents: diagonally opposite corners share a color
        # and phase; the other diagonal cycles through a second palette.
        if self._loading:
            palettes = ((QColor("#55D6BE"), QColor("#7C8CFF"), QColor("#A7F3D0")),
                        (QColor("#B07CFF"), QColor("#F0A3D2"), QColor("#8AC6FF")))
            phase = (now * 0.55) % 1.0
            def blend_palette(colors, ph):
                scaled = ph * len(colors)
                idx = int(scaled) % len(colors)
                nxt = (idx + 1) % len(colors)
                k = smoothstep(scaled - int(scaled))
                a, z = colors[idx], colors[nxt]
                return QColor(int(a.red() + (z.red()-a.red())*k),
                             int(a.green() + (z.green()-a.green())*k),
                             int(a.blue() + (z.blue()-a.blue())*k), 220)
            ca = blend_palette(palettes[0], phase)
            cb = blend_palette(palettes[1], (phase + 0.42) % 1.0)
            corner_map = ((l, t, 1, 1, ca), (r, t, -1, 1, cb),
                         (l, b, 1, -1, cb), (r, b, -1, -1, ca))
            for cx, cy, dx, dy, color in corner_map:
                color.setAlpha(int(190 * appear))
                p.setPen(QPen(color, 3.2, Qt.SolidLine, Qt.RoundCap))
                cl = max(11.0, L * 0.78)
                p.drawLine(QPointF(cx, cy), QPointF(cx + dx * cl, cy))
                p.drawLine(QPointF(cx, cy), QPointF(cx, cy + dy * cl))

        # sweep: faint shimmer band + thin line travelling top -> bottom (never opaque)
        if sp is not None:
            y = frame.top() + smoothstep(sp) * frame.height()
            band = max(8.0, frame.height() * 0.10)
            p.save()
            p.setClipRect(frame)
            grad = QLinearGradient(0, y - band, 0, y + band)
            c0 = QColor(56, 189, 248, 0)
            c1 = QColor(186, 230, 253, int(44 * pulse))
            grad.setColorAt(0.0, c0)
            grad.setColorAt(0.5, c1)
            grad.setColorAt(1.0, c0)
            p.fillRect(QRectF(frame.left(), y - band, frame.width(), 2 * band), QBrush(grad))
            p.setPen(QPen(QColor(186, 230, 253, int(95 * pulse)), 1.2))
            p.drawLine(QPointF(frame.left(), y), QPointF(frame.right(), y))
            p.restore()

        g = self._grid_level()
        if g > 0.0:
            self._paint_grid(p, w, h, g)
        p.end()

    def _paint_grid(self, p, w, h, g):
        """8x8 grid strictly inside (0,0,w,h); labels on the outer edge cells."""
        sq_w = w / 8.0
        sq_h = h / 8.0
        font_size = max(7, int(min(sq_w, sq_h) * 0.17))
        p.setFont(QFont("Segoe UI", font_size, QFont.Bold))

        model = self.model()
        for sq in chess.SQUARES:
            cell = model.rect(sq)
            f, r = chess.square_file(sq), chess.square_rank(sq)
            if sq == chess.A1:
                fill = QColor(250, 204, 21, int(100 * g))
            elif (f + r) % 2 == 0:
                fill = QColor(14, 165, 233, int(40 * g))
            else:
                fill = QColor(240, 245, 250, int(18 * g))
            p.setPen(Qt.NoPen)
            p.setBrush(fill)
            p.drawRect(cell)

        p.setPen(QPen(QColor(240, 245, 250, int(70 * g)), 1))
        p.setBrush(Qt.NoBrush)
        for i in range(1, 8):
            p.drawLine(QPointF(i * sq_w, 0), QPointF(i * sq_w, h))
            p.drawLine(QPointF(0, i * sq_h), QPointF(w, i * sq_h))

        p.setPen(QColor(255, 255, 255, int(235 * g)))
        for sq in chess.SQUARES:
            cell = model.rect(sq)
            f, r = chess.square_file(sq), chess.square_rank(sq)
            if cell.left() < 1:
                p.drawText(cell.adjusted(3, 2, 0, 0),
                           Qt.AlignLeft | Qt.AlignTop, str(r + 1))
            if cell.bottom() > h - 1:
                p.drawText(cell.adjusted(0, 0, -3, -2),
                           Qt.AlignRight | Qt.AlignBottom, "abcdefgh"[f])

        p.setPen(QPen(QColor(240, 245, 250, int(120 * g)), 1))
        p.drawRect(QRectF(0.5, 0.5, w - 1, h - 1))


class DebugOverlay(BoardOverlay):
    """
    Debug drawing on its OWN window / paint path (so it can never affect normal-mode
    geometry): board outline, corner dots, 64 squares + names + centres, and for the
    best move the origin/destination centres and the arrow control points.
    """
    def __init__(self):
        super().__init__()
        self._specs: List[ArrowSpec] = []
        self.hide()

    def start(self, rect):
        self.place(rect)
        self._active = True
        self._show_pinned()

    def stop(self):
        self._active = False
        self.hide()

    def set_specs(self, specs: List[ArrowSpec]):
        self._specs = list(specs)
        self.update()

    def paintEvent(self, _event):
        if not self._active or not cfg["debug"]:
            return
        w, h = self.width(), self.height()
        model = self.model()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setFont(QFont("Consolas", max(6, int(model.unit * 0.15))))

        p.setPen(QPen(QColor(0, 255, 255, 200), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRect(QRectF(0.5, 0.5, w - 1, h - 1))
        for si in model.squares:
            p.setPen(QPen(QColor(255, 255, 255, 90), 1))
            p.drawRect(si.rect)
            p.setPen(QColor(255, 255, 0, 220))
            p.drawText(si.rect.adjusted(2, 1, 0, 0), Qt.AlignLeft | Qt.AlignTop, si.name)
            if si.piece:
                p.setPen(QColor(0, 255, 160, 220))
                p.drawText(si.rect.adjusted(0, 0, -2, -1), Qt.AlignRight | Qt.AlignBottom, si.piece)
            c = si.rect.center()
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 120, 0, 200))
            p.drawEllipse(c, 1.8, 1.8)
        p.setBrush(QColor(255, 0, 255, 230))
        for cx, cy in ((0, 0), (w, 0), (0, h), (w, h)):
            p.drawEllipse(QPointF(cx, cy), 4.5, 4.5)

        if self._specs:
            spec = self._specs[0]
            A, B = model.center(spec.from_sq), model.center(spec.to_sq)
            p.setPen(QPen(QColor(0, 255, 0, 230), 1))
            p.setBrush(Qt.NoBrush)
            for pt in (A, B):
                p.drawLine(QPointF(pt.x() - 6, pt.y()), QPointF(pt.x() + 6, pt.y()))
                p.drawLine(QPointF(pt.x(), pt.y() - 6), QPointF(pt.x(), pt.y() + 6))
            geo = arrow_geometry((A.x(), A.y()), (B.x(), B.y()), model.unit, spec.knight)
            if geo is not None:
                _poly, ctrl = geo
                p.setPen(Qt.NoPen)
                for i, (x, y) in enumerate(ctrl):
                    p.setBrush(QColor(255, 60, 60, 240) if (spec.knight and i == 1)
                               else QColor(60, 160, 255, 230))
                    p.drawEllipse(QPointF(x, y), 3.5, 3.5)
        p.end()


class DebugHud(QWidget):
    """Small HUD window placed NEXT TO the board (never over the pieces)."""
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint |
                            Qt.WindowTransparentForInput | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self._font = QFont("Consolas", 9)
        self._lines: List[str] = []
        self._board_rect = None
        self._excluded = False
        self.hide()

    def set_lines(self, lines: List[str]):
        self._lines = lines
        fm = QFontMetrics(self._font)
        w = max([fm.horizontalAdvance(l) for l in lines] + [120]) + 16
        h = fm.height() * max(1, len(lines)) + 12
        if (w, h) != (self.width(), self.height()):
            self.setFixedSize(w, h)
            self._reposition()
        self.update()

    def anchor(self, board_rect):
        self._board_rect = board_rect
        self._reposition()
        if not self.isVisible():
            self.show()
            self.raise_()
            if not self._excluded:
                self._excluded = exclude_from_capture(self)

    def _reposition(self):
        if not self._board_rect:
            return
        x, y, w, h = self._board_rect
        screen = QGuiApplication.screenAt(QPoint(x + w // 2, y + h // 2)) or QGuiApplication.primaryScreen()
        geo = screen.availableGeometry()
        hw, hh = self.width(), self.height()
        opts = [(x + w + 6, y), (x - hw - 6, y), (x, y - hh - 6), (x, y + h + 6)]
        for ox, oy in opts:
            if geo.left() <= ox and ox + hw <= geo.right() and geo.top() <= oy and oy + hh <= geo.bottom():
                self.move(ox, oy)
                return
        self.move(x + 4, y + 4)       # no room outside: top-left corner of the board

    def hide_hud(self):
        self.hide()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(QPen(QColor(0, 255, 255, 140), 1))
        p.setBrush(QColor(10, 14, 20, 215))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 5, 5)
        p.setFont(self._font)
        p.setPen(QColor(210, 235, 245))
        fm = QFontMetrics(self._font)
        y = 6
        for ln in self._lines:
            p.drawText(QRectF(8, y, self.width() - 12, fm.height()),
                       Qt.AlignLeft | Qt.AlignVCenter, ln)
            y += fm.height()
        p.end()


def eval_bar_side(board_rect, width=EVAL_BAR_WIDTH, gap=EVAL_BAR_GAP) -> str:
    """"left" unless the board sits against the left screen edge (mirrors DebugHud._reposition)."""
    x, y, w, h = board_rect
    screen = QGuiApplication.screenAt(QPoint(x + w // 2, y + h // 2)) or QGuiApplication.primaryScreen()
    return "left" if x - gap - width >= screen.availableGeometry().left() else "right"


def eval_bar_rect(board_rect_logical, side="auto", width=EVAL_BAR_WIDTH, gap=EVAL_BAR_GAP):
    """(x, y, w, h) of the evaluation bar: `gap` px from the board (chess.com layout), exactly as
    tall as the board.  Takes LOGICAL coords - pass rect_for_overlay(geom)."""
    x, y, w, h = board_rect_logical
    if side == "auto":
        side = eval_bar_side(board_rect_logical, width, gap)
    return (x - gap - width if side == "left" else x + w + gap), y, width, h


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.session
# ═══════════════════════════════════════════════════════════════════════════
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


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.tablebase
# ═══════════════════════════════════════════════════════════════════════════
class TablebaseProbe:
    def __init__(self, path: str = ""):
        self.path = str(path or "")
        self.handle = None
        self.logged_missing = False

    def open(self) -> bool:
        if not self.path or not os.path.isdir(self.path):
            if not self.logged_missing:
                self.logged_missing = True
            return False
        try:
            self.handle = chess.syzygy.open_tablebase(self.path)
            return True
        except Exception:
            self.handle = None
            return False

    def close(self) -> None:
        handle, self.handle = self.handle, None
        if handle is not None:
            try:
                handle.close()
            except Exception:
                pass

    def probe(self, board: chess.Board) -> Optional[Tuple[str, int]]:
        if self.handle is None:
            if not self.open():
                return None
        try:
            if chess.popcount(board.occupied) > 7:
                return None
            wdl = self.handle.probe_wdl(board)
            dtz = self.handle.probe_dtz(board)
            label = "Win" if wdl > 0 else "Loss" if wdl < 0 else "Draw"
            return label, int(dtz)
        except Exception:
            return None


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.training
# ═══════════════════════════════════════════════════════════════════════════
@dataclass
class TrainingStats:
    moves: int = 0
    best_or_excellent: int = 0
    peeks: int = 0
    streak: int = 0
    best_streak: int = 0
    accuracy_sum: float = 0.0

    @property
    def average_accuracy(self) -> float:
        return self.accuracy_sum / self.moves if self.moves else 0.0

    def serialize(self) -> str:
        return json.dumps({
            "moves": self.moves,
            "best_or_excellent": self.best_or_excellent,
            "peeks": self.peeks,
            "streak": self.streak,
            "best_streak": self.best_streak,
            "accuracy_sum": self.accuracy_sum,
        })

    @classmethod
    def from_json(cls, text: str) -> "TrainingStats":
        try:
            data = json.loads(text or "{}")
            return cls(
                moves=int(data.get("moves", 0)),
                best_or_excellent=int(data.get("best_or_excellent", 0)),
                peeks=int(data.get("peeks", 0)),
                streak=int(data.get("streak", 0)),
                best_streak=int(data.get("best_streak", 0)),
                accuracy_sum=float(data.get("accuracy_sum", 0.0)),
            )
        except Exception:
            return cls()

    def record_peek(self) -> None:
        self.peeks += 1

    def record_move(self, label: str, accuracy: float) -> None:
        self.moves += 1
        self.accuracy_sum += max(0.0, min(100.0, float(accuracy)))
        good = label in ("brilliant", "great", "best", "excellent")
        if good:
            self.best_or_excellent += 1
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
        else:
            self.streak = 0

    def summary(self) -> str:
        rate = (100.0 * self.best_or_excellent / self.moves) if self.moves else 0.0
        return (f"{self.moves} moves | {rate:.0f}% best/excellent | "
                f"{self.average_accuracy:.1f}% avg | streak {self.best_streak} | peeks {self.peeks}")


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.panel
# ═══════════════════════════════════════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════
#  Control panel — frameless, dark, compact
# ═══════════════════════════════════════════════════════════════════════════════
class ControlPanel(QMainWindow):
    hover_move = pyqtSignal(str, bool)  # (UCI, is_knight) of the hovered move of an engine line ('' = none)

    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        flags = Qt.FramelessWindowHint
        if cfg["keep_on_top"]:
            flags |= Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setFixedWidth(max(320, min(560, int(cfg["panel_width"] or PANEL_WIDTH))))
        self.setStyleSheet(f"""
            QMainWindow {{ background: {C_BG}; }}
            QWidget#shell {{ background: {C_BG}; border: 1px solid {C_BORDER_HI}; }}
            QCheckBox {{ color: {C_MUTED}; font-size: 10px; spacing: 5px; }}
            QCheckBox::indicator {{ width: 12px; height: 12px;
                border: 1px solid {C_BORDER_HI}; border-radius: 3px;
                background: {C_SURFACE}; }}
            QCheckBox::indicator:checked {{
                background: {C_ACCENT}; border-color: {C_ACCENT}; }}
            QComboBox {{
                background: {C_SURFACE}; color: {C_TEXT};
                border: 1px solid {C_BORDER_HI}; border-radius: 4px;
                padding: 1px 6px; font-size: 10px;
            }}
            QComboBox::drop-down {{ border: none; width: 16px; }}
            QComboBox QAbstractItemView {{
                background: {C_SURFACE}; color: {C_TEXT};
                selection-background-color: {C_ACCENT};
                border: 1px solid {C_BORDER_HI};
            }}
            QToolButton {{ background: transparent; color: {C_MUTED};
                font-size: 10px; border: none; }}
            QToolButton:hover {{ color: {C_TEXT}; }}
            QPlainTextEdit {{
                background: {C_SURFACE}; color: {C_MUTED};
                border: 1px solid {C_BORDER}; border-radius: 4px;
                selection-background-color: {C_ACCENT};
            }}
            QMenu {{ background-color: {C_SURFACE}; color: {C_TEXT};
                border: 1px solid {C_BORDER}; padding: 4px; }}
            QMenu::item {{ padding: 6px 20px; border-radius: 3px; font-size: 11px; }}
            QMenu::item:selected {{ background-color: {C_ACCENT}; color: #FFFFFF; }}
            QMenu::item:disabled {{ color: {C_FAINT}; }}
            QMenu::separator {{ height: 1px; background: {C_BORDER}; margin: 4px 8px; }}
            QToolTip {{ background: {C_SURFACE}; color: {C_TEXT};
                border: 1px solid {C_BORDER_HI}; }}
        """)

        self.engine         = None
        self.overlay        = HoverArrowOverlay()
        self.scan_overlay   = ScanOverlay()
        self.debug_overlay  = DebugOverlay()
        self.hover_over     = HoverBlurOverlay()
        self.hud            = DebugHud()
        self.eval_bar       = EvalBar()
        self._engine_tier   = 0               # tier the live engine is running at
        self.viewer         = PositionViewer()
        self.logger         = GameLogger()
        self.thread         = None
        self.worker         = None
        self.region         = None            # selection (logical) — search region only
        self.geom: Optional[BoardGeometry] = None
        self.dpr            = 1.0
        self.depth          = max(DEPTH_MIN, min(DEPTH_MAX, int(cfg["depth"])))
        self._pos           = None
        self._has_result    = False
        self._idle_state    = "scanning"
        self._begin_token   = 0
        self._shown_once    = False
        self._startup_intro_done = False
        self._fade_anim     = None
        self._warned_cap    = False
        self._last_event: Optional[PositionEvent] = None
        self._mat_anim_done = False
        self._arrow_seq     = -1
        self._eval_seq      = -1
        self._eval_filter   = EvalFilter()
        self._detected_bb: Optional[bool] = None
        self._dbg: dict     = {}
        self._maia_action_override = None      # (text, enabled) while a Maia install runs
        self._last_depth = None                # depth shown in the engine header
        self._manual_update_check = False
        self._recorder: Optional[SessionRecorder] = None
        self._game_restore_pending = True
        self._training_stats = TrainingStats.from_json(cfg["training_stats"])
        self._training_peeked = False
        self._opening_left_reported = False
        self._tablebase = TablebaseProbe(cfg["syzygy_path"])
        self._review_dialog = None

        self._depth_timer = QTimer(self)
        self._depth_timer.setSingleShot(True)
        self._depth_timer.setInterval(350)
        self._depth_timer.timeout.connect(self._apply_depth)

        self._save_state_timer = QTimer(self)
        self._save_state_timer.setSingleShot(True)
        self._save_state_timer.setInterval(1500)
        self._save_state_timer.timeout.connect(self._save_game_state_now)

        self._init_engine()
        self._build_ui()
        self._install_shortcuts()
        self.stockfish_updater = StockfishUpdater()
        self.stockfish_updater.log_message.connect(self.log)
        self.stockfish_updater.installed.connect(self._on_stockfish_updated)
        self.stockfish_updater.state_changed.connect(self._on_update_check_done)
        self.stockfish_updater.start()

        # restore window position (only if it is still on a screen)
        x, y = int(cfg["pos_x"]), int(cfg["pos_y"])
        if x > -90000 and QGuiApplication.screenAt(QPoint(x + 20, y + 20)) is not None:
            self.move(x, y)

        self._preload = PreloadBridge()
        self._preload.done.connect(self.on_preload_done)
        if not self._engine_error:
            self.pill.set_state("loading")
            self.spinner.set_active(True)
            self._set_status("Loading vision model…")
        start_preload(self._preload)
        QTimer.singleShot(250, self._first_run)

    # ── engine / first run ────────────────────────────────────────────────────
    def _init_engine(self):
        try:
            if cfg["engine_mode"] == "maia":
                self.engine = open_engine_maia(cfg["maia_path"], int(cfg["maia_elo"]))
            else:
                path = cfg["stockfish_path"]
                if not os.path.isfile(path):
                    found = find_stockfish(path)
                    if found:
                        path = found
                        cfg["stockfish_path"] = found
                self.engine = open_engine(path)
            self._engine_tier = 0
            self._engine_error = None
        except Exception as exc:
            self.engine = None
            if cfg["engine_mode"] == "maia":
                self._engine_error = f"Maia failed to start: {exc}"
            elif not os.path.isfile(cfg["stockfish_path"]):
                self._engine_error = "Stockfish not found — open Settings (Ctrl+,)."
            else:
                self._engine_error = f"Engine failed to start: {exc}"

    def _on_stockfish_updated(self, path):
        current = str(cfg["stockfish_path"] or "").strip()
        if current and not path_is_within(current, SF_DOWNLOAD_DIR):
            return
        cfg["stockfish_path"] = path
        cfg.sync()
        if self.engine is None and cfg["engine_mode"] == "stockfish":
            self._reload_engine()
            if self.engine is not None:
                self.show_toast("Stockfish installed and ready.")

    def _first_run(self):
        if not cfg["fair_play_ack"]:
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Information)
            box.setWindowTitle("Before you start")
            box.setText("ChessOracle is for analysis, practice against bots, and "
                        "reviewing your own games.")
            box.setInformativeText(
                "Using engine assistance in rated or human games breaks the fair-play "
                "rules of chess sites and tournaments, and can get accounts banned. "
                "By continuing you agree to use it only where that is allowed.")
            box.setStandardButtons(QMessageBox.Ok | QMessageBox.Close)
            box.button(QMessageBox.Ok).setText("I understand")
            if box.exec_() != QMessageBox.Ok:
                self.close()
                return
            cfg["fair_play_ack"] = True
        if cfg["engine_mode"] == "maia" and not maia_installed():
            answer = QMessageBox.question(
                self, "Maia 3 is not installed",
                "Install the Maia 3 runtime now? It will download in the background and switch to Maia when complete.",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            if answer == QMessageBox.Yes:
                self.install_maia(auto_activate=True)
                return
            cfg["engine_mode"] = "stockfish"
            cfg.sync()
            self._sync_engine_menu()
            self._reload_engine()
            return
        if self._engine_error:
            self.open_settings()

    def leaveEvent(self, e):
        self.hover_move.emit("", False)           # pointer left the panel: drop the hover arrow
        super().leaveEvent(e)

    def showEvent(self, e):
        super().showEvent(e)
        if not self._shown_once:
            self._shown_once = True
            self.setWindowOpacity(0.0)
            self._fade_anim = QPropertyAnimation(self, b"windowOpacity", self)
            self._fade_anim.setDuration(220)
            self._fade_anim.setStartValue(0.0)
            self._fade_anim.setEndValue(1.0)
            self._fade_anim.setEasingCurve(QEasingCurve.OutCubic)
            self._fade_anim.start()

    # ── UI construction ───────────────────────────────────────────────────────
    def _build_ui(self):
        shell = QWidget()
        shell.setObjectName("shell")
        self.setCentralWidget(shell)
        outer = QVBoxLayout(shell)
        outer.setContentsMargins(1, 1, 1, 1)
        outer.setSpacing(0)

        titlebar = TitleBar(self)
        self.pill = titlebar.pill
        self.dots = titlebar.dots
        outer.addWidget(titlebar)
        outer.addWidget(self._divider())

        body = QWidget()
        root = QVBoxLayout(body)
        root.setContentsMargins(10, 8, 10, 8)
        root.setSpacing(4)
        outer.addWidget(body)

        # ── 3. Action buttons ─────────────────────────────────────────────────
        tb = QHBoxLayout()
        tb.setContentsMargins(0, 0, 0, 0)
        tb.setSpacing(5)
        self.btn_new   = _btn("New",            "primary", 54)
        self.btn_check = _btn("Check Position", "ghost",   104)
        self.chk_flip  = _btn("Flip",           "ghost",   48, checkable=True)
        self.btn_turn  = _btn("My turn",        "ghost",   66)
        self.btn_stop  = _btn("Stop",           "danger",  54)
        self.btn_new.setToolTip("Select the board on screen  (Ctrl+N)")
        self.btn_check.setToolTip("Show the position the app is reading  (Ctrl+K)")
        self.chk_flip.setToolTip("Toggle the color you play as; board orientation stays unchanged (Ctrl+F)")
        self.btn_turn.setToolTip("Declare that it is YOUR move — overrides clock / opponent detection until the next move. Press again for automatic.  (Ctrl+T)")
        self.btn_stop.setToolTip("Stop scanning  (Ctrl+.)")

        self.btn_new.clicked.connect(self.start_selection)
        self.btn_check.clicked.connect(self.check_position)
        self.chk_flip.setText("Flip")
        self.chk_flip.setChecked(bool(cfg["flip"]))
        self.chk_flip.toggled.connect(self.on_flip_toggled)
        self.btn_turn.clicked.connect(self.set_my_turn)
        self.btn_turn.setEnabled(False)
        self.btn_stop.clicked.connect(self.stop_engine)
        self.btn_stop.setEnabled(False)

        tb.addWidget(self.btn_new)
        tb.addWidget(self.btn_check)
        tb.addWidget(self.chk_flip)
        tb.addWidget(self.btn_turn)
        tb.addStretch()
        tb.addWidget(self.btn_stop)
        root.addLayout(tb)
        root.addWidget(self._divider())

        # ── 4. Option rows: side label · arrows/grid ──────────────────────────
        mh = QHBoxLayout()
        mh.setContentsMargins(0, 0, 0, 0)
        mh.setSpacing(8)
        self.moves_lbl = _lbl("", bold=True, size=8)
        mh.addWidget(self.moves_lbl)
        mh.addStretch()
        self.chk_arrows = QCheckBox("Arrows")
        self.chk_arrows.setChecked(bool(cfg["show_arrows"]))
        self.chk_arrows.setToolTip("Show / hide the arrows on the board")
        self.chk_arrows.toggled.connect(self.on_arrows_toggled)
        self.chk_grid = QCheckBox("Grid")
        self.chk_grid.setToolTip("Keep the 8×8 grid visible to check alignment")
        self.chk_grid.toggled.connect(self.scan_overlay.set_pinned_grid)
        mh.addWidget(self.chk_arrows)
        mh.addWidget(self.chk_grid)
        # One activity indicator only: the title-bar LoadingDots. `spinner` stays as an alias so every
        # existing self.spinner.set_active(...) call site keeps working (the old bar Spinner is unused).
        self.spinner = self.dots
        root.addLayout(mh)
        self._refresh_side_label()

        # ── depth · log game · log toggle ─────────────────────────────────────
        bot = QHBoxLayout()
        bot.setContentsMargins(0, 0, 0, 0)
        bot.setSpacing(6)
        bot.addWidget(_lbl("Analysis Depth", size=9, color=C_MUTED))
        self.depth_combo = QComboBox()
        for d in range(DEPTH_MIN, DEPTH_MAX + 1):
            self.depth_combo.addItem(str(d), d)
        self.depth_combo.setCurrentIndex(self.depth - DEPTH_MIN)
        self.depth_combo.setFixedSize(52, 22)
        self.depth_combo.currentIndexChanged.connect(self.on_depth_changed)
        bot.addWidget(self.depth_combo)
        self.chk_log_game = QCheckBox("Log game")
        self.chk_log_game.setToolTip("Record moves from the moment logging is enabled; enable at game start for full-game accuracy")
        self.chk_log_game.setChecked(bool(cfg["log_game"]))
        self.chk_log_game.toggled.connect(self.on_log_game_toggled)
        bot.addWidget(self.chk_log_game)
        bot.addStretch()
        self.log_toggle = QToolButton()
        self.log_toggle.setText("Show Engine Log ▸")
        self.log_toggle.setCheckable(True)
        self.log_toggle.setCursor(Qt.PointingHandCursor)
        self.log_toggle.toggled.connect(self.on_log_toggled)
        bot.addWidget(self.log_toggle)
        root.addLayout(bot)

        # ── Advanced drawer (collapsed by default) ────────────────────────────
        self.adv_toggle = QToolButton()
        self.adv_toggle.setCheckable(True)
        self.adv_toggle.setChecked(bool(cfg["advanced_open"]))
        self.adv_toggle.setCursor(Qt.PointingHandCursor)
        self.adv_toggle.setAccessibleName("Advanced options")
        self.adv_toggle.setToolTip("Show or hide the advanced options")
        self.adv_frame = QFrame()
        ag = QGridLayout(self.adv_frame)
        ag.setContentsMargins(0, 4, 0, 4)
        ag.setSpacing(6)
        self.sl_budget = QSlider(Qt.Horizontal)
        self.sl_budget.setRange(50, 200)
        self.sl_budget.setValue(int(round(float(cfg["engine_budget_scale"]) * 100)))
        self.sl_budget.setToolTip("Speed <-> Depth: scales the per-candidate search time (0.5x .. 2x)")
        self.sl_budget.setAccessibleName("Speed versus depth")
        self.sl_budget.valueChanged.connect(lambda v: cfg.__setitem__("engine_budget_scale", v / 100.0))
        self.cb_orient = QComboBox()
        self.cb_orient.addItems(["Auto", "White at bottom", "Black at bottom"])
        self.cb_orient.setCurrentIndex({"auto": 0, "white_bottom": 1, "black_bottom": 2}.get(cfg["force_orientation"], 0))
        self.cb_orient.setToolTip("Pin the board orientation instead of detecting it from the image")
        self.cb_orient.setAccessibleName("Force orientation")
        self.cb_orient.currentIndexChanged.connect(self._on_orient_changed)
        self.sp_width = QSpinBox()
        self.sp_width.setRange(320, 560)
        self.sp_width.setValue(max(320, min(560, int(cfg["panel_width"]))))
        self.sp_width.setToolTip("Panel width in pixels")
        self.sp_width.setAccessibleName("Panel width")
        self.sp_width.valueChanged.connect(self._on_width_changed)
        self.chk_perf = QCheckBox("Timing log")
        self.chk_perf.setChecked(bool(cfg["perf_log"]))
        self.chk_perf.setToolTip("Write [PERF] timing lines (recognition, orientation, engine) to the log file")
        self.chk_perf.setAccessibleName("Timing log")
        self.chk_perf.toggled.connect(lambda on: cfg.__setitem__("perf_log", bool(on)))
        self.btn_setfen = QPushButton("Set FEN…")
        self.btn_setfen.setToolTip("Type or paste a position (Ctrl+Shift+F)")
        self.btn_setfen.setAccessibleName("Set FEN")
        self.btn_setfen.clicked.connect(self.set_fen_dialog)
        self.chk_record = QCheckBox("Record session")
        self.chk_record.setChecked(bool(cfg["record_session"]))
        self.chk_record.setToolTip("Save read frames and pipeline events to DATA_DIR/sessions (Ctrl+Shift+Y)")
        self.chk_record.setAccessibleName("Record session")
        self.chk_record.toggled.connect(self.toggle_recording)
        self.cb_live_mode = QComboBox()
        self.cb_live_mode.addItems(["Full (post-game / training)", "Warn only (blunder / hanging)", "Off (no hints)"])
        self.cb_live_mode.setCurrentIndex(
            LIVE_GAME_MODES.index(cfg["live_game_mode"]) if cfg["live_game_mode"] in LIVE_GAME_MODES else 0)
        self.cb_live_mode.setToolTip(
            "Engine hints during live games violate Chess.com/Lichess rules; use Warn only or Off during live play.")
        self.cb_live_mode.setAccessibleName("Live game mode")
        self.cb_live_mode.currentIndexChanged.connect(self._on_live_mode_changed)
        self.chk_training = QCheckBox("Training mode")
        self.chk_training.setChecked(bool(cfg["training_mode"]))
        self.chk_training.setToolTip("Hide hints until you play a move or press Space")
        self.chk_training.setAccessibleName("Training mode")
        self.chk_training.toggled.connect(self._on_training_toggled)
        self.chk_opening = QCheckBox("Opening feedback")
        self.chk_opening.setChecked(bool(cfg["opening_feedback"]))
        self.chk_opening.toggled.connect(lambda on: cfg.__setitem__("opening_feedback", bool(on)))
        self.chk_threats = QCheckBox("Threat highlighting")
        self.chk_threats.setChecked(bool(cfg["show_threats"]))
        self.chk_threats.toggled.connect(lambda on: cfg.__setitem__("show_threats", bool(on)))
        self.btn_syzygy = QPushButton("Choose tablebase folder…")
        self.btn_syzygy.setToolTip("Optional Syzygy folder (5–7 piece endings)")
        self.btn_syzygy.clicked.connect(self.choose_syzygy)
        ag.addWidget(QLabel("Speed ⇄ Depth"), 0, 0)
        ag.addWidget(self.sl_budget, 0, 1)
        ag.addWidget(QLabel("Orientation"), 1, 0)
        ag.addWidget(self.cb_orient, 1, 1)
        ag.addWidget(QLabel("Panel width"), 2, 0)
        ag.addWidget(self.sp_width, 2, 1)
        ag.addWidget(self.chk_perf, 3, 0)
        ag.addWidget(self.btn_setfen, 3, 1)
        ag.addWidget(self.chk_record, 4, 0, 1, 2)
        ag.addWidget(QLabel("Live mode"), 5, 0)
        ag.addWidget(self.cb_live_mode, 5, 1)
        ag.addWidget(self.chk_training, 6, 0)
        ag.addWidget(self.chk_opening, 6, 1)
        ag.addWidget(self.chk_threats, 7, 0)
        ag.addWidget(self.btn_syzygy, 7, 1)
        self.adv_toggle.toggled.connect(self._on_adv_toggled)
        root.addWidget(self.adv_toggle)
        root.addWidget(self.adv_frame)
        self._on_adv_toggled(self.adv_toggle.isChecked(), persist=False)

        root.addWidget(self._divider())
        self.status_label = _lbl("")
        self.status_label.setFixedHeight(QFontMetrics(self.status_label.font()).height() + 2)
        self.status_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        root.addWidget(self.status_label)

        # ── 1. Engine Bar: header ("depth=18 · Stockfish 16" · "···" menu) + 3 PV rows ──
        self.moves_view = MoveList()
        self.engine_card = EngineCard(self.moves_view)
        self.moves_view.move_hovered.connect(self.hover_move)
        self.hover_move.connect(self.overlay.set_hover_arrow)
        root.addWidget(self.engine_card)
        self._build_engine_menu()

        # ── ACC readout (only while "Log game" is on) ─────────────────────────
        self.acc_box = QFrame()
        self.acc_box.setObjectName("accCard")
        self.acc_box.setStyleSheet(
            f"QFrame#accCard {{ background: {C_SURFACE}; border: 1px solid {C_BORDER}; border-radius: 6px; }}")
        ab = QHBoxLayout(self.acc_box)
        ab.setContentsMargins(10, 4, 6, 4)
        ab.setSpacing(8)
        self.acc_label = QLabel("")
        self.acc_label.setTextFormat(Qt.RichText)
        self.acc_label.setFont(QFont("Segoe UI", 9))
        self.acc_label.setStyleSheet(f"color: {C_MUTED}; background: transparent; font-size: 12px;")
        self.chip_label = ClassBadge()                 # move-quality badge (icon + label), hidden until a move is classified
        self.btn_export = QToolButton()
        self.btn_export.setText("Export PGN")
        self.btn_export.setCursor(Qt.PointingHandCursor)
        self.btn_export.setStyleSheet(f"""
            QToolButton {{ color: {C_TEXT}; background: {C_BORDER}; border: 1px solid {C_BORDER_HI};
                           border-radius: 4px; padding: 2px 8px; font-family: 'Segoe UI';
                           font-size: 11px; font-weight: 600; }}
            QToolButton:hover {{ background: {C_BORDER_HI}; }}
        """)
        self.btn_export.clicked.connect(lambda: self.export_pgn(auto=False))
        ab.addWidget(self.acc_label)
        ab.addStretch()
        ab.addWidget(self.chip_label, 0, Qt.AlignVCenter)
        ab.addWidget(self.btn_export)
        self.acc_box.hide()
        root.addWidget(self.acc_box)

        root.addWidget(self._divider())
        # ── 2. Bottom info: opening · material (White +d / Black -d) · FEN ────
        self.info = PositionInfo()
        self.material_bar = self.info.material
        root.addWidget(self.info)


        # ── engine log (wraps, no horizontal scroll) + tools ──────────────────
        self.log_box = QWidget()
        lb = QVBoxLayout(self.log_box)
        lb.setContentsMargins(0, 0, 0, 0)
        lb.setSpacing(3)
        self.log_widget = QPlainTextEdit()
        self.log_widget.setReadOnly(True)
        self.log_widget.setMaximumBlockCount(400)
        self.log_widget.setLineWrapMode(QPlainTextEdit.WidgetWidth)
        self.log_widget.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.log_widget.setFont(QFont("Cascadia Mono", 8))
        self.log_widget.setFixedHeight(88)
        self.log_widget.setStyleSheet(f"""
            QPlainTextEdit {{ background: #1F1D1B; color: #B9B6B1; border: 1px solid {C_BORDER};
                              border-radius: 6px; padding: 4px 6px;
                              font-family: 'Cascadia Mono', 'Consolas', monospace; font-size: 11px;
                              selection-background-color: {C_ACCENT}; }}
            QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
            QScrollBar::handle:vertical {{ background: {C_BORDER_HI}; border-radius: 4px; min-height: 20px; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
        """)
        lb.addWidget(self.log_widget)
        tools = QHBoxLayout()
        tools.setContentsMargins(0, 0, 0, 0)
        self._log_lines = deque(maxlen=2000)             # (tag, text): the filter re-renders from here
        self.cb_log_filter = QComboBox()
        self.cb_log_filter.addItems(["All", "Gaps", "Engine", "Overrides", "Mate"])
        self.cb_log_filter.setToolTip("Show only one kind of log line")
        self.cb_log_filter.setAccessibleName("Log filter")
        self.cb_log_filter.currentIndexChanged.connect(self._log_refilter)
        tools.addWidget(self.cb_log_filter)
        for text, slot in (("Copy", self._log_copy), ("Clear", self._log_clear)):
            t = QToolButton()
            t.setText(text)
            t.setCursor(Qt.PointingHandCursor)
            t.setStyleSheet(f"""
                QToolButton {{ color: {C_MUTED}; background: transparent; border: 1px solid {C_BORDER};
                               border-radius: 4px; padding: 1px 8px; font-family: 'Segoe UI'; font-size: 11px; }}
                QToolButton:hover {{ color: {C_TEXT}; background: {C_BORDER}; }}
            """)
            t.clicked.connect(slot)
            tools.addWidget(t)
        tools.addStretch()
        lb.addLayout(tools)
        self.log_box.hide()
        root.addWidget(self.log_box)

        if cfg["show_log"]:
            self.log_toggle.setChecked(True)
        if cfg["log_game"]:
            self.logger.start()
            self._update_acc()

        if self._engine_error:
            self.pill.set_state("error")
            self._set_status(self._engine_error, error=True)
        else:
            self._set_status("Click New, then drag around the chessboard.")
        self.adjustSize()

    def _install_shortcuts(self):
        for seq, slot in (("Ctrl+N", self.start_selection),
                          ("Ctrl+K", self.check_position),
                          ("Ctrl+F", self.chk_flip.toggle),
                          ("Ctrl+T", self.set_my_turn),
                          ("Ctrl+.", self.stop_engine),
                          ("Ctrl+,", self.open_settings),
                          ("Ctrl+Shift+D", self.toggle_debug),
                          ("Ctrl+D", lambda: self.declare_result("1/2-1/2")),
                          ("Ctrl+W", lambda: self.declare_result("1-0")),
                          ("Ctrl+B", lambda: self.declare_result("0-1")),
                          ("Ctrl+M", self.declare_mate),
                          ("Ctrl+R", self.force_reread),
                          ("Ctrl+Shift+R", self.reset_tracker),
                          ("Ctrl+Shift+F", self.set_fen_dialog),
                          ("Ctrl+Shift+Y", self._toggle_recording_shortcut),
                          ("Ctrl+Shift+E", self.export_diagnostics),
                          ("Ctrl+Shift+T", self.toggle_training_shortcut),
                          ("Space", self.reveal_training),
                          ("F1", self.show_shortcuts),
                          ("Ctrl+L", self.log_toggle.toggle), ("Ctrl+Shift+C", self.select_clock_regions),
                          ("Ctrl+[", lambda: self._step_review_moment(-1)),
                          ("Ctrl+]", lambda: self._step_review_moment(1))):
            QShortcut(QKeySequence(seq), self, activated=slot)

    @staticmethod
    def _divider():
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFixedHeight(1)
        line.setStyleSheet(f"background: {C_BORDER}; border: none;")
        return line

    # ── Status / log helpers ──────────────────────────────────────────────────
    def _set_status(self, text, error=False):
        col = C_DANGER if error else C_MUTED
        self.status_label.setStyleSheet(f"color: {col}; background: transparent;")
        self.status_label.setText(text)
        self.status_label.setToolTip(text)

    @staticmethod
    def _log_tag(text: str) -> str:
        low = text.lower()
        if "[gap]" in low or "not explained by one legal" in low or "history restarted" in low:
            return "Gaps"
        if "[override]" in low:
            return "Overrides"
        if "[mate]" in low or "result" in low and ("declared" in low or "1-0" in low or "0-1" in low):
            return "Mate"
        if any(k in low for k in ("stockfish", "maia", "engine", "uci")):
            return "Engine"
        return ""

    def log(self, text):
        tag = self._log_tag(text)
        self._log_lines.append((tag, text))
        flt = self.cb_log_filter.currentText()
        if flt == "All" or flt == tag:
            self.log_widget.appendPlainText(text)
        file_log(text)

    def _log_refilter(self, _i=0):
        flt = self.cb_log_filter.currentText()
        self.log_widget.setPlainText("\n".join(t for tag, t in self._log_lines if flt == "All" or flt == tag))

    def _log_clear(self):
        self._log_lines.clear()
        self.log_widget.clear()

    def _log_copy(self):
        QApplication.clipboard().setText(self.log_widget.toPlainText())

    def _refresh_side_label(self, my_color: Optional[bool] = None):
        if cfg["side"] in ("white", "black"):
            who = cfg["side"].upper() + " (OVERRIDE)"
        elif my_color is not None:
            who = "WHITE" if my_color == chess.WHITE else "BLACK"
        else:
            who = "AUTO"
        self.moves_lbl.setText(f"LINES FOR · {who}")

    def on_log_toggled(self, checked):
        cfg["show_log"] = bool(checked)
        self.log_toggle.setText("Hide Engine Log ▾" if checked else "Show Engine Log ▸")
        self.log_box.setVisible(checked)
        QTimer.singleShot(0, self.adjustSize)

    # ── Manual turn ───────────────────────────────────────────────────────────
    # ── result declaration / QoL ──────────────────────────────────────────────
    def show_toast(self, text: str) -> None:
        if not hasattr(self, "_toast"):
            self._toast = Toast(self)
        self._toast.show_text(text)

    def declare_result(self, result: str) -> None:
        """1-0 / 0-1 / 1/2-1/2 for the current position; pressing the same one again clears it."""
        if self.thread is None or self._last_event is None:
            self.show_toast("Start scanning first")
            return
        if self._last_event.result == result:
            self.thread.declare_result("")
        else:
            self.thread.declare_result(result)
            QTimer.singleShot(100, self.open_review)

    def clear_result(self) -> None:
        if self.thread is not None:
            self.thread.declare_result("")

    def declare_mate(self) -> None:
        """Ctrl+M: the position on the board is checkmate - work out who won and declare it."""
        ev = self._last_event
        if self.thread is None or ev is None:
            self.show_toast("Start scanning first")
            return
        for res in ("1-0", "0-1"):
            t = ev.board.copy(stack=False)
            t.turn = chess.BLACK if res == "1-0" else chess.WHITE
            t.ep_square = None
            if t.is_checkmate():
                self.thread.declare_result(res)
                return
        self.show_toast("Not checkmate — declare via Ctrl+W/Ctrl+B after verifying")

    def _on_adv_toggled(self, on: bool, persist: bool = True) -> None:
        self.adv_toggle.setText("Advanced ▾" if on else "Advanced ▸")
        self.adv_frame.setVisible(bool(on))
        if persist:
            cfg["advanced_open"] = bool(on)
            self.adjustSize()

    def _on_orient_changed(self, idx: int) -> None:
        cfg["force_orientation"] = ("auto", "white_bottom", "black_bottom")[max(0, min(2, idx))]
        if self.thread is not None:
            self.thread.request_replan()

    def _on_width_changed(self, v: int) -> None:
        cfg["panel_width"] = int(v)
        self.setFixedWidth(max(320, min(560, int(v))))

    def _on_live_mode_changed(self, idx: int) -> None:
        mode = LIVE_GAME_MODES[max(0, min(len(LIVE_GAME_MODES) - 1, idx))]
        cfg["live_game_mode"] = mode
        if mode != "full":
            self.overlay.clear_arrows()
            self.debug_overlay.set_specs([])
            self.moves_view.set_moves([])
            self.eval_bar.stop()
        else:
            self._apply_eval_bar()
        if self.thread is not None:
            self.thread.refresh()

    def _on_training_toggled(self, checked: bool) -> None:
        cfg["training_mode"] = bool(checked)
        cfg.sync()
        self._training_peeked = False
        if checked:
            self.show_toast("Training mode — hints hidden until your move or Space")
        if self.thread is not None:
            self.thread.refresh()

    def toggle_training_shortcut(self) -> None:
        self.chk_training.setChecked(not bool(cfg["training_mode"]))

    def reveal_training(self) -> None:
        if not cfg["training_mode"]:
            return
        if not self._training_peeked:
            self._training_peeked = True
            self._training_stats.record_peek()
            cfg["training_stats"] = self._training_stats.serialize()
            cfg.sync()
        if self.thread is not None:
            self.thread.refresh()
        self.show_toast("Training hint revealed (peek)")

    def choose_syzygy(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Choose Syzygy tablebase folder",
                                                str(cfg["syzygy_path"] or ""))
        if path:
            cfg["syzygy_path"] = path
            cfg.sync()
            self._tablebase.close()
            self._tablebase = TablebaseProbe(path)
            self.show_toast("Syzygy tablebase folder set")

    def open_review(self) -> None:
        if self._review_dialog is not None and self._review_dialog.isVisible():
            self._review_dialog.raise_()
            self._review_dialog.activateWindow()
            return
        summary = self._training_stats.summary()
        self._review_dialog = ReviewDialog(self.logger, getattr(self, "engine", None), summary, self)
        self._review_dialog.setAttribute(Qt.WA_DeleteOnClose, True)
        self._review_dialog.show()

    def _step_review_moment(self, delta: int) -> None:
        if self._review_dialog is None or not self._review_dialog.isVisible():
            self.open_review()
        if getattr(self, "_review_dialog", None) is not None:
            self._review_dialog.step_moment(delta)

    def _toggle_recording_shortcut(self) -> None:
        self.chk_record.setChecked(not bool(cfg["record_session"]))

    def toggle_recording(self, checked: bool) -> None:
        on = bool(checked)
        cfg["record_session"] = on
        if self.chk_record.isChecked() != on:
            self.chk_record.blockSignals(True)
            self.chk_record.setChecked(on)
            self.chk_record.blockSignals(False)
        if on:
            if self._recorder is None:
                self._recorder = SessionRecorder()
            self._recorder.start(self.geom)
            if self.thread is not None:
                self.thread.set_recorder(self._recorder)
            self.log(f"Session recording ON -> {self._recorder.session_dir}")
            self.show_toast("Session recording ON")
        else:
            if self.thread is not None:
                self.thread.set_recorder(None)
            if self._recorder is not None:
                self._recorder.stop()
                self._recorder = None
            self.log("Session recording OFF.")
            self.show_toast("Session recording OFF")

    def export_diagnostics(self) -> None:
        try:
            sdir = self._recorder.session_dir if self._recorder is not None else None
            path = export_diagnostics_bundle(session_dir=sdir)
            self.log(f"Diagnostics exported: {path}")
            self.show_toast(f"Diagnostics: {os.path.basename(path)}")
            if sys.platform == "win32" and os.environ.get("QT_QPA_PLATFORM") != "offscreen":
                try:
                    os.startfile(DIAGNOSTICS_DIR)
                except OSError:
                    pass
        except Exception as exc:
            self.log(f"Diagnostics export failed: {exc}")
            self.show_toast("Diagnostics export failed")

    def _save_game_state_now(self) -> None:
        try:
            if cfg["log_game"]:
                save_game_state(self.logger)
        except Exception as exc:
            file_log(f"game_state save failed: {exc}")

    def set_fen_dialog(self) -> None:
        if self.thread is None:
            self.show_toast("Start scanning first")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("Set position (FEN)")
        dlg.setMinimumWidth(420)
        lay = QVBoxLayout(dlg)
        edit = QLineEdit()
        edit.setPlaceholderText("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1")
        edit.setAccessibleName("FEN")
        if self._last_event is not None:
            edit.setText(self._last_event.board.fen())
        paste = QPushButton("Paste from clipboard")
        paste.clicked.connect(lambda: edit.setText(QApplication.clipboard().text().strip()))
        ok = QPushButton("Set position")
        ok.setDefault(True)
        for w in (edit, paste, ok):
            lay.addWidget(w)

        def accept():
            try:
                chess.Board(edit.text().strip())
            except Exception:
                self.show_toast("Invalid FEN")
                return                                    # stay open
            dlg.accept()
        ok.clicked.connect(accept)
        if dlg.exec_() == QDialog.Accepted:
            self.thread.request_set_fen(edit.text().strip())

    def force_reread(self) -> None:
        if self.thread is not None:
            self.thread.request_reread()
            self.show_toast("Re-reading the board…")

    def reset_tracker(self) -> None:
        if self.thread is not None:
            self.thread.request_tracker_reset()
            self._mat_anim_done = False

    def show_shortcuts(self) -> None:
        rows = (("Ctrl+N", "Select board"), ("Ctrl+K", "Check position"), ("Ctrl+T", "My turn (again = automatic)"),
                ("Ctrl+W", "White wins 1-0"), ("Ctrl+B", "Black wins 0-1"), ("Ctrl+D", "Draw 1/2-1/2"),
                ("Ctrl+M", "Mark checkmate"), ("Ctrl+R", "Re-read the board now"),
                ("Ctrl+Shift+R", "Reset turn tracker"), ("Ctrl+Shift+F", "Set position from FEN"),
                ("Ctrl+Shift+Y", "Record session"), ("Ctrl+Shift+E", "Export diagnostics"),
                ("Ctrl+Shift+T", "Toggle training mode"), ("Space", "Reveal training hint"),
                ("Ctrl+F", "Flip"), ("Ctrl+L", "Engine log"),
                ("Ctrl+[ / Ctrl+]", "Previous / next key moment"),
                ("Ctrl+Shift+D", "Debug"), ("Ctrl+.", "Stop engine"), ("Ctrl+,", "Settings"), ("F1", "This help"))
        body = "".join(f"<tr><td style='padding:2px 14px 2px 0'><b>{k}</b></td><td>{v}</td></tr>" for k, v in rows)
        QMessageBox.information(self, "Keyboard shortcuts", f"<table>{body}</table>")

    def set_my_turn(self):
        """Declare that it is MY move (only meaningful when the turn is unclear)."""
        if self.thread is None or self._last_event is None:
            return
        if self._last_event.terminal:
            return
        if self._last_event.turn_source == "manual":      # second press: back to automatic
            self.thread.release_turn()
            self._set_status("Automatic turn detection restored.")
            return
        self._set_status("Turn set to yours — analysing…")
        self.overlay.set_stale(True)
        self.thread.set_turn(self._last_event.my_color)

    # ── Live engine selection / Maia install ─────────────────────────────────
    def _build_engine_menu(self):
        m = QMenu(self)
        m.setStyleSheet(f"""
            QMenu {{ background-color: {C_SURFACE}; color: {C_TEXT};
                     border: 1px solid {C_BORDER}; padding: 4px; }}
            QMenu::item {{ padding: 6px 20px; border-radius: 3px; font-size: 11px; }}
            QMenu::item:selected {{ background-color: {C_ACCENT}; color: #FFFFFF; }}
            QMenu::item:disabled {{ color: {C_FAINT}; }}
            QMenu::separator {{ height: 1px; background: {C_BORDER}; margin: 4px 8px; }}
        """)
        self.act_switch   = m.addAction("Switch to Maia")
        self.act_settings = m.addAction("Engine Settings...")
        self.act_update   = m.addAction("Check for Engine Update")
        m.addSeparator()
        self.act_maia     = m.addAction("Install Maia 3")
        m.addSeparator()
        self.engine_sub = m.addMenu("Engine")
        self.engine_sub.aboutToShow.connect(self._fill_engine_submenu)
        dl = m.addMenu("Download engine…")
        dl.addAction("Stockfish (latest)").triggered.connect(lambda _c=False: self.download_engine("stockfish"))
        dl.addAction("Maia 3").triggered.connect(lambda _c=False: self.download_engine("maia"))
        dl.addAction("Komodo / other UCI engine (pick file)…").triggered.connect(
            lambda _c=False: self.download_engine("komodo"))
        lc = dl.addAction("Lc0 (not available yet)")
        lc.setEnabled(False)
        m.addAction("Remove engine…").triggered.connect(lambda _c=False: self.remove_engine())
        m.addAction("Verify install").triggered.connect(lambda _c=False: self.verify_engine())
        m.addAction("Set as default…").triggered.connect(lambda _c=False: self.pick_default_engine())
        m.addSeparator()
        dm = m.addMenu("Declare result")
        for label, res in (("White wins (1–0)", "1-0"), ("Black wins (0–1)", "0-1"), ("Draw", "1/2-1/2")):
            dm.addAction(label).triggered.connect(lambda _c=False, r=res: self.declare_result(r))
        dm.addAction("Clear override").triggered.connect(lambda _c=False: self.clear_result())
        m.addSeparator()
        m.addAction("Review game").triggered.connect(lambda _c=False: self.open_review())
        m.addSeparator()
        m.addAction("Export diagnostics…").triggered.connect(lambda _c=False: self.export_diagnostics())
        self.act_switch.triggered.connect(self._on_menu_switch_engine)
        self.act_settings.triggered.connect(lambda _checked=False: self.open_settings())
        self.act_update.triggered.connect(lambda _checked=False: self.check_engine_update())
        self.act_maia.triggered.connect(self.install_maia)
        m.aboutToShow.connect(self._sync_engine_menu)
        self.engine_menu = m
        self.engine_card.menu_btn.setMenu(m)
        self._sync_engine_menu()

    def _sync_engine_menu(self):
        """Refresh menu labels and the card title from cfg['engine_mode'] / installer state."""
        maia = cfg["engine_mode"] == "maia"
        self.act_switch.setText("Switch to Stockfish" if maia else "Switch to Maia")
        self._refresh_engine_header()
        if self._maia_action_override is not None:
            text, enabled = self._maia_action_override
        else:
            text, enabled = ("Update Maia 3" if maia_installed() else "Install Maia 3"), True
        self.act_maia.setText(text)
        self.act_maia.setEnabled(enabled)

    def _on_menu_switch_engine(self, _checked=False):
        self.set_engine_mode("stockfish" if cfg["engine_mode"] == "maia" else "maia")

    def check_engine_update(self):
        self._manual_update_check = True
        self.log("Checking for Stockfish update…")
        self._set_status("Checking for Stockfish update…")
        self.stockfish_updater.check_now()

    def _on_update_check_done(self, tag, _path):
        if not self._manual_update_check:
            return                                   # periodic background check: stay quiet
        self._manual_update_check = False
        current = str(cfg["stockfish_path"] or "").strip()
        if sys.platform != "win32":
            self._set_status("Automatic Stockfish updates are only available on Windows.")
        elif current and not path_is_within(current, SF_DOWNLOAD_DIR):
            self._set_status("Custom Stockfish binary configured — auto-update skipped.")
        else:
            self._set_status(f"Stockfish check complete{f' (build {tag})' if tag else ''}.")

    # ── Engine registry UI ────────────────────────────────────────────────────
    def _fill_engine_submenu(self):
        self.engine_sub.clear()
        for spec in engine_registry.list():
            act = self.engine_sub.addAction(f"{spec.name} {spec.version}".strip())
            act.setCheckable(True)
            act.setChecked(spec.name == cfg["engine_name"])
            act.triggered.connect(lambda _c=False, n=spec.name: self.select_engine(n))

    def select_engine(self, name: str) -> None:
        """Make a registry engine the active one - only after its UCI handshake succeeded."""
        spec = engine_registry.get(name)
        if spec is None:
            self.show_toast("Unknown engine")
            return
        if spec.kind == "stockfish" and not spec.path_or_cmd:
            spec = EngineSpec(spec.name, spec.kind, str(cfg["stockfish_path"] or ""), spec.version, spec.options, spec.sha256)
        if spec.kind == "maia" and not maia_installed():
            self.set_engine_mode("maia")                 # offers the Maia install
            return
        self.show_toast(f"Verifying {name}…")
        th = EngineDownloadThread("verify", spec, parent=self)
        self._verify_thread = th
        th.done.connect(lambda ok, msg, sp, n=name: self._engine_verified(ok, msg, sp, n))
        th.finished.connect(th.deleteLater)
        th.start()

    def _engine_verified(self, ok: bool, msg: str, spec, name: str) -> None:
        self._verify_thread = None
        self.log(msg)
        if not ok or spec is None:
            self.show_toast(f"{name}: handshake failed — keeping the current engine")
            return
        engine_registry.add(spec)
        cfg["engine_name"] = name
        if spec.kind == "maia":
            cfg["maia_path"] = spec.path_or_cmd or "maia3-5m"
            cfg["engine_mode"] = "maia"
        else:
            cfg["stockfish_path"] = spec.path_or_cmd
            cfg["engine_mode"] = "stockfish"
        cfg.sync()
        self._sync_engine_menu()
        self._reload_engine()
        self.show_toast(f"Engine: {spec.name} {spec.version}".strip())

    def download_engine(self, kind: str) -> None:
        spec = None
        if kind in ("komodo", "custom", "lc0"):
            path, _f = QFileDialog.getOpenFileName(self, "Choose a UCI engine executable")
            if not path:
                return
            base = os.path.splitext(os.path.basename(path))[0]
            name, ok = QInputDialog.getText(self, "Engine name", "Name for this engine:", text=base)
            if not ok or not name.strip():
                return
            spec = EngineSpec(name.strip(), kind if kind != "lc0" else "custom", path)
        dlg = EngineDownloadDialog(kind, self, spec)
        dlg.download_finished.connect(lambda ok, msg, d=dlg: self._engine_downloaded(ok, msg, d))
        dlg.start()
        dlg.exec_()

    def _engine_downloaded(self, ok: bool, msg: str, dlg) -> None:
        self.log(msg)
        if not ok or dlg.spec is None:
            self.show_toast("Engine not installed — previous engine kept")
            return
        engine_registry.add(dlg.spec)
        self.show_toast(f"Engine downloaded: {dlg.spec.name}")
        self.select_engine(dlg.spec.name)

    def remove_engine(self) -> None:
        names = [x.name for x in engine_registry.list() if x.name != cfg["engine_name"]]
        if not names:
            self.show_toast("Nothing to remove (the active engine stays)")
            return
        name, ok = QInputDialog.getItem(self, "Remove engine", "Remove from the list:", names, 0, False)
        if ok and name:
            engine_registry.remove(name)
            self.show_toast(f"Removed {name}")

    def verify_engine(self) -> None:
        spec = engine_registry.get(cfg["engine_name"])
        if spec is None:
            self.show_toast("No engine registered")
            return
        if spec.kind == "stockfish" and not spec.path_or_cmd:
            spec = EngineSpec(spec.name, spec.kind, str(cfg["stockfish_path"] or ""), spec.version, spec.options, spec.sha256)
        th = EngineDownloadThread("verify", spec, parent=self)
        self._verify_thread = th
        th.done.connect(lambda ok, msg, _sp: (self.log(msg), self.show_toast(msg[:80])))
        th.finished.connect(th.deleteLater)
        th.start()

    def pick_default_engine(self) -> None:
        names = [x.name for x in engine_registry.list()]
        if not names:
            return
        name, ok = QInputDialog.getItem(self, "Default engine", "Use as default:", names,
                                        max(0, names.index(cfg["engine_name"])) if cfg["engine_name"] in names else 0, False)
        if ok and name:
            self.select_engine(name)

    # ── Live engine selection / Maia install ─────────────────────────────────
    def set_engine_mode(self, requested):
        requested = "maia" if str(requested) == "maia" else "stockfish"
        if requested == cfg["engine_mode"]:
            self._sync_engine_menu()
            return
        if requested == "maia" and not maia_installed():
            answer = QMessageBox.question(
                self, "Install Maia 3?",
                "Maia 3 is not installed in this Python environment. Install it now in the background?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            if answer == QMessageBox.Yes:
                self.install_maia(auto_activate=True)
            self._sync_engine_menu()
            return
        cfg["engine_mode"] = requested
        cfg.sync()
        self._sync_engine_menu()
        self._reload_engine()
        if requested == "maia" and self._engine_error:
            self.log("Maia launch validation failed; returning to Stockfish mode.")
            cfg["engine_mode"] = "stockfish"
            cfg.sync()
            self._sync_engine_menu()
            self._reload_engine()

    def install_maia(self, auto_activate=True):
        if getattr(self, "_maia_installer", None) is not None and self._maia_installer.isRunning():
            self._maia_installer.cancel()
            self._maia_action_override = ("Cancelling…", False)
            self._sync_engine_menu()
            return
        installer = MaiaInstallerThread(self)
        self._maia_installer = installer
        self._maia_action_override = ("Cancel Maia install", True)
        self._sync_engine_menu()
        self._set_status("Installing Maia 3 runtime…")
        installer.progress.connect(self._on_maia_install_progress)
        installer.finished_install.connect(self._on_maia_install_finished)
        installer.finished.connect(installer.deleteLater)  # only destroy after the worker has exited
        installer.start()

    def _on_maia_install_progress(self, message):
        self._set_status(f"Maia install: {message}")

    def _on_maia_install_finished(self, success, message):
        self._maia_action_override = None
        self._sync_engine_menu()
        self.log(message)
        self._maia_installer = None
        if not success:
            if cfg["engine_mode"] == "maia" and not maia_installed():
                cfg["engine_mode"] = "stockfish"
                cfg.sync()
                self._sync_engine_menu()
                self._reload_engine()
            self._set_status(message, error=True)
            return
        cfg["maia_path"] = "maia3-5m"
        cfg["engine_mode"] = "maia"
        cfg.sync()
        self._sync_engine_menu()
        self._reload_engine()


    # ── Settings ──────────────────────────────────────────────────────────────
    def open_settings(self):
        dlg = SettingsDialog(self, updater=self.stockfish_updater)
        if dlg.exec_() != QDialog.Accepted:
            return
        new = dlg.values()
        old = {k: cfg[k] for k in new}
        for k, v in new.items():
            cfg[k] = v
        cfg.sync()

        if new["keep_on_top"] != old["keep_on_top"]:
            self._apply_on_top()
        self.chk_arrows.blockSignals(True)
        self.chk_arrows.setChecked(new["show_arrows"])
        self.chk_arrows.blockSignals(False)
        if new["log_game"] != old["log_game"]:
            self.chk_log_game.setChecked(new["log_game"])      # runs on_log_game_toggled
        self.overlay.update()
        self._refresh_side_label(self._last_event.my_color if self._last_event else None)
        self._apply_debug()
        self._update_acc()
        if new["show_eval_bar"] != old["show_eval_bar"]:
            self._apply_eval_bar()                   # off -> stop(); on (and a board exists) -> start()
        if new["hover_blur"] != old["hover_blur"] or new["hover_blur_radius"] != old["hover_blur_radius"]:
            self.hover_over.set_radius(new["hover_blur_radius"])
            if not new["hover_blur"]:
                self.hover_over.stop()
            elif self.geom is not None:
                self.hover_over.start(rect_for_overlay(self.geom))
        self.log("Settings saved.")

        engine_changed = any(new[k] != old[k] for k in
                             ("stockfish_path", "threads", "hash_mb", "engine_mode", "maia_path", "maia_elo"))
        replan = any(new[k] != old[k] for k in ("multipv", "side", "min_conf", "debounce",
                                                "show_opponent"))
        if engine_changed:
            self._sync_engine_menu()
            self._reload_engine()
        elif replan and self.thread is not None:
            self.overlay.set_stale(True)
            self.thread.refresh()
            self._set_status("Settings changed: re-planning…")

    def _apply_on_top(self):
        pos = self.pos()
        self.setWindowFlag(Qt.WindowStaysOnTopHint, bool(cfg["keep_on_top"]))
        self.show()
        self.move(pos)

    def _reload_engine(self):
        running = self.thread is not None
        self._stop_thread()
        if self.engine:
            try:
                self.engine.quit()
            except Exception:
                pass
            self.engine = None
        self._init_engine()
        self._last_depth = None
        self._refresh_engine_header()
        if self._engine_error:
            self.log(self._engine_error)
            self.stop_engine()
            self.pill.set_state("error")
            self._set_status(self._engine_error, error=True)
            return
        self.log("Engine reloaded.")
        if running and self.region is not None:
            self._launch_thread()
        else:
            self.pill.set_state("idle")
            self._set_status("Click New, then drag around the chessboard.")

    def on_arrows_toggled(self, checked):
        cfg["show_arrows"] = bool(checked)
        self.overlay.update()

    # ── Pre-load ──────────────────────────────────────────────────────────────
    def on_preload_done(self, error):
        if self.thread is not None:
            return
        self.spinner.set_active(False)
        if error:
            self.pill.set_state("error")
            self._set_status(f"Vision model failed: {error}", error=True)
            self.log(f"chessvision failed: {error}")
        elif not self._engine_error:
            self.pill.set_state("idle")
            self._set_status("Click New, then drag around the chessboard.")

    # ── Thread management ─────────────────────────────────────────────────────
    def _stop_thread(self):
        t, w = self.thread, self.worker
        self.thread = self.worker = None
        self.dots.set_active(False)
        if t is not None:
            t.stop()
            t.wait()
        if w is not None:
            w.stop()
            w.wait()
            self.engine = w.engine
            self._engine_tier = w._tier
        if self._recorder is not None:
            self._recorder.stop()
            self._recorder = None

    def _launch_thread(self):
        w = EngineWorker(self.engine, self._engine_tier)
        w.result_ready.connect(self.on_result)
        w.busy_changed.connect(self.on_busy_changed)
        w.log_message.connect(self.log)
        w.log_message.connect(self._on_engine_log)
        w.toast_message.connect(self.show_toast)
        w.failed.connect(self.on_rejected)
        w.engine_restarted.connect(self.on_engine_restarted)

        if cfg["record_session"]:
            if self._recorder is None:
                self._recorder = SessionRecorder()
            self._recorder.start(self.geom)
        t = AnalyzerThread(self.region, self.dpr, w, self.depth, recorder=self._recorder)
        t.bind_scan_overlay(self.scan_overlay)
        t.bind_hover_overlay(self.hover_over)
        t.phase_changed.connect(self.on_phase)
        t.geometry_ready.connect(self.on_geometry)
        t.startup_frame.connect(self.on_startup_frame)
        t.no_board.connect(self.on_no_board)
        t.scan_started.connect(self.scan_overlay.sweep)
        t.frame_scanned.connect(self.scan_overlay.pulse)
        t.position_read.connect(self.on_position_read)
        t.position_confirmed.connect(self.on_position_confirmed)
        t.clear_requested.connect(self.on_clear_requested)
        t.read_rejected.connect(self.on_rejected)
        t.log_message.connect(self.log)
        t.toast.connect(self.show_toast)
        t.debug_updated.connect(self.on_debug_updated)
        t.finished.connect(self._on_thread_finished)
        self.worker, self.thread = w, t
        self._mat_anim_done = False                       # play the material-load animation on the first read
        w.start()
        t.start()

    def _on_thread_finished(self):
        if self.thread is None or not self.thread.isRunning():
            self.spinner.set_active(False)
            self.scan_overlay.set_loading(False)

    # ── Board selection ───────────────────────────────────────────────────────
    def select_clock_regions(self):
        self._set_status("Select top clock, then bottom clock…")
        self.clock_selector = ClockRegionSelector(self.on_clock_regions_selected, lambda: self._set_status("Clock selection cancelled."))
        self.clock_selector.showFullScreen()

    def on_clock_regions_selected(self, top, bottom):
        cfg["clock_top"] = ",".join(map(str,top)); cfg["clock_bottom"] = ",".join(map(str,bottom)); cfg["clock_turn"] = ""
        if self.thread is not None:
            self.thread._clock_bottom_active = None; self.thread._clock_votes=[]
        self.clock_confirm = ClockConfirmOverlay([top,bottom])
        self.log(f"Clock regions saved: top={top}, bottom={bottom}")
        self._set_status("Clock regions saved. White background identifies the active clock.")

    def start_selection(self):
        if not self.btn_new.isEnabled():
            return
        if not self.engine:
            self._set_status(f"{'Maia' if cfg['engine_mode'] == 'maia' else 'Stockfish'} not loaded — open Settings (Ctrl+,).", error=True)
            return
        self._set_status("Drag a box around the board…")
        self.btn_new.setEnabled(False)
        self.selector = BoardSelector(self.on_board_selected, self.on_selection_cancelled)
        self.selector.showFullScreen()

    def on_selection_cancelled(self):
        self.btn_new.setEnabled(True)
        self._set_status("Cancelled." if self.thread is None else "Cancelled — still scanning.")

    def on_board_selected(self, x, y, w, h):
        """The selection is ONLY the search region; the real board is detected inside it."""
        screen = QGuiApplication.primaryScreen()
        geo    = screen.geometry()
        self.dpr = float(screen.devicePixelRatio())
        self.region = (geo.x() + x, geo.y() + y, w, h)
        self.log(f"Search region logical={self.region} dpr={self.dpr:g}")

        self.btn_new.setEnabled(True)
        self.btn_stop.setEnabled(True)
        self.btn_turn.setEnabled(False)
        self._stop_thread()
        self.overlay.stop()
        self.scan_overlay.stop()
        self.debug_overlay.stop()
        self.hover_over.stop()
        self.hud.hide_hud()
        self.eval_bar.stop()
        self._clear_info()
        self.moves_view.set_moves([])
        self.spinner.set_active(False)
        self.geom = None
        self._pos = None
        self._last_event = None
        self._has_result = False
        self._arrow_seq = -1
        self._dbg = {}
        self._startup_intro_done = False
        self.pill.set_state("scanning")
        self._set_status("Looking for the board in the selection…")
        self._begin_token += 1
        token = self._begin_token
        QTimer.singleShot(240, lambda: self._begin_scan(token))

    def _begin_scan(self, token):
        if token != self._begin_token or self.region is None:
            return
        self._launch_thread()

    # ── Geometry (detected board) ─────────────────────────────────────────────
    def on_startup_frame(self, board_bgr):
        if self._startup_intro_done or self.geom is None:
            return
        self._startup_intro_done = True
        pin = rect_for_overlay(self.geom)
        self.hover_over.set_dpr(self.geom.dpr)
        self.hover_over.set_radius(cfg["hover_blur_radius"])
        # Intro blur is a one-off visual reveal; normal hover blur remains opt-in.
        self.hover_over.intro(pin, board_bgr, duration=0.72)
        self.scan_overlay.raise_()
        self.overlay.raise_()
        self.debug_overlay.raise_()

    def on_geometry(self, geom: BoardGeometry):
        first = self.geom is None
        self.geom = geom
        eff = self._effective_bb()
        self.scan_overlay.set_perspective(eff)
        self.overlay.set_perspective(eff)
        self.debug_overlay.set_perspective(eff)
        pin = rect_for_overlay(geom)
        for ov in (self.hover_over, self.scan_overlay, self.overlay, self.debug_overlay):
            ov.set_dpr(geom.dpr)
        self.eval_bar.set_dpr(geom.dpr)
        self.hover_over.set_radius(cfg["hover_blur_radius"])
        if first or not self.scan_overlay._active:
            if cfg["hover_blur"]:
                self.hover_over.start(pin)
            else:
                self.hover_over.stop()
            self.scan_overlay.start(pin)
            self.overlay.start(pin)
        else:
            if cfg["hover_blur"]:
                if not self.hover_over._active:
                    self.hover_over.start(pin)
                else:
                    self.hover_over.relocate(pin)
            else:
                self.hover_over.stop()
            self.scan_overlay.relocate(pin)
            self.overlay.relocate(pin)
        if self._last_event is not None:
            self.overlay.set_board(self._last_event.board)
        self.log(f"overlay pinned to {pin} (physical {geom.physical}, dpr {geom.dpr:g})")
        want0 = QRect(*pin)
        pad = ScanOverlay.PAD
        for name, ov in (("scan", self.scan_overlay), ("arrow", self.overlay)):
            got = ov.geometry()
            want = want0.adjusted(-pad, -pad, pad, pad) if name == "scan" else want0
            if got != want:
                self.log(f"WARNING: {name} overlay geometry {got.getRect()} "
                         f"!= board {want.getRect()}")
        self._apply_eval_bar()
        if first:
            self.scan_overlay.set_loading(False)
            self.pill.set_state("scanning")
            self._set_status("Board found — scanning…")
        self._apply_debug()
        if sys.platform != "win32" or not (self.overlay._excluded and self.scan_overlay._excluded
                                             and self.hover_over._excluded):
            if not self._warned_cap:
                self._warned_cap = True
                self.log("Note: overlays could not be excluded from screen capture "
                         "(requires Windows 10 2004+).")

    def on_no_board(self, msg):
        self._has_result = False
        self.overlay.clear_arrows()
        self.hover_over.stop()
        self.eval_bar.clear()
        self._clear_info()
        self.moves_view.set_moves([])
        self.btn_turn.setEnabled(False)
        self.pill.set_state("warn")
        self._set_status(msg, error=True)

    # ── Depth ─────────────────────────────────────────────────────────────────
    def on_depth_changed(self, _index):
        self.depth = int(self.depth_combo.currentData())
        cfg["depth"] = self.depth
        self._depth_timer.start()

    def _apply_depth(self):
        self.log(f"Depth set to {self.depth}.")
        if self.thread is None:
            return
        self._set_status(f"Depth {self.depth}: re-analysing…")
        self.overlay.set_stale(True)
        self.thread.set_depth(self.depth)

    # ── Orientation helpers ───────────────────────────────────────────────────
    def _effective_bb(self) -> bool:
        return bool(self._detected_bb or False)

    def _apply_perspective(self):
        eff = self._effective_bb()
        for ov in (self.scan_overlay, self.overlay, self.debug_overlay, self.eval_bar):
            ov.set_perspective(eff)

    # ── Thread callbacks ──────────────────────────────────────────────────────
    def on_phase(self, phase):
        if phase == "loading":
            self.pill.set_state("loading")
            self._set_status("Loading vision model…")
            self.spinner.set_active(True)
            self.scan_overlay.set_loading(True)
        elif phase == "scanning":
            self.pill.set_state("scanning")
            self._set_status("Scanning the board…")
            self.spinner.set_active(False)
            self.scan_overlay.set_loading(False)
        elif phase == "error":
            self.pill.set_state("error")
            self.spinner.set_active(False)
            self.scan_overlay.set_loading(False)

    def on_busy_changed(self, busy):
        self.dots.set_active(bool(busy))          # self.spinner is the same widget
        self.pill.set_state("analysing" if busy else self._idle_state)

    def on_position_read(self, data):
        self._pos = data
        if self.viewer.isVisible():
            self.viewer.show_position(data, self._effective_bb())

    def on_position_confirmed(self, ev: PositionEvent):
        if cfg["hover_blur"] and self.geom is not None and not self.hover_over._active:
            self.hover_over.set_dpr(self.geom.dpr)
            self.hover_over.set_radius(cfg["hover_blur_radius"])
            self.hover_over.start(rect_for_overlay(self.geom))
            self.scan_overlay.raise_()
            self.overlay.raise_()
            self.debug_overlay.raise_()
        self._last_event = ev
        training_my_turn = (cfg["training_mode"] and ev.turn_known and not ev.terminal
                            and ev.board.turn == ev.my_color)
        if training_my_turn and not self._training_peeked:
            ev.wants_arrows = False
            ev.wants_eval = False
            self.overlay.clear_arrows()
            self.moves_view.set_moves([])
            self.eval_bar.stop()
            self._set_status("Your move — think, then press Space to reveal")
        self._detected_bb = ev.detected_bb
        self._apply_perspective()
        self.overlay.set_board(ev.board)
        self.debug_overlay.set_board(ev.board)
        self._arrow_seq = ev.seq if ev.wants_arrows else -1
        self._eval_seq = ev.seq
        if ev.changed:
            self._eval_filter.begin(ev.seq, time.monotonic())
        else:
            self._eval_filter.rebind(ev.seq)
        if ev.result:                                      # declared / auto-declared result: bar shows +M / -M / 0.0
            self.eval_bar.mark_terminal(ev.result)
        else:
            self.eval_bar.clear_terminal()
            if cfg["eval_bar_stale_until_confirmed"]:
                if ev.changed and (ev.gap or not ev.turn_known):
                    self.eval_bar.mark_stale("awaiting confirmation")
                elif ev.turn_known and not ev.gap:           # confirmed move, or the same position confirmed again
                    self.eval_bar.mark_fresh()
        self._refresh_side_label(ev.my_color)
        self.moves_view.set_position(ev.board)
        self._set_board_info(ev.board)
        if not self._mat_anim_done:                        # first accepted read of the session
            self._mat_anim_done = True
            self.material_bar.play_load_animation(ev.board)

        if ev.changed and not ev.reanalysis and cfg["flash_grid"]:
            self.scan_overlay.flash_grid()            # stronger cue: position really changed

        if ev.wants_arrows:
            self._has_result = False
            self.overlay.set_stale(True)
            if ev.changed:
                self.moves_view.clear()           # lines of the previous position must not linger (or be hovered)
                self.eval_bar.mark_stale()        # ... and the old score is dimmed until the new one arrives
            self._idle_state = "scanning"
            self._set_status("Position confirmed — analysing…")
        else:
            self._has_result = False
            self.overlay.clear_arrows()
            self.debug_overlay.set_specs([])
            self.moves_view.set_moves([])
            if training_my_turn and not self._training_peeked:
                self._idle_state = "unclear"
                self.pill.set_state("unclear")
                self._set_status("Your move — think, then press Space to reveal")
            elif ev.terminal:
                self._idle_state = "ready"
                self.pill.set_state("ready")
                self._set_status(ev.message)
            elif not ev.turn_known and cfg["side"] == "auto":
                self._idle_state = "unclear"
                self.pill.set_state("unclear")
                self._set_status(ev.message or "Turn unclear.")
            else:
                self._idle_state = "wait"
                self.pill.set_state("wait")
                self._set_status(ev.message or "Waiting.")
            self.spinner.set_active(False)
            if ev.changed and ev.turn_known and not ev.terminal:
                self.eval_bar.mark_stale()

        # "My turn" is always available (press again to release the override)
        self.btn_turn.setEnabled(not ev.terminal)
        self.btn_turn.setText("Auto" if ev.turn_source == "manual" else "My turn")

        # game log (never blocks, never crashes)
        try:
            if self.logger.active:
                if self._game_restore_pending and not ev.gap and ev.turn_known:
                    self._game_restore_pending = False
                    restored_n = restore_game_state(self.logger, ev.placement)
                    if restored_n is not None:
                        self.log(f"[OVERRIDE] game restored ({restored_n} moves)")
                for m in self.logger.on_position(ev):
                    self.log(m)
                if ev.result and self.logger.result != ev.result:
                    self.logger.result = ev.result
                    if self.logger.move_count:
                        path = self.logger.write_pgn()
                        if path:
                            self.log(f"[OVERRIDE] result {ev.result} written to {os.path.basename(path)}")
                elif not ev.result and self.logger.result:
                    self.logger.result = ""
                self._update_acc()
                self._save_state_timer.start()
        except Exception as exc:
            self.log(f"Game log error: {exc}")
        if cfg["opening_feedback"] and not self._opening_left_reported and self.logger.move_count:
            moves = [m.uci for seg in self.logger.segments for m in seg.moves]
            leave = opening_leave_status(moves, standard_start=bool(
                self.logger.segments and self.logger.segments[0].start_fen == chess.STARTING_FEN))
            if leave:
                ply, san = leave
                move_number = (ply + 1) // 2
                main_line = f" — main line was {san}" if san else ""
                self._opening_left_reported = True
                self.show_toast(f"Left book at move {move_number}{main_line}")
                self._set_status(f"Left book at move {move_number}{main_line}")
        if cfg["show_threats"] and ev.turn_known:
            hanging = hanging_piece_squares(ev.board, ev.my_color)
            opponent = not ev.my_color
            captures = immediate_capture_squares(ev.board, opponent, 3)
            if hanging or captures:
                count = len(set(hanging) | set(captures))
                self._set_status(f"Threats: {count} square(s) to watch")
        if cfg["live_game_mode"] != "full":
            self.overlay.clear_arrows()
            self.debug_overlay.set_specs([])
            self.moves_view.set_moves([])
            self.eval_bar.stop()
        self._refresh_hud()

    def _apply_eval_bar(self):
        """Show / hide / re-pin the evaluation bar beside the detected board."""
        if self.geom is None:
            return
        if cfg["show_eval_bar"] and cfg["live_game_mode"] == "full":
            self.eval_bar.set_perspective(self._effective_bb())
            pin = rect_for_overlay(self.geom)
            self.eval_bar.start(eval_bar_rect(pin, eval_bar_side(pin), EVAL_BAR_WIDTH))
        else:
            self.eval_bar.stop()

    def _on_engine_log(self, text):
        if "downgrading" in text:
            self.pill.hold_state("engine_low", 5000)

    def on_engine_restarted(self, engine):
        self.engine = engine

    def _eval_apply(self, res, mate) -> None:
        turn = res.board.turn
        mate_white = None if mate is None else (int(mate) if turn == chess.WHITE else -int(mate))
        if cfg["eval_smoothing"] and not self._eval_filter.offer(
                res.seq, res.cp_white, mate_white, int(getattr(res, "depth", 0) or 0),
                not res.partial, time.monotonic()):
            return
        self.eval_bar.set_score(res.cp_white, mate, turn)

    def on_result(self, res: AnalysisResult):
        if self._recorder is not None and self._recorder.active and not res.partial:
            self._recorder.record_engine_result(res)
        if cfg["perf_log"] and res.purpose == "arrows":
            if res.partial:
                if getattr(self, "_perf_first_seq", -1) != res.seq:
                    self._perf_first_seq = res.seq
                    file_log(f"[PERF] engine first-info {1000 * res.elapsed:.0f} ms (depth {res.depth})")
            else:
                file_log(f"[PERF] engine final {1000 * res.elapsed:.0f} ms (depth {res.depth})")
        try:
            if res.purpose != "maia_eval" and not res.partial:
                self.logger.on_result(res)
                self._save_state_timer.start()
            self._update_acc()
        except Exception as exc:
            self.log(f"Game log error: {exc}")

        if cfg["syzygy_path"]:
            tb = self._tablebase.probe(res.board)
            if tb:
                label, dtz = tb
                cp = 1000.0 if label == "Win" else -1000.0 if label == "Loss" else 0.0
                mate = None
                self.eval_bar.set_score(cp, mate, res.board.turn)
                self.engine_card.set_info(f"TB: {label} (DTZ {dtz})")

        if cfg["training_mode"] and not res.partial:
            stamp = self.logger.move_count
            if stamp and stamp != getattr(self, "_training_last_move", 0):
                label = self.logger.last_label()
                you, opp = self.logger.accuracy()
                acc = you if self._last_event.my_color == chess.WHITE else opp
                if acc is None:
                    acc = 0.0
                self._training_last_move = stamp
                self._training_stats.record_move(label or "good", acc)
                cfg["training_stats"] = self._training_stats.serialize()
                cfg.sync()
                self.chip_label.set_label(label, stamp)
                self.show_toast(f"Training: {label or 'unclassified'}")
            if res.board.turn == getattr(self._last_event, "my_color", chess.WHITE) and not self._training_peeked:
                self.overlay.clear_arrows()
                self.moves_view.set_moves([])
                self.eval_bar.stop()
                self._set_status("Your move — think, then press Space to reveal")
                return

        live_mode = cfg["live_game_mode"]
        if live_mode != "full":
            self.overlay.clear_arrows()
            self.debug_overlay.set_specs([])
            self.moves_view.set_moves([])
            self.eval_bar.stop()
            if live_mode == "warn_only" and not res.partial:
                lbl = self.logger.last_label()
                if lbl in ("blunder", "mistake") and self.logger.move_count != getattr(self, "_last_warn_mc", -1):
                    self._last_warn_mc = self.logger.move_count
                    self.show_toast(f"Warning: {lbl}!")
                    self._set_status(f"Warning: {lbl} detected")
            self._refresh_hud()
            return

        self.moves_view.set_position(res.board)
        self._set_board_info(res.board)
        top = res.lines[0] if res.lines else None
        if res.partial:
            pass                                    # progressive line: the final result is the one that is logged
        elif not res.cached:
            stamp = time.strftime("%H:%M:%S")
            rows = [f"[{stamp}] {res.board.board_fen()}  {res.purpose}  depth {res.depth}  "
                    f"{res.elapsed * 1000:.0f} ms"]
            for i, ln in enumerate(res.lines, 1):
                pv = " ".join(m.uci() for m in ln.moves[:6])
                rows.append(f"  pv{ln.multipv or i} | d{ln.depth} | "
                            f"{fmt_score(ln.score, res.board.turn)} | {pv}")
            self.log("\n".join(rows))
        elif cfg["debug"]:
            self.log(f"[{time.strftime('%H:%M:%S')}] [debug] cache hit {res.board.board_fen()} ({res.purpose})")

        if top is not None and top.moves:
            try:
                san = res.board.san(top.moves[0])
            except Exception:
                san = top.moves[0].uci()
            self._dbg.update({"pv1": f"{top.moves[0].uci()} / {san}", "depth": top.depth,
                              "t_analyse": res.elapsed * 1000, "cached": res.cached})

        if res.purpose == "maia_eval":
            if res.seq == self._arrow_seq and cfg["show_eval_bar"]:
                self._eval_apply(res, None)
            self._refresh_hud()
            return
        if (res.purpose == "eval" and res.seq == self._eval_seq and res.lines
                and cfg["show_eval_bar"] and self._arrow_seq != self._eval_seq):
            # opponent's move (no arrows): keep the bar live from the true side-to-move analysis
            sc = res.lines[0].score
            self._eval_apply(res, sc.pov(res.board.turn).mate() if sc is not None and sc.is_mate() else None)
        if res.purpose != "arrows" or res.seq != self._arrow_seq:
            self._refresh_hud()
            return
        if (res.lines and cfg["show_eval_bar"] and cfg["engine_mode"] != "maia"):
            sc = res.lines[0].score
            self._eval_apply(res, sc.pov(res.board.turn).mate() if sc is not None and sc.is_mate() else None)
        pv_lines = [ln for ln in res.lines if ln.moves][:3]
        moves = [ln.moves[0] for ln in pv_lines]
        self.moves_view.set_lines(res.board, pv_lines)
        if pv_lines:
            self._last_depth = pv_lines[0].depth
        self._refresh_engine_header()
        if moves:
            self._has_result = True
            self._idle_state = "ready"
            if not res.partial:                     # engine still searching: keep the "Analysing" pill
                self.pill.set_state("ready")
            self.overlay.set_board(res.board)
            self.overlay.set_perspective(self._effective_bb())
            self.overlay.show_moves(moves, res.board)
            self.debug_overlay.set_specs(self.overlay.current_specs())
            who = "White" if res.board.turn == chess.WHITE else "Black"
            note = "" if cfg["show_arrows"] else " · arrows hidden"
            self._set_status(f"{who} to move{note}")
        else:
            self._has_result = False
            self.overlay.clear_arrows()
            self.debug_overlay.set_specs([])
            self._set_status("No legal moves in this position.")
        self._refresh_hud()

    def _engine_name(self):
        if cfg["engine_mode"] == "maia":
            return "Maia 3"
        try:
            nm = str((getattr(self.engine, "id", None) or {}).get("name", "") or "").strip()
        except Exception:
            nm = ""
        return nm or "Stockfish"

    def _refresh_engine_header(self):
        name = self._engine_name()
        if self._last_depth and cfg["engine_mode"] != "maia":
            self.engine_card.set_info(f"depth={int(self._last_depth)} | {name}")
        else:
            self.engine_card.set_info(name)

    def _set_board_info(self, board):
        self.info.set_board(board)

    def _clear_info(self):
        self._last_depth = None
        self._refresh_engine_header()
        self.info.clear()

    def on_clear_requested(self, msg):
        self._has_result = False
        self.overlay.clear_arrows()
        self.hover_over.stop()
        self.debug_overlay.set_specs([])
        self.moves_view.set_moves([])
        self.spinner.set_active(False)
        self.eval_bar.mark_stale("scan")             # keep the last fill / score, dimmed (never blank)
        self.info.mark_stale()
        self._last_depth = None
        self._refresh_engine_header()
        self.btn_turn.setEnabled(False)
        self.pill.set_state("warn")
        self._set_status(msg, error=True)

    def on_rejected(self, msg):
        self._set_status(msg, error=True)

    # ── Flip ──────────────────────────────────────────────────────────────────
    def on_flip_toggled(self, checked):
        cfg["flip"] = bool(checked)
        self._apply_perspective()
        if cfg["flash_grid"]:
            self.scan_overlay.flash_grid()
        if self._pos is not None and self.viewer.isVisible():
            self.viewer.show_position(self._pos, self._effective_bb())
        if self.thread is not None:
            self.overlay.set_stale(True)
            self.thread.refresh()                    # "my colour" may have changed
        self._refresh_hud()

    # ── Check position ────────────────────────────────────────────────────────
    def check_position(self):
        if self._pos is None:
            self._set_status("No valid position yet — click New and select a board.", error=True)
            return
        self.viewer.show_position(self._pos, self._effective_bb())
        self.viewer.show()
        self.viewer.raise_()
        self.viewer.activateWindow()

    # ── Game log / accuracy ───────────────────────────────────────────────────
    def on_log_game_toggled(self, checked):
        cfg["log_game"] = bool(checked)
        if checked:
            self.logger.start()                      # starts from the CURRENT position
            if self._last_event is not None:
                try:
                    for m in self.logger.on_position(self._last_event):
                        self.log(m)
                except Exception as exc:
                    self.log(f"Game log error: {exc}")
            self.log("Game logging on.")
        else:
            self.export_pgn(auto=True)
            self.logger.stop()
            self.log("Game logging off.")
        self._update_acc()
        if self.thread is not None:
            self.thread.refresh()                    # opponent positions need analysing while logging

    def _update_acc(self):
        self.info.set_opening_name(self.logger.opening_name() if cfg["log_game"] else "")
        on = bool(cfg["log_game"]) and (self.logger.active or self.logger.move_count > 0)
        self.acc_box.setVisible(on)
        if not on:
            QTimer.singleShot(0, self.adjustSize)
            return
        n = self.logger.move_count
        need = int(cfg["acc_after_n"])
        you, opp = self.logger.accuracy()
        cy, co = self.logger.accuracy_counts()
        f = lambda v: "—" if v is None else f"{v:.1f}%"
        mu, hi, ok = C_MUTED, C_TEXT, C_ACCENT_H
        b = lambda v, c=hi: f"<b style='color:{c}'>{v}</b>"
        sep = f"<span style='color:{C_FAINT}'>&nbsp;&nbsp;|&nbsp;&nbsp;</span>"
        if n < need:
            self.acc_label.setText(
                f"<span style='color:{mu}'>LOG</span> {b(f'{n}/{need}')} <span style='color:{mu}'>moves</span>"
                f"{sep}<span style='color:{mu}'>ACC</span> {b(f(you))} <span style='color:{mu}'>/</span> {b(f(opp))}")
        else:
            self.acc_label.setText(
                f"<span style='color:{mu}'>You</span> {b(f(you), ok)} <span style='color:{mu}'>({cy})</span>"
                f"{sep}<span style='color:{mu}'>Opp</span> {b(f(opp), ok)} <span style='color:{mu}'>({co})</span>")
        # stamp = number of classified moves, so the badge pops once per newly classified move
        stamp = sum(1 for seg in self.logger.segments for m in seg.moves if m.label)
        self.chip_label.set_label(self.logger.last_label(), stamp)
        QTimer.singleShot(0, self.adjustSize)

    def export_pgn(self, auto=False):
        try:
            if self.logger.move_count == 0:
                if not auto:
                    self._set_status("Nothing to export yet — no moves logged.", error=True)
                return
            if auto and self.logger.last_saved_moves == self.logger.move_count:
                return
            path = self.logger.write_pgn()
            if path:
                self.log(f"PGN saved: {path}")
                self._set_status(f"PGN saved: {os.path.basename(path)}")
        except Exception as exc:
            self.log(f"PGN export failed: {exc}")
            self._set_status("PGN export failed (see log).", error=True)

    # ── Debug mode ────────────────────────────────────────────────────────────
    def toggle_debug(self):
        cfg["debug"] = not bool(cfg["debug"])
        cfg.sync()
        self.log(f"Debug mode {'ON' if cfg['debug'] else 'OFF'}.")
        self._apply_debug()

    def _apply_debug(self):
        if cfg["debug"] and self.geom is not None:
            self.debug_overlay.set_perspective(self._effective_bb())
            if self._last_event is not None:
                self.debug_overlay.set_board(self._last_event.board)
            self.debug_overlay.set_specs(self.overlay.current_specs())
            pin = rect_for_overlay(self.geom)
            if not self.debug_overlay._active:
                self.debug_overlay.start(pin)
            else:
                self.debug_overlay.relocate(pin)
            self.debug_overlay.raise_()
            self.hud.anchor(pin)
            self._refresh_hud()
        else:
            self.debug_overlay.stop()
            self.hud.hide_hud()

    def on_debug_updated(self, d):
        self._dbg.update(d)
        self._refresh_hud()

    def _refresh_hud(self):
        if not cfg["debug"] or self.geom is None:
            return
        g, d, ev = self.geom, self._dbg, self._last_event
        ov = self.overlay.geometry().getRect()
        L: List[str] = []
        if ev is not None:
            L.append(f"FEN   {ev.board.fen()}")
            turn = "White" if ev.board.turn == chess.WHITE else "Black"
            if cfg["side"] != "auto":
                how, turn = "override", cfg["side"].capitalize()
            elif ev.turn_known:
                how = ev.turn_source
            else:
                turn, how = "unclear", "unknown"
            L.append(f"Turn  {turn}  (from {how})   mine: "
                     f"{'White' if ev.my_color == chess.WHITE else 'Black'}")
            L.append(f"Orient {'Black' if ev.black_bottom else 'White'} at bottom "
                     f"({ev.orient_source}, conf {ev.orient_conf:.2f})")
        if "conf" in d:
            L.append(f"Conf  {d['conf']:.0%}   debounce {int(cfg['debounce'])}")
        L.append(f"Rect  logical  {g.logical}")
        L.append(f"      physical {g.physical}  dpr {g.dpr:g}")
        L.append(f"      overlay  {ov}  {'OK' if tuple(ov) == rect_for_overlay(g) else 'MISMATCH'}")
        L.append(f"Square {g.square_logical:.2f} lpx / {g.square_physical:.2f} ppx  "
                 f"grid {g.score:.1f}")
        L.append(f"Detect {d.get('detect_method', g.method)}  {d.get('detect_ms', 0):.0f} ms")
        if "t_cycle" in d:
            L.append(f"Scan  {d.get('scan_time', '')}  cap {d['t_capture']:.0f} / val "
                     f"{d['t_validate']:.0f} / rec {d['t_recognise']:.0f} ms")
        if "t_analyse" in d:
            L.append(f"Analyse {d['t_analyse']:.0f} ms{' (cache)' if d.get('cached') else ''}  "
                     f"depth {d.get('depth', '?')}")
        if "pv1" in d:
            L.append(f"PV1   {d['pv1']}")
        self.hud.set_lines(L)
        self.hud.anchor(rect_for_overlay(g))

    # ── Stop / close ──────────────────────────────────────────────────────────
    def stop_engine(self):
        self._begin_token += 1
        self._depth_timer.stop()
        self._save_state_timer.stop()
        self._save_game_state_now()
        self._set_status("Stopped. Click New to select a board.")
        self.pill.set_state("idle")
        self.btn_new.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.btn_turn.setEnabled(False)
        self.spinner.set_active(False)
        self.overlay.stop()
        self.scan_overlay.stop()
        self.debug_overlay.stop()
        self.hover_over.stop()
        self.hud.hide_hud()
        self.eval_bar.stop()
        self._clear_info()
        self.moves_view.set_moves([])
        self._has_result = False
        self._stop_thread()
        self.geom = None
        self.export_pgn(auto=True)                   # auto-save on Stop

    def closeEvent(self, event):
        installer = getattr(self, "_maia_installer", None)
        if installer is not None and installer.isRunning():
            installer.cancel()
            installer.wait()
        cfg["pos_x"], cfg["pos_y"] = self.x(), self.y()
        self._save_state_timer.stop()
        self._save_game_state_now()
        self.stop_engine()
        self.viewer.close()
        if hasattr(self, "stockfish_updater"):
            self.stockfish_updater.stop()
        if hasattr(self, "_tablebase"):
            self._tablebase.close()
        self.hover_over.close()
        self.overlay.close()
        self.scan_overlay.close()
        self.debug_overlay.close()
        self.hud.close()
        self.eval_bar.close()
        if self.engine:
            try:
                self.engine.quit()
            except Exception:
                pass
        cfg.sync()
        event.accept()


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.selftest
# ═══════════════════════════════════════════════════════════════════════════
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


# ═══════════════════════════════════════════════════════════════════════════
# Module: chesscoach.app
# ═══════════════════════════════════════════════════════════════════════════
def main():
    if "--selftest" in sys.argv:
        sys.exit(run_self_checks())
    if "--replay" in sys.argv:
        sys.exit(replay_cli(sys.argv[1:]))

    # Must be set BEFORE QApplication so logical px / overlay windows / mss
    # capture rect stay consistent on scaled (125/150/200 %) displays.
    if QApplication.instance() is None:                 # (attributes only take effect before the app exists)
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
        if hasattr(Qt, "HighDpiScaleFactorRoundingPolicy"):
            QApplication.setHighDpiScaleFactorRoundingPolicy(
                Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(ORG_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 9))
    app.setPalette(make_dark_palette())
    app.setWindowIcon(make_app_icon())

    setup_file_logging()
    install_excepthook()
    try:
        engine_registry.seed(str(cfg["stockfish_path"] or ""), str(cfg["maia_path"] or ""))
    except Exception as exc:
        file_log(f"engine registry seed failed: {exc}")
    file_log(f"{APP_NAME} {APP_VERSION} started")

    import signal
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    QToolTip.setFont(QFont("Segoe UI", 9))
    panel = ControlPanel()
    panel.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    sys.exit(main())
