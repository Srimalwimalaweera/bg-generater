"""Modular rendering backend contracts and interfaces for Background Studio.

Enables seamless switching between CPU and GPU rendering implementations
with unified context, capabilities, and error handling.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, Optional
import numpy as np


class RenderMode(str, Enum):
    """User-selected rendering preference."""
    AUTO = "auto"
    PREFER_GPU = "prefer_gpu"
    CPU_ONLY = "cpu_only"


class BackendType(str, Enum):
    """Underlying hardware execution backend."""
    CPU = "cpu"
    GPU_DIRECTX = "gpu_directx"
    GPU_VULKAN = "gpu_vulkan"
    GPU_OPENGL = "gpu_opengl"
    GPU_CUDA = "gpu_cuda"
    MOCK_GPU = "mock_gpu"


@dataclass
class DeviceCapabilities:
    """Capabilities and status of a rendering backend."""
    backend_type: BackendType
    display_name: str
    is_gpu: bool
    is_operational: bool
    max_resolution_width: int = 7680
    max_resolution_height: int = 4320
    supports_streaming: bool = True
    vram_budget_mb: int = 0
    estimated_speed_multiplier: float = 1.0
    status_message: str = "Ready"


@dataclass
class RenderContext:
    """Context parameters passed to each render invocation."""
    width: int
    height: int
    seed: int
    time_t: float = 0.0  # normalized time in [0, 1) for animations
    params: Dict[str, Any] = field(default_factory=dict)
    is_cancelled: Callable[[], bool] = field(default=lambda: False)


class RenderingBackendError(RuntimeError):
    """Base exception for rendering backend failures."""
    pass


class DeviceLostError(RenderingBackendError):
    """Raised when GPU device context is lost or disconnected."""
    pass


class VRAMExhaustedError(RenderingBackendError):
    """Raised when GPU VRAM runs out."""
    pass


class RenderingBackend(ABC):
    """Abstract base class for all rendering backends (CPU & GPU)."""

    @abstractmethod
    def initialize(self) -> bool:
        """Initializes the backend context and allocates initial resources."""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Returns True if the required hardware and drivers are present."""
        pass

    @abstractmethod
    def render_frame(
        self,
        context: RenderContext,
        generator_func: Callable[[RenderContext], np.ndarray],
    ) -> np.ndarray:
        """Renders a single frame and returns a uint8 RGB numpy array of shape (height, width, 3)."""
        pass

    @abstractmethod
    def get_capabilities(self) -> DeviceCapabilities:
        """Returns the capabilities and status of this backend."""
        pass

    @abstractmethod
    def release(self) -> None:
        """Releases all held GPU/CPU memory resources."""
        pass
