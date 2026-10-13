"""Views for My Library, Batch History, Export Profiles, and Style Discovery.

Preserves all requirements from MASTER_SPEC §23, §24, §25, §26.
"""

from __future__ import annotations

import os
from pathlib import Path
import sqlite3
import subprocess
from typing import Optional
from PySide6.QtCore import Qt, Signal, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.discovery.discovery_engine import StyleDiscoveryEngine
from core.export.export_manager import DEFAULT_OUTPUT_ROOT
from core.export.profiles import ExportProfile, get_profile, list_profiles
from core.export.validator import ProfileValidator
from infrastructure.db.repositories import CandidateRepository
from integrations.gemini import GeminiClient, GeminiConceptGenerator, GeminiConfig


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
        meta_btn = QPushButton("📋 Meta", card)
        meta_btn.setStyleSheet("background-color: #1A2C4B; color: #38D9FF; border: 1px solid #2B426B; border-radius: 4px; font-size: 11px; padding: 4px 6px;")
        meta_btn.setFixedHeight(28)
        meta_btn.clicked.connect(lambda _, fn=filename: self._open_sidecar_metadata(fn))

        rerender_btn = QPushButton("🎲 Re-render", card)
        rerender_btn.setStyleSheet("background-color: #3678FF; color: #FFFFFF; font-weight: 700; border: none; border-radius: 4px; font-size: 11px; padding: 4px 8px;")
        rerender_btn.setFixedHeight(28)
        rerender_btn.clicked.connect(lambda _, s=style_id, sd=seed: self.rerender_requested.emit(s, sd))

        btn_row.addWidget(open_btn)
        btn_row.addWidget(folder_btn)
        btn_row.addWidget(meta_btn)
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

    def _open_sidecar_metadata(self, filename: str) -> None:
        meta_file = DEFAULT_OUTPUT_ROOT / "metadata" / f"{filename}.json"
        if meta_file.exists():
            try:
                os.startfile(str(meta_file))
            except Exception:
                subprocess.Popen(["explorer", str(meta_file)])
        else:
            # Fallback to opening metadata folder
            meta_dir = DEFAULT_OUTPUT_ROOT / "metadata"
            meta_dir.mkdir(parents=True, exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(meta_dir)))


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
    """Interactive Export Profiles & Stock Compliance Studio.

    Complies with MASTER_SPEC §5, §25, §53, §56 and ADR-009:
    - Dedicated profiles for Adobe Stock, Shutterstock, and Generic Studio.
    - Policy disclaimers (no false guarantees of approval, uniqueness, or earnings).
    - Pre-flight compliance validator with instant visual feedback.
    - Quick actions to open contributor CSV catalogs and metadata sidecars.
    """

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._profiles = {p.id: p for p in list_profiles()}
        self._active_profile_id = "adobe_stock"

        self._setup_ui()
        self._refresh_profile_details()

    def _setup_ui(self) -> None:
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet("background-color: #080F21;")
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(16)

        # 1. Header
        header_box = QVBoxLayout()
        title = QLabel("Export Profiles & Stock Compliance Studio", self)
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #F3F6FF; background: transparent;")
        subtitle = QLabel(
            "Technical compliance specifications, contributor metadata CSVs, and interactive pre-flight validation.",
            self,
        )
        subtitle.setStyleSheet("color: #9BAEC9; font-size: 13px; background: transparent;")
        header_box.addWidget(title)
        header_box.addWidget(subtitle)
        main_layout.addLayout(header_box)

        # 2. Non-negotiable Policy Notice Banner
        banner = QFrame(self)
        banner.setStyleSheet(
            "background-color: rgba(244, 184, 96, 0.12); border: 1px solid #F4B860; "
            "border-radius: 10px; padding: 14px;"
        )
        b_layout = QVBoxLayout(banner)
        b_layout.setSpacing(6)
        b_title = QLabel("⚠️ Important Stock Contributor Policy Notice (MASTER_SPEC §5, §53)", banner)
        b_title.setStyleSheet("color: #F4B860; font-weight: 700; font-size: 13px; background: transparent;")
        self.policy_text_label = QLabel(banner)
        self.policy_text_label.setWordWrap(True)
        self.policy_text_label.setStyleSheet("color: #F3F6FF; font-size: 12px; line-height: 1.4; background: transparent;")
        b_layout.addWidget(b_title)
        b_layout.addWidget(self.policy_text_label)
        main_layout.addWidget(banner)

        # 3. Profile Selector Tab Bar
        selector_row = QHBoxLayout()
        selector_row.setSpacing(12)

        self.btn_adobe = QPushButton("🔵 Adobe Stock Contributor Preset", self)
        self.btn_adobe.setFixedHeight(38)
        self.btn_adobe.clicked.connect(lambda: self._select_profile("adobe_stock"))

        self.btn_shutter = QPushButton("🔴 Shutterstock Contributor Preset", self)
        self.btn_shutter.setFixedHeight(38)
        self.btn_shutter.clicked.connect(lambda: self._select_profile("shutterstock"))

        self.btn_generic = QPushButton("⚪ Generic Creative Studio", self)
        self.btn_generic.setFixedHeight(38)
        self.btn_generic.clicked.connect(lambda: self._select_profile("generic"))

        selector_row.addWidget(self.btn_adobe)
        selector_row.addWidget(self.btn_shutter)
        selector_row.addWidget(self.btn_generic)
        selector_row.addStretch()

        # Action Buttons
        btn_open_meta = QPushButton("📁 Open Metadata & CSVs", self)
        btn_open_meta.setProperty("class", "secondaryBtn")
        btn_open_meta.setFixedHeight(38)
        btn_open_meta.clicked.connect(self._open_metadata_folder)

        btn_open_out = QPushButton("📂 Open Output Folder", self)
        btn_open_out.setProperty("class", "secondaryBtn")
        btn_open_out.setFixedHeight(38)
        btn_open_out.clicked.connect(self._open_output_folder)

        selector_row.addWidget(btn_open_meta)
        selector_row.addWidget(btn_open_out)
        main_layout.addLayout(selector_row)

        # 4. Scrollable Content Area
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background-color: #080F21; border: none;")
        scroll.viewport().setStyleSheet("background-color: #080F21;")

        container = QWidget()
        container.setAttribute(Qt.WA_StyledBackground, True)
        container.setStyleSheet("background-color: #080F21;")
        c_layout = QVBoxLayout(container)
        c_layout.setContentsMargins(0, 0, 0, 0)
        c_layout.setSpacing(16)

        # Card A: Platform Technical Rules Grid
        rules_card = QFrame(container)
        rules_card.setStyleSheet("background-color: #111E35; border: 1px solid #1D2E4D; border-radius: 12px;")
        rules_layout = QVBoxLayout(rules_card)
        rules_layout.setContentsMargins(20, 20, 20, 20)
        rules_layout.setSpacing(14)

        self.card_title = QLabel("Platform Specifications", rules_card)
        self.card_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #38D9FF; background: transparent;")
        rules_layout.addWidget(self.card_title)

        grid = QGridLayout()
        grid.setHorizontalSpacing(24)
        grid.setVerticalSpacing(12)

        # Column 1: Image Specifications
        img_box = QVBoxLayout()
        img_title = QLabel("🖼️ Image Requirements", rules_card)
        img_title.setStyleSheet("font-weight: 700; color: #F3F6FF; font-size: 13px; background: transparent;")
        self.lbl_img_res = QLabel("• Resolution: Min 4.0 MP (3840x2160 UHD Recommended)", rules_card)
        self.lbl_img_fmt = QLabel("• Formats: JPEG (sRGB), PNG", rules_card)
        self.lbl_img_size = QLabel("• Max File Size: 45 MB", rules_card)
        for w in (self.lbl_img_res, self.lbl_img_fmt, self.lbl_img_size):
            w.setStyleSheet("color: #9BAEC9; font-size: 12px; background: transparent;")
        img_box.addWidget(img_title)
        img_box.addWidget(self.lbl_img_res)
        img_box.addWidget(self.lbl_img_fmt)
        img_box.addWidget(self.lbl_img_size)
        grid.addLayout(img_box, 0, 0)

        # Column 2: Video Specifications
        vid_box = QVBoxLayout()
        vid_title = QLabel("🎬 Video Requirements", rules_card)
        vid_title.setStyleSheet("font-weight: 700; color: #F3F6FF; font-size: 13px; background: transparent;")
        self.lbl_vid_res = QLabel("• Resolution: 1080p Full HD or 4K UHD", rules_card)
        self.lbl_vid_dur = QLabel("• Duration: 5.0 to 60.0 Seconds", rules_card)
        self.lbl_vid_fps = QLabel("• Framerates: 24, 25, 30, 50, 60 FPS", rules_card)
        for w in (self.lbl_vid_res, self.lbl_vid_dur, self.lbl_vid_fps):
            w.setStyleSheet("color: #9BAEC9; font-size: 12px; background: transparent;")
        vid_box.addWidget(vid_title)
        vid_box.addWidget(self.lbl_vid_res)
        vid_box.addWidget(self.lbl_vid_dur)
        vid_box.addWidget(self.lbl_vid_fps)
        grid.addLayout(vid_box, 0, 1)

        # Column 3: Metadata & CSV Specifications
        meta_box = QVBoxLayout()
        meta_title = QLabel("📋 Contributor CSV & Metadata", rules_card)
        meta_title.setStyleSheet("font-weight: 700; color: #F3F6FF; font-size: 13px; background: transparent;")
        self.lbl_keywords = QLabel("• Keywords: 5 to 49 Tags (Ordered by relevance)", rules_card)
        self.lbl_csv_target = QLabel("• CSV File: adobe_stock_metadata.csv", rules_card)
        self.lbl_sidecar = QLabel("• Sidecar: Full atomic JSON with seeds & QA scores", rules_card)
        for w in (self.lbl_keywords, self.lbl_csv_target, self.lbl_sidecar):
            w.setStyleSheet("color: #9BAEC9; font-size: 12px; background: transparent;")
        meta_box.addWidget(meta_title)
        meta_box.addWidget(self.lbl_keywords)
        meta_box.addWidget(self.lbl_csv_target)
        meta_box.addWidget(self.lbl_sidecar)
        grid.addLayout(meta_box, 0, 2)

        rules_layout.addLayout(grid)
        c_layout.addWidget(rules_card)

        # Card B: Interactive Pre-Flight Compliance Inspector
        inspector_card = QFrame(container)
        inspector_card.setStyleSheet("background-color: #111E35; border: 1px solid #1D2E4D; border-radius: 12px;")
        ins_layout = QVBoxLayout(inspector_card)
        ins_layout.setContentsMargins(20, 20, 20, 20)
        ins_layout.setSpacing(14)

        ins_title = QLabel("🔍 Interactive Pre-Flight Compliance Inspector", inspector_card)
        ins_title.setStyleSheet("font-size: 16px; font-weight: 700; color: #28C99A; background: transparent;")
        ins_desc = QLabel(
            "Test custom dimensions, durations, and keyword counts against the active stock profile rules before rendering.",
            inspector_card,
        )
        ins_desc.setStyleSheet("color: #9BAEC9; font-size: 12px; background: transparent;")
        ins_layout.addWidget(ins_title)
        ins_layout.addWidget(ins_desc)

        # Inputs Form Row
        form_row = QHBoxLayout()
        form_row.setSpacing(16)

        # Media Type
        mt_box = QVBoxLayout()
        mt_lbl = QLabel("Media Type:", inspector_card)
        mt_lbl.setStyleSheet("color: #9BAEC9; font-size: 11px;")
        self.test_type_combo = QComboBox(inspector_card)
        self.test_type_combo.addItems(["Image", "Video"])
        mt_box.addWidget(mt_lbl)
        mt_box.addWidget(self.test_type_combo)
        form_row.addLayout(mt_box)

        # Width
        w_box = QVBoxLayout()
        w_lbl = QLabel("Width (px):", inspector_card)
        w_lbl.setStyleSheet("color: #9BAEC9; font-size: 11px;")
        self.test_w_spin = QSpinBox(inspector_card)
        self.test_w_spin.setRange(640, 16384)
        self.test_w_spin.setValue(3840)
        w_box.addWidget(w_lbl)
        w_box.addWidget(self.test_w_spin)
        form_row.addLayout(w_box)

        # Height
        h_box = QVBoxLayout()
        h_lbl = QLabel("Height (px):", inspector_card)
        h_lbl.setStyleSheet("color: #9BAEC9; font-size: 11px;")
        self.test_h_spin = QSpinBox(inspector_card)
        self.test_h_spin.setRange(480, 16384)
        self.test_h_spin.setValue(2160)
        h_box.addWidget(h_lbl)
        h_box.addWidget(self.test_h_spin)
        form_row.addLayout(h_box)

        # Duration
        dur_box = QVBoxLayout()
        dur_lbl = QLabel("Duration (s):", inspector_card)
        dur_lbl.setStyleSheet("color: #9BAEC9; font-size: 11px;")
        self.test_dur_spin = QSpinBox(inspector_card)
        self.test_dur_spin.setRange(1, 120)
        self.test_dur_spin.setValue(5)
        dur_box.addWidget(dur_lbl)
        dur_box.addWidget(self.test_dur_spin)
        form_row.addLayout(dur_box)

        # Keywords Count
        kw_box = QVBoxLayout()
        kw_lbl = QLabel("Keywords Count:", inspector_card)
        kw_lbl.setStyleSheet("color: #9BAEC9; font-size: 11px;")
        self.test_kw_spin = QSpinBox(inspector_card)
        self.test_kw_spin.setRange(0, 100)
        self.test_kw_spin.setValue(30)
        kw_box.addWidget(kw_lbl)
        kw_box.addWidget(self.test_kw_spin)
        form_row.addLayout(kw_box)

        # Validate Button
        check_btn = QPushButton("Check Compliance", inspector_card)
        check_btn.setProperty("class", "primaryBtn")
        check_btn.setFixedHeight(34)
        check_btn.clicked.connect(self._run_compliance_check)
        form_row.addWidget(check_btn, alignment=Qt.AlignBottom)

        ins_layout.addLayout(form_row)

        # Validation Result Feedback Box
        self.result_box = QFrame(inspector_card)
        self.result_box.setStyleSheet(
            "background-color: #0C162B; border: 1px solid #263956; border-radius: 8px; padding: 12px;"
        )
        res_layout = QVBoxLayout(self.result_box)
        self.lbl_result_verdict = QLabel("Ready to test. Click 'Check Compliance' to evaluate settings.", self.result_box)
        self.lbl_result_verdict.setStyleSheet("font-weight: 700; color: #38D9FF; font-size: 13px; background: transparent;")
        self.lbl_result_notes = QLabel("", self.result_box)
        self.lbl_result_notes.setWordWrap(True)
        self.lbl_result_notes.setStyleSheet("color: #9BAEC9; font-size: 12px; background: transparent;")
        res_layout.addWidget(self.lbl_result_verdict)
        res_layout.addWidget(self.lbl_result_notes)
        ins_layout.addWidget(self.result_box)

        c_layout.addWidget(inspector_card)
        c_layout.addStretch()

        scroll.setWidget(container)
        main_layout.addWidget(scroll, stretch=1)

    def _select_profile(self, profile_id: str) -> None:
        self._active_profile_id = profile_id
        self._refresh_profile_details()
        self._run_compliance_check()

    def _refresh_profile_details(self) -> None:
        prof = self._profiles.get(self._active_profile_id, self._profiles["generic"])

        # Update button highlights
        active_style = "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3678FF, stop:1 #7057FF); color: #FFFFFF; font-weight: 700; border-radius: 8px;"
        default_style = "background-color: #111E35; color: #9BAEC9; border: 1px solid #263956; border-radius: 8px;"

        self.btn_adobe.setStyleSheet(active_style if prof.id == "adobe_stock" else default_style)
        self.btn_shutter.setStyleSheet(active_style if prof.id == "shutterstock" else default_style)
        self.btn_generic.setStyleSheet(active_style if prof.id == "generic" else default_style)

        # Update policy disclaimer banner text
        self.policy_text_label.setText(prof.policy_disclaimer)

        # Update specs card title
        self.card_title.setText(f"{prof.name} — Technical Specifications")

        # Update Image Specs
        w, h = prof.recommended_image_resolution
        rec_mp = (w * h) / 1_000_000.0
        self.lbl_img_res.setText(
            f"• Resolution: Min {prof.min_resolution_mp:.1f} MP (Recommended {w}x{h} = {rec_mp:.1f} MP)"
        )
        self.lbl_img_fmt.setText(
            f"• Allowed Formats: {', '.join(prof.allowed_image_formats).upper()} ({prof.color_space})"
        )
        self.lbl_img_size.setText(f"• Maximum File Size: {prof.max_image_filesize_mb:.0f} MB")

        # Update Video Specs
        vw, vh = prof.recommended_video_resolution
        self.lbl_vid_res.setText(f"• Resolution: Min {prof.min_video_resolution[0]}x{prof.min_video_resolution[1]} (Rec: {vw}x{vh})")
        self.lbl_vid_dur.setText(f"• Duration: {prof.min_video_duration_seconds:.1f}s to {prof.max_video_duration_seconds:.1f}s")
        self.lbl_vid_fps.setText(f"• Framerates: {', '.join(str(f) for f in prof.allowed_framerates)} FPS")

        # Update Metadata Specs
        self.lbl_keywords.setText(f"• Keywords: {prof.min_keywords} to {prof.max_keywords} Tags")
        csv_name = (
            "adobe_stock_metadata.csv" if prof.id == "adobe_stock"
            else "shutterstock_metadata.csv" if prof.id == "shutterstock"
            else "catalog_metadata.csv"
        )
        self.lbl_csv_target.setText(f"• Contributor CSV Target: {csv_name}")
        self.lbl_sidecar.setText(f"• Sidecars: Atomic <filename>.json in metadata/ folder")

    def _run_compliance_check(self) -> None:
        prof = self._profiles.get(self._active_profile_id, self._profiles["generic"])
        media_type = "video" if self.test_type_combo.currentText().lower() == "video" else "image"
        w = self.test_w_spin.value()
        h = self.test_h_spin.value()
        dur = float(self.test_dur_spin.value())
        kw_count = self.test_kw_spin.value()
        fake_keywords = [f"tag_{i}" for i in range(kw_count)]

        if media_type == "image":
            fmt = "jpg" if prof.id in ("adobe_stock", "shutterstock") else "png"
            res = ProfileValidator.validate_image_spec(
                profile=prof,
                width=w,
                height=h,
                file_format=fmt,
                file_size_bytes=1024 * 1024 * 5,  # 5 MB test
                title="Test Abstract Procedural Background",
                keywords=fake_keywords,
            )
        else:
            res = ProfileValidator.validate_video_spec(
                profile=prof,
                width=w,
                height=h,
                duration_seconds=dur,
                fps=30,
                file_format="mp4",
                file_size_bytes=1024 * 1024 * 25,  # 25 MB test
                title="Test Abstract Looping Video",
                keywords=fake_keywords,
            )

        if res.is_valid and not res.has_warnings:
            self.result_box.setStyleSheet(
                "background-color: rgba(40, 201, 154, 0.12); border: 1px solid #28C99A; border-radius: 8px; padding: 12px;"
            )
            self.lbl_result_verdict.setStyleSheet("font-weight: 700; color: #28C99A; font-size: 13px; background: transparent;")
            self.lbl_result_verdict.setText(f"✓ PASS: Settings are fully compliant with {prof.platform_name} specifications!")
            mp = (w * h) / 1_000_000.0
            self.lbl_result_notes.setText(
                f"Output: {w}x{h} ({mp:.2f} MP) | {kw_count} keywords | Preset: {prof.name}"
            )
        elif res.is_valid and res.has_warnings:
            self.result_box.setStyleSheet(
                "background-color: rgba(244, 184, 96, 0.12); border: 1px solid #F4B860; border-radius: 8px; padding: 12px;"
            )
            self.lbl_result_verdict.setStyleSheet("font-weight: 700; color: #F4B860; font-size: 13px; background: transparent;")
            self.lbl_result_verdict.setText(f"⚠️ COMPLIANT WITH WARNINGS for {prof.platform_name}:")
            self.lbl_result_notes.setText("\n".join(f"• {w}" for w in res.warnings))
        else:
            self.result_box.setStyleSheet(
                "background-color: rgba(244, 107, 120, 0.12); border: 1px solid #F46B78; border-radius: 8px; padding: 12px;"
            )
            self.lbl_result_verdict.setStyleSheet("font-weight: 700; color: #F46B78; font-size: 13px; background: transparent;")
            self.lbl_result_verdict.setText(f"❌ NON-COMPLIANT for {prof.platform_name}:")
            all_issues = res.errors + res.warnings
            self.lbl_result_notes.setText("\n".join(f"• {err}" for err in all_issues))

    def _open_metadata_folder(self) -> None:
        meta_dir = DEFAULT_OUTPUT_ROOT / "metadata"
        meta_dir.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(meta_dir)))

    def _open_output_folder(self) -> None:
        DEFAULT_OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(DEFAULT_OUTPUT_ROOT)))


