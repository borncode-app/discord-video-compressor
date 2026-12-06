import pytest
from unittest.mock import patch, MagicMock
from app import cli_entry


class TestCliEntryValidation:
    def test_too_long_video_exits_with_thai_error(self, tmp_path, capsys):
        """cli_entry rejects a too-long video with the Thai error, before launching FFmpeg."""
        input_file = tmp_path / "input.mp4"
        input_file.touch()

        with patch('app.get_ffmpeg_path', return_value=('ffmpeg', 'ffprobe')), \
             patch('app.should_copy_source', return_value=False), \
             patch('app.detect_h264_encoder', return_value='libx264'), \
             patch('app.get_video_duration', return_value=10000.0), \
             patch('app.tk.Tk', return_value=MagicMock()), \
             patch('app.messagebox.showerror'), \
             patch('app.subprocess.Popen') as mock_popen:
            with pytest.raises(SystemExit) as exc_info:
                cli_entry(str(input_file))

        assert exc_info.value.code == 2
        assert mock_popen.call_count == 0, "FFmpeg must not launch for a too-long video"
        captured = capsys.readouterr()
        assert "too long" in captured.out

    def test_long_video_warning_can_cancel(self, tmp_path, capsys):
        """A video over 5 minutes asks first; answering No exits without FFmpeg."""
        input_file = tmp_path / "input.mp4"
        input_file.touch()

        with patch('app.get_ffmpeg_path', return_value=('ffmpeg', 'ffprobe')), \
             patch('app.should_copy_source', return_value=False), \
             patch('app.detect_h264_encoder', return_value='libx264'), \
             patch('app.get_video_duration', return_value=400.0), \
             patch('app.tk.Tk', return_value=MagicMock()), \
             patch('app.messagebox.askyesno', return_value=False) as mock_ask, \
             patch('app.messagebox.showerror'), \
             patch('app.subprocess.Popen') as mock_popen:
            with pytest.raises(SystemExit) as exc_info:
                cli_entry(str(input_file))

        assert exc_info.value.code == 1
        assert mock_popen.call_count == 0, "FFmpeg must not launch when the user cancels"
        mock_ask.assert_called_once()
        assert "5 minutes" in mock_ask.call_args[0][0]
        captured = capsys.readouterr()
        assert "Cancelled" in captured.out

    def test_low_bitrate_prints_warning(self, tmp_path, capsys):
        """cli_entry prints the Thai low-bitrate warning, same as GUI mode."""
        input_file = tmp_path / "input.mp4"
        input_file.touch()

        # 500s gives ~6.4 kbps — below MIN_VIDEO_BITRATE_KBPS (64) but still positive
        mock_proc = MagicMock()
        mock_proc.stdout.readline.return_value = ""
        with patch('app.get_ffmpeg_path', return_value=('ffmpeg', 'ffprobe')), \
             patch('app.should_copy_source', return_value=False), \
             patch('app.detect_h264_encoder', return_value='libx264'), \
             patch('app.get_video_duration', return_value=500.0), \
             patch('app.tk.Tk', return_value=MagicMock()), \
             patch('app.messagebox.askyesno', return_value=True), \
             patch('app.messagebox.showinfo'), \
             patch('app.messagebox.showerror'), \
             patch('app.subprocess.Popen', return_value=mock_proc):
            with pytest.raises(SystemExit):
                cli_entry(str(input_file))

        captured = capsys.readouterr()
        assert "[Warning]" in captured.out
