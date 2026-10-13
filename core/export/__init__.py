"""Export package providing stock platform profiles, metadata generation, and validation."""

from core.export.profiles import (
    ADOBE_STOCK_PROFILE,
    GENERIC_PROFILE,
    SHUTTERSTOCK_PROFILE,
    ExportProfile,
    StockPlatform,
    get_profile,
    list_profiles,
)
from core.export.validator import ProfileValidationResult, ProfileValidator, ValidationIssue
from core.export.metadata_generator import (
    StockMetadataExporter,
    generate_stock_description,
    generate_stock_keywords,
    generate_stock_title,
    write_sidecar_json,
)
from core.export.export_manager import ExportManager, ExportedMediaResult

__all__ = [
    "ADOBE_STOCK_PROFILE",
    "SHUTTERSTOCK_PROFILE",
    "GENERIC_PROFILE",
    "ExportProfile",
    "StockPlatform",
    "get_profile",
    "list_profiles",
    "ProfileValidator",
    "ProfileValidationResult",
    "ValidationIssue",
    "StockMetadataExporter",
    "generate_stock_keywords",
    "generate_stock_title",
    "generate_stock_description",
    "write_sidecar_json",
    "ExportManager",
    "ExportedMediaResult",
]
