"""Harmonic wave ribbons procedural generator family."""

from __future__ import annotations

import math
import numpy as np

from core.acceleration.backend_contract import RenderContext
from core.generation.base_generator import BaseGenerator


class WaveRibbonsGenerator(BaseGenerator):
    """Multi-layered harmonic interference ribbons with glowing contours."""

    def __init__(self):
        super().__init__(
            style_id="wave_ribbons",
            display_name="Harmonic Wave Ribbons",
            family="waves",
        )

    def render_chunk(
        self,
        context: RenderContext,
        y_start: int,
        y_end: int,
        total_height: int,
        total_width: int,
        rng: np.random.Generator,
    ) -> np.ndarray:
        w, h = total_width, total_height
        t = context.time_t

        y_indices = np.arange(y_start, y_end, dtype=np.float32)[:, None]
        x_indices = np.arange(0, w, dtype=np.float32)[None, :]

        x_n = (x_indices / w) * 2.0 - 1.0
        y_n = (y_indices / h) * 2.0 - 1.0

        omega = 2.0 * np.pi * t
        chunk_h = y_end - y_start
        r = np.zeros((chunk_h, w), dtype=np.float32)
        g = np.zeros((chunk_h, w), dtype=np.float32)
        b = np.zeros((chunk_h, w), dtype=np.float32)

        # Seed-derived variations
        seed_offset = float(rng.uniform(-0.3, 0.3))
        r_mult = float(rng.uniform(0.8, 1.2))
        g_mult = float(rng.uniform(0.8, 1.2))
        b_mult = float(rng.uniform(0.8, 1.2))

        for i in range(4):
            phase = omega + i * (np.pi / 2.0)
            freq = 2.0 + i * 0.8
            wave = np.sin(x_n * freq + phase) * 0.35 + np.cos(x_n * 1.5 - phase) * 0.15
            dist = np.abs(y_n - wave - (i - 1.5) * 0.25 - seed_offset * 0.2)
            glow = np.exp(-(dist ** 2) / 0.04)

            r += glow * (0.2 + 0.25 * math.sin(phase)) * r_mult
            g += glow * (0.4 + 0.30 * math.cos(phase)) * g_mult
            b += glow * (0.8 + 0.15 * math.sin(phase)) * b_mult

        r = np.clip((r + 0.03) * 255.0, 0, 255).astype(np.uint8)
        g = np.clip((g + 0.06) * 255.0, 0, 255).astype(np.uint8)
        b = np.clip((b + 0.13) * 255.0, 0, 255).astype(np.uint8)

        return np.dstack((r, g, b))
