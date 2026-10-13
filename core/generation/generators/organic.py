"""Organic blob and metaball composition procedural generator."""

from __future__ import annotations

import math
import numpy as np

from core.acceleration.backend_contract import RenderContext
from core.generation.base_generator import BaseGenerator


class OrganicBlobGenerator(BaseGenerator):
    """Smooth metaball organic blob compositions with soft fluid gradients."""

    def __init__(self):
        super().__init__(
            style_id="organic_blobs",
            display_name="Organic Blob Composition",
            family="organic",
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

        num_blobs = 6
        pts_x = rng.uniform(0.2, 0.8, num_blobs)
        pts_y = rng.uniform(0.2, 0.8, num_blobs)
        radii = rng.uniform(0.12, 0.22, num_blobs)
        dx = rng.uniform(-0.10, 0.10, num_blobs)
        dy = rng.uniform(-0.10, 0.10, num_blobs)

        cur_x = pts_x + dx * np.cos(omega + np.arange(num_blobs))
        cur_y = pts_y + dy * np.sin(omega + np.arange(num_blobs))

        y_indices = np.arange(y_start, y_end, dtype=np.float32)[:, None]
        x_indices = np.arange(0, w, dtype=np.float32)[None, :]

        x_n = x_indices / w
        y_n = y_indices / h

        field = np.zeros((y_end - y_start, w), dtype=np.float32)
        for bx, by, br in zip(cur_x, cur_y, radii):
            dist_sq = (x_n - bx) ** 2 + (y_n - by) ** 2
            field += (br ** 2) / (dist_sq + 0.005)

        # Smooth boundary thresholding
        blob_mask = 1.0 / (1.0 + np.exp(-12.0 * (field - 1.2)))

        # Background: deep indigo #0A1128
        # Foreground blobs: glowing electric cyan to magenta gradient
        bg_r, bg_g, bg_b = 10.0, 17.0, 40.0
        fg_r = 56.0 + 180.0 * x_n
        fg_g = 180.0 - 100.0 * y_n
        fg_b = 255.0

        r = np.clip(bg_r * (1.0 - blob_mask) + fg_r * blob_mask, 0, 255).astype(np.uint8)
        g = np.clip(bg_g * (1.0 - blob_mask) + fg_g * blob_mask, 0, 255).astype(np.uint8)
        b = np.clip(bg_b * (1.0 - blob_mask) + fg_b * blob_mask, 0, 255).astype(np.uint8)

        return np.dstack((r, g, b))
