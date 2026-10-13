"""Aurora Borealis procedural generator family."""

from __future__ import annotations

import math
import numpy as np

from core.acceleration.backend_contract import RenderContext
from core.generation.base_generator import BaseGenerator
from core.generation.color_theory import ColorRGB, ColorTheoryEngine


class AuroraGenerator(BaseGenerator):
    """Luminescent atmospheric curtains with harmonic ribbons and ray dispersion."""

    def __init__(self):
        super().__init__(
            style_id="aurora_borealis",
            display_name="Aurora Borealis",
            family="aurora",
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
        chunk_h = y_end - y_start
        w, h = total_width, total_height
        t = context.time_t

        y_indices = np.arange(y_start, y_end, dtype=np.float32)[:, None]
        x_indices = np.arange(0, w, dtype=np.float32)[None, :]

        x_norm = (x_indices / w) * 2.0 - 1.0
        y_norm = (y_indices / h) * 2.0 - 1.0

        omega = 2.0 * np.pi * t
        shift1 = float(rng.uniform(0, 10))
        shift2 = float(rng.uniform(0, 10))

        # Undulating ribbon waves
        wave1 = np.sin(x_norm * 3.5 + np.sin(omega + shift1) * 1.2 + x_norm * y_norm * 1.5)
        wave2 = np.cos(x_norm * 2.2 - np.cos(omega + shift2) * 1.0 + y_norm * 2.0)
        curtain = np.exp(-((y_norm - 0.2 * wave1 - 0.15 * wave2) ** 2) / 0.12)

        # Vertical rays
        rays = 0.5 + 0.5 * np.sin(x_norm * 18.0 + np.sin(omega * 2) * 0.8)
        curtain = curtain * (0.7 + 0.3 * rays)

        # Deep sky background gradient
        sky_r = 0.02 + 0.03 * (y_norm + 1) * 0.5
        sky_g = 0.04 + 0.06 * (y_norm + 1) * 0.5
        sky_b = 0.12 + 0.10 * (y_norm + 1) * 0.5

        # Aurora luminescence
        aurora_r = curtain * (0.15 + 0.35 * (0.5 + 0.5 * np.sin(omega + x_norm)))
        aurora_g = curtain * (0.85 + 0.15 * np.cos(omega))
        aurora_b = curtain * (0.65 + 0.35 * np.sin(x_norm * 2.0))

        r = np.clip((sky_r + aurora_r) * 255.0, 0, 255).astype(np.uint8)
        g = np.clip((sky_g + aurora_g) * 255.0, 0, 255).astype(np.uint8)
        b = np.clip((sky_b + aurora_b) * 255.0, 0, 255).astype(np.uint8)

        return np.dstack((r, g, b))