class DiscoveryView(QWidget):
    """Automatic procedural style discovery, safe DSL, and staging review."""

    candidate_published = Signal(str)  # Emits newly published style_id

    def __init__(self, db_conn: Optional[sqlite3.Connection] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._db_conn = db_conn
        self._repo = CandidateRepository(db_conn) if db_conn else None

        self._setup_ui()
        self.refresh_candidates()

    def _setup_ui(self) -> None:
        self.setStyleSheet("background-color: #080F21;")
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(16)

        # Header Title Row
        header_row = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("Style Discovery & Mutation Studio", self)
        title.setStyleSheet("font-size: 22px; font-weight: 700; color: #F3F6FF;")
        subtitle = QLabel(
            "Offline grammar-based procedural synthesis, safe AST math DSL formulas, and staged approval workflow.",
            self,
        )
        subtitle.setStyleSheet("color: #9BAEC9; font-size: 13px;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header_row.addLayout(title_box)
        header_row.addStretch()
        main_layout.addLayout(header_row)

        # Controls & Discovery Toolbar
        toolbar_card = QFrame(self)
        toolbar_card.setProperty("class", "elevatedCard")
        tb_layout = QHBoxLayout(toolbar_card)
        tb_layout.setContentsMargins(16, 12, 16, 12)
        tb_layout.setSpacing(12)

        tb_layout.addWidget(QLabel("Mode:", toolbar_card))
        self.mode_combo = QComboBox(toolbar_card)
        self.mode_combo.addItems([
            "🧬 Mixed Heuristics",
            "🔬 Parameter Mutation",
            "🧬 Genetic Crossover",
            "⚡ Pure Grammar Synthesis",
        ])
        tb_layout.addWidget(self.mode_combo)

        tb_layout.addWidget(QLabel("Category:", toolbar_card))
        self.cat_combo = QComboBox(toolbar_card)
        self.cat_combo.addItems(["All", "Abstract", "Waves", "Gradients", "Geometric", "Noise", "Ethereal"])
        tb_layout.addWidget(self.cat_combo)

        tb_layout.addWidget(QLabel("Count:", toolbar_card))
        self.count_combo = QComboBox(toolbar_card)
        self.count_combo.addItems(["4 Candidates", "8 Candidates", "2 Candidates"])
        tb_layout.addWidget(self.count_combo)

        self.generate_btn = QPushButton("🚀 Generate Novel Styles", toolbar_card)
        self.generate_btn.setProperty("class", "primaryBtn")
        self.generate_btn.clicked.connect(self._on_discover_clicked)
        tb_layout.addWidget(self.generate_btn)

        tb_layout.addStretch()

        self.status_lbl = QLabel("", toolbar_card)
        self.status_lbl.setStyleSheet("color: #38D9FF; font-weight: 500; font-size: 12px;")
        main_layout.addWidget(toolbar_card)

        # Gemini AI Assistant Prompt Card (Optional Creative Co-pilot)
        gemini_box = QFrame(self)
        gemini_box.setProperty("class", "elevatedCard")
        g_layout = QHBoxLayout(gemini_box)
        g_layout.setContentsMargins(16, 12, 16, 12)
        g_layout.setSpacing(10)

        g_icon = QLabel("✨ Gemini AI Concept Assistant:", gemini_box)
        g_icon.setStyleSheet("color: #C084FC; font-weight: 700; font-size: 13px;")
        g_layout.addWidget(g_icon)

        self.gemini_prompt_input = QLineEdit(gemini_box)
        self.gemini_prompt_input.setPlaceholderText(
            "Describe an artistic concept (e.g. 'Bioluminescent abyssal flow with emerald and deep cyan ripples')..."
        )
        self.gemini_prompt_input.returnPressed.connect(self._on_gemini_brainstorm_clicked)
        g_layout.addWidget(self.gemini_prompt_input, stretch=1)

        self.gemini_ask_btn = QPushButton("✨ Brainstorm Concept", gemini_box)
        self.gemini_ask_btn.setStyleSheet(
            "background-color: #7057FF; color: #FFFFFF; font-weight: 700; border-radius: 6px; padding: 6px 14px; border: none;"
        )
        self.gemini_ask_btn.clicked.connect(self._on_gemini_brainstorm_clicked)
        g_layout.addWidget(self.gemini_ask_btn)

        main_layout.addWidget(gemini_box)

        # Status Tabs (Staged Candidates vs Published vs Rejected)
        self.tabs = QTabWidget(self)
        self.tabs.setDocumentMode(True)
        self.tabs.addTab(QWidget(), "Staged Candidates (0)")
        self.tabs.addTab(QWidget(), "Published to Catalog (0)")
        self.tabs.addTab(QWidget(), "Rejected (0)")
        self.tabs.currentChanged.connect(self.refresh_candidates)
        main_layout.addWidget(self.tabs)

        # Scroll Area for Cards Grid
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        self.scroll_area.setStyleSheet("background: transparent;")

        self.container = QWidget()
        self.container.setStyleSheet("background: transparent;")
        self.grid_layout = QGridLayout(self.container)
        self.grid_layout.setSpacing(16)
        self.grid_layout.setContentsMargins(0, 8, 0, 8)
        self.grid_layout.setAlignment(Qt.AlignTop | Qt.AlignLeft)

        self.scroll_area.setWidget(self.container)
        main_layout.addWidget(self.scroll_area, stretch=1)

    def _get_active_status(self) -> str:
        idx = self.tabs.currentIndex()
        if idx == 1:
            return "published"
        elif idx == 2:
            return "rejected"
        return "staged"

    def refresh_candidates(self) -> None:
        if not self._repo:
            return

        # Update tab counts
        counts = self._repo.get_counts()
        self.tabs.setTabText(0, f"Staged Candidates ({counts.get('staged', 0)})")
        self.tabs.setTabText(1, f"Published to Catalog ({counts.get('published', 0)})")
        self.tabs.setTabText(2, f"Rejected ({counts.get('rejected', 0)})")

        # Clear existing cards
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        status = self._get_active_status()
        candidates = self._repo.list_candidates(status)

        if not candidates:
            self._show_empty_state(status)
            return

        cols = 3
        for idx, cand in enumerate(candidates):
            card = self._create_candidate_card(cand)
            r = idx // cols
            c = idx % cols
            self.grid_layout.addWidget(card, r, c)

    def _show_empty_state(self, status: str) -> None:
        card = QFrame(self.container)
        card.setProperty("class", "elevatedCard")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(30, 40, 30, 40)
        c_layout.setAlignment(Qt.AlignCenter)

        msg = QLabel(f"No {status.capitalize()} Style Candidates", card)
        msg.setStyleSheet("font-size: 16px; font-weight: 600; color: #38D9FF;")
        desc = QLabel(
            "Click '🚀 Generate Novel Styles' above to discover, mutate, and synthesize new procedural backgrounds!",
            card,
        )
        desc.setAlignment(Qt.AlignCenter)
        desc.setStyleSheet("color: #9BAEC9; font-size: 13px;")
        c_layout.addWidget(msg, alignment=Qt.AlignCenter)
        c_layout.addWidget(desc, alignment=Qt.AlignCenter)

        self.grid_layout.addWidget(card, 0, 0)

    def _create_candidate_card(self, cand: dict) -> QFrame:
        card = QFrame(self.container)
        card.setProperty("class", "elevatedCard")
        card.setFixedWidth(360)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        # Thumbnail Image (260x140)
        thumb_lbl = QLabel(card)
        thumb_lbl.setFixedSize(332, 160)
        thumb_lbl.setAlignment(Qt.AlignCenter)
        thumb_lbl.setStyleSheet("background-color: #060B18; border-radius: 8px; border: 1px solid #1E2D4A;")
        t_path = cand.get("thumbnail_path")
        if t_path and os.path.exists(t_path):
            pix = QPixmap(t_path)
            thumb_lbl.setPixmap(pix.scaled(332, 160, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            thumb_lbl.setText("🖼️ Preview Generating...")
            thumb_lbl.setStyleSheet("color: #9BAEC9; background-color: #060B18; border-radius: 8px;")
        layout.addWidget(thumb_lbl)

        # Title & Category
        title_box = QHBoxLayout()
        name_lbl = QLabel(str(cand.get("name")), card)
        name_lbl.setStyleSheet("font-size: 15px; font-weight: 700; color: #F3F6FF;")
        title_box.addWidget(name_lbl)
        title_box.addStretch()

        novelty = float(cand.get("novelty_score", 0.5))
        nov_badge = QLabel(f"NOVELTY: {novelty:.2f}", card)
        nov_color = "#34D399" if novelty >= 0.7 else "#F4B860"
        nov_badge.setStyleSheet(f"color: {nov_color}; font-weight: 700; font-size: 10px; background: rgba(52,211,153,0.1); padding: 3px 6px; border-radius: 4px;")
        title_box.addWidget(nov_badge)
        layout.addLayout(title_box)

        # Meta tags
        meta_row = QHBoxLayout()
        meta_row.setSpacing(6)
        fam_badge = QLabel(f"Family: {cand.get('family', 'Abstract').upper()}", card)
        fam_badge.setStyleSheet("color: #38D9FF; font-size: 10px; font-weight: 600; background: rgba(56,217,255,0.1); padding: 2px 6px; border-radius: 4px;")
        prov_badge = QLabel(f"{cand.get('provenance', 'procedural').upper()}", card)
        prov_badge.setStyleSheet("color: #C084FC; font-size: 10px; font-weight: 600; background: rgba(192,132,252,0.1); padding: 2px 6px; border-radius: 4px;")
        meta_row.addWidget(fam_badge)
        meta_row.addWidget(prov_badge)
        meta_row.addStretch()
        layout.addLayout(meta_row)

        # DSL Formula snippet
        dsl = str(cand.get("dsl_formula", ""))
        dsl_lbl = QLabel(f"Formula: {dsl}", card)
        dsl_lbl.setStyleSheet("color: #9BAEC9; font-size: 11px; font-family: monospace; background: rgba(0,0,0,0.25); padding: 4px 6px; border-radius: 4px;")
        dsl_lbl.setWordWrap(True)
        layout.addWidget(dsl_lbl)

        # Description
        desc_lbl = QLabel(str(cand.get("description", "")), card)
        desc_lbl.setStyleSheet("color: #9BAEC9; font-size: 12px;")
        desc_lbl.setWordWrap(True)
        layout.addWidget(desc_lbl)

        # Action Buttons
        status = cand.get("status", "staged")
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        if status == "staged":
            approve_btn = QPushButton("✅ Approve & Publish", card)
            approve_btn.setStyleSheet(
                "background-color: #059669; color: #FFFFFF; font-weight: 700; "
                "border: none; border-radius: 6px; padding: 7px 14px; font-size: 12px;"
            )
            approve_btn.clicked.connect(lambda _, cid=cand["id"]: self._on_approve_candidate(cid))

            reject_btn = QPushButton("❌ Reject", card)
            reject_btn.setStyleSheet(
                "background-color: transparent; color: #F87171; border: 1px solid #F87171; "
                "border-radius: 6px; padding: 6px 12px; font-weight: 600; font-size: 12px;"
            )
            reject_btn.clicked.connect(lambda _, cid=cand["id"]: self._on_reject_candidate(cid))

            btn_row.addWidget(approve_btn)
            btn_row.addWidget(reject_btn)
        elif status == "published":
            pub_lbl = QLabel("✓ Published to Main Catalog", card)
            pub_lbl.setStyleSheet("color: #34D399; font-weight: 600; font-size: 12px;")
            btn_row.addWidget(pub_lbl)
        else:
            rej_lbl = QLabel("✗ Rejected Candidate", card)
            rej_lbl.setStyleSheet("color: #F87171; font-weight: 600; font-size: 12px;")
            btn_row.addWidget(rej_lbl)

        layout.addLayout(btn_row)
        return card

    def _on_discover_clicked(self) -> None:
        if not self._db_conn:
            return

        self.generate_btn.setEnabled(False)
        self.status_lbl.setText("Synthesizing novel styles...")

        mode_text = self.mode_combo.currentText()
        mode = "mixed"
        if "Mutation" in mode_text:
            mode = "mutation"
        elif "Crossover" in mode_text:
            mode = "crossover"
        elif "Synthesis" in mode_text:
            mode = "synthesis"

        count_text = self.count_combo.currentText()
        count = 4
        if "8" in count_text:
            count = 8
        elif "2" in count_text:
            count = 2

        cat_text = self.cat_combo.currentText()
        cat = None if cat_text == "All" else cat_text

        try:
            engine = StyleDiscoveryEngine(self._db_conn)
            discovered = engine.discover_batch(count=count, category=cat, mode=mode)
            self.status_lbl.setText(f"✓ Discovered {len(discovered)} novel candidates!")
            self.tabs.setCurrentIndex(0)
            self.refresh_candidates()
        except Exception as e:
            self.status_lbl.setText(f"Error: {e}")
        finally:
            self.generate_btn.setEnabled(True)

    def _on_approve_candidate(self, candidate_id: str) -> None:
        if self._repo and self._repo.approve_candidate(candidate_id):
            self.status_lbl.setText("✓ Candidate published to Style Collections!")
            self.candidate_published.emit(candidate_id)
            self.refresh_candidates()

    def _on_reject_candidate(self, candidate_id: str) -> None:
        if self._repo and self._repo.reject_candidate(candidate_id):
            self.status_lbl.setText("Candidate rejected.")
            self.refresh_candidates()

    def _on_gemini_brainstorm_clicked(self) -> None:
        if not self._db_conn:
            return
        prompt = self.gemini_prompt_input.text().strip()
        if not prompt:
            self.status_lbl.setText("Please enter an artistic concept description.")
            return

        self.gemini_ask_btn.setEnabled(False)
        self.status_lbl.setText("Gemini is synthesizing concept...")

        try:
            from infrastructure.db.repositories import SettingsRepository
            settings_repo = SettingsRepository(self._db_conn)
            saved_key = settings_repo.get("gemini_api_key", "")

            client = GeminiClient(GeminiConfig(api_key=saved_key))
            generator = GeminiConceptGenerator(client, self._db_conn)
            cand = generator.generate_and_stage_concept(
                prompt=prompt,
                category=None,
                mock_mode=not client.is_available(),
            )
            self.status_lbl.setText(f"✓ AI Concept '{cand.name}' staged for review!")
            self.tabs.setCurrentIndex(0)
            self.refresh_candidates()
            self.gemini_prompt_input.clear()
        except Exception as e:
            self.status_lbl.setText(f"Gemini error: {e}")
        finally:
            self.gemini_ask_btn.setEnabled(True)


