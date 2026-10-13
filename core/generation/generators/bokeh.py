"""Bokeh light abstractions procedural generator."""

from __future__ import annotations

import numpy as np

from core.acceleration.backend_contract import RenderContext
from core.generation.base_generator import BaseGenerator


class BokehLightGenerator(BaseGenerator):
    """Abstract overlapping luminous bokeh light discs with soft atmospheric depth."""

    def __init__(self):
        super().__init__(
            style_id="bokeh_light",
            display_name="Luminous Bokeh",
            family="lighting",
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

        num_discs = 18
        pts_x = rng.uniform(0.05, 0.95, num_discs)
        pts_y = rng.uniform(0.05, 0.95, num_discs)
        radii = rng.uniform(0.05, 0.16, num_discs)
        hues = rng.uniform(0.0, 1.0, num_discs)
        dx = rng.uniform(-0.04, 0.04, num_discs)
        dy = rng.uniform(-0.04, 0.04, num_discs)

        cur_x = pts_x + dx * np.cos(omega + np.arange(num_discs))
        cur_y = pts_y + dy * np.sin(omega + np.arange(num_discs))

        y_indices = np.arange(y_start, y_end, dtype=np.float32)[:, None]
        x_indices = np.arange(0, w, dtype=np.float32)[None, :]

        x_n = x_indices / w
        y_n = y_indices / h

        # Dark navy base
        chunk_h = y_end - y_start
        r = np.full((chunk_h, w), 12.0, dtype=np.float32)
        g = np.full((chunk_h, w), 18.0, dtype=np.float32)
        b = np.full((chunk_h, w), 35.0, dtype=np.float32)

        for bx, by, br, hue in zip(cur_x, cur_y, radii, hues):
            dist = np.sqrt((x_n - bx) ** 2 + (y_n - by) ** 2)
            # Soft circular disc with brighter ring contour
            intensity = np.exp(-((dist / br) ** 4)) * 0.45
            edge_ring = np.exp(-(((dist - br) / 0.015) ** 2)) * 0.25
            total_light = intensity + edge_ring

            # Color tint
            disc_r = 180.0 + 75.0 * np.sin(hue * 6.28)
            disc_g = 160.0 + 95.0 * np.cos(hue * 6.28)
            disc_b = 230.0 + 25.0 * np.sin(hue * 6.28 + 1.5)

            r += total_light * disc_r
            g += total_light * disc_g
            b += total_light * disc_b

        return np.dstack((np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255))).astype(np.uint8)
