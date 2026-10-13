"""Fluid mesh gradient procedural generator family."""

from __future__ import annotations

import math
import numpy as np

from core.acceleration.backend_contract import RenderContext
from core.generation.base_generator import BaseGenerator


class MeshGradientGenerator(BaseGenerator):
    """Multi-point fluid mesh gradient with smooth Hermite blending."""

    def __init__(self):
        super().__init__(
            style_id="mesh_gradient",
            display_name="Fluid Mesh Gradient",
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

        y_indices = np.arange(y_start, y_end, dtype=np.float32)[:, None]
        x_indices = np.arange(0, w, dtype=np.float32)[None, :]

        x_norm = x_indices / w
        y_norm = y_indices / h

        omega = 2.0 * np.pi * t

        # Deterministic palette shifts
        r_shift = float(rng.uniform(-25, 25))
        g_shift = float(rng.uniform(-25, 25))
        b_shift = float(rng.uniform(-25, 25))

        c1 = np.clip(np.array([54 + r_shift, 120 + g_shift, 255], dtype=np.float32), 0, 255)
        c2 = np.clip(np.array([112, 87 + r_shift, 255 + b_shift], dtype=np.float32), 0, 255)
        c3 = np.clip(np.array([56 + g_shift, 217, 255 + r_shift], dtype=np.float32), 0, 255)
        c4 = np.array([17, 30, 53], dtype=np.float32)

        cx1 = 0.35 + 0.15 * math.cos(omega)
        cy1 = 0.40 + 0.15 * math.sin(omega)
        cx2 = 0.65 - 0.15 * math.sin(omega)
        cy2 = 0.60 + 0.15 * math.cos(omega)

        d1 = np.sqrt((x_norm - cx1) ** 2 + (y_norm - cy1) ** 2)
        d2 = np.sqrt((x_norm - cx2) ** 2 + (y_norm - cy2) ** 2)
        d3 = np.sqrt((x_norm - 0.1) ** 2 + (y_norm - 0.9) ** 2)
        d4 = np.sqrt((x_norm - 0.9) ** 2 + (y_norm - 0.1) ** 2)

        w1 = 1.0 / (d1 + 0.18) ** 2
        w2 = 1.0 / (d2 + 0.18) ** 2
        w3 = 1.0 / (d3 + 0.25) ** 2
        w4 = 1.0 / (d4 + 0.25) ** 2

        w_total = w1 + w2 + w3 + w4
        w1, w2, w3, w4 = w1 / w_total, w2 / w_total, w3 / w_total, w4 / w_total

        r = w1 * c1[0] + w2 * c2[0] + w3 * c3[0] + w4 * c4[0]
        g = w1 * c1[1] + w2 * c2[1] + w3 * c3[1] + w4 * c4[1]
        b = w1 * c1[2] + w2 * c2[2] + w3 * c3[2] + w4 * c4[2]

        return np.dstack((np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255))).astype(np.uint8)
