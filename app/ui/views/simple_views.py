"""Views for My Library, Batch History, Export Profiles, and Style Discovery.

Preserves all requirements from MASTER_SPEC §23, §24, §25, §26 while clearly
distinguishing Phase 1 implemented capabilities from planned Phase 2-6 phases.
"""

from __future__ import annotations

from typing import Optional
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class LibraryView(QWidget):
    """Generated media browser, seed re-rendering, and metadata inspector."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        title = QLabel("My Library", self)
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #F3F6FF;")
        subtitle = QLabel("Browse generated images and seamlessly looping animated backgrounds.", self)
        subtitle.setStyleSheet("color: #9BAEC9; font-size: 13px;")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        card = QFrame(self)
        card.setProperty("class", "elevatedCard")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(30, 40, 30, 40)
        c_layout.setAlignment(Qt.AlignCenter)

        msg = QLabel("📁 Library Browser Ready (Phase 1 Baseline)", card)
        msg.setStyleSheet("font-size: 16px; font-weight: 600; color: #38D9FF;")
        desc = QLabel(
            "Outputs generated in Phase 2 & 3 batch production will appear here with full metadata, "
            "perceptual hashes, and seed re-render controls.",
            card,
        )
        desc.setStyleSheet("color: #9BAEC9; font-size: 13px;")
        c_layout.addWidget(msg, alignment=Qt.AlignCenter)
        c_layout.addWidget(desc, alignment=Qt.AlignCenter)

        layout.addWidget(card, stretch=1)


class HistoryView(QWidget):
    """Batch generation job queue, progress monitoring, and cancellation."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        title = QLabel("Batch History & Queue", self)
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #F3F6FF;")
        subtitle = QLabel("Track background rendering tasks, logs, and cancellation tokens.", self)
        subtitle.setStyleSheet("color: #9BAEC9; font-size: 13px;")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        card = QFrame(self)
        card.setProperty("class", "elevatedCard")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(30, 40, 30, 40)
        c_layout.setAlignment(Qt.AlignCenter)

        msg = QLabel("⏱️ Asynchronous Queue Manager", card)
        msg.setStyleSheet("font-size: 16px; font-weight: 600; color: #7057FF;")
        desc = QLabel("Job queue schema and worker signals are established in SQLite. Active jobs will track here.", card)
        desc.setStyleSheet("color: #9BAEC9; font-size: 13px;")
        c_layout.addWidget(msg, alignment=Qt.AlignCenter)
        c_layout.addWidget(desc, alignment=Qt.AlignCenter)

        layout.addWidget(card, stretch=1)


class ExportProfilesView(QWidget):
    """Platform presets (Adobe Stock, Shutterstock) and metadata rules with strict disclaimers."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        title = QLabel("Export Profiles & Stock Compliance", self)
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #F3F6FF;")
        subtitle = QLabel("Technical specifications, metadata formatting, and platform notices.", self)
        subtitle.setStyleSheet("color: #9BAEC9; font-size: 13px;")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        # Non-negotiable Disclaimer Banner
        banner = QFrame(self)
        banner.setStyleSheet("background-color: rgba(244, 184, 96, 0.15); border: 1px solid #F4B860; border-radius: 10px; padding: 14px;")
        b_layout = QVBoxLayout(banner)
        b_title = QLabel("⚠️ Important Contributor Policy Notice", banner)
        b_title.setStyleSheet("color: #F4B860; font-weight: 700; font-size: 14px;")
        b_text = QLabel(
            "Export presets assist technical compliance (e.g. resolution, bit depth, CSV metadata). "
            "Background Studio does NOT guarantee stock site approval, uniqueness, copyright eligibility, or financial earnings. "
            "Stock contributor guidelines vary and evolve over time.",
            banner,
        )
        b_text.setWordWrap(True)
        b_text.setStyleSheet("color: #F3F6FF; font-size: 12px;")
        b_layout.addWidget(b_title)
        b_layout.addWidget(b_text)
        layout.addWidget(banner)

        # Presets Card
        card = QFrame(self)
        card.setProperty("class", "elevatedCard")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(20, 20, 20, 20)
        c_layout.setSpacing(12)

        c_title = QLabel("Configured Platform Presets", card)
        c_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #38D9FF;")
        c_layout.addWidget(c_title)

        adobe_lbl = QLabel("• <b>Adobe Stock Preset:</b> Min 4MP (3840x2160 UHD), sRGB JPG/PNG, MP4 (H.264), CSV Keyword Injection", card)
        shutter_lbl = QLabel("• <b>Shutterstock Preset:</b> Min 4MP, standard keyword validation (min 5, max 50), H.264 yuv420p video", card)
        generic_lbl = QLabel("• <b>Generic Studio Preset:</b> Lossless PNG/TIFF, uncompressed audio-less MP4 loop", card)
        c_layout.addWidget(adobe_lbl)
        c_layout.addWidget(shutter_lbl)
        c_layout.addWidget(generic_lbl)

        layout.addWidget(card, stretch=1)


class DiscoveryView(QWidget):
    """Automatic procedural style discovery, safe DSL, and staging review."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        title = QLabel("Style Discovery & Mutation", self)
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #F3F6FF;")
        subtitle = QLabel("Grammar-based procedural synthesis, candidate novelty scoring, and safe review.", self)
        subtitle.setStyleSheet("color: #9BAEC9; font-size: 13px;")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        card = QFrame(self)
        card.setProperty("class", "elevatedCard")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(30, 40, 30, 40)
        c_layout.setAlignment(Qt.AlignCenter)

        msg = QLabel("🧬 Style Discovery Engine (Phase 4 Roadmap)", card)
        msg.setStyleSheet("font-size: 16px; font-weight: 600; color: #28C99A;")
        desc = QLabel(
            "Declarative JSON style schema and AST-safe math evaluator are active. "
            "Genetic mutation, crossover, and staged candidate review will be integrated in Phase 4.",
            card,
        )
        desc.setStyleSheet("color: #9BAEC9; font-size: 13px;")
        c_layout.addWidget(msg, alignment=Qt.AlignCenter)
        c_layout.addWidget(desc, alignment=Qt.AlignCenter)

        layout.addWidget(card, stretch=1)
