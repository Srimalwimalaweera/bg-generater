"""Main application window for Background Studio.

Coordinates sidebar navigation, view switching, theme styling, and status reporting.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, Optional
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from app.ui.themes.dark_theme import DARK_THEME_QSS, LIGHT_THEME_QSS
from app.ui.views.dashboard_view import DashboardView
from app.ui.views.quick_generate_view import QuickGenerateView
from app.ui.views.settings_view import SettingsView
from app.ui.views.simple_views import DiscoveryView, ExportProfilesView, HistoryView, LibraryView
from app.ui.views.styles_view import StylesView
from core.acceleration.fallback_manager import BackendOrchestrator


class MainWindow(QMainWindow):
    """Primary desktop window hosting navigation and views."""

    def __init__(
        self,
        db_conn: sqlite3.Connection,
        orchestrator: BackendOrchestrator,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._db_conn = db_conn
        self._orchestrator = orchestrator

        self.setWindowTitle("Background Studio — Procedural Stock Generator")
        self.resize(1280, 800)
        self.setMinimumSize(1024, 680)

        self._setup_ui()
        self._apply_theme("dark")

    def _setup_ui(self) -> None:
        root_widget = QWidget(self)
        root_layout = QHBoxLayout(root_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # 1. Left Sidebar Frame
        sidebar_frame = QFrame(root_widget)
        sidebar_frame.setObjectName("sidebarFrame")
        sidebar_frame.setFixedWidth(240)
        sidebar_layout = QVBoxLayout(sidebar_frame)
        sidebar_layout.setContentsMargins(14, 20, 14, 16)
        sidebar_layout.setSpacing(6)

        # App Brand Header
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        app_title = QLabel("BACKGROUND STUDIO", sidebar_frame)
        app_title.setObjectName("appTitle")
        app_subtitle = QLabel("PROCEDURAL SYNTHESIS", sidebar_frame)
        app_subtitle.setObjectName("appSubtitle")
        title_box.addWidget(app_title)
        title_box.addWidget(app_subtitle)
        sidebar_layout.addLayout(title_box)

        sidebar_layout.addSpacing(16)

        # Navigation Buttons Group
        self.nav_btn_group = QButtonGroup(self)
        self.nav_btn_group.setExclusive(True)

        self.nav_buttons: Dict[str, QPushButton] = {}
        destinations = [
            ("dashboard", "🏠  Dashboard"),
            ("quick_generate", "⚡  Quick Generate"),
            ("styles", "🎨  Style Collections"),
            ("image_styles", "🖼️  Image Styles"),
            ("video_styles", "🎬  Video Motion Styles"),
            ("library", "📁  My Library"),
            ("history", "⏱️  Batch History"),
            ("export_profiles", "📦  Export Profiles"),
            ("discovery", "🧬  Style Discovery"),
            ("settings", "⚙️  Settings"),
        ]

        for dest_id, dest_label in destinations:
            btn = QPushButton(dest_label, sidebar_frame)
            btn.setProperty("class", "navBtn")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, d=dest_id: self._navigate_to(d))
            self.nav_btn_group.addButton(btn)
            self.nav_buttons[dest_id] = btn
            sidebar_layout.addWidget(btn)

        sidebar_layout.addStretch()

        # Version & Engine Status Info
        engine_badge = QLabel("Engine: Hybrid CPU/GPU", sidebar_frame)
        engine_badge.setStyleSheet("color: #38D9FF; font-size: 11px; font-weight: 600;")
        sidebar_layout.addWidget(engine_badge)

        v_lbl = QLabel("v0.1.0 Baseline (Phase 1)", sidebar_frame)
        v_lbl.setStyleSheet("color: #9BAEC9; font-size: 11px;")
        sidebar_layout.addWidget(v_lbl)

        root_layout.addWidget(sidebar_frame)

        # 2. Central Views Stack
        self.stack = QStackedWidget(root_widget)

        # Initialize View Instances
        self.view_dashboard = DashboardView(self._db_conn, self._orchestrator, self.stack)
        self.view_quick_gen = QuickGenerateView(self._db_conn, self._orchestrator, self.stack)
        self.view_styles = StylesView(self._db_conn, self.stack)
        self.view_library = LibraryView(self._db_conn, self.stack)
        self.view_history = HistoryView(self._db_conn, self.stack)
        self.view_export = ExportProfilesView(self.stack)
        self.view_discovery = DiscoveryView(self._db_conn, self.stack)
        self.view_settings = SettingsView(self._db_conn, self._orchestrator, self.stack)

        # Connect inter-view signals
        self.view_dashboard.navigate_to.connect(self._navigate_to)
        self.view_styles.generate_style_requested.connect(self._on_style_selected_for_generation)
        self.view_library.rerender_requested.connect(self._on_rerender_requested)
        self.view_quick_gen.item_saved.connect(self._on_item_saved)
        self.view_discovery.candidate_published.connect(self._on_candidate_published)
        self.view_settings.theme_changed.connect(self._apply_theme)
        self.view_settings.settings_saved.connect(self._on_settings_saved)

        # Register Views in Stack
        self.view_map = {
            "dashboard": self.view_dashboard,
            "quick_generate": self.view_quick_gen,
            "styles": self.view_styles,
            "image_styles": self.view_styles,
            "video_styles": self.view_styles,
            "library": self.view_library,
            "history": self.view_history,
            "export_profiles": self.view_export,
            "discovery": self.view_discovery,
            "settings": self.view_settings,
        }

        for view in [
            self.view_dashboard,
            self.view_quick_gen,
            self.view_styles,
            self.view_library,
            self.view_history,
            self.view_export,
            self.view_discovery,
            self.view_settings,
        ]:
            self.stack.addWidget(view)

        root_layout.addWidget(self.stack, stretch=1)
        self.setCentralWidget(root_widget)

        # Status Bar
        self.status_bar = QStatusBar(self)
        self.setStatusBar(self.status_bar)
        self._update_status_bar()

        # Start on Dashboard
        self._navigate_to("dashboard")

    def _navigate_to(self, dest_id: str) -> None:
        """Switches view and updates sidebar checked state."""
        if dest_id in self.nav_buttons:
            self.nav_buttons[dest_id].setChecked(True)

        if dest_id == "image_styles":
            self.stack.setCurrentWidget(self.view_styles)
            self.view_styles.tabs.setCurrentIndex(2)  # Image tab
            self.view_styles.refresh_catalog()
        elif dest_id == "video_styles":
            self.stack.setCurrentWidget(self.view_styles)
            self.view_styles.tabs.setCurrentIndex(1)  # Video tab
            self.view_styles.refresh_catalog()
        elif dest_id == "styles":
            self.stack.setCurrentWidget(self.view_styles)
            self.view_styles.tabs.setCurrentIndex(0)  # All styles tab
            self.view_styles.refresh_catalog()
        elif dest_id == "library":
            self.stack.setCurrentWidget(self.view_library)
            self.view_library.refresh_items()
        elif dest_id == "history":
            self.stack.setCurrentWidget(self.view_history)
            self.view_history.refresh_jobs()
        elif dest_id == "discovery":
            self.stack.setCurrentWidget(self.view_discovery)
            self.view_discovery.refresh_candidates()
        elif dest_id in self.view_map:
            target_widget = self.view_map[dest_id]
            self.stack.setCurrentWidget(target_widget)
            if hasattr(target_widget, "refresh_metrics"):
                target_widget.refresh_metrics()

    def _on_style_selected_for_generation(self, style_id: str) -> None:
        self.view_quick_gen.select_style_by_id(style_id)
        self._navigate_to("quick_generate")

    def _on_rerender_requested(self, style_id: str, seed: int) -> None:
        self.view_quick_gen.set_seed_and_style(style_id, seed)
        self._navigate_to("quick_generate")

    def _on_item_saved(self, item_dict: dict) -> None:
        self.view_dashboard.refresh_metrics()

    def _on_candidate_published(self, style_id: str) -> None:
        self.view_styles.refresh_catalog()
        self.view_dashboard.refresh_metrics()
        self.status_bar.showMessage(f"Style '{style_id}' successfully published to collections!", 4000)

    def _apply_theme(self, theme_name: str) -> None:
        if theme_name == "light":
            self.setStyleSheet(LIGHT_THEME_QSS)
        else:
            self.setStyleSheet(DARK_THEME_QSS)

    def _on_settings_saved(self) -> None:
        self._update_status_bar()
        self.view_dashboard.refresh_metrics()

    def _update_status_bar(self) -> None:
        caps = self._orchestrator.get_active_backend().get_capabilities()
        primary_gpu = self._orchestrator.hardware_profile.primary_gpu
        gpu_str = primary_gpu.name if primary_gpu else "No Dedicated GPU"
        self.status_bar.showMessage(
            f"Active Backend: {caps.display_name}  |  GPU: {gpu_str}  |  SQLite WAL: Active  |  Zero Cloud API"
        )
