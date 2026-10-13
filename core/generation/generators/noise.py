"""Cosmic nebula and domain-warped noise procedural generator."""

from __future__ import annotations

import numpy as np

from core.acceleration.backend_contract import RenderContext
from core.generation.base_generator import BaseGenerator


class NebulaFlowGenerator(BaseGenerator):
    """Domain-warped interstellar dust clouds with cosmic luminescence."""

    def __init__(self):
        super().__init__(
            style_id="nebula_flow",
            display_name="Cosmic Nebula Flow",
            family="noise",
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

        x_n = (x_indices / w) * 3.0 - 1.5
        y_n = (y_indices / h) * 3.0 - 1.5

        # Seed variation
        ox = float(rng.uniform(-2.0, 2.0))
        oy = float(rng.uniform(-2.0, 2.0))
        r_tone = float(rng.uniform(-0.15, 0.15))
        b_tone = float(rng.uniform(-0.15, 0.15))

        # Domain warping
        q_x = np.sin((x_n + ox) * 2.0 + np.sin(omega))
        q_y = np.cos((y_n + oy) * 2.0 + np.cos(omega))

        r_x = np.sin((x_n + ox) + 2.0 * q_x + omega)
        r_y = np.cos((y_n + oy) + 2.0 * q_y - omega)

        val = 0.5 + 0.5 * np.sin(r_x * 2.0 + r_y * 2.0)
        val2 = 0.5 + 0.5 * np.cos(q_x * 3.0 - q_y * 2.0)

        r = np.clip((0.10 + r_tone + val * 0.60 + val2 * 0.20) * 255.0, 0, 255).astype(np.uint8)
        g = np.clip((0.05 + val * 0.30 + val2 * 0.50) * 255.0, 0, 255).astype(np.uint8)
        b = np.clip((0.20 + b_tone + val * 0.70 + val2 * 0.10) * 255.0, 0, 255).astype(np.uint8)

        return np.dstack((r, g, b))
