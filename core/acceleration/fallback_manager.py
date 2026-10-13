"""Fallback manager and backend orchestrator for Hybrid CPU/GPU acceleration.

Handles runtime backend selection, automatic fallback from GPU to CPU,
and transparent logging of fallback events.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Dict, List, Optional
import numpy as np

from core.acceleration.backend_contract import (
    BackendType,
    DeviceCapabilities,
    DeviceLostError,
    RenderContext,
    RenderingBackend,
    RenderingBackendError,
    RenderMode,
    VRAMExhaustedError,
)
from core.acceleration.cpu_backend import CPUBackend
from core.acceleration.hardware_detector import HardwareProfile, get_hardware_profile

logger = logging.getLogger(__name__)


@dataclass
class FallbackEvent:
    """Record of an automatic fallback from GPU to CPU."""
    timestamp: str
    failed_backend: str
    error_reason: str
    target_backend: str = "CPU"
    recovered_successfully: bool = False


class BackendOrchestrator:
    """Orchestrates hardware-aware rendering backends and automatic CPU fallback."""

    def __init__(
        self,
        mode: RenderMode = RenderMode.AUTO,
        enable_auto_fallback: bool = True,
        hardware_profile: Optional[HardwareProfile] = None,
    ):
        self._mode = mode
        self._enable_auto_fallback = enable_auto_fallback
        self._hardware_profile = hardware_profile or get_hardware_profile()
        self._cpu_backend = CPUBackend(thread_count=self._hardware_profile.cpu_cores_logical)
        self._gpu_backend: Optional[RenderingBackend] = None
        self._fallback_history: List[FallbackEvent] = []
        self._last_used_backend_name: str = "CPU"

    @property
    def mode(self) -> RenderMode:
        return self._mode

    @mode.setter
    def mode(self, new_mode: RenderMode) -> None:
        self._mode = new_mode

    @property
    def enable_auto_fallback(self) -> bool:
        return self._enable_auto_fallback

    @enable_auto_fallback.setter
    def enable_auto_fallback(self, value: bool) -> None:
        self._enable_auto_fallback = value

    @property
    def hardware_profile(self) -> HardwareProfile:
        return self._hardware_profile

    @property
    def fallback_history(self) -> List[FallbackEvent]:
        return list(self._fallback_history)

    def register_gpu_backend(self, backend: RenderingBackend) -> None:
        """Registers a GPU rendering backend."""
        self._gpu_backend = backend

    def get_active_backend(self) -> RenderingBackend:
        """Resolves the active backend according to mode and availability."""
        if self._mode == RenderMode.CPU_ONLY:
            return self._cpu_backend

        if self._mode in (RenderMode.AUTO, RenderMode.PREFER_GPU):
            if self._gpu_backend and self._gpu_backend.is_available():
                return self._gpu_backend

        return self._cpu_backend

    def get_status_info(self) -> Dict[str, str]:
        """Returns diagnostic info for UI and job metadata."""
        active = self.get_active_backend()
        caps = active.get_capabilities()
        primary_gpu = self._hardware_profile.primary_gpu
        gpu_name = primary_gpu.name if primary_gpu else "No Dedicated GPU Detected"

        return {
            "mode": self._mode.value,
            "active_backend": caps.display_name,
            "is_gpu_active": str(caps.is_gpu),
            "detected_gpu": gpu_name,
            "auto_fallback_enabled": str(self._enable_auto_fallback),
            "fallback_count": str(len(self._fallback_history)),
        }

    def render_frame_with_fallback(
        self,
        context: RenderContext,
        generator_func: Callable[[RenderContext], np.ndarray],
    ) -> np.ndarray:
        """Executes rendering on the active backend, automatically falling back to CPU if needed."""
        backend = self.get_active_backend()
        self._last_used_backend_name = backend.get_capabilities().display_name

        try:
            frame = backend.render_frame(context, generator_func)
            return frame
        except (RenderingBackendError, DeviceLostError, VRAMExhaustedError, Exception) as e:
            # If already on CPU or fallback disabled, re-raise
            if backend == self._cpu_backend or not self._enable_auto_fallback:
                logger.error(f"Render failed on backend {backend}: {e}")
                raise

            # Automatic fallback to CPU
            error_msg = str(e)
            logger.warning(
                f"GPU Backend failure encountered: '{error_msg}'. "
                "Initiating automatic graceful fallback to CPU backend."
            )

            event = FallbackEvent(
                timestamp=datetime.now().isoformat(),
                failed_backend=backend.get_capabilities().display_name,
                error_reason=error_msg,
                target_backend="Optimized CPU Engine",
            )

            try:
                # Perform fallback render on CPU
                frame = self._cpu_backend.render_frame(context, generator_func)
                event.recovered_successfully = True
                self._fallback_history.append(event)
                self._last_used_backend_name = "CPU (Fallback)"
                return frame
            except Exception as cpu_error:
                event.recovered_successfully = False
                self._fallback_history.append(event)
                raise RenderingBackendError(
                    f"Render failed on GPU ({error_msg}) and CPU fallback also failed: {cpu_error}"
                ) from cpu_error
