"""Automated UI screenshot capture utility for Phase 1 verification.

Boots the real application, navigates between views, renders genuine procedural cards,
and saves actual PNG screenshots for Phase 1 verification report.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from main import create_app

SCREENSHOT_DIR = Path("docs") / "screenshots"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)


def capture_flow():
    app, window = create_app()
    window.resize(1280, 800)
    window.show()

    step = 0

    def on_tick():
        nonlocal step
        step += 1

        if step == 1:
            # Let initial layout paint Dashboard
            pix = window.grab()
            out_path = SCREENSHOT_DIR / "phase1_dashboard.png"
            pix.save(str(out_path))
            print(f"[CAPTURE] Saved: {out_path}")

            # Navigate to Style Collections
            window._navigate_to("styles")
            QTimer.singleShot(600, on_tick)

        elif step == 2:
            # Capture Style Collections with cards
            pix = window.grab()
            out_path = SCREENSHOT_DIR / "phase1_style_collections.png"
            pix.save(str(out_path))
            print(f"[CAPTURE] Saved: {out_path}")

            # Navigate to Settings
            window._navigate_to("settings")
            QTimer.singleShot(400, on_tick)

        elif step == 3:
            # Capture Settings
            pix = window.grab()
            out_path = SCREENSHOT_DIR / "phase1_settings.png"
            pix.save(str(out_path))
            print(f"[CAPTURE] Saved: {out_path}")

            # Exit cleanly
            QTimer.singleShot(200, app.quit)

    QTimer.singleShot(500, on_tick)
    sys.exit(app.exec())


if __name__ == "__main__":
    capture_flow()
