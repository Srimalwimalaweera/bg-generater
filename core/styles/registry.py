"""Style registry and built-in procedural catalog for Background Studio.

Initializes authentic procedural style definitions into SQLite with genuine metadata,
parameter definitions, and preview generator dispatch mappings.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional
from core.styles.schema import MediaType, ParameterDefinition, ParameterType, StyleDefinition
from infrastructure.db.repositories import StyleRepository


BUILTIN_STYLES: List[StyleDefinition] = [
    StyleDefinition(
        id="aurora_borealis",
        name="Aurora Borealis",
        version="1.0.0",
        category="Atmospheric",
        media_type=MediaType.BOTH,
        family="aurora",
        description="Luminescent polar curtains with harmonic wave undulating motion.",
        default_seed=42891,
        motion_duration_seconds=5.0,
        motion_fps=30,
        tags=["atmospheric", "aurora", "green", "night", "flowing"],
        parameters={
            "wave_amplitude": ParameterDefinition(
                name="Wave Amplitude",
                param_type=ParameterType.FLOAT,
                min_value=0.5,
                max_value=2.0,
                default_value=1.0,
                description="Vertical oscillation intensity of aurora curtains.",
            ),
            "ray_density": ParameterDefinition(
                name="Ray Density",
                param_type=ParameterType.FLOAT,
                min_value=8.0,
                max_value=32.0,
                default_value=18.0,
                description="Frequency of vertical light pillars.",
            ),
        },
    ),
    StyleDefinition(
        id="mesh_gradient",
        name="Fluid Mesh Gradient",
        version="1.0.0",
        category="Gradients",
        media_type=MediaType.BOTH,
        family="gradients",
        description="Multi-stop fluid color mesh with drifting orbital anchor points.",
        default_seed=18273,
        motion_duration_seconds=6.0,
        motion_fps=30,
        tags=["gradient", "fluid", "vibrant", "modern", "electric-blue"],
        parameters={
            "blend_softness": ParameterDefinition(
                name="Blend Softness",
                param_type=ParameterType.FLOAT,
                min_value=0.1,
                max_value=0.5,
                default_value=0.18,
                description="Smoothness factor between color anchors.",
            ),
        },
    ),
    StyleDefinition(
        id="wave_ribbons",
        name="Harmonic Wave Ribbons",
        version="1.0.0",
        category="Abstract",
        media_type=MediaType.BOTH,
        family="waves",
        description="Multi-layered interference ribbons with luminous glowing contours.",
        default_seed=91823,
        motion_duration_seconds=5.0,
        motion_fps=30,
        tags=["waves", "abstract", "ribbons", "glowing", "cyan"],
        parameters={
            "ribbon_count": ParameterDefinition(
                name="Ribbon Count",
                param_type=ParameterType.INT,
                min_value=2,
                max_value=8,
                default_value=4,
                description="Number of overlapping harmonic ribbons.",
            ),
        },
    ),
    StyleDefinition(
        id="geometric_voronoi",
        name="Crystalline Voronoi",
        version="1.0.0",
        category="Geometric",
        media_type=MediaType.BOTH,
        family="geometric",
        description="Procedural cellular crystal network with pulsing distance gradients.",
        default_seed=65201,
        motion_duration_seconds=4.0,
        motion_fps=30,
        tags=["geometric", "voronoi", "crystals", "facets", "tessellation"],
        parameters={
            "cell_density": ParameterDefinition(
                name="Cell Density",
                param_type=ParameterType.INT,
                min_value=6,
                max_value=24,
                default_value=12,
                description="Number of seed points in Voronoi diagram.",
            ),
        },
    ),
    StyleDefinition(
        id="nebula_flow",
        name="Cosmic Nebula Flow",
        version="1.0.0",
        category="Cosmic",
        media_type=MediaType.BOTH,
        family="noise",
        description="Domain-warped interstellar dust clouds with deep cosmic luminescence.",
        default_seed=77192,
        motion_duration_seconds=6.0,
        motion_fps=30,
        tags=["cosmic", "nebula", "space", "particles", "violet"],
        parameters={
            "warp_factor": ParameterDefinition(
                name="Domain Warp Factor",
                param_type=ParameterType.FLOAT,
                min_value=1.0,
                max_value=4.0,
                default_value=2.0,
                description="Distortion magnitude of the fluid field.",
            ),
        },
    ),
    StyleDefinition(
        id="conic_prism",
        name="Spectral Conic Prism",
        version="1.0.0",
        category="Gradients",
        media_type=MediaType.BOTH,
        family="gradients",
        description="Rotating angular chromatic dispersion with caustic caustic dispersion.",
        default_seed=33104,
        motion_duration_seconds=5.0,
        motion_fps=30,
        tags=["prism", "spectral", "conic", "rainbow", "vignette"],
        parameters={
            "ray_frequency": ParameterDefinition(
                name="Ray Frequency",
                param_type=ParameterType.FLOAT,
                min_value=1.0,
                max_value=6.0,
                default_value=3.0,
                description="Angular cycles per 360 degrees.",
            ),
        },
    ),
    StyleDefinition(
        id="minimal_horizon",
        name="Minimal Executive Horizon",
        version="1.0.0",
        category="Minimal",
        media_type=MediaType.IMAGE,
        family="gradients",
        description="Clean, restrained negative space gradient crafted for presentation slides.",
        default_seed=51940,
        motion_duration_seconds=0.0,
        motion_fps=0,
        tags=["minimal", "presentation", "corporate", "copy-space", "subtle"],
        parameters={
            "horizon_level": ParameterDefinition(
                name="Horizon Level",
                param_type=ParameterType.FLOAT,
                min_value=0.2,
                max_value=0.8,
                default_value=0.5,
                description="Vertical position of atmospheric transition.",
            ),
        },
    ),
    StyleDefinition(
        id="fractal_tendrils",
        name="Cyber Resonance Waves",
        version="1.0.0",
        category="Cyber",
        media_type=MediaType.BOTH,
        family="waves",
        description="Interlocking mathematical wave resonance with metallic sheen.",
        default_seed=88412,
        motion_duration_seconds=5.0,
        motion_fps=30,
        tags=["cyber", "neon", "resonance", "metallic", "violet-cyan"],
        parameters={
            "resonance_factor": ParameterDefinition(
                name="Resonance Factor",
                param_type=ParameterType.FLOAT,
                min_value=1.0,
                max_value=5.0,
                default_value=2.0,
                description="Frequency multiplier of harmonic interference.",
            ),
        },
    ),
]


def seed_database_catalog(conn: sqlite3.Connection) -> None:
    """Inserts all built-in styles into SQLite database."""
    repo = StyleRepository(conn)
    for style in BUILTIN_STYLES:
        repo.upsert_style(
            style_id=style.id,
            name=style.name,
            category=style.category,
            media_type=style.media_type.value,
            family=style.family,
            description=style.description,
            parameters={k: v.model_dump() for k, v in style.parameters.items()},
            is_builtin=True,
            version=style.version,
        )
