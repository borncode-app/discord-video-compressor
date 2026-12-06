import subprocess
from unittest.mock import patch

import pytest

from app import compress_once, remove_partial_output


def test_remove_partial_output_deletes_the_file(tmp_path):
    partial = tmp_path / "clip_compressed_9mb.mp4"
    partial.write_bytes(b"unfinished")
    remove_partial_output(str(partial))
    assert not partial.exists()


def test_remove_partial_output_ignores_missing_files(tmp_path):
    remove_partial_output(str(tmp_path / "missing.mp4"))


def test_compress_once_failure_removes_the_partial_output(tmp_path):
    source = tmp_path / "input.mp4"
    source.touch()
    output = tmp_path / "output.mp4"
    output.write_bytes(b"partial")

    with patch('app.get_video_duration', return_value=60.0), \
         patch('app.subprocess.run', side_effect=subprocess.CalledProcessError(1, 'ffmpeg')):
        with pytest.raises(subprocess.CalledProcessError):
            compress_once("ffmpeg", "ffprobe", str(source), str(output), copy_if_small=False)

    assert not output.exists()
