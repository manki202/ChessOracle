"""chesscoach.overlays — mechanically split from Chess.py."""

import time
import math
from dataclasses import dataclass
from typing import List, Optional
import numpy as np
import cv2
import chess
from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import (
    Qt, QRect, QRectF, QPoint, QPointF, QTimer
)
from PyQt5.QtGui import (
    QPainter, QColor, QGuiApplication, QPolygonF, QBrush, QPainterPath, QLinearGradient, QPen,
    QFont, QFontMetrics, QImage
)

from .constants import (
    KNIGHT_LONG_LEG_FIRST, HIGHLIGHT_FILL_ALPHA, PV_OPACITY, SWEEP_TIME, EVAL_BAR_WIDTH,
    EVAL_BAR_GAP, C_HOVER_ARROW, C_SKY, ARROW_ALPHA, ARROW_SHAFT_FRAC, ARROW_HEAD_W_FRAC,
    ARROW_HEAD_L_FRAC, ARROW_TAIL_INSET, ARROW_TIP_GAP, Point
)
from .config import cfg
from .vision import snap_rect_to_capture_grid, BoardModel
from .widgets import exclude_from_capture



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

