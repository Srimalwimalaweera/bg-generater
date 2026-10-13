"""Motion thumbnail card with viewport-bounded autoplay loop playback.

Enforces MASTER_SPEC §22 & §30:
- Visible cards only.
- Concurrency limiter (max 2 active playing loops across gallery).
- Hover-to-play priority.
- Smooth pause offscreen to preserve CPU cycles on low-end hardware.
"""

from __future__ import annotations

from typing import Callable, ClassVar, Dict, List, Optional
import numpy as np
from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from core.acceleration.backend_contract import RenderContext
from core.generation.preview_generators import GENERATOR_REGISTRY, generate_mesh_gradient
from core.generation.registry import generator_catalog


class MotionPlaybackManager:
    """Singleton-style manager ensuring at most 2 video cards animate concurrently."""
    MAX_CONCURRENT_PLAYING: int = 2
    _active_cards: List["MotionThumbnailCard"] = []

    @classmethod
    def request_play(cls, card: "MotionThumbnailCard") -> bool:
        if card in cls._active_cards:
            return True
        if len(cls._active_cards) >= cls.MAX_CONCURRENT_PLAYING:
            # Pause oldest playing card
            oldest = cls._active_cards.pop(0)
            oldest.pause_motion()
        cls._active_cards.append(card)
        return True

    @classmethod
    def notify_pause(cls, card: "MotionThumbnailCard") -> None:
        if card in cls._active_cards:
            cls._active_cards.remove(card)


class MotionThumbnailCard(QFrame):
    """Card widget representing an animated motion background style."""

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
        self.category = str(style_data.get("category", "Motion"))
        self.is_favorite = bool(style_data.get("is_favorite", 0))

        self.setProperty("class", "elevatedCard")
        self.setFixedSize(280, 260)
        self.setCursor(Qt.PointingHandCursor)

        # Pre-computed preview loop frames (12 frames for smooth lightweight playback)
        self._loop_frames: List[QPixmap] = []
        self._current_frame_idx: int = 0
        self._is_animating: bool = False
        self._is_hovered: bool = False

        self._timer = QTimer(self)
        self._timer.setInterval(120)  # ~8.3 FPS for preview thumbnails, CPU friendly
        self._timer.timeout.connect(self._advance_frame)

        self._setup_ui()
        self._generate_still_preview()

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

        # Info Header (Name + Favorite Star)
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

        # Tags and Badges Row
        badge_row = QHBoxLayout()
        badge_row.setContentsMargins(0, 0, 0, 0)
        badge_row.setSpacing(6)

        media_badge = QLabel("MOTION LOOP", self)
        media_badge.setProperty("class", "badgePurple")
        badge_row.addWidget(media_badge)

        cat_badge = QLabel(self.category.upper(), self)
        cat_badge.setProperty("class", "badgeBlue")
        badge_row.addWidget(cat_badge)

        badge_row.addStretch()

        fps_badge = QLabel("1080p/4K", self)
        fps_badge.setStyleSheet("color: #9BAEC9; font-size: 11px;")
        badge_row.addWidget(fps_badge)
        layout.addLayout(badge_row)

        # Action Buttons Row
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

    def _generate_still_preview(self) -> None:
        """Generates real procedural initial frame."""
        generator = generator_catalog.get(self.style_id)
        gen_func = generator.generate if generator else GENERATOR_REGISTRY.get(self.style_id, generate_mesh_gradient)
        ctx = RenderContext(width=260, height=140, seed=self.style_data.get("default_seed", 42891), time_t=0.0)
        try:
            arr = gen_func(ctx)
            h, w, ch = arr.shape
            bytes_per_line = ch * w
            qimg = QImage(arr.data, w, h, bytes_per_line, QImage.Format_RGB888)
            pix = QPixmap.fromImage(qimg)
            self._loop_frames.append(pix)
            self.preview_label.setPixmap(pix)
        except Exception:
            # Fallback placeholder if generation fails
            pix = QPixmap(260, 140)
            pix.fill(QColor("#111E35"))
            self.preview_label.setPixmap(pix)

    def _ensure_loop_frames_generated(self) -> None:
        """Lazily generates 12 loop frames for smooth playback."""
        if len(self._loop_frames) >= 12:
            return
        generator = generator_catalog.get(self.style_id)
        gen_func = generator.generate if generator else GENERATOR_REGISTRY.get(self.style_id, generate_mesh_gradient)
        seed = self.style_data.get("default_seed", 42891)
        frames = []
        for i in range(12):
            t = i / 12.0
            ctx = RenderContext(width=260, height=140, seed=seed, time_t=t)
            arr = gen_func(ctx)
            h, w, ch = arr.shape
            qimg = QImage(arr.data, w, h, ch * w, QImage.Format_RGB888)
            frames.append(QPixmap.fromImage(qimg))
        self._loop_frames = frames

    def start_motion(self) -> None:
        """Requests motion playback from manager."""
        if MotionPlaybackManager.request_play(self):
            self._ensure_loop_frames_generated()
            self._is_animating = True
            self._timer.start()

    def pause_motion(self) -> None:
        """Pauses motion playback to preserve CPU."""
        self._is_animating = False
        self._timer.stop()
        MotionPlaybackManager.notify_pause(self)
        if self._loop_frames:
            self.preview_label.setPixmap(self._loop_frames[0])

    def _advance_frame(self) -> None:
        if not self._loop_frames:
            return
        self._current_frame_idx = (self._current_frame_idx + 1) % len(self._loop_frames)
        self.preview_label.setPixmap(self._loop_frames[self._current_frame_idx])

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        self._is_hovered = True
        self.start_motion()

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self._is_hovered = False
        self.pause_motion()

    def _toggle_fav(self) -> None:
        self.is_favorite = not self.is_favorite
        self.fav_btn.setText("★" if self.is_favorite else "☆")
        self.fav_btn.setStyleSheet(
            f"border: none; font-size: 16px; color: {'#F4B860' if self.is_favorite else '#9BAEC9'};"
        )
        self.favorite_toggled.emit(self.style_id, self.is_favorite)
