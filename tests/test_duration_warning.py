from unittest.mock import patch

from app import (
    MAX_WARN_DURATION_SECONDS,
    confirm_long_video,
    format_duration_thai,
)


def test_format_duration_thai():
    assert format_duration_thai(45) == "45 วินาที"
    assert format_duration_thai(125) == "2 นาที 5 วินาที"
    assert format_duration_thai(3723) == "1 ชั่วโมง 2 นาที"


def test_short_video_does_not_prompt():
    with patch('app.messagebox.askyesno') as ask:
        assert confirm_long_video(MAX_WARN_DURATION_SECONDS) is True
    ask.assert_not_called()


def test_long_video_prompts_and_can_cancel():
    with patch('app.messagebox.askyesno', return_value=False) as ask:
        assert confirm_long_video(MAX_WARN_DURATION_SECONDS + 1) is False
    ask.assert_called_once()
    title, message = ask.call_args[0]
    assert title == "วิดีโอยาวเกิน 5 นาที"
    assert "5 นาที" in message
    assert "ต้องการบีบอัดต่อหรือไม่?" in message


def test_long_video_prompts_and_can_continue():
    with patch('app.messagebox.askyesno', return_value=True):
        assert confirm_long_video(600) is True
