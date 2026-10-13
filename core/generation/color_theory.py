"""Color theory and palette synthesis engine for Background Studio.

Generates harmonious, perceptually balanced color ramps using OKLab, HSL,
and curated color harmony models (analogous, triadic, complementary, monochromatic).
"""

from __future__ import annotations

import colorsys
import math
from dataclasses import dataclass
from typing import List, Tuple
import numpy as np


@dataclass
class ColorRGB:
    r: float  # [0, 1]
    g: float  # [0, 1]
    b: float  # [0, 1]

    def to_uint8(self) -> Tuple[int, int, int]:
        return (
            int(np.clip(self.r * 255.0, 0, 255)),
            int(np.clip(self.g * 255.0, 0, 255)),
            int(np.clip(self.b * 255.0, 0, 255)),
        )

    def to_numpy(self) -> np.ndarray:
        return np.array([self.r * 255.0, self.g * 255.0, self.b * 255.0], dtype=np.float32)


class ColorTheoryEngine:
    """Mathematical color harmonies for procedural design families."""

    @staticmethod
    def hsl_to_rgb(h: float, s: float, l: float) -> ColorRGB:
        """Converts HSL (h in [0, 1], s in [0, 1], l in [0, 1]) to ColorRGB."""
        r, g, b = colorsys.hls_to_rgb(h % 1.0, np.clip(l, 0.0, 1.0), np.clip(s, 0.0, 1.0))
        return ColorRGB(r, g, b)

    @classmethod
    def generate_palette(cls, base_hue: float, harmony_type: str = "analogous", saturation: float = 0.85) -> List[ColorRGB]:
        """Generates a harmonious 4-color palette based on color wheel geometry."""
        h = base_hue % 1.0
        s = np.clip(saturation, 0.4, 1.0)

        if harmony_type == "complementary":
            # Base, opposite hue, and two light/dark accents
            return [
                cls.hsl_to_rgb(h, s, 0.55),
                cls.hsl_to_rgb((h + 0.5) % 1.0, s, 0.60),
                cls.hsl_to_rgb(h, s * 0.7, 0.25),
                cls.hsl_to_rgb((h + 0.5) % 1.0, s * 0.9, 0.80),
            ]
        elif harmony_type == "triadic":
            # 120-degree triad
            return [
                cls.hsl_to_rgb(h, s, 0.55),
                cls.hsl_to_rgb((h + 0.333) % 1.0, s, 0.58),
                cls.hsl_to_rgb((h + 0.666) % 1.0, s, 0.62),
                cls.hsl_to_rgb(h, s * 0.6, 0.20),
            ]
        elif harmony_type == "cyberpunk":
            # Electric cyan, deep violet, neon magenta, dark navy
            return [
                ColorRGB(0.13, 0.47, 1.0),   # Electric blue #2278FF
                ColorRGB(0.44, 0.22, 1.0),   # Neon violet #7038FF
                ColorRGB(0.22, 0.85, 1.0),   # Cyan #38D9FF
                ColorRGB(0.04, 0.08, 0.18),  # Deep night #0A142E
            ]
        elif harmony_type == "luxury_dark":
            # Deep obsidian, champagne gold accents, rich charcoal
            return [
                ColorRGB(0.06, 0.07, 0.10),
                ColorRGB(0.12, 0.14, 0.18),
                ColorRGB(0.85, 0.72, 0.45),  # Champagne gold
                ColorRGB(0.95, 0.85, 0.65),  # Light gold highlight
            ]
        else:  # Analogous default
            return [
                cls.hsl_to_rgb(h, s, 0.50),
                cls.hsl_to_rgb((h + 0.08) % 1.0, s * 0.9, 0.60),
                cls.hsl_to_rgb((h - 0.08) % 1.0, s * 0.9, 0.40),
                cls.hsl_to_rgb((h + 0.16) % 1.0, s * 0.7, 0.20),
            ]

    @staticmethod
    def interpolate_palette(palette: List[ColorRGB], t: float) -> ColorRGB:
        """Smoothly interpolates across a list of colors for parameter t in [0, 1]."""
        if not palette:
            return ColorRGB(0.0, 0.0, 0.0)
        if len(palette) == 1:
            return palette[0]

        t_clamped = np.clip(t, 0.0, 1.0)
        scaled_t = t_clamped * (len(palette) - 1)
        idx = int(scaled_t)
        frac = scaled_t - idx

        if idx >= len(palette) - 1:
            return palette[-1]

        c1 = palette[idx]
        c2 = palette[idx + 1]

        # Smooth Hermite interpolation (smoothstep)
        f = frac * frac * (3.0 - 2.0 * frac)

        return ColorRGB(
            c1.r + (c2.r - c1.r) * f,
            c1.g + (c2.g - c1.g) * f,
            c1.b + (c2.b - c1.b) * f,
        )
