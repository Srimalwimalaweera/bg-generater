"""Style Collections view with live independent count tabs and working procedural gallery.

Implements MASTER_SPEC §20:
- Top tabs: 'All Styles', 'Video Motion Styles', 'Image Styles' with live independent counts.
- Search, category filter, sorting, favorites toggle.
- Responsive grid of genuine procedural cards.
- Interactive Style Details drawer/modal.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.ui.widgets.motion_thumbnail_card import MotionThumbnailCard
from app.ui.widgets.static_thumbnail_card import StaticThumbnailCard
from infrastructure.db.repositories import StyleRepository


class StyleDetailsDialog(QDialog):
    """Modal dialog displaying detailed style parameters and generator specification."""

    def __init__(self, style_data: Dict, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.style_data = style_data
        self.setWindowTitle(f"Style Details — {style_data.get('name', 'Style')}")
        self.setFixedSize(480, 420)
        self.setStyleSheet("background-color: #0C162B; color: #F3F6FF;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        # Title
        title_label = QLabel(str(style_data.get("name")), self)
        title_label.setStyleSheet("font-size: 18px; font-weight: 700; color: #38D9FF;")
        layout.addWidget(title_label)

        desc_label = QLabel(str(style_data.get("description", "")), self)
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("color: #9BAEC9; font-size: 13px;")
        layout.addWidget(desc_label)

        # Specs form
        form = QFormLayout()
        form.setSpacing(10)

        form.addRow("Family:", QLabel(str(style_data.get("family", "")).title()))
        form.addRow("Category:", QLabel(str(style_data.get("category", ""))))
        form.addRow("Media Compatibility:", QLabel(str(style_data.get("media_type", "")).upper()))
        form.addRow("Default Seed:", QLabel(str(style_data.get("default_seed", 42891))))

        layout.addLayout(form)

        # Parameters Box
        params_box = QFrame(self)
        params_box.setStyleSheet("background-color: #111E35; border: 1px solid #263956; border-radius: 8px; padding: 10px;")
        params_layout = QVBoxLayout(params_box)
        params_title = QLabel("Configurable Parameters (Pydantic Schema):")
        params_title.setStyleSheet("font-weight: 600; color: #38D9FF;")
        params_layout.addWidget(params_title)

        params_dict = style_data.get("parameters", {})
        if params_dict:
            for p_name, p_info in params_dict.items():
                p_desc = p_info.get("description", "") if isinstance(p_info, dict) else ""
                param_row = QLabel(f"• <b>{p_name}</b>: {p_desc}")
                param_row.setStyleSheet("color: #F3F6FF; font-size: 12px;")
                params_layout.addWidget(param_row)
        else:
            params_layout.addWidget(QLabel("Standard harmonic parameters"))

        layout.addWidget(params_box)

        layout.addStretch()

        close_btn = QPushButton("Close", self)
        close_btn.setProperty("class", "primaryBtn")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)


class StylesView(QWidget):
    """Style Collections main view with tabs, search, filters, and cards grid."""

    generate_style_requested = Signal(str)

    def __init__(self, db_conn: sqlite3.Connection, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._db_conn = db_conn
        self._repo = StyleRepository(db_conn)
        self._cards: List[QWidget] = []

        self._setup_ui()
        self.refresh_catalog()

    def _setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(16)

        # Header Title Row
        header_row = QHBoxLayout()
        title_box = QVBoxLayout()
        view_title = QLabel("Style Collections", self)
        view_title.setStyleSheet("font-size: 22px; font-weight: 700; color: #F3F6FF;")
        view_subtitle = QLabel("Browse genuine procedural styles with live counts and working motion loops.", self)
        view_subtitle.setStyleSheet("color: #9BAEC9; font-size: 13px;")
        title_box.addWidget(view_title)
        title_box.addWidget(view_subtitle)
        header_row.addLayout(title_box)
        header_row.addStretch()
        main_layout.addLayout(header_row)

        # Filter and Search Bar
        filter_bar = QHBoxLayout()
        filter_bar.setSpacing(12)

        self.search_input = QLineEdit(self)
        self.search_input.setPlaceholderText("🔍  Search styles by name, category, or keyword...")
        self.search_input.setFixedWidth(300)
        self.search_input.textChanged.connect(self.refresh_catalog)
        filter_bar.addWidget(self.search_input)

        filter_bar.addWidget(QLabel("Category:", self))
        self.category_combo = QComboBox(self)
        self.category_combo.addItems([
            "All", "Gradients", "Atmospheric", "Abstract", "Geometric", "Cosmic", "Cyber", "Minimal"
        ])
        self.category_combo.currentTextChanged.connect(self.refresh_catalog)
        filter_bar.addWidget(self.category_combo)

        filter_bar.addWidget(QLabel("Sort:", self))
        self.sort_combo = QComboBox(self)
        self.sort_combo.addItems(["Name (A-Z)", "Name (Z-A)", "Category"])
        self.sort_combo.currentTextChanged.connect(self.refresh_catalog)
        filter_bar.addWidget(self.sort_combo)

        self.fav_only_cb = QCheckBox("★ Favorites Only", self)
        self.fav_only_cb.setStyleSheet("color: #F4B860; font-weight: 500;")
        self.fav_only_cb.toggled.connect(self.refresh_catalog)
        filter_bar.addWidget(self.fav_only_cb)

        filter_bar.addStretch()
        main_layout.addLayout(filter_bar)

        # Top Tabs Bar (Live Counts in Tab Headers!)
        self.tabs = QTabWidget(self)
        self.tabs.setDocumentMode(True)
        self.tabs.addTab(QWidget(), "All Styles (0)")
        self.tabs.addTab(QWidget(), "Video Motion Styles (0)")
        self.tabs.addTab(QWidget(), "Image Styles (0)")
        self.tabs.currentChanged.connect(self.refresh_catalog)
        main_layout.addWidget(self.tabs)

        # Scroll Area for Cards
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        self.scroll_area.setStyleSheet("background: transparent;")

        self.grid_container = QWidget()
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setContentsMargins(0, 8, 0, 8)
        self.grid_layout.setSpacing(16)
        self.grid_layout.setAlignment(Qt.AlignTop | Qt.AlignLeft)

        self.scroll_area.setWidget(self.grid_container)
        main_layout.addWidget(self.scroll_area, stretch=1)

    def refresh_catalog(self) -> None:
        """Fetches styles and updates live counts and card grid."""
        # Update live counts dynamically
        counts = self._repo.get_counts()
        self.tabs.setTabText(0, f"All Styles ({counts['all']})")
        self.tabs.setTabText(1, f"Video Motion Styles ({counts['video']})")
        self.tabs.setTabText(2, f"Image Styles ({counts['image']})")

        # Determine media type filter from selected tab
        tab_idx = self.tabs.currentIndex()
        media_type = "all" if tab_idx == 0 else ("video" if tab_idx == 1 else "image")

        cat = self.category_combo.currentText()
        search = self.search_input.text().strip()
        fav_only = self.fav_only_cb.isChecked()

        sort_map = {
            "Name (A-Z)": "name_asc",
            "Name (Z-A)": "name_desc",
            "Category": "category",
        }
        sort_by = sort_map.get(self.sort_combo.currentText(), "name_asc")

        # Query database
        styles = self._repo.list_styles(
            media_type=media_type,
            category=cat,
            search_query=search,
            favorites_only=fav_only,
            sort_by=sort_by,
        )

        # Clear existing cards
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self._cards.clear()

        # Populate grid
        columns = 3  # 3 cards per row
        for idx, style_data in enumerate(styles):
            row = idx // columns
            col = idx % columns
            m_type = style_data.get("media_type", "image")

            # For video-capable styles in Motion tab or All tab with video capability, instantiate Motion card
            if m_type in ("video", "both") and tab_idx != 2:
                card = MotionThumbnailCard(style_data, self.grid_container)
            else:
                card = StaticThumbnailCard(style_data, self.grid_container)

            card.favorite_toggled.connect(self._on_fav_toggle)
            card.generate_requested.connect(self._on_generate_style)
            card.details_requested.connect(self._show_style_details)

            self.grid_layout.addWidget(card, row, col)
            self._cards.append(card)

        # Empty state if no styles match
        if not styles:
            empty_label = QLabel("No procedural styles match your current filter criteria.", self.grid_container)
            empty_label.setStyleSheet("color: #9BAEC9; font-size: 14px; padding: 40px;")
            self.grid_layout.addWidget(empty_label, 0, 0, 1, columns)

    def _on_fav_toggle(self, style_id: str, new_state: bool) -> None:
        self._repo.toggle_favorite(style_id)
        # Refresh live counts and cards
        self.refresh_catalog()

    def _on_generate_style(self, style_id: str) -> None:
        self.generate_style_requested.emit(style_id)

    def _show_style_details(self, style_id: str) -> None:
        style_data = self._repo.get_style(style_id)
        if style_data:
            dialog = StyleDetailsDialog(style_data, self)
            dialog.exec()
