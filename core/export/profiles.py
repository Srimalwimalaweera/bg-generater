"""Export profile definitions and stock platform technical specifications.

Complies with MASTER_SPEC §5, §25, §53, §56 and ADR-009:
- Configurable profiles for Adobe Stock, Shutterstock, and Generic Studio.
- Platform-specific technical constraints: resolution (min 4MP), formats, durations, keywords.
- Strict non-promissory disclaimer notices regarding platform acceptance and copyright.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple


class StockPlatform(str, Enum):
    ADOBE_STOCK = "adobe_stock"
    SHUTTERSTOCK = "shutterstock"
    GENERIC = "generic"


@dataclass(frozen=True)
class ExportProfile:
    """Technical and metadata specifications for a stock agency or output target."""

    id: str
    name: str
    platform_name: str
    description: str

    # Image specs
    min_resolution_mp: float           # Megapixels (w * h / 1_000_000)
    max_resolution_mp: float
    allowed_image_formats: Tuple[str, ...]
    recommended_image_resolution: Tuple[int, int]
    max_image_filesize_mb: float
    color_space: str = "sRGB"
    jpeg_quality: int = 95

    # Video specs
    allowed_video_formats: Tuple[str, ...] = ("mp4", "mov")
    allowed_video_codecs: Tuple[str, ...] = ("h264", "prores")
    min_video_resolution: Tuple[int, int] = (1920, 1080)
    recommended_video_resolution: Tuple[int, int] = (3840, 2160)
    min_video_duration_seconds: float = 5.0
    max_video_duration_seconds: float = 60.0
    allowed_framerates: Tuple[int, ...] = (24, 25, 30, 50, 60)
    max_video_filesize_mb: float = 3900.0

    # Metadata specs
    min_keywords: int = 5
    max_keywords: int = 49
    min_title_length: int = 5
    max_title_length: int = 120
    csv_format_id: str = "adobe_stock"

    # Mandatory Legal & Policy Notice
    policy_disclaimer: str = (
        "Export presets assist technical formatting and metadata packaging. "
        "Background Studio does NOT guarantee stock agency acceptance, content uniqueness, "
        "copyright eligibility, or financial earnings. Contributor guidelines differ and evolve."
    )

    guidelines_summary: Tuple[str, ...] = field(default_factory=tuple)


# --- Platform Profile Presets ---

ADOBE_STOCK_PROFILE = ExportProfile(
    id="adobe_stock",
    name="Adobe Stock Contributor Preset",
    platform_name="Adobe Stock",
    description="Optimized for Adobe Stock contributor submissions (4K/UHD, sRGB, min 4MP, structured CSV).",
    min_resolution_mp=4.0,           # Adobe Stock requirement: minimum 4 MP (e.g. 3000x2000+)
    max_resolution_mp=100.0,
    allowed_image_formats=("jpg", "jpeg", "png"),
    recommended_image_resolution=(3840, 2160),
    max_image_filesize_mb=45.0,
    color_space="sRGB",
    jpeg_quality=95,
    allowed_video_formats=("mp4", "mov"),
    allowed_video_codecs=("h264", "prores"),
    min_video_resolution=(1920, 1080),
    recommended_video_resolution=(3840, 2160),
    min_video_duration_seconds=5.0,
    max_video_duration_seconds=60.0,
    allowed_framerates=(24, 25, 30, 50, 60),
    max_video_filesize_mb=3900.0,
    min_keywords=5,
    max_keywords=49,
    min_title_length=5,
    max_title_length=120,
    csv_format_id="adobe_stock",
    policy_disclaimer=(
        "Adobe Stock requires minimum 4MP images and HD/4K videos (5-60s). "
        "Procedural and generative AI works must be accurately categorized and tagged. "
        "Compliance with technical presets does not guarantee platform acceptance or commercial sales."
    ),
    guidelines_summary=(
        "Minimum image resolution: 4 Megapixels (e.g. 3840x2160 UHD).",
        "Supported formats: JPEG (sRGB) with high quality compression, MP4 (H.264).",
        "Video duration: 5.0 to 60.0 seconds; audio tracks must be omitted for video backgrounds.",
        "Keyword range: 5 to 49 relevant comma-separated tags, sorted by importance.",
        "CSV metadata headers: Filename, Title, Keywords, Category.",
    ),
)


SHUTTERSTOCK_PROFILE = ExportProfile(
    id="shutterstock",
    name="Shutterstock Contributor Preset",
    platform_name="Shutterstock",
    description="Tailored to Shutterstock contributor specs (min 4MP, JPEG sRGB, standard keyword validation).",
    min_resolution_mp=4.0,           # Shutterstock requirement: minimum 4 MP
    max_resolution_mp=100.0,
    allowed_image_formats=("jpg", "jpeg"),
    recommended_image_resolution=(3840, 2160),
    max_image_filesize_mb=50.0,
    color_space="sRGB",
    jpeg_quality=95,
    allowed_video_formats=("mp4", "mov"),
    allowed_video_codecs=("h264", "prores"),
    min_video_resolution=(1920, 1080),
    recommended_video_resolution=(3840, 2160),
    min_video_duration_seconds=5.0,
    max_video_duration_seconds=60.0,
    allowed_framerates=(24, 25, 30, 50, 60),
    max_video_filesize_mb=4000.0,
    min_keywords=7,
    max_keywords=50,
    min_title_length=5,
    max_title_length=150,
    csv_format_id="shutterstock",
    policy_disclaimer=(
        "Shutterstock enforces strict policies regarding AI and procedural asset submission. "
        "Procedural outputs must not infringe copyright and must use accurate descriptions. "
        "Platform acceptance, review outcome, and earnings remain solely determined by Shutterstock."
    ),
    guidelines_summary=(
        "Minimum image resolution: 4 Megapixels; JPEG format only for raster art.",
        "Color space: sRGB exclusively; maximum file size 50 MB.",
        "Video duration: 5 to 60 seconds; H.264 MP4 with progressive scan.",
        "Keyword requirements: 7 to 50 keywords; descriptive title/description required.",
        "CSV metadata headers: Filename, Description, Keywords, Categories, Illustration, Mature Content.",
    ),
)


GENERIC_PROFILE = ExportProfile(
    id="generic",
    name="Generic Creative Studio Preset",
    platform_name="Generic Studio",
    description="Universal preset for general creative workflows, lossless formats, and presentation graphics.",
    min_resolution_mp=0.5,           # Unrestricted resolution
    max_resolution_mp=100.0,
    allowed_image_formats=("png", "jpg", "jpeg", "tiff"),
    recommended_image_resolution=(1920, 1080),
    max_image_filesize_mb=200.0,
    color_space="sRGB",
    jpeg_quality=95,
    allowed_video_formats=("mp4", "mov"),
    allowed_video_codecs=("h264", "prores"),
    min_video_resolution=(1280, 720),
    recommended_video_resolution=(1920, 1080),
    min_video_duration_seconds=1.0,
    max_video_duration_seconds=120.0,
    allowed_framerates=(24, 25, 30, 60),
    max_video_filesize_mb=10000.0,
    min_keywords=3,
    max_keywords=50,
    min_title_length=3,
    max_title_length=200,
    csv_format_id="generic",
    policy_disclaimer=(
        "Standard local creative preset. Outputs are stored cleanly with full sidecar JSON metadata "
        "and reproducible procedural seed logs."
    ),
    guidelines_summary=(
        "Flexible resolutions: Full HD, 4K UHD, Square, Vertical, or custom.",
        "Lossless PNG and high-bitrate MP4 supported.",
        "Generates universal CSV and sidecar JSON files in metadata/ folder.",
    ),
)


PROFILE_REGISTRY: Dict[str, ExportProfile] = {
    "adobe_stock": ADOBE_STOCK_PROFILE,
    "shutterstock": SHUTTERSTOCK_PROFILE,
    "generic": GENERIC_PROFILE,
}


def get_profile(profile_id: Optional[str]) -> ExportProfile:
    """Retrieves an ExportProfile by ID, defaulting to Generic."""
    if not profile_id:
        return GENERIC_PROFILE
    return PROFILE_REGISTRY.get(profile_id.lower().strip(), GENERIC_PROFILE)


def list_profiles() -> List[ExportProfile]:
    """Returns all available export profiles in order."""
    return list(PROFILE_REGISTRY.values())
