"""Automated multi-stage Quality Assurance (QA) pipeline for Background Studio.

Gating checks:
1. Dimensions & channel integrity.
2. Perceptual duplicate check (Hamming distance threshold).
3. Gradient color banding / posterization.
4. Luminance clipping (over-exposure / crushed shadows).
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from typing import Dict, List, Optional
import numpy as np

from core.quality.banding_detector import BandingDetector
from core.quality.clipping_detector import ClippingDetector
from core.quality.duplicate_detector import DuplicateDetector, HashSignature


@dataclass
class QAReport:
    verdict: str  # 'passed', 'flagged', 'rejected'
    signature: HashSignature
    min_phash_distance: int
    banding_score: float
    clipping_ratio: float
    shadow_ratio: float
    notes: List[str] = field(default_factory=list)

    @property
    def is_acceptable(self) -> bool:
        return self.verdict in ("passed", "flagged")


class ImageQAPipeline:
    """Orchestrates quality evaluation and duplicate gating for generated images."""

    def __init__(self, db_conn: Optional[sqlite3.Connection] = None):
        self.duplicate_detector = DuplicateDetector(db_conn)
        self.banding_detector = BandingDetector()
        self.clipping_detector = ClippingDetector()

    def evaluate_image(
        self,
        image_array: np.ndarray,
        expected_width: int,
        expected_height: int,
        current_batch_signatures: Optional[List[HashSignature]] = None,
    ) -> QAReport:
        notes: List[str] = []
        is_rejected = False
        is_flagged = False

        # 1. Dimension & Shape check
        h, w = image_array.shape[:2]
        if w != expected_width or h != expected_height:
            notes.append(f"Dimension mismatch: got {w}x{h}, expected {expected_width}x{expected_height}")
            is_rejected = True

        # 2. Perceptual duplicate check
        signature = self.duplicate_detector.compute_signature(image_array)
        dup_result = self.duplicate_detector.check_duplicate(signature, current_batch_signatures)

        if dup_result.is_duplicate:
            notes.append(
                f"Perceptual twin duplicate detected (Hamming distance: {dup_result.min_hamming_distance})"
            )
            is_rejected = True
        elif dup_result.is_near_duplicate:
            notes.append(
                f"High visual similarity to existing item (Hamming distance: {dup_result.min_hamming_distance})"
            )
            is_flagged = True

        # 3. Banding check
        banding_score, severe_banding = self.banding_detector.analyze_banding(image_array)
        if severe_banding:
            notes.append(f"Severe color banding detected (Score: {banding_score:.2f})")
            is_flagged = True

        # 4. Highlight / Shadow clipping check
        high_clip, shadow_clip, severe_clipping = self.clipping_detector.analyze_clipping(image_array)
        if severe_clipping:
            notes.append(f"High highlight clipping detected: {high_clip * 100:.1f}% of canvas")
            is_flagged = True

        if is_rejected:
            verdict = "rejected"
        elif is_flagged:
            verdict = "flagged"
        else:
            verdict = "passed"
            notes.append("Passed all automated stock quality and novelty checks.")

        return QAReport(
            verdict=verdict,
            signature=signature,
            min_phash_distance=dup_result.min_hamming_distance,
            banding_score=banding_score,
            clipping_ratio=high_clip,
            shadow_ratio=shadow_clip,
            notes=notes,
        )
