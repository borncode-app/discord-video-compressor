"""CPU workload for the app's FFmpeg progress parser.

Compression itself is dominated by the external `ffmpeg.exe`, so a wall-clock
profile of `python app.py <video>` reports only child-process waits. This script
isolates the per-line work the app does while FFmpeg runs: every progress line
goes through `parse_ffmpeg_time()` to update the progress bar.
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import app  # noqa: E402

LINES = [
    "frame=  100 fps= 25 q=28.0 size=    1024kB time=00:01:05.04 bitrate= 900.0kbits/s speed=1.1x",
    "frame=  200 fps= 25 q=28.0 size=    2048kB time=00:02:10.08 bitrate= 900.0kbits/s speed=1.1x",
    "frame=  300 fps= 25 q=28.0 size=    3072kB time=01:30.50 bitrate= 900.0kbits/s speed=1.0x",
    "frame=  400 fps= 25 q=28.0 size=    4096kB time=45.20 bitrate= 900.0kbits/s speed=1.0x",
    "frame=  500 fps= 25 q=28.0 size=    5120kB time=01:02:03.50 bitrate=900.0kbits/s speed=0.9x",
    "Stream #0:0: Video: h264, yuv420p, 1280x720, 30 fps",
    "Press [q] to stop, [?] for help",
    "",
]


def main() -> None:
    iterations = int(sys.argv[1]) if len(sys.argv) > 1 else 50_000
    total = 0.0
    for i in range(iterations):
        seconds = app.parse_ffmpeg_time(LINES[i % len(LINES)])
        if seconds is not None:
            total += seconds
    print(f"{iterations} lines parsed, total={total:.2f}s")


if __name__ == "__main__":
    main()
