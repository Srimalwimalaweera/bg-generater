"""Asynchronous batch generation worker with cooperative cancellation and progress signals."""

from __future__ import annotations

import logging
import sqlite3
import time
import uuid
from dataclasses import dataclass
from typing import Dict, List, Optional
import numpy as np
from PySide6.QtCore import QObject, QRunnable, Signal

from core.acceleration.backend_contract import RenderContext
from core.acceleration.fallback_manager import BackendOrchestrator
from core.export.export_manager import ExportManager
from core.generation.registry import generator_catalog
from core.quality.duplicate_detector import HashSignature
from core.quality.qa_pipeline import ImageQAPipeline

logger = logging.getLogger(__name__)


class BatchWorkerSignals(QObject):
    progress = Signal(int, int)                 # (current, total)
    item_completed = Signal(dict)              # metadata dict of finished item
    item_rejected = Signal(str)                # reason for rejection
    batch_finished = Signal(int, int)          # (successful_count, total_count)
    failed = Signal(str)                       # fatal error string


class BatchRenderWorker(QRunnable):
    """Background worker generating a batch of procedural images outside the UI thread."""

    def __init__(
        self,
        style_id: str,
        style_name: str,
        category: str,
        quantity: int,
        width: int,
        height: int,
        base_seed: int,
        orchestrator: BackendOrchestrator,
        db_conn: sqlite3.Connection,
        export_manager: Optional[ExportManager] = None,
    ):
        super().__init__()
        self.style_id = style_id
        self.style_name = style_name
        self.category = category
        self.quantity = quantity
        self.width = width
        self.height = height
        self.base_seed = base_seed
        self.orchestrator = orchestrator
        self._db_conn = db_conn
        self.export_manager = export_manager or ExportManager(db_conn)
        self.qa_pipeline = ImageQAPipeline(db_conn)

        self.signals = BatchWorkerSignals()
        self._is_cancelled: bool = False
        self._is_paused: bool = False
        self.job_id: str = str(uuid.uuid4())[:8]

    def cancel(self) -> None:
        """Sets the cooperative cancellation token."""
        self._is_cancelled = True

    def pause(self) -> None:
        self._is_paused = True

    def resume(self) -> None:
        self._is_paused = False

    def is_cancelled(self) -> bool:
        return self._is_cancelled

    def run(self) -> None:
        logger.info(f"Starting batch job {self.job_id} for style {self.style_id} (qty: {self.quantity})")

        # 1. Register job in SQLite
        sql_job = """
        INSERT INTO generation_jobs (
            id, name, status, media_type, target_quantity, completed_count, output_dir, render_backend
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        """
        with self._db_conn:
            self._db_conn.execute(
                sql_job,
                (
                    self.job_id,
                    f"Batch {self.style_name} ({self.quantity} items)",
                    "running",
                    "image",
                    self.quantity,
                    0,
                    str(self.export_manager.images_dir),
                    self.orchestrator.get_active_backend().get_capabilities().display_name,
                ),
            )

        generator = generator_catalog.get(self.style_id)
        if not generator:
            err = f"Generator for style '{self.style_id}' not found in registry."
            self.signals.failed.emit(err)
            return

        completed_count = 0
        batch_signatures: List[HashSignature] = []

        for idx in range(self.quantity):
            # Check cancellation token between items
            if self._is_cancelled:
                logger.info(f"Batch job {self.job_id} cancelled cooperatively.")
                self._update_job_status("cancelled", completed_count)
                self.signals.batch_finished.emit(completed_count, self.quantity)
                return

            # Handle pause
            while self._is_paused:
                if self._is_cancelled:
                    self._update_job_status("cancelled", completed_count)
                    return
                time.sleep(0.2)

            # Seed progression: deterministic 64-bit variation
            item_seed = (self.base_seed + idx * 104729) % 2147483647

            ctx = RenderContext(
                width=self.width,
                height=self.height,
                seed=item_seed,
                time_t=0.0,
                is_cancelled=lambda: self._is_cancelled,
            )

            try:
                # Execute render with automatic hardware fallback
                frame = self.orchestrator.render_frame_with_fallback(ctx, generator.generate)

                # Quality evaluation & duplicate check
                qa_report = self.qa_pipeline.evaluate_image(
                    image_array=frame,
                    expected_width=self.width,
                    expected_height=self.height,
                    current_batch_signatures=batch_signatures,
                )

                if qa_report.verdict == "rejected":
                    reason = f"Item {idx + 1} rejected: " + "; ".join(qa_report.notes)
                    self.signals.item_rejected.emit(reason)
                    continue

                # Add to batch cache to avoid visual twins inside the same batch
                batch_signatures.append(qa_report.signature)

                # Atomic export to disk & database
                active_backend_name = self.orchestrator.get_active_backend().get_capabilities().display_name
                exported = self.export_manager.export_image(
                    image_array=frame,
                    style_id=self.style_id,
                    style_name=self.style_name,
                    category=self.category,
                    seed=item_seed,
                    batch_index=idx + 1,
                    qa_report=qa_report,
                    backend_name=active_backend_name,
                )

                completed_count += 1
                self.signals.progress.emit(completed_count, self.quantity)
                self.signals.item_completed.emit({
                    "id": exported.item_id,
                    "filepath": str(exported.filepath),
                    "thumbnail_path": str(exported.thumbnail_path),
                    "seed": item_seed,
                    "verdict": qa_report.verdict,
                })

            except Exception as e:
                logger.error(f"Error rendering item {idx + 1}: {e}")
                self.signals.item_rejected.emit(f"Render failure: {e}")

        self._update_job_status("completed", completed_count)
        self.signals.batch_finished.emit(completed_count, self.quantity)

    def _update_job_status(self, status: str, completed: int) -> None:
        sql = """
        UPDATE generation_jobs
        SET status = ?, completed_count = ?, completed_at = CURRENT_TIMESTAMP
        WHERE id = ?;
        """
        with self._db_conn:
            self._db_conn.execute(sql, (status, completed, self.job_id))
