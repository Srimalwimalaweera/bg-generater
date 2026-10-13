"""Procedural Motion Engine enforcing harmonic periodic continuity and seamless loop synthesis.

Enforces MASTER_SPEC §14, §35, §36:
- Seamless infinite loop continuity with zero jump cuts or stutter (t=0.0 <-> t=1.0).
- Pure harmonic periodic functions f(x, y, t, seed) with integer harmonic multipliers.
- Time-normalized coordinate evolution t in [0.0, 1.0).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterator, Tuple
import numpy as np

from core.acceleration.backend_contract import RenderContext


@dataclass
class MotionTimeline:
    """Configures duration, framerate, and normalized time progression for looping backgrounds."""
    fps: int = 30
    duration_seconds: float = 5.0

    @property
    def total_frames(self) -> int:
        return int(round(self.fps * self.duration_seconds))

    def get_time(self, frame_idx: int) -> float:
        """Returns normalized time t in [0.0, 1.0) for a given frame index."""
        if self.total_frames <= 0:
            return 0.0
        return float(frame_idx) / float(self.total_frames)

    def iter_timeline(self) -> Iterator[Tuple[int, float]]:
        """Yields (frame_index, normalized_time_t) for all frames in the loop sequence."""
        total = self.total_frames
        for idx in range(total):
            yield idx, float(idx) / float(total)


class HarmonicMotion:
    """Math utilities ensuring exact periodicity f(t) == f(t + 1.0)."""

    @staticmethod
    def angle(t: float, k: int = 1) -> float:
        """Returns 2 * pi * k * t."""
        return 2.0 * math.pi * k * t

    @staticmethod
    def sin_loop(t: float, k: int = 1, phase: float = 0.0) -> float:
        """Periodic sine wave completing exactly k cycles as t traverses [0.0, 1.0)."""
        return math.sin(2.0 * math.pi * k * t + phase)

    @staticmethod
    def cos_loop(t: float, k: int = 1, phase: float = 0.0) -> float:
        """Periodic cosine wave completing exactly k cycles as t traverses [0.0, 1.0)."""
        return math.cos(2.0 * math.pi * k * t + phase)

    @staticmethod
    def orbital_path(t: float, radius: float = 1.0, k: int = 1, phase: float = 0.0) -> Tuple[float, float]:
        """Circular 2D orbit with perfect loop closure."""
        ang = 2.0 * math.pi * k * t + phase
        return radius * math.cos(ang), radius * math.sin(ang)

    @staticmethod
    def lemniscate_path(t: float, a: float = 1.0, phase: float = 0.0) -> Tuple[float, float]:
        """Figure-8 (infinity) trajectory with perfect loop closure."""
        ang = 2.0 * math.pi * t + phase
        x = a * math.cos(ang)
        y = a * math.sin(2.0 * ang) * 0.5
        return x, y
