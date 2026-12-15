"""chesscoach.profiles — per-site gate/settle calibration profiles."""

import json
import statistics
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any, List, Optional, Sequence, Tuple

import numpy as np
from PyQt5.QtCore import QSettings

from .constants import APP_NAME, GATE_MAX_HOLD, ORG_NAME, SETTLE_SECONDS
from .config import cfg
from .vision import MoveGate, square_texture


PROFILE_LEARN_MOVES = 8


def quantise_bgr(bgr: Sequence[float], step: int = 16) -> Tuple[int, int, int]:
    """Quantise a BGR triplet so minor theme/compression noise hashes to the same bucket."""
    s = max(1, int(step))
    return tuple(max(0, min(255, int(round(float(c) / s) * s))) for c in bgr[:3])  # type: ignore[return-value]


def profile_key(light_bgr: Sequence[float], dark_bgr: Sequence[float], step: int = 16) -> str:
    lq = quantise_bgr(light_bgr, step)
    dq = quantise_bgr(dark_bgr, step)
    return f"{lq[0]},{lq[1]},{lq[2]}|{dq[0]},{dq[1]},{dq[2]}"


def extract_board_colors(bgr: np.ndarray) -> Tuple[List[int], List[int]]:
    """Sample square corners of an 8x8 board crop -> (light_bgr, dark_bgr)."""
    h, w = bgr.shape[:2]
    if h < 16 or w < 16:
        return [220, 220, 220], [100, 100, 100]
    sq_h = h / 8.0
    sq_w = w / 8.0
    even_px: List[np.ndarray] = []
    odd_px: List[np.ndarray] = []
    for r in range(8):
        y1 = max(0, min(h - 1, int(round(r * sq_h + 0.08 * sq_h))))
        y2 = max(y1 + 1, min(h, int(round(r * sq_h + 0.24 * sq_h))))
        for c in range(8):
            x1 = max(0, min(w - 1, int(round(c * sq_w + 0.08 * sq_w))))
            x2 = max(x1 + 1, min(w, int(round(c * sq_w + 0.24 * sq_w))))
            med = np.median(bgr[y1:y2, x1:x2].reshape(-1, 3), axis=0)
            if (r + c) % 2 == 0:
                even_px.append(med)
            else:
                odd_px.append(med)
    e_med = np.median(np.vstack(even_px), axis=0)
    o_med = np.median(np.vstack(odd_px), axis=0)
    if float(e_med.mean()) >= float(o_med.mean()):
        light, dark = e_med, o_med
    else:
        light, dark = o_med, e_med
    return [int(round(x)) for x in light], [int(round(x)) for x in dark]


@dataclass
class SiteProfile:
    name: str
    light_bgr: List[int]
    dark_bgr: List[int]
    use_pieces: bool = True
    settle_seconds: float = SETTLE_SECONDS
    gate_hold: float = GATE_MAX_HOLD
    square_texture_baseline: float = 0.0
    created: str = ""
    samples: int = PROFILE_LEARN_MOVES

    @property
    def key(self) -> str:
        return profile_key(self.light_bgr, self.dark_bgr)


