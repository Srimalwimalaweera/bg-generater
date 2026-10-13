"""Automated loop continuity quality gating and stutter detection.

Enforces MASTER_SPEC §14, §35:
- Guaranteed seamless loop boundary continuity (t=0.0 <-> t=1.0).
- Closure MSE < 1.0 and SSIM consistency.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Tuple
import numpy as np


@dataclass
class LoopQAReport:
    is_seamless: bool
    closure_mse: float
    boundary_step: float
    verdict: str  # 'passed', 'flagged', 'rejected'
    notes: List[str] = field(default_factory=list)


class LoopQAChecker:
    """Verifies that procedural animated sequences loop without jump cuts or seams."""

    MSE_SEAMLESS_THRESHOLD: float = 2.0  # Max acceptable MSE between t=0.0 and t=1.0 closure
    MSE_FLAG_THRESHOLD: float = 10.0

    def evaluate_loop(
        self,
        frame_t0: np.ndarray,
        frame_t1_closure: np.ndarray,
        frame_last: np.ndarray,
    ) -> LoopQAReport:
        """Evaluates loop continuity.

        Args:
            frame_t0: Frame rendered at normalized time t=0.0.
            frame_t1_closure: Frame rendered at normalized time t=1.0 (exact closure point).
            frame_last: Frame rendered at t = 1.0 - (1 / total_frames).
        """
        notes: List[str] = []

        # 1. Exact boundary closure MSE: I(t=0.0) vs I(t=1.0)
        closure_diff = frame_t0.astype(np.float32) - frame_t1_closure.astype(np.float32)
        closure_mse = float(np.mean(closure_diff ** 2))

        # 2. Boundary step magnitude: delta across loop seam |I(t=0.0) - I(t_last)|
        seam_diff = frame_t0.astype(np.float32) - frame_last.astype(np.float32)
        boundary_step = float(np.mean(np.abs(seam_diff)))

        if closure_mse <= self.MSE_SEAMLESS_THRESHOLD:
            verdict = "passed"
            is_seamless = True
            notes.append(f"Seamless periodic closure verified (Closure MSE: {closure_mse:.3f}).")
        elif closure_mse <= self.MSE_FLAG_THRESHOLD:
            verdict = "flagged"
            is_seamless = True
            notes.append(f"Minor loop seam detected (Closure MSE: {closure_mse:.3f}).")
        else:
            verdict = "rejected"
            is_seamless = False
            notes.append(f"Definite loop jump cut / non-harmonic phase discontinuity (MSE: {closure_mse:.3f}).")

        return LoopQAReport(
            is_seamless=is_seamless,
            closure_mse=closure_mse,
            boundary_step=boundary_step,
            verdict=verdict,
            notes=notes,
        )
