"""Genuine procedural mathematical generators for Phase 1 preview generation.

All generators are pure CPU vectorized NumPy implementations f(x, y, t, seed)
guaranteeing low memory consumption, determinism, and seamless periodic looping.
"""

from __future__ import annotations

import math
from typing import Dict, Tuple
import numpy as np

from core.acceleration.backend_contract import RenderContext


def _get_rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def generate_aurora_waves(context: RenderContext) -> np.ndarray:
    """Procedural aurora borealis curtains with periodic time looping."""
    w, h, seed, t = context.width, context.height, context.seed, context.time_t
    rng = _get_rng(seed)

    # Base coordinates in [-1, 1]
    y_coords, x_coords = np.mgrid[0:h, 0:w]
    x_norm = (x_coords / w) * 2.0 - 1.0
    y_norm = (y_coords / h) * 2.0 - 1.0

    # Periodic phase angles
    omega = 2.0 * np.pi * t
    shift1 = float(rng.uniform(0, 10))
    shift2 = float(rng.uniform(0, 10))

    # Undulating ribbon waves
    wave1 = np.sin(x_norm * 3.5 + np.sin(omega + shift1) * 1.2 + x_norm * y_norm * 1.5)
    wave2 = np.cos(x_norm * 2.2 - np.cos(omega + shift2) * 1.0 + y_norm * 2.0)
    curtain = np.exp(-((y_norm - 0.2 * wave1 - 0.15 * wave2) ** 2) / 0.12)

    # Vertical ray flares
    rays = 0.5 + 0.5 * np.sin(x_norm * 18.0 + np.sin(omega * 2) * 0.8)
    curtain = curtain * (0.7 + 0.3 * rays)

    # Deep sky background gradient (Dark navy to midnight cyan)
    sky_r = (0.02 + 0.03 * (y_norm + 1) * 0.5)
    sky_g = (0.04 + 0.06 * (y_norm + 1) * 0.5)
    sky_b = (0.12 + 0.10 * (y_norm + 1) * 0.5)

    # Aurora luminescence (Electric emerald green to cyan violet)
    aurora_r = curtain * (0.15 + 0.35 * (0.5 + 0.5 * np.sin(omega + x_norm)))
    aurora_g = curtain * (0.85 + 0.15 * np.cos(omega))
    aurora_b = curtain * (0.65 + 0.35 * np.sin(x_norm * 2.0))

    r = np.clip((sky_r + aurora_r) * 255.0, 0, 255).astype(np.uint8)
    g = np.clip((sky_g + aurora_g) * 255.0, 0, 255).astype(np.uint8)
    b = np.clip((sky_b + aurora_b) * 255.0, 0, 255).astype(np.uint8)

    return np.dstack((r, g, b))


def generate_mesh_gradient(context: RenderContext) -> np.ndarray:
    """Multi-point fluid mesh gradient with orbital center anchors."""
    w, h, seed, t = context.width, context.height, context.seed, context.time_t
    rng = _get_rng(seed)

    y_coords, x_coords = np.mgrid[0:h, 0:w]
    x_norm = x_coords / w
    y_norm = y_coords / h

    omega = 2.0 * np.pi * t

    # Palette anchors vary deterministically based on seed
    r_shift = float(rng.uniform(-30, 30))
    g_shift = float(rng.uniform(-30, 30))
    b_shift = float(rng.uniform(-30, 30))

    c1 = np.clip(np.array([54 + r_shift, 120 + g_shift, 255], dtype=np.float32), 0, 255)   # Electric Blue
    c2 = np.clip(np.array([112, 87 + r_shift, 255 + b_shift], dtype=np.float32), 0, 255)   # Violet
    c3 = np.clip(np.array([56 + g_shift, 217, 255 + r_shift], dtype=np.float32), 0, 255)   # Cyan
    c4 = np.array([17, 30, 53], dtype=np.float32)                                          # Deep Navy

    # Orbiting center points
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

    frame = np.dstack((np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255))).astype(np.uint8)
    return frame


