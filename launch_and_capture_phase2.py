"""Automated UI screenshot capture utility for Phase 2 verification."""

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
            # Navigate to Quick Generate
            window._navigate_to("quick_generate")
            QTimer.singleShot(800, on_tick)

        elif step == 2:
            # Capture Quick Generate View with Live Procedural Canvas Preview
            pix = window.grab()
            out_path = SCREENSHOT_DIR / "phase2_quick_generate.png"
            pix.save(str(out_path))
            print(f"[CAPTURE] Saved: {out_path}")

            # Navigate to My Library
            window._navigate_to("library")
            QTimer.singleShot(800, on_tick)

        elif step == 3:
            # Capture My Library View with generated item cards, badges, and thumbnails
            pix = window.grab()
            out_path = SCREENSHOT_DIR / "phase2_library.png"
            pix.save(str(out_path))
            print(f"[CAPTURE] Saved: {out_path}")

            # Navigate to Dashboard to see updated stats
            window._navigate_to("dashboard")
            QTimer.singleShot(600, on_tick)

        elif step == 4:
            # Capture Dashboard
            pix = window.grab()
            out_path = SCREENSHOT_DIR / "phase2_dashboard.png"
            pix.save(str(out_path))
            print(f"[CAPTURE] Saved: {out_path}")

            print("[CAPTURE] Phase 2 verification captures complete.")
            app.quit()

    QTimer.singleShot(500, on_tick)
    app.exec()


if __name__ == "__main__":
    capture_flow()
