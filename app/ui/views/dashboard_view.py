"""Dashboard view presenting live counts, hardware status, and quick generation."""

from __future__ import annotations

import sqlite3
from typing import Optional
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.acceleration.fallback_manager import BackendOrchestrator
from infrastructure.db.repositories import StyleRepository


class DashboardView(QWidget):
    """Home view summarizing application state and quick actions."""

    navigate_to = Signal(str)  # Emits destination view name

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

        self._setup_ui()
        self.refresh_metrics()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(20)

        # Welcome Banner Card
        banner = QFrame(self)
        banner.setProperty("class", "elevatedCard")
        banner_layout = QHBoxLayout(banner)
        banner_layout.setContentsMargins(24, 20, 24, 20)

        banner_text = QVBoxLayout()
        title = QLabel("Background Studio", self)
        title.setStyleSheet("font-size: 24px; font-weight: 700; color: #F3F6FF;")
        subtitle = QLabel(
            "Local, hardware-aware procedural generator for abstract stock backgrounds & seamless motion loops.",
            self,
        )
        subtitle.setStyleSheet("color: #9BAEC9; font-size: 13px;")
        banner_text.addWidget(title)
        banner_text.addWidget(subtitle)
        banner_layout.addLayout(banner_text, stretch=1)

        start_btn = QPushButton("Quick Generate", self)
        start_btn.setProperty("class", "primaryBtn")
        start_btn.setFixedSize(160, 42)
        start_btn.clicked.connect(lambda: self.navigate_to.emit("quick_generate"))
        banner_layout.addWidget(start_btn)

        layout.addWidget(banner)

        # Metric Stats Row
        stats_grid = QGridLayout()
        stats_grid.setSpacing(16)

        # Stat 1: All Styles
        self.stat_all_card, self.stat_all_val = self._create_stat_card("All Styles Catalog", "0", "#3678FF")
        stats_grid.addWidget(self.stat_all_card, 0, 0)

        # Stat 2: Video Motion Styles
        self.stat_video_card, self.stat_video_val = self._create_stat_card("Video Motion Styles", "0", "#7057FF")
        stats_grid.addWidget(self.stat_video_card, 0, 1)

        # Stat 3: Image Styles
        self.stat_image_card, self.stat_image_val = self._create_stat_card("Image Styles", "0", "#38D9FF")
        stats_grid.addWidget(self.stat_image_card, 0, 2)

        # Stat 4: Hardware Engine Mode
        active_backend = self._orchestrator.get_active_backend().get_capabilities().display_name
        self.stat_hw_card, self.stat_hw_val = self._create_stat_card("Hardware Engine", "Auto (CPU)", "#28C99A")
        stats_grid.addWidget(self.stat_hw_card, 0, 3)

        layout.addLayout(stats_grid)

        # Hardware & System Info Card
        sys_card = QFrame(self)
        sys_card.setProperty("class", "elevatedCard")
        sys_layout = QVBoxLayout(sys_card)
        sys_layout.setContentsMargins(20, 20, 20, 20)
        sys_layout.setSpacing(12)

        sys_title = QLabel("System Hardware Diagnostics", self)
        sys_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #38D9FF;")
        sys_layout.addWidget(sys_title)

        hw_prof = self._orchestrator.hardware_profile
        primary_gpu = hw_prof.primary_gpu
        gpu_name = primary_gpu.name if primary_gpu else "Integrated / No Dedicated GPU"

        sys_grid = QGridLayout()
        sys_grid.setSpacing(10)
        sys_grid.addWidget(QLabel("<b>Host OS:</b>"), 0, 0)
        sys_grid.addWidget(QLabel(f"{hw_prof.os_name} ({hw_prof.os_version})"), 0, 1)

        sys_grid.addWidget(QLabel("<b>Detected CPU:</b>"), 1, 0)
        sys_grid.addWidget(QLabel(f"{hw_prof.cpu_name} ({hw_prof.cpu_cores_logical} Logical Cores)"), 1, 1)

        sys_grid.addWidget(QLabel("<b>Detected GPU:</b>"), 2, 0)
        sys_grid.addWidget(QLabel(gpu_name), 2, 1)

        sys_grid.addWidget(QLabel("<b>FFmpeg Pipeline:</b>"), 3, 0)
        ffmpeg_status = f"Ready ({hw_prof.ffmpeg_path})" if hw_prof.ffmpeg_path else "Not found in default PATH"
        sys_grid.addWidget(QLabel(ffmpeg_status), 3, 1)

        sys_layout.addLayout(sys_grid)
        layout.addWidget(sys_card)

        layout.addStretch()

    def _create_stat_card(self, title: str, value: str, accent_color: str) -> tuple[QFrame, QLabel]:
        card = QFrame(self)
        card.setProperty("class", "elevatedCard")
        l = QVBoxLayout(card)
        l.setContentsMargins(18, 16, 18, 16)
        l.setSpacing(6)

        t_lbl = QLabel(title, card)
        t_lbl.setStyleSheet("color: #9BAEC9; font-size: 12px; font-weight: 500;")
        l.addWidget(t_lbl)

        v_lbl = QLabel(value, card)
        v_lbl.setStyleSheet(f"color: {accent_color}; font-size: 26px; font-weight: 700;")
        l.addWidget(v_lbl)

        return card, v_lbl

    def refresh_metrics(self) -> None:
        """Queries live catalog counts and hardware status."""
        counts = self._repo.get_counts()
        self.stat_all_val.setText(str(counts["all"]))
        self.stat_video_val.setText(str(counts["video"]))
        self.stat_image_val.setText(str(counts["image"]))

        active = self._orchestrator.get_active_backend().get_capabilities()
        self.stat_hw_val.setText("GPU" if active.is_gpu else "CPU Vectorized")
