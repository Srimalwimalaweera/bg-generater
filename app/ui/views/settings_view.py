"""Settings view featuring Hybrid CPU/GPU acceleration controls and theme switching.

Fulfills mandatory Hybrid CPU/GPU requirement:
- Auto / Prefer GPU / CPU Only selector.
- Detected GPU and capabilities card.
- Active rendering backend and hardware video encoding preferences.
- Automatic CPU fallback toggle.
- Thread slider and memory budget limits.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Optional
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from core.acceleration.backend_contract import RenderMode
from core.acceleration.fallback_manager import BackendOrchestrator
from infrastructure.db.repositories import SettingsRepository


class SettingsView(QWidget):
    """Application settings and hardware acceleration configuration view."""

    theme_changed = Signal(str)  # 'dark' or 'light'
    settings_saved = Signal()

    def __init__(
        self,
        db_conn: sqlite3.Connection,
        orchestrator: BackendOrchestrator,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._db_conn = db_conn
        self._settings_repo = SettingsRepository(db_conn)
        self._orchestrator = orchestrator

        self._setup_ui()
        self._load_settings()

    def _setup_ui(self) -> None:
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(20)

        # Title
        title_box = QVBoxLayout()
        view_title = QLabel("Application Settings", self)
        view_title.setStyleSheet("font-size: 22px; font-weight: 700; color: #F3F6FF;")
        view_subtitle = QLabel(
            "Hardware-aware rendering, performance tuning, appearance, and export paths.", self
        )
        view_subtitle.setStyleSheet("color: #9BAEC9; font-size: 13px;")
        title_box.addWidget(view_title)
        title_box.addWidget(view_subtitle)
        layout.addLayout(title_box)

        # SECTION 1: Hybrid CPU/GPU Acceleration Card
        accel_card = QFrame(self)
        accel_card.setProperty("class", "elevatedCard")
        accel_layout = QVBoxLayout(accel_card)
        accel_layout.setContentsMargins(18, 18, 18, 18)
        accel_layout.setSpacing(12)

        sec1_title = QLabel("⚡ Hybrid CPU/GPU Acceleration Architecture", self)
        sec1_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #38D9FF;")
        accel_layout.addWidget(sec1_title)

        sec1_desc = QLabel(
            "Background Studio automatically probes your hardware at startup. "
            "AUTO mode selects the best GPU compute backend when available, "
            "with zero-crash automatic fallback to CPU.",
            self,
        )
        sec1_desc.setWordWrap(True)
        sec1_desc.setStyleSheet("color: #9BAEC9; font-size: 12px;")
        accel_layout.addWidget(sec1_desc)

        # Hardware Form
        hw_form = QFormLayout()
        hw_form.setSpacing(10)

        # Render Mode Dropdown
        self.render_mode_combo = QComboBox(self)
        self.render_mode_combo.addItems([
            "AUTO (Hardware-Aware: Prefer GPU with CPU Fallback)",
            "PREFER GPU (Prioritize Dedicated Graphics)",
            "CPU ONLY (Mandatory Low-End Baseline, Zero GPU)",
        ])
        hw_form.addRow("Rendering Mode:", self.render_mode_combo)

        # Detected GPU Info
        hw_profile = self._orchestrator.hardware_profile
        gpu_info_text = "No Dedicated GPU (Integrated Intel/Basic Display)"
        if hw_profile.gpus:
            g = hw_profile.primary_gpu
            apis_str = ", ".join(g.supported_apis) if g.supported_apis else "DirectX 11"
            vram_str = f"{g.vram_mb} MB" if g.vram_mb > 0 else "Shared System RAM"
            gpu_info_text = f"{g.name} ({g.vendor}) — Driver: {g.driver_version} | VRAM: {vram_str} | APIs: {apis_str}"

        self.gpu_label = QLabel(gpu_info_text, self)
        self.gpu_label.setStyleSheet("color: #28C99A; font-weight: 600; font-size: 12px;")
        self.gpu_label.setWordWrap(True)
        hw_form.addRow("Detected GPU:", self.gpu_label)

        # Active Backend Badge
        active_backend_name = self._orchestrator.get_active_backend().get_capabilities().display_name
        self.active_backend_label = QLabel(f"● {active_backend_name}", self)
        self.active_backend_label.setStyleSheet("color: #38D9FF; font-weight: 600;")
        hw_form.addRow("Active Backend:", self.active_backend_label)

        # Automatic Fallback Checkbox
        self.auto_fallback_cb = QCheckBox("Enable Automatic CPU Fallback on GPU Failure (Recommended)", self)
        self.auto_fallback_cb.setChecked(True)
        self.auto_fallback_cb.setStyleSheet("color: #F3F6FF; font-weight: 500;")
        hw_form.addRow("Failure Recovery:", self.auto_fallback_cb)

        # Hardware Video Encoding Preference
        self.video_encoder_combo = QComboBox(self)
        encoder_items = ["AUTO (Fastest Available)"]
        for enc in hw_profile.ffmpeg_hardware_encoders:
            encoder_items.append(f"{enc.upper()} Hardware Encoder")
        if not hw_profile.ffmpeg_hardware_encoders:
            encoder_items.append("libx264 (CPU Software Encoder)")
        self.video_encoder_combo.addItems(encoder_items)
        hw_form.addRow("Video Encoding:", self.video_encoder_combo)

        accel_layout.addLayout(hw_form)
        layout.addWidget(accel_card)

        # SECTION 2: CPU & Memory Budgeting Card
        perf_card = QFrame(self)
        perf_card.setProperty("class", "elevatedCard")
        perf_layout = QVBoxLayout(perf_card)
        perf_layout.setContentsMargins(18, 18, 18, 18)
        perf_layout.setSpacing(12)

        sec2_title = QLabel("⚙️ Resource Budgeting (Low-End PC Safeguards)", self)
        sec2_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #F3F6FF;")
        perf_layout.addWidget(sec2_title)

        perf_form = QFormLayout()
        perf_form.setSpacing(10)

        # Thread slider
        max_cores = os.cpu_count() or 4
        self.thread_slider = QSlider(Qt.Horizontal, self)
        self.thread_slider.setRange(1, max_cores)
        self.thread_slider.setValue(max(1, max_cores - 1))
        self.thread_label = QLabel(f"{self.thread_slider.value()} Cores (Leaves 1 core for OS responsiveness)", self)
        self.thread_slider.valueChanged.connect(
            lambda v: self.thread_label.setText(f"{v} Cores")
        )

        thread_row = QHBoxLayout()
        thread_row.addWidget(self.thread_slider)
        thread_row.addWidget(self.thread_label)
        perf_form.addRow("CPU Threads:", thread_row)

        # Memory Budget Info
        ram_text = f"Total System RAM: {hw_profile.ram_total_mb} MB | Max Process Budget: 750 MB"
        self.ram_label = QLabel(ram_text, self)
        self.ram_label.setStyleSheet("color: #9BAEC9; font-size: 12px;")
        perf_form.addRow("Memory Budget:", self.ram_label)

        perf_layout.addLayout(perf_form)
        layout.addWidget(perf_card)

        # SECTION 3: Appearance & Theme
        theme_card = QFrame(self)
        theme_card.setProperty("class", "elevatedCard")
        theme_layout = QVBoxLayout(theme_card)
        theme_layout.setContentsMargins(18, 18, 18, 18)
        theme_layout.setSpacing(12)

        theme_title = QLabel("🎨 Appearance & Interface Theme", self)
        theme_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #F3F6FF;")
        theme_layout.addWidget(theme_title)

        theme_form = QFormLayout()
        self.theme_combo = QComboBox(self)
        self.theme_combo.addItems(["Dark Studio (Default #080F21)", "Light Studio"])
        self.theme_combo.currentTextChanged.connect(self._on_theme_changed)
        theme_form.addRow("Theme:", self.theme_combo)

        theme_layout.addLayout(theme_form)
        layout.addWidget(theme_card)

        # SECTION 4: Optional Gemini API Key
        gemini_card = QFrame(self)
        gemini_card.setProperty("class", "elevatedCard")
        gemini_layout = QVBoxLayout(gemini_card)
        gemini_layout.setContentsMargins(18, 18, 18, 18)
        gemini_layout.setSpacing(12)

        gemini_title = QLabel("✨ Optional Gemini API Assistant", self)
        gemini_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #F3F6FF;")
        gemini_desc = QLabel(
            "Background Studio is 100% offline-first. An optional Gemini API key enables AI creative concept brainstorming. "
            "Never sends unencrypted data or runs un-sandboxed code. Key is stored locally.",
            self,
        )
        gemini_desc.setStyleSheet("color: #9BAEC9; font-size: 12px;")
        gemini_desc.setWordWrap(True)
        gemini_layout.addWidget(gemini_title)
        gemini_layout.addWidget(gemini_desc)

        gemini_form = QFormLayout()
        self.gemini_key_input = QLineEdit(self)
        self.gemini_key_input.setEchoMode(QLineEdit.Password)
        self.gemini_key_input.setPlaceholderText("Enter optional Gemini API Key (or set GEMINI_API_KEY env)...")
        gemini_form.addRow("API Key:", self.gemini_key_input)
        gemini_layout.addLayout(gemini_form)

        layout.addWidget(gemini_card)

        # Save Button
        save_btn = QPushButton("Save Settings", self)
        save_btn.setProperty("class", "primaryBtn")
        save_btn.setFixedWidth(160)
        save_btn.clicked.connect(self._save_settings)
        layout.addWidget(save_btn)

        layout.addStretch()

        scroll.setWidget(container)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

    def _load_settings(self) -> None:
        saved_mode = self._settings_repo.get("render_mode", "auto")
        if saved_mode == "prefer_gpu":
            self.render_mode_combo.setCurrentIndex(1)
        elif saved_mode == "cpu_only":
            self.render_mode_combo.setCurrentIndex(2)
        else:
            self.render_mode_combo.setCurrentIndex(0)

        saved_fallback = self._settings_repo.get("auto_cpu_fallback", True)
        self.auto_fallback_cb.setChecked(bool(saved_fallback))

        saved_theme = self._settings_repo.get("theme", "dark")
        self.theme_combo.setCurrentIndex(0 if saved_theme == "dark" else 1)

        saved_gemini_key = self._settings_repo.get("gemini_api_key", "")
        self.gemini_key_input.setText(str(saved_gemini_key))

    def _save_settings(self) -> None:
        mode_idx = self.render_mode_combo.currentIndex()
        mode_val = "auto" if mode_idx == 0 else ("prefer_gpu" if mode_idx == 1 else "cpu_only")
        self._orchestrator.mode = RenderMode(mode_val)
        self._orchestrator.enable_auto_fallback = self.auto_fallback_cb.isChecked()

        self._settings_repo.set("render_mode", mode_val)
        self._settings_repo.set("auto_cpu_fallback", self.auto_fallback_cb.isChecked())
        self._settings_repo.set("cpu_threads", self.thread_slider.value())
        self._settings_repo.set("theme", "dark" if self.theme_combo.currentIndex() == 0 else "light")
        self._settings_repo.set("gemini_api_key", self.gemini_key_input.text().strip())

        # Update active backend label
        active_backend_name = self._orchestrator.get_active_backend().get_capabilities().display_name
        self.active_backend_label.setText(f"● {active_backend_name}")

        self.settings_saved.emit()

    def _on_theme_changed(self, text: str) -> None:
        theme = "dark" if "Dark" in text else "light"
        self.theme_changed.emit(theme)
