"""Pure training-mode scoring and peek bookkeeping."""

import json
from dataclasses import dataclass


@dataclass
class TrainingStats:
    moves: int = 0
    best_or_excellent: int = 0
    peeks: int = 0
    streak: int = 0
    best_streak: int = 0
    accuracy_sum: float = 0.0

    @property
    def average_accuracy(self) -> float:
        return self.accuracy_sum / self.moves if self.moves else 0.0

    def serialize(self) -> str:
        return json.dumps({
            "moves": self.moves,
            "best_or_excellent": self.best_or_excellent,
            "peeks": self.peeks,
            "streak": self.streak,
            "best_streak": self.best_streak,
            "accuracy_sum": self.accuracy_sum,
        })

    @classmethod
    def from_json(cls, text: str) -> "TrainingStats":
        try:
            data = json.loads(text or "{}")
            return cls(
                moves=int(data.get("moves", 0)),
                best_or_excellent=int(data.get("best_or_excellent", 0)),
                peeks=int(data.get("peeks", 0)),
                streak=int(data.get("streak", 0)),
                best_streak=int(data.get("best_streak", 0)),
                accuracy_sum=float(data.get("accuracy_sum", 0.0)),
            )
        except Exception:
            return cls()

    def record_peek(self) -> None:
        self.peeks += 1

    def record_move(self, label: str, accuracy: float) -> None:
        self.moves += 1
        self.accuracy_sum += max(0.0, min(100.0, float(accuracy)))
        good = label in ("brilliant", "great", "best", "excellent")
        if good:
            self.best_or_excellent += 1
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
        else:
            self.streak = 0

    def summary(self) -> str:
        rate = (100.0 * self.best_or_excellent / self.moves) if self.moves else 0.0
        return (f"{self.moves} moves | {rate:.0f}% best/excellent | "
                f"{self.average_accuracy:.1f}% avg | streak {self.best_streak} | peeks {self.peeks}")
