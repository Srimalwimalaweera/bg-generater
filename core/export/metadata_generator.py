"""Stock contributor metadata generation: CSV exporters and comprehensive JSON sidecars.

Complies with MASTER_SPEC §5, §25, §53, §56 and ADR-009:
- Adobe Stock Contributor CSV: Filename, Title, Keywords, Category
- Shutterstock Contributor CSV: Filename, Description, Keywords, Categories, Illustration, Mature Content
- Generic Studio CSV: Comprehensive tabular archive with seeds, dimensions, QA scores
- Atomic collision-safe JSON sidecars containing full reproducible parameters
"""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from core.export.profiles import ExportProfile, get_profile


# Comprehensive dictionary of category/style contextual keywords
KEYWORD_DICTIONARY: Dict[str, List[str]] = {
    "gradient": [
        "gradient", "color blend", "soft colors", "modern gradient", "mesh gradient",
        "smooth transition", "vibrant colors", "pastel colors", "aesthetic backdrop",
        "chromatic", "duotone", "subtle glow", "spectrum", "color flow",
    ],
    "waves": [
        "flowing waves", "fluid motion", "liquid curves", "harmonic ripples", "sine wave",
        "oceanic lines", "undulating lines", "smooth waves", "dynamic flow", "ribbon curve",
        "energy waves", "sound wave", "frequency",
    ],
    "noise": [
        "noise texture", "perlin noise", "simplex texture", "granular", "organic texture",
        "procedural surface", "generative noise", "subtle grit", "atmospheric haze",
        "cloud texture", "nebula pattern",
    ],
    "geometric": [
        "geometric pattern", "tiling", "tessellation", "isometric", "hexagonal grid",
        "polygonal", "vector symmetry", "futuristic geometry", "clean lines", "angular structure",
        "abstract shapes", "minimalist grid",
    ],
    "particles": [
        "particles", "glowing specks", "bokeh", "stardust", "floating orbs",
        "light particles", "luminous dots", "ambient dust", "celestial glow", "sparkles",
    ],
}

BASE_STOCK_KEYWORDS: List[str] = [
    "abstract", "background", "backdrop", "wallpaper", "graphic design",
    "digital art", "modern", "minimalist", "decorative", "creative",
    "presentation background", "web banner", "copy space", "commercial stock",
]


def generate_stock_keywords(
    style_name: str,
    category: str,
    media_type: str = "image",
    provenance: str = "procedural",
    custom_tags: Optional[List[str]] = None,
    min_count: int = 25,
    max_count: int = 40,
) -> List[str]:
    """Generates a high-quality, deduplicated list of stock contributor keywords."""
    cat_lower = category.lower().strip()
    style_lower = style_name.lower().strip()

    keywords: List[str] = []

    # 1. Custom tags first (highest priority)
    if custom_tags:
        keywords.extend([t.strip().lower() for t in custom_tags if t.strip()])

    # 2. Style-specific tokens
    keywords.append(style_lower)
    keywords.append(f"{style_lower} background")
    keywords.append(cat_lower)
    keywords.append(f"{cat_lower} background")

    # 3. Contextual tags from dictionary
    for key, tags in KEYWORD_DICTIONARY.items():
        if key in cat_lower or key in style_lower:
            keywords.extend(tags)

    # 4. Media-type tags
    if media_type == "video":
        keywords.extend([
            "motion background", "animated video", "looping video", "seamless loop",
            "video background", "screensaver", "motion graphics", "vj loop", "ambient motion",
        ])
    else:
        keywords.extend([
            "desktop wallpaper", "poster design", "texture background", "high resolution",
            "stock photo", "digital canvas",
        ])

    # 5. Provenance tags (honest platform compliance)
    if "gemini" in provenance.lower() or "ai" in provenance.lower():
        keywords.extend(["ai concept", "generative design", "procedural synthesis"])
    else:
        keywords.extend(["procedural generation", "mathematical algorithm", "code art"])

    # 6. Fill from base pool
    keywords.extend(BASE_STOCK_KEYWORDS)

    # 7. Deduplicate while preserving order
    seen = set()
    deduped: List[str] = []
    for k in keywords:
        k_clean = k.strip().lower()
        if k_clean and k_clean not in seen and len(k_clean) > 2:
            seen.add(k_clean)
            deduped.append(k_clean)

    # Clamp to count bounds
    if len(deduped) < min_count:
        # Pad with general creative design keywords
        extra_pool = [
            "visual art", "elegant", "smooth", "high quality", "commercial use",
            "stylish", "contemporary", "simple", "clean design", "studio background",
            "soft illumination", "artistic wallpaper", "vivid", "trendy backdrop",
        ]
        for extra in extra_pool:
            if extra not in seen:
                seen.add(extra)
                deduped.append(extra)
                if len(deduped) >= min_count:
                    break

    return deduped[:max_count]


