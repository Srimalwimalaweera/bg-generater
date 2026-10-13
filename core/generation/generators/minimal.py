"""Minimal executive horizon procedural generator."""

from __future__ import annotations

import math
import numpy as np

from core.acceleration.backend_contract import RenderContext
from core.generation.base_generator import BaseGenerator


class MinimalHorizonGenerator(BaseGenerator):
    """Clean copy-space horizon gradient crafted for professional presentation slides."""

    def __init__(self):
        super().__init__(
            style_id="minimal_horizon",
            display_name="Minimal Executive Horizon",
            family="gradients",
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
        omega = 2.0 * np.pi * t
        shift = 0.03 * math.sin(omega)

        y_indices = np.arange(y_start, y_end, dtype=np.float32)[:, None]
        y_n = y_indices / h

        # Seed variation
        r_tint = float(rng.uniform(-8.0, 15.0))
        b_tint = float(rng.uniform(-10.0, 20.0))
        horizon_bias = float(rng.uniform(-0.15, 0.15))

        # Dark atmospheric luxury background with generous negative space
        r = np.clip((24 + r_tint + 18 * np.sin((y_n + shift + horizon_bias) * np.pi)) * (1.0 - y_n * 0.4), 0, 255).astype(np.uint8)
        g = np.clip((38 + 32 * np.sin((y_n + shift + horizon_bias) * np.pi)) * (1.0 - y_n * 0.3), 0, 255).astype(np.uint8)
        b = np.clip((72 + b_tint + 55 * np.sin((y_n + shift + horizon_bias) * np.pi)) * (1.0 - y_n * 0.2), 0, 255).astype(np.uint8)

        # Broadcast across width
        chunk_h = y_end - y_start
        r_full = np.tile(r, (1, w))
        g_full = np.tile(g, (1, w))
        b_full = np.tile(b, (1, w))

        return np.dstack((r_full, g_full, b_full))
