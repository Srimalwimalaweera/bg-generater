"""Generates real sample looping MP4 videos using BatchRenderWorker into the app database and library."""

import logging
import sqlite3
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.acceleration.fallback_manager import BackendOrchestrator
from core.export.export_manager import ExportManager
from core.jobs.batch_worker import BatchRenderWorker
from infrastructure.db.migrations import apply_migrations

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

db_path = Path.home() / ".background_studio" / "background_studio.db"
db_path.parent.mkdir(parents=True, exist_ok=True)
conn = sqlite3.connect(db_path)
apply_migrations(conn)

orchestrator = BackendOrchestrator()
export_mgr = ExportManager(conn)

styles_to_render = [
    ("aurora_borealis", "Aurora Waves", "Ethereal", 42001),
    ("wave_ribbons", "Harmonic Wave Ribbons", "Abstract", 77102),
]

for style_id, name, cat, seed in styles_to_render:
    print(f"\n>>> Generating Video for style '{name}' (seed {seed})...")
    worker = BatchRenderWorker(
        style_id=style_id,
        style_name=name,
        category=cat,
        quantity=1,
        width=640,
        height=360,
        base_seed=seed,
        orchestrator=orchestrator,
        db_conn=conn,
        export_manager=export_mgr,
        media_type="video",
        duration_seconds=3.0,
        fps=30,
        video_codec="libx264",
    )

    worker.signals.frame_progress.connect(
        lambda item_i, cur, total: print(f"[{name}] Frame {cur}/{total} encoded...", end="\r")
    )
    worker.signals.item_completed.connect(
        lambda item: print(f"\n[Completed] Video: {item['filepath']} (Thumbnail: {item['thumbnail_path']})")
    )
    worker.run()

print("\nAll sample videos generated successfully!")
