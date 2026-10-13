"""Tests for rendering backend contracts and automatic CPU fallback."""

import numpy as np
import pytest
from core.acceleration.backend_contract import (
    BackendType,
    DeviceCapabilities,
    DeviceLostError,
    RenderContext,
    RenderingBackend,
    RenderingBackendError,
    RenderMode,
)
from core.acceleration.cpu_backend import CPUBackend
from core.acceleration.fallback_manager import BackendOrchestrator
from core.generation.preview_generators import generate_mesh_gradient


class MockFailingGPUBackend(RenderingBackend):
    """Mock GPU backend that simulates a driver crash or device loss."""

    def initialize(self) -> bool:
        return True

    def is_available(self) -> bool:
        return True

    def render_frame(self, context: RenderContext, generator_func) -> np.ndarray:
        raise DeviceLostError("Simulated GPU Device Loss / Driver Timeout")

    def get_capabilities(self) -> DeviceCapabilities:
        return DeviceCapabilities(
            backend_type=BackendType.MOCK_GPU,
            display_name="Mock Failing GPU",
            is_gpu=True,
            is_operational=True,
        )

    def release(self) -> None:
        pass


def test_cpu_backend_rendering():
    backend = CPUBackend(thread_count=2)
    assert backend.is_available() is True
    ctx = RenderContext(width=160, height=90, seed=42891, time_t=0.0)
    frame = backend.render_frame(ctx, generate_mesh_gradient)
    assert isinstance(frame, np.ndarray)
    assert frame.shape == (90, 160, 3)
    assert frame.dtype == np.uint8


def test_automatic_cpu_fallback():
    orchestrator = BackendOrchestrator(mode=RenderMode.AUTO, enable_auto_fallback=True)
    failing_gpu = MockFailingGPUBackend()
    orchestrator.register_gpu_backend(failing_gpu)

    # Active backend initially resolves to GPU
    assert orchestrator.get_active_backend() == failing_gpu

    ctx = RenderContext(width=160, height=90, seed=42891, time_t=0.0)
    # Render with fallback must catch the GPU error, fall back to CPU, and succeed
    frame = orchestrator.render_frame_with_fallback(ctx, generate_mesh_gradient)
    assert isinstance(frame, np.ndarray)
    assert frame.shape == (90, 160, 3)

    # Assert fallback event was logged
    history = orchestrator.fallback_history
    assert len(history) == 1
    assert history[0].recovered_successfully is True
    assert "Mock Failing GPU" in history[0].failed_backend
    assert "Optimized CPU Engine" in history[0].target_backend


def test_cpu_only_mode_ignores_gpu():
    orchestrator = BackendOrchestrator(mode=RenderMode.CPU_ONLY)
    orchestrator.register_gpu_backend(MockFailingGPUBackend())
    assert orchestrator.get_active_backend().get_capabilities().is_gpu is False
