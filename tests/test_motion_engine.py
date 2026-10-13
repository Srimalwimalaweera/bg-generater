"""Test suite validating procedural motion engine and harmonic periodic continuity."""

import math
import pytest
from core.motion.motion_engine import HarmonicMotion, MotionTimeline


def test_motion_timeline_progression():
    """Verifies frame counts and normalized time t bounds [0.0, 1.0)."""
    timeline = MotionTimeline(fps=30, duration_seconds=5.0)
    assert timeline.total_frames == 150

    frames = list(timeline.iter_timeline())
    assert len(frames) == 150

    # First frame must be exactly t=0.0
    first_idx, first_t = frames[0]
    assert first_idx == 0
    assert first_t == 0.0

    # Last frame must be strictly less than 1.0 (to avoid duplicate t=0.0 boundary frame)
    last_idx, last_t = frames[-1]
    assert last_idx == 149
    assert math.isclose(last_t, 149.0 / 150.0, rel_tol=1e-6)
    assert last_t < 1.0

    # Step size consistency
    step = 1.0 / 150.0
    for idx, t in frames:
        expected = idx * step
        assert math.isclose(t, expected, rel_tol=1e-6)


def test_harmonic_motion_periodicity():
    """Verifies that HarmonicMotion math primitives close with bitwise or mathematical equality at t=0.0 and t=1.0."""
    harmonics = [1, 2, 3, 4, 8]

    for k in harmonics:
        # Sine loop closure: sin(0) == sin(2 * pi * k * 1.0) == 0.0
        sin_0 = HarmonicMotion.sin_loop(0.0, k=k)
        sin_1 = HarmonicMotion.sin_loop(1.0, k=k)
        assert math.isclose(sin_0, sin_1, abs_tol=1e-9)
        assert math.isclose(sin_0, 0.0, abs_tol=1e-9)

        # Cosine loop closure: cos(0) == cos(2 * pi * k * 1.0) == 1.0
        cos_0 = HarmonicMotion.cos_loop(0.0, k=k)
        cos_1 = HarmonicMotion.cos_loop(1.0, k=k)
        assert math.isclose(cos_0, cos_1, abs_tol=1e-9)
        assert math.isclose(cos_0, 1.0, abs_tol=1e-9)

        # Orbital path closure
        ox0, oy0 = HarmonicMotion.orbital_path(0.0, radius=2.5, k=k)
        ox1, oy1 = HarmonicMotion.orbital_path(1.0, radius=2.5, k=k)
        assert math.isclose(ox0, ox1, abs_tol=1e-9)
        assert math.isclose(oy0, oy1, abs_tol=1e-9)


def test_lemniscate_path_periodicity():
    """Verifies figure-8 trajectory closes at boundary t=0.0 and t=1.0."""
    lx0, ly0 = HarmonicMotion.lemniscate_path(0.0, a=3.0)
    lx1, ly1 = HarmonicMotion.lemniscate_path(1.0, a=3.0)
    assert math.isclose(lx0, lx1, abs_tol=1e-9)
    assert math.isclose(ly0, ly1, abs_tol=1e-9)
    assert math.isclose(lx0, 3.0, abs_tol=1e-9)
    assert math.isclose(ly0, 0.0, abs_tol=1e-9)


def test_zero_duration_timeline():
    """Verifies edge case handling for 0 duration or frames."""
    timeline = MotionTimeline(fps=30, duration_seconds=0.0)
    assert timeline.total_frames == 0
    assert timeline.get_time(0) == 0.0
    assert list(timeline.iter_timeline()) == []
