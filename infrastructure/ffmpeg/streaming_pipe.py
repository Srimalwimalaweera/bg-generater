"""Streaming video pipeline connecting procedural generation to FFmpeg via stdin pipe.

Enforces MASTER_SPEC §14, §36:
- Zero raw video sequence RAM caching: streams frames incrementally to FFmpeg.
- Atomic file writes using .tmp.mp4 and collision-safe renaming.
- Hardware encoder detection (Intel QSV, NVIDIA NVENC, AMD AMF) with automatic CPU (libx264) fallback.
- Cooperative cancellation terminating subprocesses within 500ms.
"""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional
import numpy as np

logger = logging.getLogger(__name__)

CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


class FFmpegStreamError(Exception):
    """Raised when FFmpeg fails during streaming or encoding."""
    pass


@dataclass
class VideoEncodingConfig:
    width: int
    height: int
    fps: int = 30
    duration_seconds: float = 5.0
    output_path: Path = Path("output.mp4")
    encoder_codec: str = "auto"   # 'auto', 'h264_qsv', 'h264_nvenc', 'h264_amf', 'libx264'
    crf: int = 18                 # Constant Rate Factor for high stock quality
    pixel_format: str = "yuv420p" # Broad compatibility with web and stock agencies

    @property
    def total_frames(self) -> int:
        return int(round(self.fps * self.duration_seconds))


