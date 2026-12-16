"""Post-game review dialog and missing-ply analysis helpers."""

import os
from datetime import datetime
import math
from typing import Iterable, List, Optional, Tuple
import chess
import chess.pgn
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPen, QPainterPath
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
