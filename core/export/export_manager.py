"""Export manager handling atomic collision-safe file writes, metadata CSVs, and database registration.

Complies with MASTER_SPEC §5, §25, §53, §56 and ADR-009:
- Configurable profiles for Adobe Stock, Shutterstock, and Generic Studio.
- Generates contributor CSV files (Adobe Stock, Shutterstock, Generic) and atomic sidecar JSON files.
- Atomic collision-safe file writes with .tmp replacements.
- Records technical specifications, QA metrics, seeds, and provenance in SQLite.
"""

from __future__ import annotations

import csv
import json
import os
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
import numpy as np
from PIL import Image

from core.quality.qa_pipeline import QAReport
from core.export.profiles import ExportProfile, get_profile
from core.export.validator import ProfileValidationResult, ProfileValidator
from core.export.metadata_generator import (
    StockMetadataExporter,
    generate_stock_description,
    generate_stock_keywords,
    generate_stock_title,
    write_sidecar_json,
)


DEFAULT_OUTPUT_ROOT = Path.home() / "Downloads" / "BackgroundStudio"


@dataclass
class ExportedMediaResult:
    item_id: str
    filepath: Path
    thumbnail_path: Path
    qa_report: QAReport
    file_size_bytes: int
    sidecar_json_path: Optional[Path] = None
    profile_id: str = "generic"
    validation_result: Optional[ProfileValidationResult] = None


