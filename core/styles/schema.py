"""Declarative, versioned style definition schema for Background Studio.

Validated with Pydantic to ensure all procedural styles conform to strict contracts.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class MediaType(str, Enum):
    IMAGE = "image"
    VIDEO = "video"
    BOTH = "both"


class ParameterType(str, Enum):
    FLOAT = "float"
    INT = "int"
    COLOR = "color"
    CHOICE = "choice"


class ParameterDefinition(BaseModel):
    """Defines a tunable parameter for a procedural generator."""
    name: str
    param_type: ParameterType = ParameterType.FLOAT
    min_value: float = 0.0
    max_value: float = 1.0
    default_value: Any = 0.5
    step: float = 0.05
    description: str = ""
    choices: List[str] = Field(default_factory=list)


class ColorStop(BaseModel):
    position: float = Field(ge=0.0, le=1.0)
    hex_color: str


class ColorPalette(BaseModel):
    name: str
    stops: List[ColorStop]


class StyleDefinition(BaseModel):
    """Complete declarative specification of a procedural background style."""
    id: str
    name: str
    version: str = "1.0.0"
    category: str = "Abstract"
    media_type: MediaType = MediaType.IMAGE
    family: str  # 'gradients', 'waves', 'organic', 'geometric', 'noise', 'tunnel'
    description: str = ""
    is_builtin: bool = True
    parameters: Dict[str, ParameterDefinition] = Field(default_factory=dict)
    default_palette: Optional[ColorPalette] = None
    default_seed: int = 42891
    supported_aspect_ratios: List[str] = Field(default_factory=lambda: ["16:9", "1:1", "9:16", "4:3"])
    motion_duration_seconds: float = 5.0
    motion_fps: int = 30
    tags: List[str] = Field(default_factory=list)
    thumbnail_path: Optional[str] = None
    motion_preview_path: Optional[str] = None
