"""chesscoach.chesslogic — mechanically split from Chess.py."""

import json
import time
import math
import dataclasses
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple
import chess
from PyQt5.QtCore import QSettings

from .constants import APP_NAME, ORG_NAME, GAP_RESET_LIMIT
from .config import file_log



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