class SiteProfileStore:
    """JSON list of SiteProfile stored in QSettings['site_profiles']."""

    KEY = "site_profiles"

    def __init__(self, store: Any = None) -> None:
        self._store = store if store is not None else QSettings(ORG_NAME, APP_NAME)

    def list(self) -> List[SiteProfile]:
        try:
            raw = json.loads(str(self._store.value(self.KEY, "[]") or "[]"))
        except Exception:
            raw = []
        out: List[SiteProfile] = []
        for d in raw if isinstance(raw, list) else []:
            try:
                out.append(SiteProfile(
                    name=str(d["name"]),
                    light_bgr=[int(x) for x in d["light_bgr"][:3]],
                    dark_bgr=[int(x) for x in d["dark_bgr"][:3]],
                    use_pieces=bool(d.get("use_pieces", True)),
                    settle_seconds=float(d.get("settle_seconds", SETTLE_SECONDS)),
                    gate_hold=float(d.get("gate_hold", GATE_MAX_HOLD)),
                    square_texture_baseline=float(d.get("square_texture_baseline", 0.0)),
                    created=str(d.get("created", "")),
                    samples=int(d.get("samples", PROFILE_LEARN_MOVES)),
                ))
            except Exception:
                continue
        return out

    def save_all(self, profiles: Sequence[SiteProfile]) -> None:
        self._store.setValue(self.KEY, json.dumps([asdict(p) for p in profiles]))
        self._store.sync()

    def match(self, light_bgr: Sequence[float], dark_bgr: Sequence[float]) -> Optional[SiteProfile]:
        key = profile_key(light_bgr, dark_bgr)
        profiles = self.list()
        for p in profiles:
            if p.key == key:
                return p
        # Fallback: close within 12 levels per channel
        for p in profiles:
            dl = max(abs(int(a) - int(b)) for a, b in zip(p.light_bgr, light_bgr))
            dd = max(abs(int(a) - int(b)) for a, b in zip(p.dark_bgr, dark_bgr))
            if dl <= 12 and dd <= 12:
                return p
        return None

    def upsert(self, profile: SiteProfile) -> None:
        profiles = [p for p in self.list() if p.key != profile.key and p.name != profile.name]
        profiles.append(profile)
        self.save_all(profiles)

    def rename(self, old_name: str, new_name: str) -> bool:
        new_name = str(new_name).strip()
        if not new_name:
            return False
        profiles = self.list()
        for p in profiles:
            if p.name == old_name:
                p.name = new_name
                self.save_all(profiles)
                return True
        return False

    def delete(self, name: str) -> bool:
        profiles = self.list()
        kept = [p for p in profiles if p.name != name]
        if len(kept) == len(profiles):
            return False
        self.save_all(kept)
        return True

    def reset(self) -> None:
        self.save_all([])


class ProfileLearner:
    """Applies a matching SiteProfile or silently learns one after 8 confirmed moves."""

    def __init__(self, store: Optional[SiteProfileStore] = None, target_moves: int = PROFILE_LEARN_MOVES) -> None:
        self.store = store or SiteProfileStore()
        self.target_moves = max(1, int(target_moves))
        self.active_profile: Optional[SiteProfile] = None
        self.reset_session()

    def reset_session(self) -> None:
        self._checked = False
        self._learned = False
        self._light: Optional[List[int]] = None
        self._dark: Optional[List[int]] = None
        self._settle_samples: List[float] = []
        self._tex_samples: List[float] = []
        self.active_profile = None

    def on_board_frame(self, bgr: np.ndarray, gate: MoveGate) -> Optional[SiteProfile]:
        if not cfg["site_profiles"] or self._checked:
            return None
        self._checked = True
        light, dark = extract_board_colors(bgr)
        self._light, self._dark = light, dark
        prof = self.store.match(light, dark)
        if prof is not None:
            self.active_profile = prof
            self._learned = True
            gate.use_pieces = bool(prof.use_pieces)
            gate.hold_seconds = float(prof.gate_hold) if prof.gate_hold > 0 else GATE_MAX_HOLD
            return prof
        return None

    def on_confirmed_move(self, bgr: np.ndarray, settle_elapsed: Optional[float], gate: MoveGate) -> Optional[SiteProfile]:
        if not cfg["site_profiles"] or self._learned:
            return None
        if self._light is None or self._dark is None:
            self._light, self._dark = extract_board_colors(bgr)
        if settle_elapsed is not None and 0.0 < settle_elapsed <= 1.0:
            self._settle_samples.append(float(settle_elapsed))
        try:
            self._tex_samples.append(float(square_texture(bgr).mean()))
        except Exception:
            self._tex_samples.append(0.0)
        if len(self._tex_samples) < self.target_moves:
            return None

        self._learned = True
        med_settle = (
            max(0.03, min(0.50, float(statistics.median(self._settle_samples))))
            if self._settle_samples
            else float(SETTLE_SECONDS)
        )
        med_tex = float(statistics.median(self._tex_samples)) if self._tex_samples else 0.0
        lq = quantise_bgr(self._light)
        prof = SiteProfile(
            name=f"Site ({lq[2]},{lq[1]},{lq[0]})",
            light_bgr=list(self._light),
            dark_bgr=list(self._dark),
            use_pieces=bool(gate.use_pieces),
            settle_seconds=round(med_settle, 4),
            gate_hold=float(GATE_MAX_HOLD),
            square_texture_baseline=round(med_tex, 3),
            created=datetime.now().isoformat(timespec="seconds"),
            samples=len(self._tex_samples),
        )
        self.store.upsert(prof)
        self.active_profile = prof
        return prof
