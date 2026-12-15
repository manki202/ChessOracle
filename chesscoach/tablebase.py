"""Optional Syzygy tablebase probing and threat helpers."""

import os
from typing import Optional, Tuple
import chess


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
