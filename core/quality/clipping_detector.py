"""Luminance clipping and over-exposure / under-exposure detector."""

from __future__ import annotations

import numpy as np


class ClippingDetector:
    """Checks for blown-out highlights and crushed shadows."""

    HIGHLIGHT_THRESHOLD = 252
    SHADOW_THRESHOLD = 3
    MAX_ALLOWABLE_CLIPPED_RATIO = 0.18

    @classmethod
    def analyze_clipping(cls, image_array: np.ndarray) -> tuple[float, float, bool]:
        """Calculates highlight clipping ratio, shadow crushing ratio, and overexposure flag.

        Returns (highlight_ratio, shadow_ratio, has_severe_clipping).
        """
        total_pixels = image_array.shape[0] * image_array.shape[1]

        # Grayscale luminance (Rec. 601 coefficients)
        lum = (
            0.299 * image_array[:, :, 0]
            + 0.587 * image_array[:, :, 1]
            + 0.114 * image_array[:, :, 2]
        )

        clipped_highlights = np.count_nonzero(lum >= cls.HIGHLIGHT_THRESHOLD)
        crushed_shadows = np.count_nonzero(lum <= cls.SHADOW_THRESHOLD)

        highlight_ratio = float(clipped_highlights / total_pixels)
        shadow_ratio = float(crushed_shadows / total_pixels)

        has_severe_clipping = highlight_ratio > cls.MAX_ALLOWABLE_CLIPPED_RATIO
        return highlight_ratio, shadow_ratio, has_severe_clipping
