"""Cyber resonance waves procedural generator."""

from __future__ import annotations

import numpy as np

from core.acceleration.backend_contract import RenderContext
from core.generation.base_generator import BaseGenerator


class CyberWavesGenerator(BaseGenerator):
    """Trigonometric resonance waves with metallic cyber violet/cyan sheen."""

    def __init__(self):
        super().__init__(
            style_id="fractal_tendrils",
            display_name="Cyber Resonance Waves",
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
        omega = 2.0 * np.pi * t

        y_indices = np.arange(y_start, y_end, dtype=np.float32)[:, None]
        x_indices = np.arange(0, w, dtype=np.float32)[None, :]

        x_n = (x_indices / w) * 4.0 - 2.0
        y_n = (y_indices / h) * 4.0 - 2.0

        # Seed variation
        k1 = float(rng.uniform(1.5, 3.0))
        k2 = float(rng.uniform(1.5, 3.0))
        r_bias = float(rng.uniform(-0.1, 0.15))
        g_bias = float(rng.uniform(-0.1, 0.15))

        f = np.sin(x_n * k1 + omega) * np.cos(y_n * k2 - omega)
        g = np.sin(x_n * y_n * 2.0 + np.sin(omega))

        field = np.abs(f + g)
        r = np.clip((0.15 + r_bias + field * 0.45) * 255.0, 0, 255).astype(np.uint8)
        g = np.clip((0.10 + g_bias + field * 0.60) * 255.0, 0, 255).astype(np.uint8)
        b = np.clip((0.35 + field * 0.55) * 255.0, 0, 255).astype(np.uint8)

        return np.dstack((r, g, b))
