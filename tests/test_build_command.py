import pytest
from app import build_ffmpeg_command, calculate_video_bitrate


def test_too_long_video_raises():
    """Raises RuntimeError with Thai message when duration cannot fit target size."""
    with pytest.raises(RuntimeError, match="too long"):
        build_ffmpeg_command("ffmpeg", "in.mp4", "out.mp4", 10000.0)


def test_low_bitrate_prints_warning(capsys):
    """Prints Thai warning when bitrate is below MIN_VIDEO_BITRATE_KBPS."""
    build_ffmpeg_command("ffmpeg", "in.mp4", "out.mp4", 500.0)
    captured = capsys.readouterr()
    assert "[Warning]" in captured.out


def test_command_structure():
    """Command contains input, output, codec, and the calculated bitrate."""
    duration = 60.0
    expected_kbps = int(calculate_video_bitrate(duration))
    cmd = build_ffmpeg_command("ffmpeg", "in.mp4", "out.mp4", duration)
    assert cmd[0] == "ffmpeg"
    assert "in.mp4" in cmd
    assert cmd[-1] == "out.mp4"
    assert "libx264" in cmd
    assert f"{expected_kbps}k" in cmd


def test_custom_target_and_audio():
    """Custom target_mb and audio_kbps flow into the command."""
    expected_kbps = int(calculate_video_bitrate(60.0, target_mb=25, audio_kbps=192))
    cmd = build_ffmpeg_command("ffmpeg", "in.mp4", "out.mp4", 60.0,
                               target_mb=25, audio_kbps=192)
    assert f"{expected_kbps}k" in cmd
    assert "192k" in cmd
