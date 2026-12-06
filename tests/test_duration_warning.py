from unittest.mock import patch

from app import (
    MAX_WARN_DURATION_SECONDS,
    confirm_long_video,
    format_duration,
)


def test_format_duration():
    assert format_duration(45) == "45 sec"
    assert format_duration(125) == "2 min 5 sec"
    assert format_duration(3723) == "1 h 2 min"


def test_short_video_does_not_prompt():
    with patch('app.messagebox.askyesno') as ask:
        assert confirm_long_video(MAX_WARN_DURATION_SECONDS) is True
    ask.assert_not_called()


def test_long_video_prompts_and_can_cancel():
    with patch('app.messagebox.askyesno', return_value=False) as ask:
        assert confirm_long_video(MAX_WARN_DURATION_SECONDS + 1) is False
    ask.assert_called_once()
    title, message = ask.call_args[0]
    assert title == "BornCode • Video over 5 minutes"
    assert "over 5 min" in message
    assert "Continue?" in message


def test_long_video_prompts_and_can_continue():
    with patch('app.messagebox.askyesno', return_value=True):
        assert confirm_long_video(600) is True
