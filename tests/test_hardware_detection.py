"""Tests for hardware detection and capability probing."""

import pytest
from core.acceleration.hardware_detector import (
    GPUInfo,
    HardwareProfile,
    detect_ffmpeg_encoders,
    detect_system_apis,
    find_ffmpeg,
    get_hardware_profile,
)


def test_hardware_profile_detection():
    profile = get_hardware_profile()
    assert profile.cpu_cores_logical >= 1
    assert profile.cpu_cores_physical >= 1
    assert profile.ram_total_mb > 0
    assert "Windows" in profile.os_name
    assert isinstance(profile.gpus, list)


def test_system_apis_check():
    apis = detect_system_apis()
    assert "directx" in apis
    assert "vulkan" in apis
    assert "opencl" in apis
    assert "cuda" in apis


def test_ffmpeg_detection():
    ffmpeg_path = find_ffmpeg()
    # If ffmpeg is present in environment, it should be a valid string
    if ffmpeg_path:
        assert "ffmpeg" in ffmpeg_path.lower()
        encoders = detect_ffmpeg_encoders(ffmpeg_path)
        assert isinstance(encoders, list)
