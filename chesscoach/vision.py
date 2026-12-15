"""chesscoach.vision — mechanically split from Chess.py."""

import sys
import time
import math
import threading
import itertools
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple
import numpy as np
import cv2
import chess
from PIL import Image
from PyQt5.QtCore import QRectF, QPointF, QObject, pyqtSignal

from .constants import (
    SETTLE_PIXEL_THR, GATE_MAX_HOLD, GATE_CURSOR_QUIET, GATE_PIECE_DSTD, GATE_OCCUPIED_STD,
    GATE_REPLACE_DIFF, GATE_JUMP_SQUARES, GATE_MISS_LIMIT, GEOM_JITTER_PX, MIN_SQUARE_PX,
    MIN_CONTRAST, MIN_ALT_MATCH
)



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

