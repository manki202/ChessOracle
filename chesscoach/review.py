"""Post-game review dialog and missing-ply analysis helpers."""

import os
from datetime import datetime
from typing import Iterable, List, Optional, Tuple
import chess
import chess.pgn
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPen
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QListWidget, QListWidgetItem,
    QWidget, QFileDialog, QApplication
)

from .constants import C_BG, C_SURFACE, C_BORDER, C_TEXT, C_MUTED, C_ACCENT, GAMES_DIR
from .config import cfg
from .widgets import badge_icon


def critical_moments(moves: Iterable, limit: int = 5) -> List[Tuple[float, object]]:
    ranked = []
    for move in moves:
        if move.cp_before is not None and move.cp_after is not None:
            swing = abs(float(move.cp_before) - float(move.cp_after)) / 100.0
            if move.label in ("brilliant", "great") or swing >= 0.5:
                ranked.append((swing, move))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return ranked[:limit]


def annotated_pgn(logger) -> str:
    nag_by_label = {
        "best": "$1", "excellent": "$1", "great": "$1", "brilliant": "$3",
        "inaccuracy": "$6", "mistake": "$2", "blunder": "$4",
    }
    output = []
    now = datetime.now()
    for seg in logger.segments:
        if not seg.moves:
            continue
        game = chess.pgn.Game()
        start = chess.Board(seg.start_fen)
        game.setup(start)
        game.headers["Event"] = "Chess Coach game"
        game.headers["Site"] = "Chess Coach"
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

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor(C_SURFACE))
        values = [m.cp_after for seg in self.logger.segments for m in seg.moves
                  if m.cp_after is not None]
        if not values:
            painter.setPen(QColor(C_MUTED))
            painter.drawText(self.rect(), Qt.AlignCenter, "No evaluation data")
            painter.end()
            return
        painter.setPen(QPen(QColor(C_BORDER), 1))
        mid = self.height() // 2
        painter.drawLine(0, mid, self.width(), mid)
        xs = [i * (self.width() - 1) / max(1, len(values) - 1) for i in range(len(values))]
        ys = [mid - max(-500, min(500, v)) * (mid - 8) / 500.0 for v in values]
        painter.setPen(QPen(QColor(C_ACCENT), 2))
        for i in range(1, len(xs)):
            painter.drawLine(int(xs[i - 1]), int(ys[i - 1]), int(xs[i]), int(ys[i]))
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
            item = QListWidgetItem(
                f"{badge_icon(move.label)} {move.san}  {swing:.1f} win-% swing")
            item.setData(Qt.UserRole, move)
            self.moment_list.addItem(item)
        if not moments:
            self.moment_list.addItem("No critical moments found")
        layout.addWidget(QLabel("<b>Critical moments</b>"))
        layout.addWidget(self.moment_list)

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
