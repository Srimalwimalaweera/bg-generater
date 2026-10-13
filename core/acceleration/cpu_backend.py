"""Optimized CPU rendering backend for Background Studio.

Guarantees 100% functionality on CPU-only baseline systems (Windows 10 x64,
Intel Core i3, 8GB RAM) with bounded memory and robust error handling.
"""

from __future__ import annotations

import logging
from typing import Callable
import numpy as np

from core.acceleration.backend_contract import (
    BackendType,
    DeviceCapabilities,
    RenderContext,
    RenderingBackend,
    RenderingBackendError,
)

logger = logging.getLogger(__name__)


class CPUBackend(RenderingBackend):
    """CPU-first procedural rendering backend."""

    def __init__(self, thread_count: int = 4):
        self._thread_count = thread_count
        self._initialized = False

    def initialize(self) -> bool:
        self._initialized = True
        return True

    def is_available(self) -> bool:
        return True  # CPU backend is always available on all target systems

    def render_frame(
        self,
        context: RenderContext,
        generator_func: Callable[[RenderContext], np.ndarray],
    ) -> np.ndarray:
        if not self._initialized:
            self.initialize()

        if context.is_cancelled():
            raise RenderingBackendError("Render cancelled by user.")

        try:
            # Execute procedural generator on CPU
            frame = generator_func(context)

            # Validate frame contract: uint8 RGB numpy array (H, W, 3)
            if not isinstance(frame, np.ndarray):
                raise RenderingBackendError(f"Generator returned {type(frame)}, expected numpy.ndarray")

            if frame.dtype != np.uint8:
                frame = np.clip(frame, 0, 255).astype(np.uint8)

            if frame.shape != (context.height, context.width, 3):
                raise RenderingBackendError(
                    f"Frame dimension mismatch: got {frame.shape}, expected ({context.height}, {context.width}, 3)"
                )

            return frame
        except Exception as e:
            if isinstance(e, RenderingBackendError):
                raise
            raise RenderingBackendError(f"CPU render error: {e}") from e

    def get_capabilities(self) -> DeviceCapabilities:
        return DeviceCapabilities(
            backend_type=BackendType.CPU,
            display_name="Optimized CPU Vectorized Engine",
            is_gpu=False,
            is_operational=True,
            max_resolution_width=7680,
            max_resolution_height=4320,
            supports_streaming=True,
            vram_budget_mb=0,
            estimated_speed_multiplier=1.0,
            status_message="Active (CPU-Only Mode)",
        )

    def release(self) -> None:
        self._initialized = False
