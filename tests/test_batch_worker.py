"""Test suite validating asynchronous batch rendering worker and atomic file exports."""

import sqlite3
import pytest
from pathlib import Path

from core.acceleration.fallback_manager import BackendOrchestrator
from core.acceleration.hardware_detector import HardwareProfile
from core.export.export_manager import ExportManager
from core.jobs.batch_worker import BatchRenderWorker
from infrastructure.db.migrations import apply_migrations


@pytest.fixture
def memory_db():
    conn = sqlite3.connect(":memory:")
    apply_migrations(conn)
    return conn


@pytest.fixture
def orchestrator():
    return BackendOrchestrator()


def test_batch_worker_execution(tmp_path, memory_db, orchestrator):
    """Verifies that BatchRenderWorker generates files, records them in SQLite, and writes thumbnails."""
    export_mgr = ExportManager(memory_db, output_root=tmp_path)

    worker = BatchRenderWorker(
        style_id="aurora_borealis",
        style_name="Aurora Waves",
        category="Ethereal",
        quantity=2,
        width=160,
        height=90,
        base_seed=12345,
        orchestrator=orchestrator,
        db_conn=memory_db,
        export_manager=export_mgr,
    )

    completed_items = []
    finished_counts = []

    worker.signals.item_completed.connect(lambda item: completed_items.append(item))
    worker.signals.batch_finished.connect(lambda done, total: finished_counts.append((done, total)))

    # Execute synchronously in test
    worker.run()

    assert len(completed_items) == 2
    assert len(finished_counts) == 1
    assert finished_counts[0] == (2, 2)

    # Check SQLite media_items
    cursor = memory_db.execute("SELECT id, filename, filepath, thumbnail_path, qa_status FROM media_items;")
    rows = cursor.fetchall()
    assert len(rows) == 2

    for row in rows:
        item_id, filename, filepath, thumb_path, qa_status = row
        assert Path(filepath).exists()
        assert Path(thumb_path).exists()
        assert qa_status in ("passed", "flagged")

    # Check job status in SQLite
    cursor = memory_db.execute("SELECT status, completed_count FROM generation_jobs WHERE id = ?;", (worker.job_id,))
    job_row = cursor.fetchone()
    assert job_row is not None
    assert job_row[0] == "completed"
    assert job_row[1] == 2


def test_batch_worker_cooperative_cancellation(tmp_path, memory_db, orchestrator):
    """Ensures setting cancellation token halts the batch loop early."""
    export_mgr = ExportManager(memory_db, output_root=tmp_path)

    worker = BatchRenderWorker(
        style_id="mesh_gradient",
        style_name="Fluid Mesh",
        category="Gradient",
        quantity=10,
        width=160,
        height=90,
        base_seed=54321,
        orchestrator=orchestrator,
        db_conn=memory_db,
        export_manager=export_mgr,
    )

    # Cancel immediately
    worker.cancel()
    worker.run()

    # Zero items should be produced because it cancelled before item 0
    cursor = memory_db.execute("SELECT status, completed_count FROM generation_jobs WHERE id = ?;", (worker.job_id,))
    job_row = cursor.fetchone()
    assert job_row is not None
    assert job_row[0] == "cancelled"
    assert job_row[1] == 0