class ExportManager:
    """Manages atomic image/video saving, thumbnails, platform CSVs, and metadata sidecars."""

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
        profile_id: str = "generic",
        provenance: str = "procedural",
    ) -> ExportedMediaResult:
        """Atomically saves the generated image, writes thumbnail, sidecar JSON, CSV, and records to SQLite."""
        profile = get_profile(profile_id)
        h, w = image_array.shape[:2]
        item_id = str(uuid.uuid4())[:8]

        # Use profile-specific default extension: stock agencies prefer/require JPEG
        fmt_target = file_format.lower()
        if profile.id in ("adobe_stock", "shutterstock") and fmt_target == "png":
            fmt_target = "jpg"
        elif profile.id == "shutterstock" and fmt_target not in ("jpg", "jpeg"):
            fmt_target = "jpg"
        elif profile.id == "adobe_stock" and fmt_target not in ("jpg", "jpeg", "png"):
            fmt_target = "jpg"

        ext = "jpg" if fmt_target in ("jpg", "jpeg") else "png"

        # Collision-safe filename
        filename = f"BG_{style_id}_{seed}_{w}x{h}_{batch_index:03d}_{item_id}.{ext}"
        target_path = self.images_dir / filename
        temp_path = self.images_dir / f"{filename}.tmp"

        # 1. Atomic write: save to .tmp first
        pil_image = Image.fromarray(image_array)
        if ext == "jpg":
            pil_image.save(temp_path, format="JPEG", quality=profile.jpeg_quality)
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

        # 3. Generate compliant title, description, and keywords
        title = generate_stock_title(style_name, category, media_type="image")
        description = generate_stock_description(style_name, category, media_type="image", seed=seed)
        keywords = generate_stock_keywords(
            style_name=style_name,
            category=category,
            media_type="image",
            provenance=provenance,
            min_count=profile.min_keywords,
            max_count=profile.max_keywords,
        )

        # 4. Technical compliance validation
        validation_result = ProfileValidator.validate_image_spec(
            profile=profile,
            width=w,
            height=h,
            file_format=ext,
            file_size_bytes=file_size,
            title=title,
            keywords=keywords,
        )

        # 5. Sidecar JSON Metadata
        sidecar_filename = f"{filename}.json"
        sidecar_path = self.metadata_dir / sidecar_filename
        sidecar_data = {
            "id": item_id,
            "filename": filename,
            "media_type": "image",
            "style_id": style_id,
            "style_name": style_name,
            "category": category,
            "seed": seed,
            "resolution": [w, h],
            "megapixels": round((w * h) / 1_000_000.0, 2),
            "file_size_bytes": file_size,
            "render_backend": backend_name,
            "engine_version": "0.1.0",
            "export_profile": profile.id,
            "platform_name": profile.platform_name,
            "provenance": provenance,
            "title": title,
            "description": description,
            "keywords": keywords,
            "qa_status": qa_report.verdict,
            "quality_metrics": {
                "phash": qa_report.signature.phash,
                "dhash": qa_report.signature.dhash,
                "colorhash": qa_report.signature.colorhash,
                "min_phash_distance": qa_report.min_phash_distance,
                "banding_score": qa_report.banding_score,
                "clipping_ratio": qa_report.clipping_ratio,
                "notes": qa_report.notes,
            },
            "profile_validation": {
                "is_valid": validation_result.is_valid,
                "errors": validation_result.errors,
                "warnings": validation_result.warnings,
            },
            "exported_at": datetime.now(timezone.utc).isoformat(),
        }
        write_sidecar_json(sidecar_data, sidecar_path)

        # 6. Append to Platform Contributor CSVs
        self._append_to_platform_csvs(
            profile=profile,
            filename=filename,
            title=title,
            description=description,
            category=category,
            keywords=keywords,
            width=w,
            height=h,
            seed=seed,
            qa_verdict=qa_report.verdict,
            provenance=provenance,
        )

        # 7. Register in SQLite media_items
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
                    provenance,
                ),
            )

        # 8. Record QA Report in SQLite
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

        return ExportedMediaResult(
            item_id=item_id,
            filepath=target_path,
            thumbnail_path=thumb_path,
            qa_report=qa_report,
            file_size_bytes=file_size,
            sidecar_json_path=sidecar_path,
            profile_id=profile.id,
            validation_result=validation_result,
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
        profile_id: str = "generic",
        provenance: str = "procedural_motion",
    ) -> ExportedMediaResult:
        """Saves video thumbnail, writes sidecar JSON, platform CSV, and registers video in SQLite."""
        profile = get_profile(profile_id)
        filename = video_path.name
        file_size = video_path.stat().st_size if video_path.exists() else 0

        # Thumbnail creation (260x140) from first frame
        thumb_filename = f"thumb_{video_path.stem}.png"
        thumb_path = self.previews_dir / thumb_filename
        pil_thumb = Image.fromarray(first_frame).resize((260, 140), Image.Resampling.LANCZOS)
        pil_thumb.save(thumb_path, format="PNG")

        # Generate stock title, description, and keywords
        title = generate_stock_title(style_name, category, media_type="video")
        description = generate_stock_description(style_name, category, media_type="video", seed=seed)
        keywords = generate_stock_keywords(
            style_name=style_name,
            category=category,
            media_type="video",
            provenance=provenance,
            min_count=profile.min_keywords,
            max_count=profile.max_keywords,
        )

        # Technical validation
        validation_result = ProfileValidator.validate_video_spec(
            profile=profile,
            width=width,
            height=height,
            duration_seconds=duration,
            fps=fps,
            file_format="mp4",
            file_size_bytes=file_size,
            title=title,
            keywords=keywords,
        )

        # Sidecar JSON Metadata
        sidecar_filename = f"{filename}.json"
        sidecar_path = self.metadata_dir / sidecar_filename
        sidecar_data = {
            "id": item_id,
            "filename": filename,
            "media_type": "video",
            "style_id": style_id,
            "style_name": style_name,
            "category": category,
            "seed": seed,
            "resolution": [width, height],
            "fps": fps,
            "duration": duration,
            "file_size_bytes": file_size,
            "render_backend": backend_name,
            "engine_version": "0.1.0",
            "export_profile": profile.id,
            "platform_name": profile.platform_name,
            "provenance": provenance,
            "title": title,
            "description": description,
            "keywords": keywords,
            "qa_status": qa_report.verdict,
            "quality_metrics": {
                "phash": qa_report.signature.phash,
                "dhash": qa_report.signature.dhash,
                "colorhash": qa_report.signature.colorhash,
                "min_phash_distance": qa_report.min_phash_distance,
                "banding_score": qa_report.banding_score,
                "clipping_ratio": qa_report.clipping_ratio,
                "notes": qa_report.notes,
            },
            "profile_validation": {
                "is_valid": validation_result.is_valid,
                "errors": validation_result.errors,
                "warnings": validation_result.warnings,
            },
            "exported_at": datetime.now(timezone.utc).isoformat(),
        }
        write_sidecar_json(sidecar_data, sidecar_path)

        # Append to Platform Contributor CSVs
        self._append_to_platform_csvs(
            profile=profile,
            filename=filename,
            title=title,
            description=description,
            category=category,
            keywords=keywords,
            width=width,
            height=height,
            seed=seed,
            qa_verdict=qa_report.verdict,
            provenance=provenance,
        )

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
                    provenance,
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

        return ExportedMediaResult(
            item_id=item_id,
            filepath=video_path,
            thumbnail_path=thumb_path,
            qa_report=qa_report,
            file_size_bytes=file_size,
            sidecar_json_path=sidecar_path,
            profile_id=profile.id,
            validation_result=validation_result,
        )

    def _append_to_platform_csvs(
        self,
        profile: ExportProfile,
        filename: str,
        title: str,
        description: str,
        category: str,
        keywords: List[str],
        width: int,
        height: int,
        seed: int,
        qa_verdict: str,
        provenance: str,
    ) -> None:
        """Appends rows to the general catalog CSV and platform-specific CSV."""
        # 1. Always append to universal catalog CSV
        catalog_csv = self.metadata_dir / "catalog_metadata.csv"
        StockMetadataExporter.append_generic_csv(
            csv_path=catalog_csv,
            filename=filename,
            title=title,
            category=category,
            keywords=keywords,
            width=width,
            height=height,
            seed=seed,
            qa_verdict=qa_verdict,
            provenance=provenance,
        )

        # 2. Append to profile-specific CSV
        if profile.id == "adobe_stock":
            adobe_csv = self.metadata_dir / "adobe_stock_metadata.csv"
            StockMetadataExporter.append_adobe_stock_csv(
                csv_path=adobe_csv,
                filename=filename,
                title=title,
                keywords=keywords,
                category=category,
            )
        elif profile.id == "shutterstock":
            shutter_csv = self.metadata_dir / "shutterstock_metadata.csv"
            StockMetadataExporter.append_shutterstock_csv(
                csv_path=shutter_csv,
                filename=filename,
                description=description,
                keywords=keywords,
                category1=category,
            )
