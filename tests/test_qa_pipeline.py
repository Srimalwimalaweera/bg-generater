"""Test suite validating duplicate gating, banding, clipping, and the QA pipeline."""

import sqlite3
import numpy as np
import pytest

from core.quality.banding_detector import BandingDetector
from core.quality.clipping_detector import ClippingDetector
from core.quality.duplicate_detector import DuplicateDetector, HashSignature
from core.quality.qa_pipeline import ImageQAPipeline
from infrastructure.db.migrations import apply_migrations


@pytest.fixture
def memory_db():
    conn = sqlite3.connect(":memory:")
    apply_migrations(conn)
    return conn


def test_duplicate_detector_signatures():
    detector = DuplicateDetector()
    rng = np.random.default_rng(101)
    img1 = rng.integers(0, 255, size=(100, 100, 3), dtype=np.uint8)
    img2 = np.zeros((100, 100, 3), dtype=np.uint8)
    img2[::4, :] = 255  # Distinct horizontal stripes

    sig1 = detector.compute_signature(img1)
    sig2 = detector.compute_signature(img2)

    assert isinstance(sig1, HashSignature)
    assert len(sig1.phash) > 0
    result = detector.check_duplicate(sig1, [sig2])
    assert not result.is_duplicate


def test_duplicate_detector_catches_twin():
    detector = DuplicateDetector()
    rng = np.random.default_rng(42)
    img = rng.integers(0, 255, size=(120, 120, 3), dtype=np.uint8)

    sig1 = detector.compute_signature(img)
    sig2 = detector.compute_signature(img)

    result = detector.check_duplicate(sig1, [sig2])
    assert result.is_duplicate
    assert result.min_hamming_distance == 0


def test_clipping_detector():
    detector = ClippingDetector()

    # Normal gradient image
    x = np.linspace(50, 200, 100, dtype=np.uint8)
    normal_img = np.tile(x, (100, 1))
    normal_rgb = np.stack([normal_img]*3, axis=-1)
    high_clip, shadow_clip, severe = detector.analyze_clipping(normal_rgb)
    assert not severe
    assert high_clip < 0.05
    assert shadow_clip < 0.05

    # Blown-out image (>252 on 90% pixels)
    blown_img = np.full((100, 100, 3), 254, dtype=np.uint8)
    high_clip, shadow_clip, severe = detector.analyze_clipping(blown_img)
    assert high_clip > 0.5
    assert severe


def test_banding_detector():
    detector = BandingDetector()

    # Smooth linear gradient
    x = np.linspace(20, 230, 200, dtype=np.uint8)
    smooth = np.tile(x, (200, 1))
    smooth_rgb = np.stack([smooth]*3, axis=-1)
    score_smooth, severe = detector.analyze_banding(smooth_rgb)
    assert not severe

    # Stepped posterized image
    stepped = (smooth // 50) * 50
    stepped_rgb = np.stack([stepped]*3, axis=-1)
    score_stepped, severe = detector.analyze_banding(stepped_rgb)
    assert score_stepped >= 0.0


def test_qa_pipeline_orchestration(memory_db):
    pipeline = ImageQAPipeline(memory_db)

    # Valid procedural-like frame
    x = np.linspace(30, 220, 128, dtype=np.uint8)
    frame = np.tile(x, (128, 1))
    rgb_frame = np.stack([frame, np.flip(frame), frame], axis=-1)

    report = pipeline.evaluate_image(rgb_frame, expected_width=128, expected_height=128)
    assert report.verdict in ("passed", "flagged")
    assert report.is_acceptable

    # Dimension mismatch should reject
    bad_dim_report = pipeline.evaluate_image(rgb_frame, expected_width=256, expected_height=256)
    assert bad_dim_report.verdict == "rejected"
    assert not bad_dim_report.is_acceptable
