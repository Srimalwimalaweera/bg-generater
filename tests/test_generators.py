"""Tests for genuine procedural generators and loop continuity."""

import numpy as np
import pytest
from core.acceleration.backend_contract import RenderContext
from core.generation.preview_generators import (
    GENERATOR_REGISTRY,
    generate_aurora_waves,
    generate_conic_prism,
    generate_fractal_tendrils,
    generate_geometric_voronoi,
    generate_mesh_gradient,
    generate_minimal_horizon,
    generate_nebula_flow,
    generate_wave_ribbons,
)


@pytest.mark.parametrize("style_id,gen_func", list(GENERATOR_REGISTRY.items()))
def test_generator_output_contract(style_id, gen_func):
    """Every registered generator must return a uint8 RGB array of the requested dimensions."""
    w, h = 160, 90
    ctx = RenderContext(width=w, height=h, seed=42891, time_t=0.0)
    frame = gen_func(ctx)

    assert isinstance(frame, np.ndarray)
    assert frame.shape == (h, w, 3)
    assert frame.dtype == np.uint8
    assert np.min(frame) >= 0
    assert np.max(frame) <= 255


def test_generator_determinism():
    """Identical seeds must yield bitwise identical output arrays."""
    ctx_a = RenderContext(width=160, height=90, seed=77192, time_t=0.5)
    ctx_b = RenderContext(width=160, height=90, seed=77192, time_t=0.5)

    frame_a = generate_aurora_waves(ctx_a)
    frame_b = generate_aurora_waves(ctx_b)

    np.testing.assert_array_equal(frame_a, frame_b)


def test_distinct_seeds_yield_different_output():
    """Different seeds must yield distinct perceptual results."""
    ctx_a = RenderContext(width=160, height=90, seed=11111, time_t=0.0)
    ctx_b = RenderContext(width=160, height=90, seed=99999, time_t=0.0)

    frame_a = generate_mesh_gradient(ctx_a)
    frame_b = generate_mesh_gradient(ctx_b)

    assert not np.array_equal(frame_a, frame_b)


def test_motion_loop_continuity():
    """For periodic looping, time t=0.0 and t=1.0 must be mathematically continuous."""
    # At t=0.0 and t=1.0, 2*pi*t is 0 and 2*pi, yielding exact harmonic equivalence
    ctx_start = RenderContext(width=120, height=80, seed=42891, time_t=0.0)
    ctx_end = RenderContext(width=120, height=80, seed=42891, time_t=1.0)

    frame_start = generate_wave_ribbons(ctx_start)
    frame_end = generate_wave_ribbons(ctx_end)

    # Calculate Mean Squared Error across loop boundary
    mse = np.mean((frame_start.astype(float) - frame_end.astype(float)) ** 2)
    assert mse < 1.0  # Flawless seamless loop
