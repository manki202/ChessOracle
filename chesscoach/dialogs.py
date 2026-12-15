"""chesscoach.dialogs — mechanically split from Chess.py."""

import os
import sys
import webbrowser
from typing import Optional
import chess
import chess.svg
from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QCheckBox,
    QPlainTextEdit, QLineEdit, QProgressBar, QComboBox, QDialog, QSpinBox, QFileDialog,
    QMessageBox, QGridLayout
)
from PyQt5.QtCore import Qt, QByteArray, QTimer, pyqtSignal
from PyQt5.QtGui import QPainter, QColor, QFont, QPixmap
from PyQt5.QtSvg import QSvgRenderer

from .constants import (
    APP_NAME, APP_VERSION, MAX_MULTIPV, MAIA_ELO_MIN, MAIA_ELO_MAX, SIDE_VALUES, C_BG, C_SURFACE,
    C_BORDER, C_BORDER_HI, C_TEXT, C_MUTED, C_FAINT, C_ACCENT, C_WARN, DATA_DIR
)
from .config import DEFAULTS, SETTING_KEYS, cfg, EngineSpec
from .engine import find_stockfish, MaiaInstallerThread, EngineDownloadThread, StockfishUpdater
from .widgets import _btn, _lbl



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

