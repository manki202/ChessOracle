"""chesscoach.widgets — mechanically split from Chess.py."""

import os
import sys
import html as _html
import time
import math
from typing import Optional, Tuple
import chess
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

from .constants import (
    C_BG, C_SURFACE, C_BORDER, C_BORDER_HI, C_TEXT, C_MUTED, C_FAINT, C_ACCENT, C_ACCENT_H,
    C_ACCENT_P, C_GREEN_DARK, C_SKY, C_DANGER, C_DANGER_H, C_DANGER_P, C_OK, C_WARN, CLASS_COLORS
)
from .stability import DelayedFlag
from .config import cfg
from .chesslogic import eval_bar_fraction
from .vision import snap_rect_to_capture_grid
from .animator import spring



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