def generate_wave_ribbons(context: RenderContext) -> np.ndarray:
    """Layered sine/cosine interference ribbons with glowing highlights."""
    w, h, seed, t = context.width, context.height, context.seed, context.time_t
    rng = _get_rng(seed)

    y_coords, x_coords = np.mgrid[0:h, 0:w]
    x_n = (x_coords / w) * 2.0 - 1.0
    y_n = (y_coords / h) * 2.0 - 1.0

    omega = 2.0 * np.pi * t
    r = np.zeros((h, w), dtype=np.float32)
    g = np.zeros((h, w), dtype=np.float32)
    b = np.zeros((h, w), dtype=np.float32)

    # 4 Harmonic ribbons
    for i in range(4):
        phase = omega + i * (np.pi / 2.0)
        freq = 2.0 + i * 0.8
        wave = np.sin(x_n * freq + phase) * 0.35 + np.cos(x_n * 1.5 - phase) * 0.15
        dist = np.abs(y_n - wave - (i - 1.5) * 0.25)
        glow = np.exp(-(dist ** 2) / 0.04)

        r += glow * (0.2 + 0.25 * math.sin(phase))
        g += glow * (0.4 + 0.30 * math.cos(phase))
        b += glow * (0.8 + 0.15 * math.sin(phase))

    # Base background #080F21
    r = np.clip((r + 0.03) * 255.0, 0, 255).astype(np.uint8)
    g = np.clip((g + 0.06) * 255.0, 0, 255).astype(np.uint8)
    b = np.clip((b + 0.13) * 255.0, 0, 255).astype(np.uint8)

    return np.dstack((r, g, b))


