"""Spectral conic prism procedural generator."""

from __future__ import annotations

import numpy as np

from core.acceleration.backend_contract import RenderContext
from core.generation.base_generator import BaseGenerator


class ConicPrismGenerator(BaseGenerator):
    """Angular spectral prism dispersion with rotating caustic dispersion."""

    def __init__(self):
        super().__init__(
            style_id="conic_prism",
            display_name="Spectral Conic Prism",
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

        cx, cy = w / 2.0, h / 2.0

        y_indices = np.arange(y_start, y_end, dtype=np.float32)[:, None]
        x_indices = np.arange(0, w, dtype=np.float32)[None, :]

        dx = x_indices - cx
        dy = y_indices - cy

        angles = np.arctan2(dy, dx)
        radius = np.sqrt(dx ** 2 + dy ** 2) / (w * 0.5)

        seed_phase = float(rng.uniform(0.0, 2.0 * np.pi))
        freq_k = round(float(rng.uniform(2.0, 5.0)))

        rot_angle = angles + omega + seed_phase

        r = 0.5 + 0.5 * np.sin(rot_angle * freq_k)
        g = 0.5 + 0.5 * np.sin(rot_angle * freq_k + 2.09)
        b = 0.5 + 0.5 * np.sin(rot_angle * freq_k + 4.18)

        vignette = np.clip(1.2 - radius * 0.6, 0.0, 1.0)
        r = np.clip(r * vignette * 240.0, 0, 255).astype(np.uint8)
        g = np.clip(g * vignette * 240.0, 0, 255).astype(np.uint8)
        b = np.clip(b * vignette * 240.0, 0, 255).astype(np.uint8)

        return np.dstack((r, g, b))
