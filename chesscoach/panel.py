"""chesscoach.panel — mechanically split from Chess.py."""

import os
import sys
import time
from collections import deque
from typing import List, Optional
import chess
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QPushButton, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QCheckBox, QPlainTextEdit, QLineEdit, QToolButton, QInputDialog, QSlider, QSizePolicy,
    QComboBox, QDialog, QSpinBox, QFileDialog, QMessageBox, QShortcut, QGridLayout, QMenu
)
from PyQt5.QtCore import (
    Qt, QRect, QPoint, QTimer, QPropertyAnimation, QEasingCurve, pyqtSignal
)
from PyQt5.QtGui import QGuiApplication, QFont, QFontMetrics, QKeySequence

from .constants import (
    APP_NAME, DEPTH_MIN, DEPTH_MAX, PANEL_WIDTH, EVAL_BAR_WIDTH, C_BG, C_SURFACE, C_BORDER,
    C_BORDER_HI, C_TEXT, C_MUTED, C_FAINT, C_ACCENT, C_ACCENT_H, C_DANGER, SF_DOWNLOAD_DIR,
    DIAGNOSTICS_DIR, LIVE_GAME_MODES
)
from .config import cfg, file_log, EngineSpec, engine_registry
from .chesslogic import fmt_score, opening_leave_status, hanging_piece_squares, immediate_capture_squares
from .vision import PreloadBridge, start_preload, BoardGeometry, rect_for_overlay
from .engine import (
    find_stockfish, open_engine, maia_installed, open_engine_maia, path_is_within,
    MaiaInstallerThread, EngineDownloadThread, StockfishUpdater, AnalysisResult, EngineWorker
)
from .analyzer import PositionEvent, AnalyzerThread, GameLogger
from .session import SessionRecorder, export_diagnostics_bundle, save_game_state, restore_game_state
from .widgets import (
    _btn, _lbl, EvalBar, Toast, ClassBadge, MoveList, EngineCard, PositionInfo, TitleBar
)
from .overlays import (
    BoardSelector, ClockRegionSelector, ClockConfirmOverlay, HoverBlurOverlay, HoverArrowOverlay,
    ScanOverlay, DebugOverlay, DebugHud, eval_bar_side, eval_bar_rect
)
from .dialogs import EngineDownloadDialog, PositionViewer, SettingsDialog
from .review import ReviewDialog
from .training import TrainingStats
from .tablebase import TablebaseProbe
from .stability import EvalFilter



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

