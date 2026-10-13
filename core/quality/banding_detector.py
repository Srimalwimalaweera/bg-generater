"""Color gradient banding and posterization detector."""

from __future__ import annotations

import cv2
import numpy as np


class BandingDetector:
    """Detects false contours, quantization artifacts, and banding in procedural gradients."""

    @staticmethod
    def analyze_banding(image_array: np.ndarray) -> tuple[float, bool]:
        """Analyzes 2nd derivative Laplacian smoothness across color channels.

        Returns (banding_score, has_severe_banding).
        Score in [0, 1], where > 0.35 suggests visible discrete stepping.
        """
        # Downscale for fast CPU analysis on low-end hardware
        h, w = image_array.shape[:2]
        small = cv2.resize(image_array, (min(320, w), min(180, h)), interpolation=cv2.INTER_AREA)

        gray = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY)
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)

        # Variance of laplacian measures high-frequency edge transitions
        variance = float(laplacian.var())

        # Check unique discrete intensity levels along horizontal/vertical lines
        unique_levels = len(np.unique(gray))
        total_possible = 256

        # Stepped quantization ratio: low unique levels in a large area indicates posterization
        quant_ratio = unique_levels / total_possible

        # Score formulation
        if quant_ratio < 0.15 and variance > 50.0:
            banding_score = 0.65
        elif quant_ratio < 0.25:
            banding_score = 0.38
        else:
            banding_score = 0.05

        has_severe_banding = banding_score > 0.40
        return banding_score, has_severe_banding
