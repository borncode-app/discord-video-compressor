import os
import subprocess
from unittest.mock import MagicMock, patch

import pytest

import app
from app import (
    COPY_MAX_BYTES,
    build_ffmpeg_command,
    copy_or_remux,
    detect_h264_encoder,
    should_copy_source,
)


def test_build_ffmpeg_command_uses_x264_by_default():
    cmd = build_ffmpeg_command("ffmpeg", "in.mp4", "out.mp4", 60)
    assert "libx264" in cmd
    assert "-preset" in cmd and cmd[cmd.index("-preset") + 1] == "faster"


def test_build_ffmpeg_command_uses_nvenc():
    cmd = build_ffmpeg_command("ffmpeg", "in.mp4", "out.mp4", 60, encoder="h264_nvenc")
    assert "h264_nvenc" in cmd
    assert cmd[cmd.index("-preset") + 1] == "p1"
    assert "libx264" not in cmd


def test_build_ffmpeg_command_fast_mode_scales_and_caps_fps():
    cmd = build_ffmpeg_command("ffmpeg", "in.mp4", "out.mp4", 60, fast_mode=True)
    assert "-vf" in cmd
    assert "min(1280,iw)" in cmd[cmd.index("-vf") + 1]
    assert cmd[cmd.index("-r") + 1] == "30"


def test_detect_nvenc_when_the_test_encode_succeeds(monkeypatch):
    monkeypatch.delenv("BORNCODE_ENCODER", raising=False)
    app._ENCODER_CACHE.clear()
    with patch('app.subprocess.run', return_value=MagicMock(returncode=0)):
        assert detect_h264_encoder("ffmpeg") == "h264_nvenc"


def test_detect_falls_back_to_x264(monkeypatch):
    monkeypatch.delenv("BORNCODE_ENCODER", raising=False)
    app._ENCODER_CACHE.clear()
    with patch('app.subprocess.run', return_value=MagicMock(returncode=1)):
        assert detect_h264_encoder("ffmpeg") == "libx264"


def test_force_x264_skips_detection(monkeypatch):
    monkeypatch.setenv("BORNCODE_ENCODER", "x264")
    with patch('app.subprocess.run') as run:
        assert detect_h264_encoder("ffmpeg") == "libx264"
    run.assert_not_called()


def test_should_copy_small_file(tmp_path):
    small = tmp_path / "small.mp4"
    small.write_bytes(b"x" * 1024)
    assert should_copy_source(str(small)) is True


def test_should_not_copy_large_file(tmp_path):
    large = tmp_path / "large.mp4"
    with open(large, "wb") as handle:
        handle.truncate(COPY_MAX_BYTES + 1)
    assert should_copy_source(str(large)) is False


def test_copy_mp4_copies_the_file(tmp_path):
    src = tmp_path / "small.mp4"
    src.write_bytes(b"video-bytes")
    dst = tmp_path / "out.mp4"
    assert copy_or_remux("ffmpeg", str(src), str(dst)) is True
    assert dst.read_bytes() == b"video-bytes"


def test_copy_remuxes_other_containers(tmp_path):
    src = tmp_path / "small.mkv"
    src.write_bytes(b"video-bytes")
    dst = tmp_path / "out.mp4"
    with patch('app.subprocess.run', return_value=MagicMock(returncode=0)) as run:
        assert copy_or_remux("ffmpeg", str(src), str(dst)) is True
    assert "-c" in run.call_args[0][0]
    assert "copy" in run.call_args[0][0]


def test_copy_failure_returns_false_and_removes_partial(tmp_path):
    src = tmp_path / "small.mkv"
    src.write_bytes(b"video-bytes")
    dst = tmp_path / "out.mp4"
    dst.write_bytes(b"partial")
    with patch('app.subprocess.run', side_effect=subprocess.CalledProcessError(1, 'ffmpeg')):
        assert copy_or_remux("ffmpeg", str(src), str(dst)) is False
    assert not dst.exists()
