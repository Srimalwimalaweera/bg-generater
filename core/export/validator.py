"""Validation engine checking compliance against stock platform specifications."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from core.export.profiles import ExportProfile, get_profile


@dataclass
class ValidationIssue:
    level: str  # 'error' or 'warning'
    field: str
    message: str


@dataclass
class ProfileValidationResult:
    is_valid: bool
    profile_id: str
    issues: List[ValidationIssue] = field(default_factory=list)
    details: Dict[str, Any] = field(default_factory=dict)

    @property
    def errors(self) -> List[str]:
        return [i.message for i in self.issues if i.level == "error"]

    @property
    def warnings(self) -> List[str]:
        return [i.message for i in self.issues if i.level == "warning"]

    @property
    def has_warnings(self) -> bool:
        return any(i.level == "warning" for i in self.issues)


class ProfileValidator:
    """Validates images, videos, and batch requests against stock platform technical rules."""

    @staticmethod
    def validate_image_spec(
        profile: ExportProfile,
        width: int,
        height: int,
        file_format: str,
        file_size_bytes: int = 0,
        title: Optional[str] = None,
        keywords: Optional[List[str]] = None,
    ) -> ProfileValidationResult:
        """Validates rendered image properties against the given profile."""
        issues: List[ValidationIssue] = []
        megapixels = (width * height) / 1_000_000.0
        fmt_clean = file_format.lower().replace(".", "")

        # 1. Resolution / Megapixel check
        if megapixels < profile.min_resolution_mp:
            issues.append(
                ValidationIssue(
                    level="error",
                    field="resolution",
                    message=(
                        f"Resolution {width}x{height} is {megapixels:.2f} MP, below {profile.platform_name} "
                        f"minimum of {profile.min_resolution_mp:.1f} MP. Recommended: 3840x2160 UHD."
                    ),
                )
            )
        elif megapixels > profile.max_resolution_mp:
            issues.append(
                ValidationIssue(
                    level="error",
                    field="resolution",
                    message=(
                        f"Resolution {width}x{height} is {megapixels:.2f} MP, exceeding maximum "
                        f"limit of {profile.max_resolution_mp:.1f} MP."
                    ),
                )
            )

        # 2. Format check
        if fmt_clean not in profile.allowed_image_formats:
            issues.append(
                ValidationIssue(
                    level="error",
                    field="format",
                    message=(
                        f"Format '{fmt_clean}' is not accepted by {profile.platform_name}. "
                        f"Allowed formats: {', '.join(profile.allowed_image_formats).upper()}."
                    ),
                )
            )

        # 3. File size check (if provided)
        if file_size_bytes > 0:
            size_mb = file_size_bytes / (1024 * 1024)
            if size_mb > profile.max_image_filesize_mb:
                issues.append(
                    ValidationIssue(
                        level="error",
                        field="file_size",
                        message=(
                            f"File size {size_mb:.2f} MB exceeds {profile.platform_name} "
                            f"maximum of {profile.max_image_filesize_mb:.1f} MB."
                        ),
                    )
                )

        # 4. Title length check (if provided)
        if title is not None:
            t_len = len(title.strip())
            if t_len < profile.min_title_length:
                issues.append(
                    ValidationIssue(
                        level="warning",
                        field="title",
                        message=f"Title length ({t_len}) is below recommended minimum ({profile.min_title_length} chars).",
                    )
                )
            elif t_len > profile.max_title_length:
                issues.append(
                    ValidationIssue(
                        level="warning",
                        field="title",
                        message=f"Title length ({t_len}) exceeds platform limit ({profile.max_title_length} chars).",
                    )
                )

        # 5. Keywords check (if provided)
        if keywords is not None:
            k_count = len(keywords)
            if k_count < profile.min_keywords:
                issues.append(
                    ValidationIssue(
                        level="warning",
                        field="keywords",
                        message=(
                            f"Keyword count ({k_count}) is below {profile.platform_name} "
                            f"recommended minimum ({profile.min_keywords})."
                        ),
                    )
                )
            elif k_count > profile.max_keywords:
                issues.append(
                    ValidationIssue(
                        level="warning",
                        field="keywords",
                        message=(
                            f"Keyword count ({k_count}) exceeds {profile.platform_name} "
                            f"maximum limit ({profile.max_keywords}). Extra tags may be truncated."
                        ),
                    )
                )

        is_valid = not any(i.level == "error" for i in issues)
        return ProfileValidationResult(
            is_valid=is_valid,
            profile_id=profile.id,
            issues=issues,
            details={
                "megapixels": round(megapixels, 2),
                "format": fmt_clean,
                "file_size_mb": round(file_size_bytes / (1024 * 1024), 2) if file_size_bytes else 0,
            },
        )

    @staticmethod
    def validate_video_spec(
        profile: ExportProfile,
        width: int,
        height: int,
        duration_seconds: float,
        fps: int,
        file_format: str = "mp4",
        file_size_bytes: int = 0,
        title: Optional[str] = None,
        keywords: Optional[List[str]] = None,
    ) -> ProfileValidationResult:
        """Validates rendered video properties against the given profile."""
        issues: List[ValidationIssue] = []
        fmt_clean = file_format.lower().replace(".", "")

        # 1. Minimum video dimensions (e.g. at least 1920x1080)
        min_w, min_h = profile.min_video_resolution
        if width < min_w or height < min_h:
            issues.append(
                ValidationIssue(
                    level="error",
                    field="video_resolution",
                    message=(
                        f"Video dimensions {width}x{height} are smaller than {profile.platform_name} "
                        f"minimum of {min_w}x{min_h} (Full HD)."
                    ),
                )
            )

        # 2. Duration check
        if duration_seconds < profile.min_video_duration_seconds:
            issues.append(
                ValidationIssue(
                    level="error",
                    field="duration",
                    message=(
                        f"Video duration {duration_seconds:.1f}s is shorter than {profile.platform_name} "
                        f"minimum of {profile.min_video_duration_seconds:.1f}s."
                    ),
                )
            )
        elif duration_seconds > profile.max_video_duration_seconds:
            issues.append(
                ValidationIssue(
                    level="error",
                    field="duration",
                    message=(
                        f"Video duration {duration_seconds:.1f}s exceeds {profile.platform_name} "
                        f"maximum of {profile.max_video_duration_seconds:.1f}s."
                    ),
                )
            )

        # 3. Framerate check
        if fps not in profile.allowed_framerates:
            issues.append(
                ValidationIssue(
                    level="warning",
                    field="fps",
                    message=(
                        f"Framerate {fps} FPS is non-standard for stock video. "
                        f"Standard rates: {', '.join(str(f) for f in profile.allowed_framerates)} FPS."
                    ),
                )
            )

        # 4. Format check
        if fmt_clean not in profile.allowed_video_formats:
            issues.append(
                ValidationIssue(
                    level="error",
                    field="format",
                    message=(
                        f"Video container '{fmt_clean}' is not accepted. "
                        f"Allowed containers: {', '.join(profile.allowed_video_formats).upper()}."
                    ),
                )
            )

        # 5. File size check
        if file_size_bytes > 0:
            size_mb = file_size_bytes / (1024 * 1024)
            if size_mb > profile.max_video_filesize_mb:
                issues.append(
                    ValidationIssue(
                        level="error",
                        field="file_size",
                        message=(
                            f"Video file size {size_mb:.2f} MB exceeds {profile.platform_name} "
                            f"limit of {profile.max_video_filesize_mb:.1f} MB."
                        ),
                    )
                )

        is_valid = not any(i.level == "error" for i in issues)
        return ProfileValidationResult(
            is_valid=is_valid,
            profile_id=profile.id,
            issues=issues,
            details={
                "dimensions": f"{width}x{height}",
                "duration_s": duration_seconds,
                "fps": fps,
                "format": fmt_clean,
            },
        )

    @classmethod
    def validate_preflight(
        cls,
        profile_id: str,
        media_type: str,
        width: int,
        height: int,
        duration_seconds: float = 5.0,
        fps: int = 30,
        file_format: str = "png",
    ) -> ProfileValidationResult:
        """Pre-flight check before launching batch render worker."""
        profile = get_profile(profile_id)
        if media_type in ("image", "both"):
            img_fmt = "jpg" if profile_id in ("adobe_stock", "shutterstock") else file_format
            img_res = cls.validate_image_spec(profile, width, height, file_format=img_fmt)
            if not img_res.is_valid:
                return img_res

        if media_type in ("video", "both"):
            vid_res = cls.validate_video_spec(
                profile, width, height, duration_seconds=duration_seconds, fps=fps
            )
            if not vid_res.is_valid:
                return vid_res

        return ProfileValidationResult(
            is_valid=True,
            profile_id=profile.id,
            details={"preflight": "passed", "profile": profile.name},
        )
