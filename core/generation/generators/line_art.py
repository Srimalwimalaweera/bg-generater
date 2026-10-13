"""Parametric mathematical line-art background generator."""

from __future__ import annotations

import numpy as np

from core.acceleration.backend_contract import RenderContext
from core.generation.base_generator import BaseGenerator


class LineArtGenerator(BaseGenerator):
    """Mathematical parametric curves and interference line-art patterns."""

    def __init__(self):
        super().__init__(
            style_id="line_art",
            display_name="Parametric Line Art",
            family="geometric",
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

        y_indices = np.arange(y_start, y_end, dtype=np.float32)[:, None]
        x_indices = np.arange(0, w, dtype=np.float32)[None, :]

        x_n = (x_indices / w) * 2.0 - 1.0
        y_n = (y_indices / h) * 2.0 - 1.0

        # Seed variation
        k_freq = round(float(rng.uniform(18.0, 32.0)))
        r_line = float(rng.uniform(150.0, 240.0))
        g_line = float(rng.uniform(140.0, 230.0))
        b_line = float(rng.uniform(180.0, 255.0))

        # Spirograph / Lissajous interference grid
        lines1 = np.sin(x_n * k_freq + np.sin(y_n * 10.0 + omega) * 4.0)
        lines2 = np.cos(y_n * k_freq + np.cos(x_n * 10.0 - omega) * 4.0)

        pattern = np.abs(lines1 * lines2)
        lines_mask = np.clip(1.0 - pattern * 2.5, 0.0, 1.0)

        # Deep obsidian background with crisp lines
        r = np.clip(15.0 + lines_mask * r_line, 0, 255).astype(np.uint8)
        g = np.clip(20.0 + lines_mask * g_line, 0, 255).astype(np.uint8)
        b = np.clip(35.0 + lines_mask * b_line, 0, 255).astype(np.uint8)

        return np.dstack((r, g, b))
