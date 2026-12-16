"""chesscoach.constants — mechanically split from Chess.py."""

import os
from typing import Tuple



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

