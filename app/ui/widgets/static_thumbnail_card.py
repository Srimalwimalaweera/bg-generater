"""Static thumbnail card for image background styles.

Displays high-resolution representative procedural thumbnails with hover elevation,
badges, seed information, and favorite management.
"""

from __future__ import annotations

from typing import Dict, Optional
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QImage, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from core.acceleration.backend_contract import RenderContext
from core.generation.preview_generators import GENERATOR_REGISTRY, generate_mesh_gradient


class StaticThumbnailCard(QFrame):
    """Card widget representing a static procedural background image style."""

    favorite_toggled = Signal(str, bool)
    generate_requested = Signal(str)
    details_requested = Signal(str)

    def __init__(
        self,
        style_data: Dict,
        parent: Optional[QFrame] = None,
    ):
        super().__init__(parent)
        self.style_data = style_data
        self.style_id = str(style_data.get("id", ""))
        self.style_name = str(style_data.get("name", "Unnamed Style"))
        self.category = str(style_data.get("category", "Gradients"))
        self.is_favorite = bool(style_data.get("is_favorite", 0))

        self.setProperty("class", "elevatedCard")
        self.setFixedSize(280, 260)
        self.setCursor(Qt.PointingHandCursor)

        self._setup_ui()
        self._generate_thumbnail()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # Preview Container
        self.preview_label = QLabel(self)
        self.preview_label.setFixedSize(260, 140)
        self.preview_label.setStyleSheet("border-radius: 8px; background-color: #0C162B;")
        self.preview_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.preview_label)

        # Header Row
        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)

        self.name_label = QLabel(self.style_name, self)
        self.name_label.setStyleSheet("font-weight: 600; font-size: 14px; color: #F3F6FF;")
        header_row.addWidget(self.name_label, stretch=1)

        self.fav_btn = QPushButton("★" if self.is_favorite else "☆", self)
        self.fav_btn.setFixedSize(28, 28)
        self.fav_btn.setStyleSheet(
            f"border: none; font-size: 16px; color: {'#F4B860' if self.is_favorite else '#9BAEC9'};"
        )
        self.fav_btn.clicked.connect(self._toggle_fav)
        header_row.addWidget(self.fav_btn)
        layout.addLayout(header_row)

        # Badges Row
        badge_row = QHBoxLayout()
        badge_row.setContentsMargins(0, 0, 0, 0)
        badge_row.setSpacing(6)

        media_badge = QLabel("STATIC IMAGE", self)
        media_badge.setProperty("class", "badgeBlue")
        badge_row.addWidget(media_badge)

        cat_badge = QLabel(self.category.upper(), self)
        cat_badge.setProperty("class", "badgeGreen")
        badge_row.addWidget(cat_badge)

        badge_row.addStretch()

        res_badge = QLabel("4K Ready", self)
        res_badge.setStyleSheet("color: #9BAEC9; font-size: 11px;")
        badge_row.addWidget(res_badge)
        layout.addLayout(badge_row)

        # Buttons Row
        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(6)

        self.details_btn = QPushButton("Details", self)
        self.details_btn.setProperty("class", "secondaryBtn")
        self.details_btn.clicked.connect(lambda: self.details_requested.emit(self.style_id))
        btn_row.addWidget(self.details_btn)

        self.gen_btn = QPushButton("Generate", self)
        self.gen_btn.setProperty("class", "primaryBtn")
        self.gen_btn.clicked.connect(lambda: self.generate_requested.emit(self.style_id))
        btn_row.addWidget(self.gen_btn)

        layout.addLayout(btn_row)

    def _generate_thumbnail(self) -> None:
        """Renders crisp procedural thumbnail."""
        gen_func = GENERATOR_REGISTRY.get(self.style_id, generate_mesh_gradient)
        ctx = RenderContext(width=260, height=140, seed=self.style_data.get("default_seed", 42891), time_t=0.0)
        try:
            arr = gen_func(ctx)
            h, w, ch = arr.shape
            qimg = QImage(arr.data, w, h, ch * w, QImage.Format_RGB888)
            self.preview_label.setPixmap(QPixmap.fromImage(qimg))
        except Exception:
            pix = QPixmap(260, 140)
            pix.fill(QColor("#111E35"))
            self.preview_label.setPixmap(pix)

    def _toggle_fav(self) -> None:
        self.is_favorite = not self.is_favorite
        self.fav_btn.setText("★" if self.is_favorite else "☆")
        self.fav_btn.setStyleSheet(
            f"border: none; font-size: 16px; color: {'#F4B860' if self.is_favorite else '#9BAEC9'};"
        )
        self.favorite_toggled.emit(self.style_id, self.is_favorite)