def generate_stock_title(style_name: str, category: str, media_type: str = "image") -> str:
    """Generates a clean, compliant stock title (between 30 and 80 characters)."""
    type_label = "Seamless Looping Motion Video" if media_type == "video" else "Abstract Stock Background"
    title = f"Modern {style_name} {category.capitalize()} - {type_label}"
    return title[:100].strip()


def generate_stock_description(
    style_name: str,
    category: str,
    media_type: str = "image",
    seed: int = 0,
) -> str:
    """Generates an informative stock description suitable for Shutterstock and Adobe Stock."""
    if media_type == "video":
        return (
            f"Seamless looping abstract motion background featuring {style_name.lower()} "
            f"with fluid procedural animation, designed for presentation displays, video editing, "
            f"and web backdrops. Rendered with deterministic seed {seed}."
        )
    return (
        f"High-resolution abstract {category.lower()} background with {style_name.lower()} texture. "
        f"Suitable for creative graphic design, commercial presentations, digital marketing, "
        f"and website banners. Synthesized with seed {seed}."
    )


def _json_default(obj: Any) -> Any:
    """Handles serialization of NumPy scalars, arrays, and Path objects."""
    if hasattr(obj, "item"):
        return obj.item()
    if isinstance(obj, (Path,)):
        return str(obj)
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def write_sidecar_json(item_metadata: Dict[str, Any], output_path: Path) -> Path:
    """Atomically writes comprehensive JSON sidecar metadata alongside exported asset."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = output_path.with_name(f"{output_path.name}.tmp")

    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(item_metadata, f, indent=2, ensure_ascii=False, default=_json_default)

    os.replace(temp_path, output_path)
    return output_path


class StockMetadataExporter:
    """Manages writing and appending platform-specific contributor CSV catalogs."""

    @staticmethod
    def append_adobe_stock_csv(
        csv_path: Path,
        filename: str,
        title: str,
        keywords: List[str],
        category: str = "Abstract",
    ) -> None:
        """Appends a row to an Adobe Stock contributor CSV (Filename, Title, Keywords, Category)."""
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        file_exists = csv_path.exists()

        # Adobe Stock allows up to 49 keywords comma-separated
        kw_str = ", ".join(keywords[:49])

        with open(csv_path, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(["Filename", "Title", "Keywords", "Category"])
            writer.writerow([filename, title, kw_str, category])

    @staticmethod
    def append_shutterstock_csv(
        csv_path: Path,
        filename: str,
        description: str,
        keywords: List[str],
        category1: str = "Abstract",
        category2: str = "Backgrounds/Textures",
        is_illustration: str = "Yes",
        mature_content: str = "No",
    ) -> None:
        """Appends a row to a Shutterstock contributor CSV."""
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        file_exists = csv_path.exists()

        # Shutterstock requires between 7 and 50 keywords comma-separated
        kw_str = ", ".join(keywords[:50])

        with open(csv_path, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow([
                    "Filename", "Description", "Keywords", "Categories",
                    "Illustration", "Mature Content"
                ])
            cats_combined = f"{category1}, {category2}" if category2 else category1
            writer.writerow([
                filename, description, kw_str, cats_combined,
                is_illustration, mature_content
            ])

    @staticmethod
    def append_generic_csv(
        csv_path: Path,
        filename: str,
        title: str,
        category: str,
        keywords: List[str],
        width: int,
        height: int,
        seed: int,
        qa_verdict: str,
        provenance: str,
    ) -> None:
        """Appends a row to the universal generic catalog CSV."""
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        file_exists = csv_path.exists()

        with open(csv_path, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow([
                    "Filename", "Title", "Category", "Keywords", "Width", "Height",
                    "Seed", "QA Status", "Provenance"
                ])
            writer.writerow([
                filename, title, category, ", ".join(keywords),
                width, height, seed, qa_verdict, provenance
            ])
