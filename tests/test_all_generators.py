"""Test suite validating all 12 procedural generator plugins."""

import numpy as np
import pytest

from core.acceleration.backend_contract import RenderContext
from core.generation.registry import generator_catalog


def test_generator_catalog_registration():
    """Verifies all 12 planned procedural styles are registered."""
    generators = generator_catalog.list_all()
    assert len(generators) >= 12
    expected_styles = {
        "aurora_borealis",
        "mesh_gradient",
        "wave_ribbons",
        "geometric_voronoi",
        "organic_blobs",
        "nebula_flow",
        "conic_prism",
        "minimal_horizon",
        "fractal_tendrils",
        "bokeh_light",
        "line_art",
        "abstract_3d",
    }
    registered_ids = {g.style_id for g in generators}
    assert expected_styles.issubset(registered_ids)


@pytest.mark.parametrize("generator", generator_catalog.list_all(), ids=lambda g: g.style_id)
def test_generator_output_contract(generator):
    """Ensures each generator produces standard RGB888 arrays adhering to bounds."""
    width, height = 320, 180
    ctx = RenderContext(width=width, height=height, seed=42891, time_t=0.0)
    img = generator.generate(ctx)

    assert isinstance(img, np.ndarray)
    assert img.shape == (height, width, 3)
    assert img.dtype == np.uint8
    assert img.min() >= 0
    assert img.max() <= 255


@pytest.mark.parametrize("generator", generator_catalog.list_all(), ids=lambda g: g.style_id)
def test_generator_determinism(generator):
    """Ensures identical (seed, resolution, time_t) produces identical bitwise output."""
    ctx1 = RenderContext(width=160, height=90, seed=12345, time_t=0.0)
    ctx2 = RenderContext(width=160, height=90, seed=12345, time_t=0.0)

    img1 = generator.generate(ctx1)
    img2 = generator.generate(ctx2)

    assert np.array_equal(img1, img2), f"{generator.style_id} failed determinism test"


@pytest.mark.parametrize("generator", generator_catalog.list_all(), ids=lambda g: g.style_id)
def test_generator_seed_variation(generator):
    """Ensures distinct seeds yield visually distinct output."""
    ctx1 = RenderContext(width=160, height=90, seed=1001, time_t=0.0)
    ctx2 = RenderContext(width=160, height=90, seed=9999, time_t=0.0)

    img1 = generator.generate(ctx1)
    img2 = generator.generate(ctx2)

    diff = np.mean(np.abs(img1.astype(np.float32) - img2.astype(np.float32)))
    assert diff > 0.05, f"{generator.style_id} produced identical output for different seeds"
