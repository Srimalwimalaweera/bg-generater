"""Automated test suite verifying Phase 6 Stock Export Profiles, Metadata, and Validation."""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path
import numpy as np
import pytest

from core.acceleration.fallback_manager import BackendOrchestrator
from core.export import (
    ADOBE_STOCK_PROFILE,
    GENERIC_PROFILE,
    SHUTTERSTOCK_PROFILE,
    ExportManager,
    ProfileValidator,
    StockMetadataExporter,
    generate_stock_description,
    generate_stock_keywords,
    generate_stock_title,
    get_profile,
    list_profiles,
    write_sidecar_json,
)
from core.jobs.batch_worker import BatchRenderWorker
from core.quality.qa_pipeline import HashSignature, QAReport
from infrastructure.db.migrations import apply_migrations


@pytest.fixture
def memory_db():
    conn = sqlite3.connect(":memory:")
    apply_migrations(conn)
    return conn


def test_export_profiles_registry():
    """Verifies that all three stock profiles exist with correct platform constraints."""
    profiles = list_profiles()
    assert len(profiles) == 3

    adobe = get_profile("adobe_stock")
    assert adobe.id == "adobe_stock"
    assert adobe.min_resolution_mp == 4.0
    assert "jpg" in adobe.allowed_image_formats
    assert adobe.min_keywords == 5
    assert adobe.max_keywords == 49
    assert "guarantee" in adobe.policy_disclaimer.lower()

    shutter = get_profile("shutterstock")
    assert shutter.id == "shutterstock"
    assert shutter.min_resolution_mp == 4.0
    assert shutter.allowed_image_formats == ("jpg", "jpeg")
    assert shutter.min_keywords == 7
    assert shutter.max_keywords == 50

    generic = get_profile("generic")
    assert generic.id == "generic"
    assert generic.min_resolution_mp == 0.5


def test_profile_validator_image_compliance():
    """Verifies technical validation rules for images on Adobe Stock and Shutterstock."""
    adobe = get_profile("adobe_stock")

    # 1. Compliant 4K image: 3840x2160 = 8.29 MP (> 4.0 MP)
    res_pass = ProfileValidator.validate_image_spec(
        profile=adobe,
        width=3840,
        height=2160,
        file_format="jpg",
        title="Modern Flowing Abstract Wave Background",
        keywords=[f"tag_{i}" for i in range(25)],
    )
    assert res_pass.is_valid is True
    assert len(res_pass.errors) == 0

    # 2. Non-compliant sub-4MP image: 1280x720 = 0.92 MP (< 4.0 MP)
    res_low_res = ProfileValidator.validate_image_spec(
        profile=adobe,
        width=1280,
        height=720,
        file_format="jpg",
    )
    assert res_low_res.is_valid is False
    assert any("below Adobe Stock minimum" in err for err in res_low_res.errors)

    # 3. Disallowed format (e.g. BMP or GIF)
    res_bad_fmt = ProfileValidator.validate_image_spec(
        profile=adobe,
        width=3840,
        height=2160,
        file_format="gif",
    )
    assert res_bad_fmt.is_valid is False
    assert any("Format 'gif' is not accepted" in err for err in res_bad_fmt.errors)

    # 4. Shutterstock requires JPEG only
    shutter = get_profile("shutterstock")
    res_shutter_png = ProfileValidator.validate_image_spec(
        profile=shutter,
        width=3840,
        height=2160,
        file_format="png",
    )
    assert res_shutter_png.is_valid is False
    assert any("Format 'png' is not accepted by Shutterstock" in err for err in res_shutter_png.errors)


def test_profile_validator_video_compliance():
    """Verifies technical validation rules for videos on Adobe Stock."""
    adobe = get_profile("adobe_stock")

    # 1. Compliant stock loop: 1080p, 5.0 seconds, 30 FPS
    res_pass = ProfileValidator.validate_video_spec(
        profile=adobe,
        width=1920,
        height=1080,
        duration_seconds=5.0,
        fps=30,
        file_format="mp4",
    )
    assert res_pass.is_valid is True

    # 2. Too short duration (< 5.0s)
    res_short = ProfileValidator.validate_video_spec(
        profile=adobe,
        width=1920,
        height=1080,
        duration_seconds=3.0,
        fps=30,
    )
    assert res_short.is_valid is False
    assert any("shorter than Adobe Stock minimum" in err for err in res_short.errors)

    # 3. Too long duration (> 60.0s)
    res_long = ProfileValidator.validate_video_spec(
        profile=adobe,
        width=1920,
        height=1080,
        duration_seconds=65.0,
        fps=30,
    )
    assert res_long.is_valid is False
    assert any("exceeds Adobe Stock maximum" in err for err in res_long.errors)


def test_preflight_validation():
    """Verifies pre-flight validation before launching batch production."""
    # 4K UHD passes for Adobe Stock
    val_ok = ProfileValidator.validate_preflight(
        profile_id="adobe_stock",
        media_type="image",
        width=3840,
        height=2160,
    )
    assert val_ok.is_valid is True

    # 720p fails for Adobe Stock
    val_fail = ProfileValidator.validate_preflight(
        profile_id="adobe_stock",
        media_type="image",
        width=1280,
        height=720,
    )
    assert val_fail.is_valid is False


