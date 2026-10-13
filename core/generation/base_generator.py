"""Base generator class and tiled memory-bounded rendering framework for Background Studio.

Enforces MASTER_SPEC §14:
- Low-end CPU-first bounded RAM usage.
- Tiled / scanline chunking for 4K renders (target < 200MB process RAM).
- Deterministic 64-bit seed reproduction.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, Optional
import numpy as np

from core.acceleration.backend_contract import RenderContext, RenderingBackendError


class BaseGenerator(ABC):
    """Abstract base class for all procedural background generators."""

    CHUNK_ROW_SIZE: int = 256  # Row height for memory-bounded chunked 4K rendering

    def __init__(self, style_id: str, display_name: str, family: str):
        self.style_id = style_id
        self.display_name = display_name
        self.family = family

    @abstractmethod
    def render_chunk(
        self,
        context: RenderContext,
        y_start: int,
        y_end: int,
        total_height: int,
        total_width: int,
        rng: np.random.Generator,
    ) -> np.ndarray:
        """Renders a horizontal slice [y_start:y_end, 0:total_width, 3] of the image.

        Must return uint8 RGB array of shape (y_end - y_start, total_width, 3).
        """
        pass

    def generate(self, context: RenderContext) -> np.ndarray:
        """Executes full frame generation with chunked memory management."""
        w, h = context.width, context.height
        seed = context.seed
        rng = np.random.default_rng(seed)

        # For small previews (< 1080p), single-pass chunk is fast and optimal
        if h <= 1080 and w <= 1920:
            frame = self.render_chunk(context, 0, h, h, w, rng)
            return self._validate_frame(frame, w, h)

        # For 4K and large resolutions, execute memory-bounded chunking
        output_buffer = np.empty((h, w, 3), dtype=np.uint8)

        for y_start in range(0, h, self.CHUNK_ROW_SIZE):
            if context.is_cancelled():
                raise RenderingBackendError("Generation cancelled by user token.")

            y_end = min(y_start + self.CHUNK_ROW_SIZE, h)
            # Re-seed a deterministic sub-RNG for the chunk if needed or pass parent rng
            chunk = self.render_chunk(context, y_start, y_end, h, w, rng)

            output_buffer[y_start:y_end, :, :] = chunk

        return output_buffer

    def _validate_frame(self, frame: np.ndarray, width: int, height: int) -> np.ndarray:
        if not isinstance(frame, np.ndarray):
            raise RenderingBackendError(f"Generator {self.style_id} returned invalid type {type(frame)}")

        if frame.shape != (height, width, 3):
            raise RenderingBackendError(
                f"Dimension mismatch in {self.style_id}: expected ({height}, {width}, 3), got {frame.shape}"
            )

        if frame.dtype != np.uint8:
            frame = np.clip(frame, 0, 255).astype(np.uint8)

        return frame
