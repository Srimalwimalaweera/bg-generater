"""Crystalline Voronoi geometric procedural generator."""

from __future__ import annotations

import cv2
import numpy as np

from core.acceleration.backend_contract import RenderContext
from core.generation.base_generator import BaseGenerator


class GeometricVoronoiGenerator(BaseGenerator):
    """Crystalline Voronoi tessellation with cellular distance fields."""

    def __init__(self):
        super().__init__(
            style_id="geometric_voronoi",
            display_name="Crystalline Voronoi",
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

        num_points = 14
        pts_x = rng.uniform(0.05, 0.95, num_points)
        pts_y = rng.uniform(0.05, 0.95, num_points)
        dx = rng.uniform(-0.06, 0.06, num_points)
        dy = rng.uniform(-0.06, 0.06, num_points)

        cur_x = pts_x + dx * np.cos(omega)
        cur_y = pts_y + dy * np.sin(omega)

        y_indices = np.arange(y_start, y_end, dtype=np.float32)[:, None]
        x_indices = np.arange(0, w, dtype=np.float32)[None, :]

        x_n = x_indices / w
        y_n = y_indices / h

        chunk_h = y_end - y_start
        min_dist1 = np.full((chunk_h, w), 1e6, dtype=np.float32)
        min_dist2 = np.full((chunk_h, w), 1e6, dtype=np.float32)

        for px, py in zip(cur_x, cur_y):
            d = (x_n - px) ** 2 + (y_n - py) ** 2
            mask1 = d < min_dist1
            min_dist2 = np.where(mask1, min_dist1, np.minimum(min_dist2, d))
            min_dist1 = np.where(mask1, d, min_dist1)

        border = np.sqrt(min_dist2) - np.sqrt(min_dist1)
        cell_val = np.clip(border * 7.0, 0.0, 1.0)

        r = (cell_val * 0.15 + (1.0 - cell_val) * 0.40) * 255.0
        g = (cell_val * 0.35 + (1.0 - cell_val) * 0.70) * 255.0
        b = (cell_val * 0.85 + (1.0 - cell_val) * 0.95) * 255.0

        return np.dstack((np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255))).astype(np.uint8)
