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
from core.motion.motion_engine import MotionTimeline
from core.quality.duplicate_detector import HashSignature
from core.quality.loop_qa import LoopQAChecker
from core.quality.qa_pipeline import ImageQAPipeline
from infrastructure.ffmpeg.streaming_pipe import FFmpegStreamer, VideoEncodingConfig

logger = logging.getLogger(__name__)


class BatchWorkerSignals(QObject):
    progress = Signal(int, int)                 # (current, total items)
    frame_progress = Signal(int, int, int)      # (item_index, current_frame, total_frames)
    item_completed = Signal(dict)              # metadata dict of finished item
    item_rejected = Signal(str)                # reason for rejection
    batch_finished = Signal(int, int)          # (successful_count, total_count)
    failed = Signal(str)                       # fatal error string


class BatchRenderWorker(QRunnable):
    """Background worker generating a batch of procedural images or videos outside the UI thread."""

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
        media_type: str = "image",  # 'image', 'video', or 'both'
        duration_seconds: float = 5.0,
        fps: int = 30,
        video_codec: str = "auto",
        profile_id: str = "generic",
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
        self.loop_qa = LoopQAChecker()
        self.media_type = media_type
        self.duration_seconds = duration_seconds
        self.fps = fps
        self.video_codec = video_codec
        self.profile_id = profile_id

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
        logger.info(
            f"Starting batch job {self.job_id} for style {self.style_id} "
            f"(media: {self.media_type}, qty: {self.quantity})"
        )

        out_dir = str(self.export_manager.videos_dir if self.media_type == "video" else self.export_manager.images_dir)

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
                    f"Batch {self.style_name} ({self.quantity} {self.media_type}s)",
                    "running",
                    self.media_type,
                    self.quantity,
                    0,
                    out_dir,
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
            if self._is_cancelled:
                logger.info(f"Batch job {self.job_id} cancelled cooperatively.")
                self._update_job_status("cancelled", completed_count)
                self.signals.batch_finished.emit(completed_count, self.quantity)
                return

            while self._is_paused:
                if self._is_cancelled:
                    self._update_job_status("cancelled", completed_count)
                    return
                time.sleep(0.2)

            item_seed = (self.base_seed + idx * 104729) % 2147483647

            try:
                if self.media_type in ("image", "both"):
                    self._render_image_item(generator, item_seed, idx, batch_signatures)
                    completed_count += 1
                    self.signals.progress.emit(completed_count, self.quantity)

                if self.media_type in ("video", "both"):
                    self._render_video_item(generator, item_seed, idx, batch_signatures)
                    if self.media_type == "video":
                        completed_count += 1
                        self.signals.progress.emit(completed_count, self.quantity)

            except Exception as e:
                logger.error(f"Error rendering item {idx + 1}: {e}")
                self.signals.item_rejected.emit(f"Render failure: {e}")

        self._update_job_status("completed", completed_count)
        self.signals.batch_finished.emit(completed_count, self.quantity)

    def _render_image_item(
        self,
        generator,
        seed: int,
        idx: int,
        batch_signatures: List[HashSignature],
    ) -> None:
        ctx = RenderContext(
            width=self.width,
            height=self.height,
            seed=seed,
            time_t=0.0,
            is_cancelled=lambda: self._is_cancelled,
        )
        frame = self.orchestrator.render_frame_with_fallback(ctx, generator.generate)

        qa_report = self.qa_pipeline.evaluate_image(
            image_array=frame,
            expected_width=self.width,
            expected_height=self.height,
            current_batch_signatures=batch_signatures,
        )

        if qa_report.verdict == "rejected":
            reason = f"Image {idx + 1} rejected: " + "; ".join(qa_report.notes)
            self.signals.item_rejected.emit(reason)
            return

        batch_signatures.append(qa_report.signature)

        active_backend_name = self.orchestrator.get_active_backend().get_capabilities().display_name
        exported = self.export_manager.export_image(
            image_array=frame,
            style_id=self.style_id,
            style_name=self.style_name,
            category=self.category,
            seed=seed,
            batch_index=idx + 1,
            qa_report=qa_report,
            backend_name=active_backend_name,
            profile_id=self.profile_id,
        )

        self.signals.item_completed.emit({
            "id": exported.item_id,
            "media_type": "image",
            "filepath": str(exported.filepath),
            "thumbnail_path": str(exported.thumbnail_path),
            "sidecar_json_path": str(exported.sidecar_json_path) if exported.sidecar_json_path else "",
            "profile_id": exported.profile_id,
            "seed": seed,
            "verdict": qa_report.verdict,
        })

    def _render_video_item(
        self,
        generator,
        seed: int,
        idx: int,
        batch_signatures: List[HashSignature],
    ) -> None:
        timeline = MotionTimeline(fps=self.fps, duration_seconds=self.duration_seconds)
        target_path, item_id = self.export_manager.get_video_target_path(
            self.style_id, seed, self.width, self.height, idx + 1
        )

        enc_config = VideoEncodingConfig(
            width=self.width,
            height=self.height,
            fps=self.fps,
            duration_seconds=self.duration_seconds,
            output_path=target_path,
            encoder_codec=self.video_codec,
        )
        streamer = FFmpegStreamer(enc_config)
        streamer.start()

        first_frame: Optional[np.ndarray] = None
        total_frames = timeline.total_frames

        try:
            for f_idx, t in timeline.iter_timeline():
                if self._is_cancelled:
                    streamer.cancel()
                    return

                ctx = RenderContext(
                    width=self.width,
                    height=self.height,
                    seed=seed,
                    time_t=t,
                    is_cancelled=lambda: self._is_cancelled,
                )
                frame = self.orchestrator.render_frame_with_fallback(ctx, generator.generate)
                if first_frame is None:
                    first_frame = frame

                streamer.write_frame(frame)
                self.signals.frame_progress.emit(idx + 1, f_idx + 1, total_frames)

            final_video_path = streamer.finish()

            # Run QA check on first frame
            qa_report = self.qa_pipeline.evaluate_image(
                image_array=first_frame,
                expected_width=self.width,
                expected_height=self.height,
                current_batch_signatures=batch_signatures,
            )

            active_backend_name = self.orchestrator.get_active_backend().get_capabilities().display_name
            exported = self.export_manager.export_video(
                video_path=final_video_path,
                item_id=item_id,
                first_frame=first_frame,
                style_id=self.style_id,
                style_name=self.style_name,
                category=self.category,
                seed=seed,
                width=self.width,
                height=self.height,
                fps=self.fps,
                duration=self.duration_seconds,
                qa_report=qa_report,
                backend_name=active_backend_name,
                profile_id=self.profile_id,
            )

            self.signals.item_completed.emit({
                "id": exported.item_id,
                "media_type": "video",
                "filepath": str(exported.filepath),
                "thumbnail_path": str(exported.thumbnail_path),
                "sidecar_json_path": str(exported.sidecar_json_path) if exported.sidecar_json_path else "",
                "profile_id": exported.profile_id,
                "seed": seed,
                "fps": self.fps,
                "duration": self.duration_seconds,
                "verdict": qa_report.verdict,
            })

        except Exception as e:
            streamer.cancel()
            raise e

    def _update_job_status(self, status: str, completed: int) -> None:
        sql = """
        UPDATE generation_jobs
        SET status = ?, completed_count = ?, completed_at = CURRENT_TIMESTAMP
        WHERE id = ?;
        """
        with self._db_conn:
            self._db_conn.execute(sql, (status, completed, self.job_id))
