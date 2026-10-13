"""Unified procedural generator registry for Background Studio."""

from __future__ import annotations

from typing import Dict, List, Optional
from core.generation.base_generator import BaseGenerator
from core.generation.generators.abstract_3d import Abstract3DGenerator
from core.generation.generators.aurora import AuroraGenerator
from core.generation.generators.bokeh import BokehLightGenerator
from core.generation.generators.conic import ConicPrismGenerator
from core.generation.generators.cyber import CyberWavesGenerator
from core.generation.generators.geometric import GeometricVoronoiGenerator
from core.generation.generators.line_art import LineArtGenerator
from core.generation.generators.mesh import MeshGradientGenerator
from core.generation.generators.minimal import MinimalHorizonGenerator
from core.generation.generators.noise import NebulaFlowGenerator
from core.generation.generators.organic import OrganicBlobGenerator
from core.generation.generators.waves import WaveRibbonsGenerator


class GeneratorRegistry:
    """Registry maintaining active procedural generator instances."""

    def __init__(self):
        self._generators: Dict[str, BaseGenerator] = {}
        self._register_default_families()

    def _register_default_families(self) -> None:
        defaults: List[BaseGenerator] = [
            AuroraGenerator(),
            MeshGradientGenerator(),
            WaveRibbonsGenerator(),
            GeometricVoronoiGenerator(),
            OrganicBlobGenerator(),
            NebulaFlowGenerator(),
            ConicPrismGenerator(),
            MinimalHorizonGenerator(),
            CyberWavesGenerator(),
            BokehLightGenerator(),
            LineArtGenerator(),
            Abstract3DGenerator(),
        ]
        for gen in defaults:
            self._generators[gen.style_id] = gen

    def get(self, style_id: str) -> Optional[BaseGenerator]:
        return self._generators.get(style_id)

    def list_all(self) -> List[BaseGenerator]:
        return list(self._generators.values())

    def contains(self, style_id: str) -> bool:
        return style_id in self._generators

    def get_all_ids(self) -> List[str]:
        return list(self._generators.keys())


# Singleton instance
generator_catalog = GeneratorRegistry()
