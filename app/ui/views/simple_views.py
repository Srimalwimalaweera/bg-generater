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
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.discovery.discovery_engine import StyleDiscoveryEngine
from core.export.export_manager import DEFAULT_OUTPUT_ROOT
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


