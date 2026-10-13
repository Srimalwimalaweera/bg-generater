"""Automated UI screenshot capture utility for Phase 6 verification (Export Profiles & Library)."""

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
            # Navigate to Export Profiles Studio
            window._navigate_to("export_profiles")
            QTimer.singleShot(800, on_tick)

        elif step == 2:
            # Capture Export Profiles Studio with Adobe Stock active and compliance inspector
            pix = window.grab()
            out_path = SCREENSHOT_DIR / "phase6_export_profiles_adobe.png"
            pix.save(str(out_path))
            print(f"[CAPTURE] Saved: {out_path}")

            # Switch to Shutterstock in Export Profiles
            export_view = window.view_export
            if export_view and hasattr(export_view, "_select_profile"):
                export_view._select_profile("shutterstock")
            QTimer.singleShot(800, on_tick)

        elif step == 3:
            # Capture Export Profiles Studio with Shutterstock active
            pix = window.grab()
            out_path = SCREENSHOT_DIR / "phase6_export_profiles_shutterstock.png"
            pix.save(str(out_path))
            print(f"[CAPTURE] Saved: {out_path}")

            # Navigate to Quick Generate to show Export Profile dropdown
            window._navigate_to("quick_generate")
            QTimer.singleShot(800, on_tick)

        elif step == 4:
            # Capture Quick Generate with Export Profile selector
            pix = window.grab()
            out_path = SCREENSHOT_DIR / "phase6_quick_generate.png"
            pix.save(str(out_path))
            print(f"[CAPTURE] Saved: {out_path}")

            # Navigate to My Library to show item cards with Meta button
            window._navigate_to("library")
            QTimer.singleShot(800, on_tick)

        elif step == 5:
            # Capture My Library
            pix = window.grab()
            out_path = SCREENSHOT_DIR / "phase6_library.png"
            pix.save(str(out_path))
            print(f"[CAPTURE] Saved: {out_path}")

            print("[CAPTURE] Phase 6 screenshots complete.")
            app.quit()

    QTimer.singleShot(600, on_tick)
    sys.exit(app.exec())


if __name__ == "__main__":
    capture_flow()
