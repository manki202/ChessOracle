"""Shared 60 fps easing and spring primitives for ChessOracle UI motion."""

import math
import time
from typing import Callable, Iterable, Optional


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, float(t)))
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_quad(t: float) -> float:
    t = max(0.0, min(1.0, float(t)))
    if t < 0.5:
        return 2.0 * t * t
    return 1.0 - ((-2.0 * t + 2.0) ** 2) / 2.0


def spring(t: float, frequency: float = 8.0, damping: float = 0.78) -> float:
    t = max(0.0, min(1.0, float(t)))
    if t >= 1.0:
        return 1.0
    w = math.pi * 2.0 * frequency
    decay = math.exp(-damping * w * t)
    return 1.0 - decay * math.cos(w * t)


class DampedSpring:
    def __init__(self, value: float = 0.0, frequency: float = 3.0, zeta: float = 0.82):
        self.x = self.target = float(value)
        self.velocity = 0.0
        self.frequency = float(frequency)
        self.zeta = float(zeta)

    def snap(self, value: float) -> None:
        self.x = self.target = float(value)
        self.velocity = 0.0

    def retarget(self, target: float) -> None:
        self.target = float(target)

    def settled(self, eps: float = 0.0005) -> bool:
        return abs(self.x - self.target) <= eps and abs(self.velocity) <= eps

    def step(self, dt: float) -> float:
        dt = max(0.0, min(0.05, float(dt)))
        if dt <= 0.0:
            return self.x
        omega = 2.0 * math.pi * self.frequency
        steps = max(1, int(math.ceil(dt / 0.004)))
        h = dt / steps
        for _ in range(steps):
            acceleration = omega * omega * (self.target - self.x) - 2.0 * self.zeta * omega * self.velocity
            self.velocity += acceleration * h
            self.x += self.velocity * h
        if self.settled():
            self.x = self.target
            self.velocity = 0.0
        return self.x


class AnimationScheduler:
    """Qt-independent fixed-duration animation registry; consumers call update() in their 16 ms timer."""

    def __init__(self):
        self._tracks = {}
        self._monotonic = time.monotonic

    def animate(self, key: str, duration_ms: int, from_value: float, to_value: float,
                on_update: Callable[[float], None], easing: Callable[[float], float] = ease_out_cubic,
                on_done: Optional[Callable[[], None]] = None) -> None:
        now = self._monotonic()
        self._tracks[str(key)] = {
            "start": now,
            "duration": max(0.001, float(duration_ms) / 1000.0),
            "from": float(from_value),
            "to": float(to_value),
            "easing": easing,
            "update": on_update,
            "done": on_done,
        }

    def cancel(self, key: str) -> None:
        self._tracks.pop(str(key), None)

    def update(self) -> bool:
        if not self._tracks:
            return False
        now = self._monotonic()
        for key in list(self._tracks):
            track = self._tracks[key]
            raw = (now - track["start"]) / track["duration"]
            raw = max(0.0, min(1.0, raw))
            value = track["from"] + (track["to"] - track["from"]) * track["easing"](raw)
            track["update"](value)
            if raw >= 1.0:
                done = track["done"]
                del self._tracks[key]
                if done is not None:
                    done()
        return bool(self._tracks)
