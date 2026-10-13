"""Automated UI screenshot capture utility for Phase 5 verification (Gemini AI Assistant & Settings)."""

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
            # Navigate to Style Discovery to see Gemini prompt card and staged AI proposal
            window._navigate_to("discovery")
            QTimer.singleShot(800, on_tick)

        elif step == 2:
            # Capture Style Discovery Studio with Gemini assistant prompt bar
            pix = window.grab()
            out_path = SCREENSHOT_DIR / "phase5_gemini_discovery.png"
            pix.save(str(out_path))
            print(f"[CAPTURE] Saved: {out_path}")

            # Navigate to Settings to see Optional Gemini API Key section
            window._navigate_to("settings")
            QTimer.singleShot(800, on_tick)

        elif step == 3:
            # Capture Settings View
            pix = window.grab()
            out_path = SCREENSHOT_DIR / "phase5_settings.png"
            pix.save(str(out_path))
            print(f"[CAPTURE] Saved: {out_path}")

            print("[CAPTURE] Phase 5 verification captures complete.")
            app.quit()

    QTimer.singleShot(500, on_tick)
    app.exec()


if __name__ == "__main__":
    capture_flow()