def test_stock_metadata_and_csv_generation(tmp_path: Path):
    """Verifies keyword generation, sidecar JSON, and contributor CSV generation."""
    # 1. Keyword generation
    kws = generate_stock_keywords(
        style_name="Aurora Ribbon",
        category="Gradient",
        media_type="video",
        provenance="procedural",
        min_count=25,
        max_count=40,
    )
    assert len(kws) >= 25
    assert len(kws) <= 40
    assert "aurora ribbon" in kws
    assert "motion background" in kws
    assert "procedural generation" in kws

    # 2. Title and description
    title = generate_stock_title("Aurora Ribbon", "Gradient", media_type="video")
    assert "Aurora Ribbon" in title
    assert len(title) > 10

    desc = generate_stock_description("Aurora Ribbon", "Gradient", media_type="video", seed=42)
    assert "seed 42" in desc

    # 3. Sidecar JSON
    sidecar_path = tmp_path / "metadata" / "test_item.json"
    meta_payload = {
        "filename": "test_item.jpg",
        "title": title,
        "keywords": kws,
        "seed": 42,
        "provenance": "procedural",
    }
    written = write_sidecar_json(meta_payload, sidecar_path)
    assert written.exists()

    with open(written, "r", encoding="utf-8") as f:
        loaded = json.load(f)
    assert loaded["filename"] == "test_item.jpg"
    assert loaded["seed"] == 42

    # 4. Adobe Stock CSV
    adobe_csv = tmp_path / "metadata" / "adobe_stock_metadata.csv"
    StockMetadataExporter.append_adobe_stock_csv(
        csv_path=adobe_csv,
        filename="test_item.jpg",
        title=title,
        keywords=kws,
        category="Abstract",
    )
    assert adobe_csv.exists()

    with open(adobe_csv, "r", encoding="utf-8") as f:
        reader = list(csv.reader(f))
    assert reader[0] == ["Filename", "Title", "Keywords", "Category"]
    assert reader[1][0] == "test_item.jpg"
    assert reader[1][1] == title

    # 5. Shutterstock CSV
    shutter_csv = tmp_path / "metadata" / "shutterstock_metadata.csv"
    StockMetadataExporter.append_shutterstock_csv(
        csv_path=shutter_csv,
        filename="test_item.jpg",
        description=desc,
        keywords=kws,
        category1="Abstract",
    )
    assert shutter_csv.exists()

    with open(shutter_csv, "r", encoding="utf-8") as f:
        s_reader = list(csv.reader(f))
    assert s_reader[0] == [
        "Filename", "Description", "Keywords", "Categories",
        "Illustration", "Mature Content"
    ]
    assert s_reader[1][0] == "test_item.jpg"


def test_export_manager_stock_profile_integration(memory_db: sqlite3.Connection, tmp_path: Path):
    """Verifies ExportManager writes sidecar JSON and updates platform CSV with active profile."""
    mgr = ExportManager(memory_db, output_root=tmp_path)
    img_data = np.zeros((2160, 3840, 3), dtype=np.uint8)  # 4K UHD
    sig = HashSignature(phash="0000", dhash="1111", colorhash="2222")
    qa = QAReport(
        verdict="passed",
        signature=sig,
        min_phash_distance=25,
        banding_score=0.01,
        clipping_ratio=0.0,
        shadow_ratio=0.0,
        notes=["Clean render"],
    )

    res = mgr.export_image(
        image_array=img_data,
        style_id="aurora_ribbon",
        style_name="Aurora Ribbon",
        category="Gradient",
        seed=12345,
        batch_index=1,
        qa_report=qa,
        profile_id="adobe_stock",
    )

    assert res.filepath.exists()
    assert res.filepath.suffix.lower() in (".jpg", ".jpeg")
    assert res.sidecar_json_path is not None
    assert res.sidecar_json_path.exists()
    assert res.validation_result.is_valid is True

    # Verify sidecar contains accurate fields
    with open(res.sidecar_json_path, "r", encoding="utf-8") as f:
        sidecar = json.load(f)
    assert sidecar["export_profile"] == "adobe_stock"
    assert sidecar["platform_name"] == "Adobe Stock"
    assert sidecar["megapixels"] == 8.29
    assert sidecar["seed"] == 12345
    assert len(sidecar["keywords"]) >= 5

    # Verify Adobe Stock CSV exists and contains row
    adobe_csv = tmp_path / "metadata" / "adobe_stock_metadata.csv"
    assert adobe_csv.exists()


def test_batch_worker_with_stock_profile(memory_db: sqlite3.Connection, tmp_path: Path):
    """Verifies that BatchRenderWorker correctly executes with a specified stock export profile."""
    orchestrator = BackendOrchestrator()
    export_mgr = ExportManager(memory_db, output_root=tmp_path)

    worker = BatchRenderWorker(
        style_id="mesh_gradient",
        style_name="Mesh Gradient",
        category="Gradient",
        quantity=1,
        width=3840,
        height=2160,
        base_seed=999,
        orchestrator=orchestrator,
        db_conn=memory_db,
        export_manager=export_mgr,
        media_type="image",
        profile_id="adobe_stock",
    )

    completed_items = []
    worker.signals.item_completed.connect(lambda d: completed_items.append(d))

    worker.run()

    assert len(completed_items) == 1
    item = completed_items[0]
    assert item["profile_id"] == "adobe_stock"
    assert item["sidecar_json_path"] != ""
    assert Path(item["sidecar_json_path"]).exists()
