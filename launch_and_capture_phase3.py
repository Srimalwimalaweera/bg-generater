"""Automated UI screenshot capture utility for Phase 3 verification (Motion & Video)."""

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
            # Navigate to Quick Generate and select Looping Video (MP4)
            window._navigate_to("quick_generate")
            quick_view = window.view_map.get("quick_generate")
            if quick_view and hasattr(quick_view, "media_type_combo"):
                quick_view.media_type_combo.setCurrentText("Looping Video (MP4)")
            QTimer.singleShot(800, on_tick)

        elif step == 2:
            # Capture Quick Generate View with Video controls (Duration, FPS)
            pix = window.grab()
            out_path = SCREENSHOT_DIR / "phase3_quick_generate.png"
            pix.save(str(out_path))
            print(f"[CAPTURE] Saved: {out_path}")

            # Navigate to My Library and refresh items
            window._navigate_to("library")
            if hasattr(window, "view_library"):
                window.view_library.refresh_items()
            QTimer.singleShot(800, on_tick)

        elif step == 3:
            # Capture My Library View with generated video cards, badges, and thumbnails
            pix = window.grab()
            out_path = SCREENSHOT_DIR / "phase3_library.png"
            pix.save(str(out_path))
            print(f"[CAPTURE] Saved: {out_path}")

            # Navigate to Dashboard
            window._navigate_to("dashboard")
            if hasattr(window, "view_dashboard"):
                window.view_dashboard.refresh_metrics()
            QTimer.singleShot(600, on_tick)

        elif step == 4:
            # Capture Dashboard
            pix = window.grab()
            out_path = SCREENSHOT_DIR / "phase3_dashboard.png"
            pix.save(str(out_path))
            print(f"[CAPTURE] Saved: {out_path}")

            print("[CAPTURE] Phase 3 verification captures complete.")
            app.quit()

    QTimer.singleShot(500, on_tick)
    app.exec()


if __name__ == "__main__":
    capture_flow()