def generate_geometric_voronoi(context: RenderContext) -> np.ndarray:
    """Procedural cellular Voronoi crystals with subtle chromatic dispersion."""
    w, h, seed, t = context.width, context.height, context.seed, context.time_t
    rng = _get_rng(seed)

    # Low-res compute then upscale for low-end CPU speed
    scale = 4
    sw, sh = max(16, w // scale), max(16, h // scale)
    y_coords, x_coords = np.mgrid[0:sh, 0:sw]
    x_n = x_coords / sw
    y_n = y_coords / sh

    omega = 2.0 * np.pi * t
    num_points = 12
    pts_x = rng.uniform(0.1, 0.9, num_points)
    pts_y = rng.uniform(0.1, 0.9, num_points)
    dx = rng.uniform(-0.08, 0.08, num_points)
    dy = rng.uniform(-0.08, 0.08, num_points)

    # Periodic orbit of Voronoi seed points
    cur_x = pts_x + dx * np.cos(omega)
    cur_y = pts_y + dy * np.sin(omega)

    min_dist1 = np.full((sh, sw), 1e6, dtype=np.float32)
    min_dist2 = np.full((sh, sw), 1e6, dtype=np.float32)

    for px, py in zip(cur_x, cur_y):
        d = (x_n - px) ** 2 + (y_n - py) ** 2
        mask1 = d < min_dist1
        min_dist2 = np.where(mask1, min_dist1, np.minimum(min_dist2, d))
        min_dist1 = np.where(mask1, d, min_dist1)

    min_dist1 = np.sqrt(min_dist1)
    min_dist2 = np.sqrt(min_dist2)
    border = min_dist2 - min_dist1

    # Shading
    cell_val = np.clip(border * 6.0, 0.0, 1.0)
    r_small = (cell_val * 0.15 + (1.0 - cell_val) * 0.40) * 255.0
    g_small = (cell_val * 0.35 + (1.0 - cell_val) * 0.70) * 255.0
    b_small = (cell_val * 0.85 + (1.0 - cell_val) * 0.95) * 255.0

    # Repeat/tile to original size
    import cv2
    full_r = cv2.resize(r_small, (w, h), interpolation=cv2.INTER_LINEAR)
    full_g = cv2.resize(g_small, (w, h), interpolation=cv2.INTER_LINEAR)
    full_b = cv2.resize(b_small, (w, h), interpolation=cv2.INTER_LINEAR)

    return np.dstack((np.clip(full_r, 0, 255), np.clip(full_g, 0, 255), np.clip(full_b, 0, 255))).astype(np.uint8)


def generate_nebula_flow(context: RenderContext) -> np.ndarray:
    """Cosmic nebula dust flow with domain warping."""
    w, h, seed, t = context.width, context.height, context.seed, context.time_t
    y_coords, x_coords = np.mgrid[0:h, 0:w]
    x_n = (x_coords / w) * 3.0 - 1.5
    y_n = (y_coords / h) * 3.0 - 1.5

    omega = 2.0 * np.pi * t
    # Domain warping
    q_x = np.sin(x_n * 2.0 + np.sin(omega))
    q_y = np.cos(y_n * 2.0 + np.cos(omega))

    r_x = np.sin(x_n + 2.0 * q_x + omega)
    r_y = np.cos(y_n + 2.0 * q_y - omega)

    val = 0.5 + 0.5 * np.sin(r_x * 2.0 + r_y * 2.0)
    val2 = 0.5 + 0.5 * np.cos(q_x * 3.0 - q_y * 2.0)

    r = np.clip((0.1 + val * 0.6 + val2 * 0.2) * 255.0, 0, 255).astype(np.uint8)
    g = np.clip((0.05 + val * 0.3 + val2 * 0.5) * 255.0, 0, 255).astype(np.uint8)
    b = np.clip((0.2 + val * 0.7 + val2 * 0.1) * 255.0, 0, 255).astype(np.uint8)

    return np.dstack((r, g, b))


def generate_conic_prism(context: RenderContext) -> np.ndarray:
    """Conic spectral prism dispersion with rotating caustic rays."""
    w, h, seed, t = context.width, context.height, context.seed, context.time_t
    y_coords, x_coords = np.mgrid[0:h, 0:w]
    cx, cy = w / 2.0, h / 2.0
    dx = x_coords - cx
    dy = y_coords - cy

    angles = np.arctan2(dy, dx)
    radius = np.sqrt(dx ** 2 + dy ** 2) / (w * 0.5)

    omega = 2.0 * np.pi * t
    rot_angle = angles + omega

    r = 0.5 + 0.5 * np.sin(rot_angle * 3.0)
    g = 0.5 + 0.5 * np.sin(rot_angle * 3.0 + 2.09)
    b = 0.5 + 0.5 * np.sin(rot_angle * 3.0 + 4.18)

    # Vignette
    vignette = np.clip(1.2 - radius * 0.6, 0.0, 1.0)
    r = np.clip(r * vignette * 240.0, 0, 255).astype(np.uint8)
    g = np.clip(g * vignette * 240.0, 0, 255).astype(np.uint8)
    b = np.clip(b * vignette * 240.0, 0, 255).astype(np.uint8)

    return np.dstack((r, g, b))


def generate_minimal_horizon(context: RenderContext) -> np.ndarray:
    """Minimal copy-space gradient designed for professional presentation slides."""
    w, h, seed, t = context.width, context.height, context.seed, context.time_t
    y_coords, _ = np.mgrid[0:h, 0:w]
    y_n = y_coords / h

    omega = 2.0 * np.pi * t
    shift = 0.03 * math.sin(omega)

    # Dark atmospheric luxury background
    r = np.clip((24 + 18 * np.sin((y_n + shift) * np.pi)) * (1.0 - y_n * 0.4), 0, 255).astype(np.uint8)
    g = np.clip((38 + 32 * np.sin((y_n + shift) * np.pi)) * (1.0 - y_n * 0.3), 0, 255).astype(np.uint8)
    b = np.clip((72 + 55 * np.sin((y_n + shift) * np.pi)) * (1.0 - y_n * 0.2), 0, 255).astype(np.uint8)

    return np.dstack((r, g, b))


def generate_fractal_tendrils(context: RenderContext) -> np.ndarray:
    """Trigonometric resonance waves with cyber violet/cyan metallic sheen."""
    w, h, seed, t = context.width, context.height, context.seed, context.time_t
    y_coords, x_coords = np.mgrid[0:h, 0:w]
    x_n = (x_coords / w) * 4.0 - 2.0
    y_n = (y_coords / h) * 4.0 - 2.0

    omega = 2.0 * np.pi * t
    f = np.sin(x_n * 2.0 + omega) * np.cos(y_n * 2.0 - omega)
    g = np.sin(x_n * y_n * 2.0 + np.sin(omega))

    field = np.abs(f + g)
    r = np.clip((0.15 + field * 0.45) * 255.0, 0, 255).astype(np.uint8)
    g = np.clip((0.10 + field * 0.60) * 255.0, 0, 255).astype(np.uint8)
    b = np.clip((0.35 + field * 0.55) * 255.0, 0, 255).astype(np.uint8)

    return np.dstack((r, g, b))


# Generator Dispatch Table
GENERATOR_REGISTRY: Dict[str, callable] = {
    "aurora_borealis": generate_aurora_waves,
    "mesh_gradient": generate_mesh_gradient,
    "wave_ribbons": generate_wave_ribbons,
    "geometric_voronoi": generate_geometric_voronoi,
    "nebula_flow": generate_nebula_flow,
    "conic_prism": generate_conic_prism,
    "minimal_horizon": generate_minimal_horizon,
    "fractal_tendrils": generate_fractal_tendrils,
}
