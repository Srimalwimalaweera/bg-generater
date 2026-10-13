"""Automated UI screenshot capture utility for Phase 4 verification (Style Discovery & Safe DSL)."""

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
            # Navigate to Style Discovery
            window._navigate_to("discovery")
            QTimer.singleShot(800, on_tick)

        elif step == 2:
            # Capture Style Discovery Studio with staged candidate cards
            pix = window.grab()
            out_path = SCREENSHOT_DIR / "phase4_discovery.png"
            pix.save(str(out_path))
            print(f"[CAPTURE] Saved: {out_path}")

            # Navigate to Style Collections to see live count increment (All Styles (13))
            window._navigate_to("styles")
            QTimer.singleShot(800, on_tick)

        elif step == 3:
            # Capture Style Collections View
            pix = window.grab()
            out_path = SCREENSHOT_DIR / "phase4_styles.png"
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
            out_path = SCREENSHOT_DIR / "phase4_dashboard.png"
            pix.save(str(out_path))
            print(f"[CAPTURE] Saved: {out_path}")

            print("[CAPTURE] Phase 4 verification captures complete.")
            app.quit()

    QTimer.singleShot(500, on_tick)
    app.exec()


if __name__ == "__main__":
    capture_flow()
