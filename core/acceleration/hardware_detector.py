"""Hardware detection and capability probing module for Background Studio.

Detects Windows GPUs (NVIDIA, AMD, Intel), driver versions, graphics/compute APIs,
and available FFmpeg hardware video encoders.
"""

from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional


@dataclass
class GPUInfo:
    """Represents a detected graphics adapter."""
    name: str
    vendor: str  # 'NVIDIA', 'AMD', 'Intel', 'Microsoft', or 'Unknown'
    driver_version: str
    vram_mb: int = 0
    is_dedicated: bool = False
    supported_apis: List[str] = field(default_factory=list)


@dataclass
class HardwareProfile:
    """Full system hardware profile."""
    os_name: str
    os_version: str
    cpu_name: str
    cpu_cores_logical: int
    cpu_cores_physical: int
    ram_total_mb: int
    gpus: List[GPUInfo] = field(default_factory=list)
    ffmpeg_path: Optional[str] = None
    ffmpeg_hardware_encoders: List[str] = field(default_factory=list)
    has_cuda: bool = False
    has_vulkan: bool = False
    has_opencl: bool = False
    has_directx: bool = True

    @property
    def primary_gpu(self) -> Optional[GPUInfo]:
        """Returns the dedicated GPU if available, else first GPU."""
        for gpu in self.gpus:
            if gpu.is_dedicated:
                return gpu
        return self.gpus[0] if self.gpus else None


def _classify_vendor(name: str) -> str:
    name_lower = name.lower()
    if "nvidia" in name_lower or "geforce" in name_lower or "quadro" in name_lower or "rtx" in name_lower:
        return "NVIDIA"
    if "amd" in name_lower or "radeon" in name_lower:
        return "AMD"
    if "intel" in name_lower or "arc" in name_lower or "iris" in name_lower or "uhd" in name_lower:
        return "Intel"
    if "microsoft" in name_lower:
        return "Microsoft"
    return "Unknown"


def detect_gpus_windows() -> List[GPUInfo]:
    """Detects graphics cards via PowerShell WMI / CIM query on Windows."""
    gpus: List[GPUInfo] = []
    if sys.platform != "win32":
        return gpus

    try:
        # Use PowerShell to query Win32_VideoController with fast JSON output
        cmd = [
            "powershell",
            "-NoProfile",
            "-Command",
            "Get-CimInstance Win32_VideoController | Select-Object Name, DriverVersion, AdapterRAM | ConvertTo-Json -Compress",
        ]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=4,
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0,
        )
        if result.returncode == 0 and result.stdout.strip():
            raw_data = json.loads(result.stdout.strip())
            if isinstance(raw_data, dict):
                items = [raw_data]
            elif isinstance(raw_data, list):
                items = raw_data
            else:
                items = []

            for item in items:
                name = str(item.get("Name", "Unknown Adapter")).strip()
                driver = str(item.get("DriverVersion", "Unknown")).strip()
                ram_bytes = item.get("AdapterRAM", 0) or 0
                vram_mb = int(ram_bytes) // (1024 * 1024) if isinstance(ram_bytes, (int, float)) else 0
                vendor = _classify_vendor(name)

                # Ignore generic Microsoft Basic Display Adapter if other GPU exists
                if "basic display" in name.lower() and len(items) > 1:
                    continue

                is_dedicated = vendor in ("NVIDIA", "AMD") or (vendor == "Intel" and "arc" in name.lower()) or vram_mb >= 2048

                gpu = GPUInfo(
                    name=name,
                    vendor=vendor,
                    driver_version=driver,
                    vram_mb=vram_mb,
                    is_dedicated=is_dedicated,
                )
                gpus.append(gpu)
    except Exception:
        # Graceful fallback: return empty list on query failure
        pass

    return gpus


def detect_system_apis() -> dict:
    """Checks presence of graphics/compute API runtime libraries on Windows."""
    system32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
    has_cuda = (system32 / "nvcuda.dll").exists()
    has_vulkan = (system32 / "vulkan-1.dll").exists()
    has_opencl = (system32 / "OpenCL.dll").exists()
    has_directx = (system32 / "d3d11.dll").exists() or (system32 / "d3d12.dll").exists()

    return {
        "cuda": has_cuda,
        "vulkan": has_vulkan,
        "opencl": has_opencl,
        "directx": has_directx,
    }


def find_ffmpeg() -> Optional[str]:
    """Finds the FFmpeg executable path."""
    # Check default spec path first
    known_paths = [
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\ffmpeg\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
    ]
    for p in known_paths:
        if os.path.isfile(p):
            return p

    # Check PATH
    import shutil
    found = shutil.which("ffmpeg")
    return found if found else None


def detect_ffmpeg_encoders(ffmpeg_bin: Optional[str]) -> List[str]:
    """Detects supported video encoders in the detected FFmpeg installation."""
    if not ffmpeg_bin or not os.path.isfile(ffmpeg_bin):
        return []

    encoders: List[str] = []
    try:
        cmd = [ffmpeg_bin, "-encoders", "-hide_banner"]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=3,
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0,
        )
        output = result.stdout
        # Check for hardware and software H.264 encoders
        target_encoders = [
            ("h264_nvenc", "NVIDIA NVENC H.264"),
            ("h264_qsv", "Intel QuickSync H.264"),
            ("h264_amf", "AMD AMF H.264"),
            ("libx264", "CPU Software x264"),
        ]
        for codec_id, _ in target_encoders:
            if codec_id in output:
                encoders.append(codec_id)
    except Exception:
        encoders = ["libx264"]

    return encoders


def get_hardware_profile() -> HardwareProfile:
    """Builds a complete hardware profile of the current machine."""
    logical_cores = os.cpu_count() or 4
    # Estimate physical cores if not available
    physical_cores = max(1, logical_cores // 2)

    # RAM detection
    ram_mb = 8192  # baseline default
    try:
        if sys.platform == "win32":
            import ctypes
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                ram_mb = int(stat.ullTotalPhys // (1024 * 1024))
    except Exception:
        pass

    gpus = detect_gpus_windows()
    apis = detect_system_apis()
    ffmpeg_bin = find_ffmpeg()
    encoders = detect_ffmpeg_encoders(ffmpeg_bin)

    # Attach APIs to GPUs
    for gpu in gpus:
        supported: List[str] = ["DirectX 11/12"]
        if apis["vulkan"]:
            supported.append("Vulkan")
        if apis["opencl"]:
            supported.append("OpenCL")
        if apis["cuda"] and gpu.vendor == "NVIDIA":
            supported.append("CUDA")
        gpu.supported_apis = supported

    cpu_name = platform.processor() or "x86_64 Multi-Core CPU"

    return HardwareProfile(
        os_name=f"Windows {platform.release()}",
        os_version=platform.version(),
        cpu_name=cpu_name,
        cpu_cores_logical=logical_cores,
        cpu_cores_physical=physical_cores,
        ram_total_mb=ram_mb,
        gpus=gpus,
        ffmpeg_path=ffmpeg_bin,
        ffmpeg_hardware_encoders=encoders,
        has_cuda=apis["cuda"],
        has_vulkan=apis["vulkan"],
        has_opencl=apis["opencl"],
        has_directx=apis["directx"],
    )
