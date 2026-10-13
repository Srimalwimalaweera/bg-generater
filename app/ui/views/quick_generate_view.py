"""Quick Generate view with 1-click batch workflow and live preview rendering."""

import os
import random
import re
import sqlite3
from typing import Optional
import numpy as np
from PySide6.QtCore import QObject, QRunnable, QSize, Qt, QThread, QThreadPool, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from core.acceleration.backend_contract import RenderContext
from core.acceleration.fallback_manager import BackendOrchestrator
from core.generation.preview_generators import GENERATOR_REGISTRY, generate_mesh_gradient
from core.generation.registry import generator_catalog
from core.jobs.batch_worker import BatchRenderWorker
from infrastructure.db.repositories import StyleRepository


class PreviewWorkerSignals(QObject):
    finished = Signal(object)  # QPixmap
    failed = Signal(str)


class PreviewRenderWorker(QRunnable):
    """Worker runnable executing procedural preview outside the UI thread."""

    def __init__(
        self,
        style_id: str,
        width: int,
        height: int,
        seed: int,
        time_t: float,
        orchestrator: BackendOrchestrator,
    ):
        super().__init__()
        self.style_id = style_id
        self.width = width
        self.height = height
        self.seed = seed
        self.time_t = time_t
        self.orchestrator = orchestrator
        self.signals = PreviewWorkerSignals()

    def run(self) -> None:
        try:
            # Check generator_catalog first, fallback to preview registry
            generator = generator_catalog.get(self.style_id)
            if generator:
                gen_func = generator.generate
            else:
                gen_func = GENERATOR_REGISTRY.get(self.style_id, generate_mesh_gradient)

            ctx = RenderContext(
                width=self.width,
                height=self.height,
                seed=self.seed,
                time_t=self.time_t,
            )
            frame = self.orchestrator.render_frame_with_fallback(ctx, gen_func)
            h, w, ch = frame.shape
            qimg = QImage(frame.data, w, h, ch * w, QImage.Format_RGB888)
            pix = QPixmap.fromImage(qimg)
            self.signals.finished.emit(pix)
        except Exception as e:
            self.signals.failed.emit(str(e))


