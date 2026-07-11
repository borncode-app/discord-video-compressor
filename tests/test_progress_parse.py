import pytest
from app import parse_ffmpeg_time


@pytest.mark.parametrize("line,expected", [
    ("frame=  100 fps= 25 time=00:01:05.04 bitrate= 900kbits/s", 65.04),
    ("time=01:30.5 bitrate= 500kbits/s", 90.5),
    ("time=45.2 bitrate= 500kbits/s", 45.2),
    ("time=01:02:03.5 speed=1.2x", 3723.5),
])
def test_parses_time_formats(line, expected):
    """Parses h:m:s, m:s, and s-only time= values into seconds."""
    assert parse_ffmpeg_time(line) == pytest.approx(expected)


def test_line_without_time_returns_none():
    """Lines without time= (e.g. codec info) return None."""
    assert parse_ffmpeg_time("Stream #0:0: Video: h264, yuv420p") is None


def test_empty_line_returns_none():
    assert parse_ffmpeg_time("") is None
