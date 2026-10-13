"""Abstract 3D-inspired geometric form procedural generator."""

from __future__ import annotations

import math
import numpy as np

from core.acceleration.backend_contract import RenderContext
from core.generation.base_generator import BaseGenerator


class Abstract3DGenerator(BaseGenerator):
    """Abstract 3D-inspired geometric torus with directional diffuse and specular lighting."""

    def __init__(self):
        super().__init__(
            style_id="abstract_3d",
            display_name="Abstract 3D Torus",
            family="3d",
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

        # Normalized coordinates centered at (0, 0)
        x_n = (x_indices - w * 0.5) / (h * 0.5)
        y_n = (y_indices - h * 0.5) / (h * 0.5)

        # Distance to torus ring with seed variation
        seed_r = float(rng.uniform(-0.08, 0.08))
        r_major = 0.60 + seed_r
        r_minor = 0.25

        # Subtle rotation with seed
        seed_rot = float(rng.uniform(0.0, 2.0 * np.pi))
        cos_rot = math.cos(omega * 0.5 + seed_rot)
        sin_rot = math.sin(omega * 0.5 + seed_rot)
        xr = x_n * cos_rot - y_n * sin_rot
        yr = x_n * sin_rot + y_n * cos_rot

        radius_xy = np.sqrt(xr ** 2 + yr ** 2)
        dist_ring = np.sqrt((radius_xy - r_major) ** 2)

        # Height z from torus equation: z^2 = r_minor^2 - (radius_xy - r_major)^2
        inside_mask = dist_ring < r_minor
        z = np.where(inside_mask, np.sqrt(np.maximum(0.0, r_minor ** 2 - (radius_xy - r_major) ** 2)), 0.0)

        # Surface normals (nx, ny, nz)
        nx = np.where(inside_mask, (xr / (radius_xy + 1e-6)) * (radius_xy - r_major) / r_minor, 0.0)
        ny = np.where(inside_mask, (yr / (radius_xy + 1e-6)) * (radius_xy - r_major) / r_minor, 0.0)
        nz = np.where(inside_mask, z / r_minor, 0.0)

        # Directional Light from top-left (lx, ly, lz)
        lx, ly, lz = -0.577, -0.577, 0.577
        diffuse = np.maximum(0.0, nx * lx + ny * ly + nz * lz)

        # Specular highlight (Blinn-Phong)
        specular = diffuse ** 16.0

        # Background gradient
        bg_val = 0.05 + 0.08 * (y_n + 1.0) * 0.5
        bg_r = bg_val * 20.0
        bg_g = bg_val * 35.0
        bg_b = bg_val * 70.0

        # Torus color with seed variation
        r_mult = float(rng.uniform(0.7, 1.4))
        g_mult = float(rng.uniform(0.7, 1.3))
        b_mult = float(rng.uniform(0.8, 1.2))
        obj_r = (diffuse * 0.35 * r_mult + specular * 0.9 + 0.1) * 255.0
        obj_g = (diffuse * 0.55 * g_mult + specular * 0.9 + 0.1) * 255.0
        obj_b = (diffuse * 0.95 * b_mult + specular * 1.0 + 0.2) * 255.0

        mask_f = inside_mask.astype(np.float32)
        r = np.clip(bg_r * (1.0 - mask_f) + obj_r * mask_f, 0, 255).astype(np.uint8)
        g = np.clip(bg_g * (1.0 - mask_f) + obj_g * mask_f, 0, 255).astype(np.uint8)
        b = np.clip(bg_b * (1.0 - mask_f) + obj_b * mask_f, 0, 255).astype(np.uint8)

        return np.dstack((r, g, b))
