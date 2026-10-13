"""Application entrypoint for Background Studio.

Initializes the database, runs migrations, seeds procedural styles,
probes system hardware, and launches the PySide6 desktop interface.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from app.ui.main_window import MainWindow
from core.acceleration.fallback_manager import BackendOrchestrator
from core.acceleration.hardware_detector import get_hardware_profile
from core.styles.registry import seed_database_catalog
from infrastructure.db.connection import DatabaseManager
from infrastructure.db.migrations import apply_migrations


def create_app() -> tuple[QApplication, MainWindow]:
    """Factory function for testing and standalone execution."""
    # High DPI scaling attributes are automatic in Qt 6
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
    app.setApplicationName("Background Studio")
    app.setOrganizationName("BackgroundStudio")

    # Set modern default font
    font = QFont("Segoe UI", 10)
    app.setFont(font)

    # 1. Initialize SQLite Database
    db_manager = DatabaseManager()
    conn = db_manager.get_connection()

    # 2. Apply Migrations & Seed Procedural Catalog
    apply_migrations(conn)
    seed_database_catalog(conn)

    # 3. Probe Hardware & Initialize Acceleration Orchestrator
    hw_profile = get_hardware_profile()
    orchestrator = BackendOrchestrator(hardware_profile=hw_profile)

    # 4. Construct Main Window
    window = MainWindow(db_conn=conn, orchestrator=orchestrator)
    return app, window


def main() -> int:
    app, window = create_app()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