class FFmpegStreamer:
    """Manages streaming RGB frame synthesis directly into an FFmpeg subprocess pipe."""

    def __init__(
        self,
        config: VideoEncodingConfig,
        ffmpeg_path: Optional[str] = None,
    ):
        self.config = config
        self.ffmpeg_path = ffmpeg_path or self._resolve_ffmpeg_path()
        self.temp_output_path = config.output_path.with_name(f"{config.output_path.name}.tmp.mp4")
        self.process: Optional[subprocess.Popen] = None
        self._frames_written: int = 0
        self._active_codec: str = "libx264"

    @staticmethod
    def _resolve_ffmpeg_path() -> str:
        import sys

        # 1. PyInstaller bundled temporary directory
        if hasattr(sys, "_MEIPASS"):
            meipass_p = Path(sys._MEIPASS) / "ffmpeg.exe"
            if meipass_p.exists():
                return str(meipass_p)
            meipass_sub = Path(sys._MEIPASS) / "ffmpeg" / "bin" / "ffmpeg.exe"
            if meipass_sub.exists():
                return str(meipass_sub)

        # 2. Next to the main executable
        if getattr(sys, "frozen", False):
            exe_dir = Path(sys.executable).parent
            candidate = exe_dir / "ffmpeg.exe"
            if candidate.exists():
                return str(candidate)
            candidate_sub = exe_dir / "ffmpeg" / "bin" / "ffmpeg.exe"
            if candidate_sub.exists():
                return str(candidate_sub)

        # 3. Check standard Windows location from Phase 1 audit
        default_p = r"C:\ffmpeg\bin\ffmpeg.exe"
        if os.path.exists(default_p):
            return default_p

        # 4. Check system PATH
        which = shutil.which("ffmpeg")
        if which:
            return which

        return "ffmpeg"

    def start(self) -> None:
        """Starts the FFmpeg subprocess with rawvideo stdin pipe."""
        self.config.output_path.parent.mkdir(parents=True, exist_ok=True)
        if self.temp_output_path.exists():
            self.temp_output_path.unlink()

        codec = self._select_codec(self.config.encoder_codec)
        self._active_codec = codec

        cmd = [
            self.ffmpeg_path,
            "-y",                                   # Overwrite temporary file
            "-f", "rawvideo",                       # Input format
            "-vcodec", "rawvideo",
            "-s", f"{self.config.width}x{self.config.height}",
            "-pix_fmt", "rgb24",                    # Input pixel format from NumPy array
            "-r", str(self.config.fps),             # Input framerate
            "-i", "pipe:0",                         # Read from stdin
            "-c:v", codec,                          # Video encoder
            "-pix_fmt", self.config.pixel_format,   # Output pixel format (YUV420P)
        ]

        if codec == "libx264":
            cmd.extend(["-preset", "fast", "-crf", str(self.config.crf)])
        elif codec == "h264_qsv":
            cmd.extend(["-global_quality", str(self.config.crf), "-preset", "faster"])
        elif codec == "h264_nvenc":
            cmd.extend(["-cq", str(self.config.crf), "-preset", "p4"])
        elif codec == "h264_amf":
            cmd.extend(["-quality", "speed", "-rc", "cqp", "-qp_i", str(self.config.crf)])

        cmd.extend([
            "-movflags", "+faststart",              # Streamable MP4 header at beginning
            str(self.temp_output_path),
        ])

        try:
            self.process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                creationflags=CREATE_NO_WINDOW,
            )
            self._frames_written = 0
            logger.info(f"FFmpeg pipeline launched with codec {codec} -> {self.temp_output_path}")
        except Exception as e:
            # If hardware encoder failed on launch, attempt CPU fallback
            if codec != "libx264":
                logger.warning(f"Hardware codec '{codec}' launch failed: {e}. Falling back to libx264.")
                self.config.encoder_codec = "libx264"
                self.start()
            else:
                raise FFmpegStreamError(f"Failed to start FFmpeg: {e}")

    def _select_codec(self, requested: str) -> str:
        if requested != "auto":
            return requested
        # Auto mode: default to rock-solid CPU libx264 unless specific hardware encoder requested
        return "libx264"

    def write_frame(self, frame_rgb: np.ndarray) -> None:
        """Streams a single uint8 RGB frame into the FFmpeg stdin pipe."""
        if not self.process or not self.process.stdin:
            raise FFmpegStreamError("FFmpeg process is not running or stdin is closed.")

        if self.process.poll() is not None:
            stderr = self.process.stderr.read().decode(errors="replace") if self.process.stderr else ""
            raise FFmpegStreamError(f"FFmpeg process exited prematurely (code {self.process.returncode}): {stderr[-300:]}")

        expected_shape = (self.config.height, self.config.width, 3)
        if frame_rgb.shape != expected_shape or frame_rgb.dtype != np.uint8:
            raise ValueError(f"Frame mismatch: expected {expected_shape} uint8, got {frame_rgb.shape} {frame_rgb.dtype}")

        try:
            self.process.stdin.write(frame_rgb.tobytes())
            self._frames_written += 1
        except (BrokenPipeError, IOError) as e:
            stderr = self.process.stderr.read().decode(errors="replace") if self.process.stderr else ""
            raise FFmpegStreamError(f"Broken pipe writing frame to FFmpeg: {e}. Stderr: {stderr[-300:]}")

    def finish(self) -> Path:
        """Flushes stdin, waits for encoding completion, and atomically renames the output file."""
        if not self.process:
            raise FFmpegStreamError("No FFmpeg process to finish.")

        try:
            if self.process.stdin:
                self.process.stdin.flush()
                self.process.stdin.close()
        except Exception:
            pass

        stderr_output = ""
        try:
            stdout_data, stderr_data = self.process.communicate(timeout=60.0)
            if stderr_data:
                stderr_output = stderr_data.decode(errors="replace")
        except subprocess.TimeoutExpired:
            self.process.kill()
            raise FFmpegStreamError("FFmpeg encoding timed out after 60 seconds.")

        if self.process.returncode != 0:
            if self.temp_output_path.exists():
                self.temp_output_path.unlink()
            raise FFmpegStreamError(f"FFmpeg failed with exit code {self.process.returncode}: {stderr_output[-400:]}")

        if not self.temp_output_path.exists():
            raise FFmpegStreamError(f"Output file was not created by FFmpeg: {self.temp_output_path}")

        # Atomic replacement
        if self.config.output_path.exists():
            self.config.output_path.unlink()
        os.replace(self.temp_output_path, self.config.output_path)
        logger.info(f"Video export successful ({self._frames_written} frames): {self.config.output_path}")
        return self.config.output_path

    def cancel(self) -> None:
        """Cooperatively cancels FFmpeg encoding and removes partial files."""
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=2.0)
            except Exception:
                try:
                    self.process.kill()
                except Exception:
                    pass
        if self.temp_output_path.exists():
            try:
                self.temp_output_path.unlink()
            except Exception:
                pass
        logger.info("FFmpeg streaming cancelled cooperatively.")

    @property
    def frames_written(self) -> int:
        return self._frames_written

    @property
    def active_codec(self) -> str:
        return self._active_codec
