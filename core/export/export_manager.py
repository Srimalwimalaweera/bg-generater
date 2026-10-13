"""Export manager handling atomic collision-safe file writes, metadata CSVs, and database registration."""

from __future__ import annotations

import csv
import json
import os
import sqlite3
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional
import numpy as np
from PIL import Image

from core.quality.qa_pipeline import QAReport


DEFAULT_OUTPUT_ROOT = Path.home() / "Downloads" / "BackgroundStudio"


@dataclass
class ExportedMediaResult:
    item_id: str
    filepath: Path
    thumbnail_path: Path
    qa_report: QAReport
    file_size_bytes: int


class ExportManager:
    """Manages atomic image saving, thumbnails, and metadata sidecars."""

    def __init__(self, db_conn: sqlite3.Connection, output_root: Optional[Path] = None):
        self._db_conn = db_conn
        self.output_root = output_root or DEFAULT_OUTPUT_ROOT
        self.images_dir = self.output_root / "images"
        self.videos_dir = self.output_root / "videos"
        self.previews_dir = self.output_root / "previews"
        self.metadata_dir = self.output_root / "metadata"

        self.images_dir.mkdir(parents=True, exist_ok=True)
        self.videos_dir.mkdir(parents=True, exist_ok=True)
        self.previews_dir.mkdir(parents=True, exist_ok=True)
        self.metadata_dir.mkdir(parents=True, exist_ok=True)

    def export_image(
        self,
        image_array: np.ndarray,
        style_id: str,
        style_name: str,
        category: str,
        seed: int,
        batch_index: int,
        qa_report: QAReport,
        backend_name: str = "CPU",
        file_format: str = "PNG",
    ) -> ExportedMediaResult:
        """Atomically saves the generated image, writes thumbnail, and records to SQLite."""
        h, w = image_array.shape[:2]
        item_id = str(uuid.uuid4())[:8]

        # Collision-safe filename
        filename = f"BG_{style_id}_{seed}_{w}x{h}_{batch_index:03d}_{item_id}.{file_format.lower()}"
        target_path = self.images_dir / filename
        temp_path = self.images_dir / f"{filename}.tmp"

        # 1. Atomic write: save to .tmp first
        pil_image = Image.fromarray(image_array)
        if file_format.upper() == "JPG" or file_format.upper() == "JPEG":
            pil_image.save(temp_path, format="JPEG", quality=95)
        else:
            pil_image.save(temp_path, format="PNG", compress_level=4)

        # Atomic replace
        os.replace(temp_path, target_path)
        file_size = target_path.stat().st_size

        # 2. Thumbnail creation (260x140)
        thumb_filename = f"thumb_{target_path.stem}.png"
        thumb_path = self.previews_dir / thumb_filename
        thumb_image = pil_image.resize((260, 140), Image.Resampling.LANCZOS)
        thumb_image.save(thumb_path, format="PNG")

        # 3. Register in SQLite media_items
        sql_media = """
        INSERT INTO media_items (
            id, filename, media_type, style_id, seed, width, height,
            filepath, thumbnail_path, phash, dhash, colorhash,
            file_size_bytes, render_backend, qa_status, provenance
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """
        with self._db_conn:
            self._db_conn.execute(
                sql_media,
                (
                    item_id,
                    filename,
                    "image",
                    style_id,
                    seed,
                    w,
                    h,
                    str(target_path),
                    str(thumb_path),
                    qa_report.signature.phash,
                    qa_report.signature.dhash,
                    qa_report.signature.colorhash,
                    file_size,
                    backend_name,
                    qa_report.verdict,
                    "procedural",
                ),
            )

        # 4. Record QA Report in SQLite
        report_id = str(uuid.uuid4())[:8]
        sql_qa = """
        INSERT INTO quality_reports (
            id, media_item_id, phash_distance_min, banding_score,
            clipping_ratio, qa_verdict, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?);
        """
        with self._db_conn:
            self._db_conn.execute(
                sql_qa,
                (
                    report_id,
                    item_id,
                    qa_report.min_phash_distance,
                    qa_report.banding_score,
                    qa_report.clipping_ratio,
                    qa_report.verdict,
                    "\n".join(qa_report.notes),
                ),
            )

        # 5. Append sidecar metadata row
        self._append_metadata_csv(
            filename=filename,
            style_name=style_name,
            category=category,
            seed=seed,
            width=w,
            height=h,
            qa_verdict=qa_report.verdict,
        )

        return ExportedMediaResult(
            item_id=item_id,
            filepath=target_path,
            thumbnail_path=thumb_path,
            qa_report=qa_report,
            file_size_bytes=file_size,
        )

    def get_video_target_path(
        self,
        style_id: str,
        seed: int,
        width: int,
        height: int,
        batch_index: int,
    ) -> tuple[Path, str]:
        item_id = str(uuid.uuid4())[:8]
        filename = f"BG_VID_{style_id}_{seed}_{width}x{height}_{batch_index:03d}_{item_id}.mp4"
        return self.videos_dir / filename, item_id

    def export_video(
        self,
        video_path: Path,
        item_id: str,
        first_frame: np.ndarray,
        style_id: str,
        style_name: str,
        category: str,
        seed: int,
        width: int,
        height: int,
        fps: int,
        duration: float,
        qa_report: QAReport,
        backend_name: str = "CPU",
    ) -> ExportedMediaResult:
        """Saves video thumbnail, registers video in SQLite, and logs QA report."""
        filename = video_path.name
        file_size = video_path.stat().st_size if video_path.exists() else 0

        # Thumbnail creation (260x140) from first frame
        thumb_filename = f"thumb_{video_path.stem}.png"
        thumb_path = self.previews_dir / thumb_filename
        pil_thumb = Image.fromarray(first_frame).resize((260, 140), Image.Resampling.LANCZOS)
        pil_thumb.save(thumb_path, format="PNG")

        # Register in SQLite media_items
        sql_media = """
        INSERT INTO media_items (
            id, filename, media_type, style_id, seed, width, height,
            fps, duration, filepath, thumbnail_path, phash, dhash, colorhash,
            file_size_bytes, render_backend, qa_status, provenance
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """
        with self._db_conn:
            self._db_conn.execute(
                sql_media,
                (
                    item_id,
                    filename,
                    "video",
                    style_id,
                    seed,
                    width,
                    height,
                    fps,
                    duration,
                    str(video_path),
                    str(thumb_path),
                    qa_report.signature.phash,
                    qa_report.signature.dhash,
                    qa_report.signature.colorhash,
                    file_size,
                    backend_name,
                    qa_report.verdict,
                    "procedural_motion",
                ),
            )

        # Record QA Report
        report_id = str(uuid.uuid4())[:8]
        sql_qa = """
        INSERT INTO quality_reports (
            id, media_item_id, phash_distance_min, banding_score,
            clipping_ratio, qa_verdict, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?);
        """
        with self._db_conn:
            self._db_conn.execute(
                sql_qa,
                (
                    report_id,
                    item_id,
                    qa_report.min_phash_distance,
                    qa_report.banding_score,
                    qa_report.clipping_ratio,
                    qa_report.verdict,
                    "\n".join(qa_report.notes),
                ),
            )

        self._append_metadata_csv(
            filename=filename,
            style_name=style_name,
            category=category,
            seed=seed,
            width=width,
            height=height,
            qa_verdict=qa_report.verdict,
        )

        return ExportedMediaResult(
            item_id=item_id,
            filepath=video_path,
            thumbnail_path=thumb_path,
            qa_report=qa_report,
            file_size_bytes=file_size,
        )

    def _append_metadata_csv(
        self,
        filename: str,
        style_name: str,
        category: str,
        seed: int,
        width: int,
        height: int,
        qa_verdict: str,
    ) -> None:
        csv_path = self.metadata_dir / "catalog_metadata.csv"
        file_exists = csv_path.exists()

        keywords = [
            "abstract", "background", "texture", "wallpaper", category.lower(),
            style_name.lower(), "procedural", "graphic design", "modern", "digital art",
            "minimal", "stock background", "motion background", "looping video"
        ]

        with open(csv_path, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow([
                    "Filename", "Title", "Category", "Keywords", "Width", "Height",
                    "Seed", "QA Status", "Provenance"
                ])
            writer.writerow([
                filename,
                f"Abstract {style_name} Procedural Background",
                category,
                ", ".join(keywords),
                width,
                height,
                seed,
                qa_verdict,
                "Procedural mathematical synthesis"
            ])
