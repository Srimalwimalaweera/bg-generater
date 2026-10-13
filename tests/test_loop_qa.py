"""Test suite validating loop continuity QA gating and stutter detection."""

import numpy as np
import pytest
from core.quality.loop_qa import LoopQAChecker, LoopQAReport


def test_loop_qa_perfect_seamless():
    """Identical frame at t=0.0 and t=1.0 closure must pass with zero closure MSE."""
    checker = LoopQAChecker()

    # Generate synthetic frames
    t0 = np.full((100, 100, 3), 128, dtype=np.uint8)
    t1_closure = np.full((100, 100, 3), 128, dtype=np.uint8)  # Exact closure
    t_last = np.full((100, 100, 3), 127, dtype=np.uint8)      # Just preceding frame

    report = checker.evaluate_loop(t0, t1_closure, t_last)
    assert report.is_seamless is True
    assert report.verdict == "passed"
    assert report.closure_mse == 0.0
    assert report.boundary_step == 1.0


def test_loop_qa_flagged_minor_seam():
    """Minor boundary drift between 2.0 and 10.0 MSE should flag but not completely reject."""
    checker = LoopQAChecker()

    t0 = np.full((100, 100, 3), 120, dtype=np.uint8)
    # Delta of 2 per channel: diff^2 = 4 -> MSE = 4.0
    t1_closure = np.full((100, 100, 3), 122, dtype=np.uint8)
    t_last = np.full((100, 100, 3), 121, dtype=np.uint8)

    report = checker.evaluate_loop(t0, t1_closure, t_last)
    assert report.is_seamless is True
    assert report.verdict == "flagged"
    assert report.closure_mse == 4.0


def test_loop_qa_rejected_jump_cut():
    """Major phase mismatch (e.g. jump cut from dark to light) must be rejected."""
    checker = LoopQAChecker()

    t0 = np.zeros((100, 100, 3), dtype=np.uint8)
    t1_closure = np.full((100, 100, 3), 255, dtype=np.uint8)  # Discontinuous jump
    t_last = np.full((100, 100, 3), 250, dtype=np.uint8)

    report = checker.evaluate_loop(t0, t1_closure, t_last)
    assert report.is_seamless is False
    assert report.verdict == "rejected"
    assert report.closure_mse > 60000.0
    assert "jump cut" in report.notes[0].lower()
