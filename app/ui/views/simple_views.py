"""Views for My Library, Batch History, Export Profiles, and Style Discovery.

Preserves all requirements from MASTER_SPEC §23, §24, §25, §26.
"""

from __future__ import annotations

import os
from pathlib import Path
import sqlite3
import subprocess
from typing import Optional
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from core.export.export_manager import DEFAULT_OUTPUT_ROOT


class LibraryView(QWidget):
    """Generated media browser, seed re-rendering, and metadata inspector."""

    rerender_requested = Signal(str, int)  # (style_id, seed)

    def __init__(self, db_conn: Optional[sqlite3.Connection] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._db_conn = db_conn

        self._setup_ui()
        self.refresh_items()

    def _setup_ui(self) -> None:
        self.setStyleSheet("background-color: #080F21;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        # Header
        header_row = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("My Library", self)
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #F3F6FF; background: transparent;")
        self.subtitle = QLabel("Browse generated images and seamlessly looping animated backgrounds.", self)
        self.subtitle.setStyleSheet("color: #9BAEC9; font-size: 13px; background: transparent;")
        title_box.addWidget(title)
        title_box.addWidget(self.subtitle)
        header_row.addLayout(title_box)
        header_row.addStretch()

        open_folder_btn = QPushButton("📁 Open Output Folder", self)
        open_folder_btn.setProperty("class", "secondaryBtn")
        open_folder_btn.clicked.connect(self._open_output_folder)
        header_row.addWidget(open_folder_btn)

        refresh_btn = QPushButton("🔄 Refresh", self)
        refresh_btn.setProperty("class", "secondaryBtn")
        refresh_btn.clicked.connect(self.refresh_items)
        header_row.addWidget(refresh_btn)

        layout.addLayout(header_row)

        # Scroll Area for Media Grid
        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("background-color: transparent; border: none;")

        self.container = QWidget()
        self.container.setStyleSheet("background-color: transparent;")
        self.grid_layout = QGridLayout(self.container)
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        self.grid_layout.setSpacing(16)

        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll, stretch=1)

    def _open_output_folder(self) -> None:
        img_dir = DEFAULT_OUTPUT_ROOT / "images"
        img_dir.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(img_dir))
        except Exception:
            subprocess.Popen(["explorer", str(img_dir)])

    def refresh_items(self) -> None:
        # Clear existing items
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        if not self._db_conn:
            self._show_empty_placeholder("Database connection not initialized.")
            return

        try:
            sql = """
            SELECT id, filename, media_type, style_id, seed, width, height,
                   filepath, thumbnail_path, file_size_bytes, render_backend,
                   qa_status, fps, duration, created_at
            FROM media_items
            ORDER BY created_at DESC;
            """
            cursor = self._db_conn.execute(sql)
            items = cursor.fetchall()
        except Exception as e:
            self._show_empty_placeholder(f"Could not load library: {e}")
            return

        if not items:
            self.subtitle.setText("No generated items yet. Use Quick Generate to produce backgrounds.")
            self._show_empty_placeholder(
                "No generated items found yet in SQLite catalog.\n\n"
                "Visit Quick Generate to render your first batch of procedural backgrounds!"
            )
            return

        self.subtitle.setText(f"Showing {len(items)} cataloged procedural background asset(s).")

        cols = 3
        for idx, row in enumerate(items):
            (
                item_id,
                filename,
                media_type,
                style_id,
                seed,
                w,
                h,
                filepath,
                thumb_path,
                size_bytes,
                backend,
                qa_status,
                fps,
                duration,
                created_at,
            ) = row

            card = self._create_item_card(
                item_id=item_id,
                filename=filename,
                style_id=style_id,
                seed=seed,
                width=w,
                height=h,
                filepath=filepath,
                thumb_path=thumb_path,
                size_bytes=size_bytes,
                backend=backend,
                qa_status=qa_status,
                media_type=media_type,
                fps=fps or 0,
                duration=duration or 0.0,
            )
            r = idx // cols
            c = idx % cols
            self.grid_layout.addWidget(card, r, c)

    def _show_empty_placeholder(self, message: str) -> None:
        card = QFrame(self.container)
        card.setProperty("class", "elevatedCard")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(30, 40, 30, 40)
        c_layout.setAlignment(Qt.AlignCenter)

        msg = QLabel("📁 Library Is Empty", card)
        msg.setStyleSheet("font-size: 16px; font-weight: 600; color: #38D9FF;")
        desc = QLabel(message, card)
        desc.setAlignment(Qt.AlignCenter)
        desc.setStyleSheet("color: #9BAEC9; font-size: 13px;")
        c_layout.addWidget(msg, alignment=Qt.AlignCenter)
        c_layout.addWidget(desc, alignment=Qt.AlignCenter)

        self.grid_layout.addWidget(card, 0, 0)

    def _create_item_card(
        self,
        item_id: str,
        filename: str,
        style_id: str,
        seed: int,
        width: int,
        height: int,
        filepath: str,
        thumb_path: str,
        size_bytes: int,
        backend: str,
        qa_status: str,
        media_type: str = "image",
        fps: int = 0,
        duration: float = 0.0,
    ) -> QFrame:
        card = QFrame(self.container)
        card.setStyleSheet(
            "background-color: #111E35; border: 1px solid #1D2E4D; border-radius: 10px; padding: 6px;"
        )
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # Thumbnail
        thumb_label = QLabel(card)
        thumb_label.setFixedSize(260, 140)
        thumb_label.setAlignment(Qt.AlignCenter)
        thumb_label.setStyleSheet("background-color: #0C162B; border-radius: 8px; border: 1px solid #263956;")

        if thumb_path and os.path.exists(thumb_path):
            pix = QPixmap(thumb_path)
            if not pix.isNull():
                thumb_label.setPixmap(pix.scaled(thumb_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            thumb_label.setText("🖼️ No Preview")
            thumb_label.setStyleSheet("color: #9BAEC9; background-color: #0C162B; border-radius: 8px;")

        layout.addWidget(thumb_label, alignment=Qt.AlignCenter)

        # Title & Style
        is_video = media_type == "video"
        title_prefix = "🎬 " if is_video else "🖼️ "
        title = QLabel(f"{title_prefix}{style_id.replace('_', ' ').title()}", card)
        title.setStyleSheet("font-size: 14px; font-weight: 700; color: #F3F6FF;")
        layout.addWidget(title)

        # Metadata Specs
        size_mb = size_bytes / (1024 * 1024) if size_bytes else 0
        if is_video:
            details = QLabel(f"Seed: {seed} | {width}x{height} | {duration:.1f}s @ {fps}fps | {size_mb:.2f} MB", card)
        else:
            details = QLabel(f"Seed: {seed} | {width}x{height} | {size_mb:.2f} MB", card)
        details.setStyleSheet("color: #9BAEC9; font-size: 11px;")
        layout.addWidget(details)

        # Badges row
        badge_row = QHBoxLayout()
        if is_video:
            v_badge = QLabel("LOOP MP4", card)
            v_badge.setStyleSheet("color: #A78BFA; font-size: 10px; font-weight: 700; background: rgba(167,139,250,0.15); padding: 2px 6px; border-radius: 4px;")
            badge_row.addWidget(v_badge)

        qa_badge = QLabel(f"QA: {qa_status.upper()}", card)
        qa_color = "#34D399" if qa_status == "passed" else ("#F4B860" if qa_status == "flagged" else "#F87171")
        qa_badge.setStyleSheet(f"color: {qa_color}; font-size: 10px; font-weight: 700; background: rgba(52,211,153,0.1); padding: 2px 6px; border-radius: 4px;")
        badge_row.addWidget(qa_badge)

        eng_badge = QLabel(backend or "CPU", card)
        eng_badge.setStyleSheet("color: #38D9FF; font-size: 10px; background: rgba(56,217,255,0.1); padding: 2px 6px; border-radius: 4px;")
        badge_row.addWidget(eng_badge)
        badge_row.addStretch()
        layout.addLayout(badge_row)

        # Action Buttons
        btn_row = QHBoxLayout()
        open_btn = QPushButton("📂 Open", card)
        open_btn.setStyleSheet("background-color: #1A2C4B; color: #F3F6FF; border: 1px solid #2B426B; border-radius: 4px; font-size: 11px; padding: 4px 8px;")
        open_btn.setFixedHeight(28)
        open_btn.clicked.connect(lambda _, p=filepath: self._open_file(p))

        folder_btn = QPushButton("📁 Folder", card)
        folder_btn.setStyleSheet("background-color: #1A2C4B; color: #F3F6FF; border: 1px solid #2B426B; border-radius: 4px; font-size: 11px; padding: 4px 8px;")
        folder_btn.setFixedHeight(28)
        folder_btn.clicked.connect(lambda _, p=filepath: self._open_folder(p))

        rerender_btn = QPushButton("🎲 Re-render", card)
        rerender_btn.setStyleSheet("background-color: #3678FF; color: #FFFFFF; font-weight: 700; border: none; border-radius: 4px; font-size: 11px; padding: 4px 8px;")
        rerender_btn.setFixedHeight(28)
        rerender_btn.clicked.connect(lambda _, s=style_id, sd=seed: self.rerender_requested.emit(s, sd))

        btn_row.addWidget(open_btn)
        btn_row.addWidget(folder_btn)
        btn_row.addWidget(rerender_btn)
        layout.addLayout(btn_row)

        return card

    def _open_file(self, filepath: str) -> None:
        if filepath and os.path.exists(filepath):
            try:
                os.startfile(filepath)
            except Exception:
                subprocess.Popen(["explorer", filepath])

    def _open_folder(self, filepath: str) -> None:
        if filepath and os.path.exists(filepath):
            norm = os.path.normpath(filepath)
            subprocess.Popen(f'explorer /select,"{norm}"')
        else:
            self._open_output_folder()


class HistoryView(QWidget):
    """Batch generation job queue, progress monitoring, and cancellation."""

    def __init__(self, db_conn: Optional[sqlite3.Connection] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._db_conn = db_conn
        self._setup_ui()
        self.refresh_jobs()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        header_row = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("Batch History & Queue", self)
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #F3F6FF;")
        subtitle = QLabel("Track background rendering tasks, logs, and cancellation tokens.", self)
        subtitle.setStyleSheet("color: #9BAEC9; font-size: 13px;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header_row.addLayout(title_box)
        header_row.addStretch()

        refresh_btn = QPushButton("🔄 Refresh Queue", self)
        refresh_btn.setProperty("class", "secondaryBtn")
        refresh_btn.clicked.connect(self.refresh_jobs)
        header_row.addWidget(refresh_btn)
        layout.addLayout(header_row)

        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("background: transparent; border: none;")

        self.container = QWidget()
        self.jobs_layout = QVBoxLayout(self.container)
        self.jobs_layout.setContentsMargins(0, 0, 0, 0)
        self.jobs_layout.setSpacing(12)

        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll, stretch=1)

    def refresh_jobs(self) -> None:
        while self.jobs_layout.count():
            item = self.jobs_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        if not self._db_conn:
            return

        try:
            sql = """
            SELECT id, name, status, media_type, target_quantity, completed_count,
                   render_backend, created_at, completed_at
            FROM generation_jobs
            ORDER BY created_at DESC;
            """
            cursor = self._db_conn.execute(sql)
            jobs = cursor.fetchall()
        except Exception:
            jobs = []

        if not jobs:
            card = QFrame(self.container)
            card.setProperty("class", "elevatedCard")
            c_layout = QVBoxLayout(card)
            c_layout.setContentsMargins(30, 40, 30, 40)
            c_layout.setAlignment(Qt.AlignCenter)
            msg = QLabel("⏱️ No Batch Jobs Logged", card)
            msg.setStyleSheet("font-size: 16px; font-weight: 600; color: #7057FF;")
            desc = QLabel("Queue entries recorded during Quick Generate runs will display here.", card)
            desc.setStyleSheet("color: #9BAEC9; font-size: 13px;")
            c_layout.addWidget(msg, alignment=Qt.AlignCenter)
            c_layout.addWidget(desc, alignment=Qt.AlignCenter)
            self.jobs_layout.addWidget(card)
            return

        for job in jobs:
            jid, name, status, mtype, target_qty, comp_qty, backend, created, completed = job
            card = QFrame(self.container)
            card.setProperty("class", "elevatedCard")
            c_layout = QHBoxLayout(card)
            c_layout.setContentsMargins(16, 12, 16, 12)

            info_col = QVBoxLayout()
            j_title = QLabel(f"{name} (Job: #{jid})", card)
            j_title.setStyleSheet("font-size: 14px; font-weight: 700; color: #F3F6FF;")
            j_meta = QLabel(f"Completed: {comp_qty}/{target_qty} | Backend: {backend} | Started: {created}", card)
            j_meta.setStyleSheet("color: #9BAEC9; font-size: 11px;")
            info_col.addWidget(j_title)
            info_col.addWidget(j_meta)
            c_layout.addLayout(info_col)
            c_layout.addStretch()

            status_badge = QLabel(status.upper(), card)
            st_color = "#34D399" if status == "completed" else ("#38D9FF" if status == "running" else "#F87171")
            status_badge.setStyleSheet(f"color: {st_color}; font-weight: 700; padding: 4px 10px; border-radius: 6px; background: rgba(56,217,255,0.1);")
            c_layout.addWidget(status_badge)

            self.jobs_layout.addWidget(card)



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