class QuickGenerateView(QWidget):
    """View providing the one-click batch generation experience."""

    item_saved = Signal(dict)

    def __init__(
        self,
        db_conn: sqlite3.Connection,
        orchestrator: BackendOrchestrator,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._db_conn = db_conn
        self._repo = StyleRepository(db_conn)
        self._orchestrator = orchestrator
        self._thread_pool = QThreadPool.globalInstance()
        self._active_worker: Optional[BatchRenderWorker] = None

        self._setup_ui()
        self._populate_styles()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        # Title
        title_box = QVBoxLayout()
        view_title = QLabel("Quick Generate", self)
        view_title.setStyleSheet("font-size: 22px; font-weight: 700; color: #F3F6FF;")
        view_subtitle = QLabel(
            "One-click batch production with persistent defaults and non-blocking background workers.", self
        )
        view_subtitle.setStyleSheet("color: #9BAEC9; font-size: 13px;")
        title_box.addWidget(view_title)
        title_box.addWidget(view_subtitle)
        layout.addLayout(title_box)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(24)

        # LEFT COLUMN: Configuration Form Card
        cfg_card = QFrame(self)
        cfg_card.setProperty("class", "elevatedCard")
        cfg_card.setFixedWidth(440)
        cfg_layout = QVBoxLayout(cfg_card)
        cfg_layout.setContentsMargins(20, 20, 20, 20)
        cfg_layout.setSpacing(14)

        form = QFormLayout()
        form.setSpacing(12)

        # Media Type
        media_row = QHBoxLayout()
        self.rb_images = QRadioButton("Images Only", self)
        self.rb_images.setChecked(True)
        self.rb_videos = QRadioButton("Videos Only", self)
        self.rb_both = QRadioButton("Both", self)
        media_row.addWidget(self.rb_images)
        media_row.addWidget(self.rb_videos)
        media_row.addWidget(self.rb_both)
        form.addRow("Media Type:", media_row)

        # Style Dropdown
        self.style_combo = QComboBox(self)
        self.style_combo.currentIndexChanged.connect(self._render_preview)
        form.addRow("Style:", self.style_combo)

        # Quantity
        self.quantity_spin = QSpinBox(self)
        self.quantity_spin.setRange(1, 1000)
        self.quantity_spin.setValue(5)
        form.addRow("Batch Quantity:", self.quantity_spin)

        # Export Profile
        self.profile_combo = QComboBox(self)
        self.profile_combo.addItem("Generic Creative Studio (Lossless PNG / MP4)", "generic")
        self.profile_combo.addItem("Adobe Stock (4K UHD / sRGB / CSV Metadata)", "adobe_stock")
        self.profile_combo.addItem("Shutterstock (4K UHD / JPEG / CSV Metadata)", "shutterstock")
        self.profile_combo.currentIndexChanged.connect(self._on_profile_changed)
        form.addRow("Export Profile:", self.profile_combo)

        # Resolution Preset
        self.res_combo = QComboBox(self)
        self.res_combo.addItems([
            "1920x1080 (Full HD 16:9)",
            "3840x2160 (4K UHD 16:9)",
            "2048x2048 (Square 1:1)",
            "1080x1920 (Vertical 9:16)",
        ])
        form.addRow("Resolution:", self.res_combo)

        # Duration & Framerate for Video Modes
        self.duration_combo = QComboBox(self)
        self.duration_combo.addItems([
            "5.0s (Standard Stock Loop)",
            "10.0s (Extended Ambient Loop)",
            "3.0s (Short Motion Loop)",
        ])
        form.addRow("Loop Duration:", self.duration_combo)

        self.fps_combo = QComboBox(self)
        self.fps_combo.addItems([
            "30 FPS (Standard 60Hz Display)",
            "60 FPS (Ultra Smooth Motion)",
            "24 FPS (Cinematic Framerate)",
        ])
        form.addRow("Framerate:", self.fps_combo)

        # Seed Input
        seed_row = QHBoxLayout()
        self.seed_input = QSpinBox(self)
        self.seed_input.setRange(1, 99999999)
        self.seed_input.setValue(42891)
        self.seed_input.valueChanged.connect(self._render_preview)

        random_btn = QPushButton("🎲 Random", self)
        random_btn.setProperty("class", "secondaryBtn")
        random_btn.clicked.connect(self._randomize_seed)

        seed_row.addWidget(self.seed_input)
        seed_row.addWidget(random_btn)
        form.addRow("Seed:", seed_row)

        cfg_layout.addLayout(form)

        # Action Buttons
        btn_layout = QHBoxLayout()
        self.start_btn = QPushButton("🚀 Start Batch Production", self)
        self.start_btn.setProperty("class", "primaryBtn")
        self.start_btn.setFixedHeight(40)
        self.start_btn.clicked.connect(self._start_batch)

        self.cancel_btn = QPushButton("🛑 Cancel Batch", self)
        self.cancel_btn.setProperty("class", "dangerBtn")
        self.cancel_btn.setFixedHeight(40)
        self.cancel_btn.setVisible(False)
        self.cancel_btn.clicked.connect(self._cancel_batch)

        btn_layout.addWidget(self.start_btn)
        btn_layout.addWidget(self.cancel_btn)
        cfg_layout.addLayout(btn_layout)

        # Progress bar
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        cfg_layout.addWidget(self.progress_bar)

        self.batch_stats_label = QLabel("", self)
        self.batch_stats_label.setStyleSheet("color: #38D9FF; font-size: 12px; font-weight: 600;")
        self.batch_stats_label.setVisible(False)
        cfg_layout.addWidget(self.batch_stats_label)

        content_layout.addWidget(cfg_card)

        # RIGHT COLUMN: Live Procedural Preview Canvas
        prev_card = QFrame(self)
        prev_card.setProperty("class", "elevatedCard")
        prev_layout = QVBoxLayout(prev_card)
        prev_layout.setContentsMargins(20, 20, 20, 20)
        prev_layout.setSpacing(12)

        prev_title_row = QHBoxLayout()
        prev_title = QLabel("Live Procedural Canvas Preview", self)
        prev_title.setStyleSheet("font-size: 15px; font-weight: 700; color: #38D9FF;")
        prev_title_row.addWidget(prev_title)
        prev_title_row.addStretch()

        refresh_prev_btn = QPushButton("🔄 Refresh Preview", self)
        refresh_prev_btn.setProperty("class", "secondaryBtn")
        refresh_prev_btn.clicked.connect(self._render_preview)
        prev_title_row.addWidget(refresh_prev_btn)
        prev_layout.addLayout(prev_title_row)

        self.canvas_label = QLabel(self)
        self.canvas_label.setMinimumSize(480, 270)
        self.canvas_label.setStyleSheet("background-color: #0C162B; border-radius: 10px; border: 1px solid #263956;")
        self.canvas_label.setAlignment(Qt.AlignCenter)
        prev_layout.addWidget(self.canvas_label, stretch=1)

        self.status_label = QLabel("Ready to generate.", self)
        self.status_label.setStyleSheet("color: #9BAEC9; font-size: 12px;")
        prev_layout.addWidget(self.status_label)

        content_layout.addWidget(prev_card, stretch=1)
        layout.addLayout(content_layout)

    def _populate_styles(self) -> None:
        styles = self._repo.list_styles()
        self.style_combo.clear()
        for s in styles:
            self.style_combo.addItem(f"{s['name']} ({s['category']})", s["id"])
        self._render_preview()

    def _randomize_seed(self) -> None:
        new_seed = random.randint(10000, 999999)
        self.seed_input.setValue(new_seed)

    def select_style_by_id(self, style_id: str) -> None:
        """Selects a specific style by id in the dropdown."""
        idx = self.style_combo.findData(style_id)
        if idx >= 0:
            self.style_combo.setCurrentIndex(idx)

    def set_seed_and_style(self, style_id: str, seed: int) -> None:
        """Sets both style and seed for deterministic re-rendering."""
        self.select_style_by_id(style_id)
        self.seed_input.setValue(seed)
        self._render_preview()

    def _parse_resolution(self) -> tuple[int, int]:
        txt = self.res_combo.currentText()
        match = re.match(r"(\d+)x(\d+)", txt)
        if match:
            return int(match.group(1)), int(match.group(2))
        return 1920, 1080

    def _render_preview(self) -> None:
        style_id = self.style_combo.currentData()
        if not style_id:
            return

        self.status_label.setText("Rendering non-blocking preview outside UI thread...")
        seed = self.seed_input.value()

        worker = PreviewRenderWorker(
            style_id=str(style_id),
            width=540,
            height=300,
            seed=seed,
            time_t=0.0,
            orchestrator=self._orchestrator,
        )
        worker.signals.finished.connect(self._on_preview_ready)
        worker.signals.failed.connect(self._on_preview_failed)
        self._thread_pool.start(worker)

    def _on_preview_ready(self, pixmap: QPixmap) -> None:
        self.canvas_label.setPixmap(pixmap.scaled(self.canvas_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        active_engine = self._orchestrator.get_active_backend().get_capabilities().display_name
        self.status_label.setText(f"Preview updated with seed {self.seed_input.value()} via {active_engine}.")

    def _on_preview_failed(self, error: str) -> None:
        self.status_label.setText(f"Preview render error: {error}")

    def _on_profile_changed(self) -> None:
        prof_id = self.profile_combo.currentData()
        if prof_id in ("adobe_stock", "shutterstock"):
            idx_4k = self.res_combo.findText("3840x2160 (4K UHD 16:9)")
            if idx_4k >= 0:
                self.res_combo.setCurrentIndex(idx_4k)
            self.status_label.setText(
                f"Selected {self.profile_combo.currentText()}. Auto-switched to 4K UHD (min 4MP requirement)."
            )
        else:
            self.status_label.setText("Selected Generic Studio Profile. Custom resolutions enabled.")

    def _start_batch(self) -> None:
        style_id = str(self.style_combo.currentData())
        if not style_id:
            return

        # Fetch style details
        style_data = self._repo.get_style(style_id)
        style_name = style_data["name"] if style_data else style_id
        category = style_data["category"] if style_data else "Abstract"

        qty = self.quantity_spin.value()
        width, height = self._parse_resolution()
        base_seed = self.seed_input.value()
        profile_id = str(self.profile_combo.currentData() or "generic")

        # Parse media type
        if self.rb_videos.isChecked():
            media_type = "video"
        elif self.rb_both.isChecked():
            media_type = "both"
        else:
            media_type = "image"

        # Parse duration & FPS
        dur_match = re.search(r"(\d+(?:\.\d+)?)s", self.duration_combo.currentText())
        duration = float(dur_match.group(1)) if dur_match else 5.0

        fps_match = re.search(r"(\d+)\s*FPS", self.fps_combo.currentText())
        fps = int(fps_match.group(1)) if fps_match else 30

        # UI state transition
        self.start_btn.setEnabled(False)
        self.cancel_btn.setVisible(True)
        self.cancel_btn.setEnabled(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, qty)
        self.progress_bar.setValue(0)
        self.batch_stats_label.setVisible(True)
        self.batch_stats_label.setText(f"Starting batch of {qty} {media_type}(s) ({width}x{height}) [{profile_id}]...")
        self.status_label.setText("Executing batch generation with streaming FFmpeg pipe & QA gates...")

        worker = BatchRenderWorker(
            style_id=style_id,
            style_name=style_name,
            category=category,
            quantity=qty,
            width=width,
            height=height,
            base_seed=base_seed,
            orchestrator=self._orchestrator,
            db_conn=self._db_conn,
            media_type=media_type,
            duration_seconds=duration,
            fps=fps,
            profile_id=profile_id,
        )
        self._active_worker = worker

        worker.signals.progress.connect(self._on_batch_progress)
        worker.signals.frame_progress.connect(self._on_frame_progress)
        worker.signals.item_completed.connect(self._on_batch_item_completed)
        worker.signals.item_rejected.connect(self._on_batch_item_rejected)
        worker.signals.batch_finished.connect(self._on_batch_finished)
        worker.signals.failed.connect(self._on_batch_failed)

        self._thread_pool.start(worker)

    def _cancel_batch(self) -> None:
        if self._active_worker:
            self._active_worker.cancel()
            self.cancel_btn.setEnabled(False)
            self.status_label.setText("Cancellation requested. Stopping cooperatively within 500ms...")

    def _on_frame_progress(self, item_idx: int, frame_idx: int, total_frames: int) -> None:
        pct = int(frame_idx / total_frames * 100) if total_frames else 0
        self.batch_stats_label.setText(
            f"Encoding Item {item_idx}: Frame {frame_idx}/{total_frames} ({pct}%)"
        )

    def _on_batch_progress(self, current: int, total: int) -> None:
        self.progress_bar.setValue(current)
        self.batch_stats_label.setText(f"Batch Progress: {current} of {total} completed")

    def _on_batch_item_completed(self, item_dict: dict) -> None:
        thumb_path = item_dict.get("thumbnail_path")
        if thumb_path and os.path.exists(thumb_path):
            pix = QPixmap(thumb_path)
            if not pix.isNull():
                self.canvas_label.setPixmap(pix.scaled(self.canvas_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

        verdict = item_dict.get("verdict", "passed").upper()
        self.status_label.setText(
            f"Saved: {item_dict.get('id')} (Seed: {item_dict.get('seed')}) | QA Status: {verdict}"
        )
        self.item_saved.emit(item_dict)

    def _on_batch_item_rejected(self, reason: str) -> None:
        self.status_label.setText(f"⚠️ QA Flag: {reason}")

    def _on_batch_finished(self, completed: int, total: int) -> None:
        self.start_btn.setEnabled(True)
        self.cancel_btn.setVisible(False)
        self._active_worker = None
        self.batch_stats_label.setText(f"Batch Finished: {completed} / {total} items produced.")
        self.status_label.setText(
            f"✅ Batch completed! {completed} assets cataloged into SQLite and saved to disk."
        )

    def _on_batch_failed(self, error: str) -> None:
        self.start_btn.setEnabled(True)
        self.cancel_btn.setVisible(False)
        self._active_worker = None
        self.status_label.setText(f"❌ Batch generation failed: {error}")

