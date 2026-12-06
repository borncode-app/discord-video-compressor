"""Headless copy of the app's compression workload.

`python app.py <video>` opens a Tk progress window and waits for the user, so it
cannot finish unattended. This script runs the same FFmpeg command and feeds
FFmpeg's merged output through the same `parse_ffmpeg_time()` loop that
`show_compress_progress()` uses, then prints the output size.
"""

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import app  # noqa: E402


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "sample.mp4")
    out = os.path.join(here, "out.mp4")

    ffmpeg_path, ffprobe_path = app.get_ffmpeg_path()
    if not ffmpeg_path or not ffprobe_path:
        print("ไม่พบ FFmpeg/ffprobe")
        return 1

    duration = app.get_video_duration(ffprobe_path, src)
    cmd = app.build_ffmpeg_command(ffmpeg_path, src, out, duration)

    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        app.parse_ffmpeg_time(line)
    proc.wait()

    mb = os.path.getsize(out) / (1024 * 1024)
    print(f"OK: {out} ({mb:.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
