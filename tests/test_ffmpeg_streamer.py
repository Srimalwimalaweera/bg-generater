"""Test suite validating FFmpeg streaming raw video pipeline and cooperative cancellation."""

import numpy as np
import pytest
from pathlib import Path

from infrastructure.ffmpeg.streaming_pipe import (
    FFmpegStreamer,
    FFmpegStreamError,
    VideoEncodingConfig,
)


def test_encoding_config_properties():
    """Validates configuration defaults and total frame computation."""
    cfg = VideoEncodingConfig(width=1920, height=1080, fps=30, duration_seconds=5.0)
    assert cfg.total_frames == 150
    assert cfg.encoder_codec == "auto"
    assert cfg.pixel_format == "yuv420p"
    assert cfg.crf == 18


def test_ffmpeg_streamer_full_render(tmp_path):
    """Streams synthetic RGB frames into FFmpeg and verifies produced MP4 container."""
    output_mp4 = tmp_path / "test_stream_render.mp4"
    width, height = 160, 90
    fps = 15
    duration = 1.0
    total_frames = 15

    cfg = VideoEncodingConfig(
        width=width,
        height=height,
        fps=fps,
        duration_seconds=duration,
        output_path=output_mp4,
        encoder_codec="libx264",
    )

    streamer = FFmpegStreamer(cfg)
    streamer.start()

    # Stream 15 frames of smooth color ramp
    for i in range(total_frames):
        color_val = int((i / total_frames) * 255)
        frame = np.full((height, width, 3), color_val, dtype=np.uint8)
        streamer.write_frame(frame)

    result_path = streamer.finish()

    assert result_path.exists()
    assert result_path == output_mp4
    assert result_path.stat().st_size > 500  # Valid MP4 header and encoded frames
    assert streamer.frames_written == 15
    assert not streamer.temp_output_path.exists()


def test_ffmpeg_streamer_mismatched_frame(tmp_path):
    """Ensures improper shapes or dtypes immediately raise ValueError before writing to pipe."""
    output_mp4 = tmp_path / "test_mismatch.mp4"
    cfg = VideoEncodingConfig(
        width=160,
        height=90,
        fps=15,
        duration_seconds=1.0,
        output_path=output_mp4,
    )
    streamer = FFmpegStreamer(cfg)
    streamer.start()

    try:
        # Wrong dimensions
        bad_shape_frame = np.zeros((100, 100, 3), dtype=np.uint8)
        with pytest.raises(ValueError):
            streamer.write_frame(bad_shape_frame)

        # Wrong dtype (float32 instead of uint8)
        bad_dtype_frame = np.zeros((90, 160, 3), dtype=np.float32)
        with pytest.raises(ValueError):
            streamer.write_frame(bad_dtype_frame)
    finally:
        streamer.cancel()


def test_ffmpeg_streamer_cooperative_cancellation(tmp_path):
    """Ensures cancellation halts FFmpeg subprocess and purges incomplete temporary artifacts."""
    output_mp4 = tmp_path / "test_cancelled.mp4"
    cfg = VideoEncodingConfig(
        width=160,
        height=90,
        fps=15,
        duration_seconds=3.0,
        output_path=output_mp4,
    )
    streamer = FFmpegStreamer(cfg)
    streamer.start()

    # Write a couple of frames
    frame = np.zeros((90, 160, 3), dtype=np.uint8)
    streamer.write_frame(frame)
    streamer.write_frame(frame)

    # Cancel
    streamer.cancel()

    assert not streamer.temp_output_path.exists()
    assert not output_mp4.exists()
