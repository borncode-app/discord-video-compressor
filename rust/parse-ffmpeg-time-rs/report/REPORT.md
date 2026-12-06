## `parse-ffmpeg-time-rs` in Rust

![parse-ffmpeg-time-rs report card](card.svg)

| | |
| --- | --- |
| Unit | `app.py` (Python) |
| Comparison | exact |
| Recorded cases matched | 43 / 43 |
| Speedup, call included | 2.6x (geometric mean) |
| Fallback to the original | 0.0% (0 of 43 recorded cases) |
| Switched on | on |
| End state | not chosen |

| Function | Cases | Original per call | Rust per call | Speedup |
| --- | ---: | ---: | ---: | ---: |
| `parse_ffmpeg_time` | 43 | 1.3 µs | 502 ns | 2.6x |

### Kept in Python

| Export | Where | Reason |
| --- | --- | --- |
| `calculate_video_bitrate` | `app.py:10` | not hot in the profiled run; 'go' ports one function |
| `get_ffmpeg_path` | `app.py:14` | not hot in the profiled run; 'go' ports one function |
| `get_video_duration` | `app.py:36` | not hot in the profiled run; 'go' ports one function |
| `build_ffmpeg_command` | `app.py:57` | not hot in the profiled run; 'go' ports one function |
| `compress_once` | `app.py:68` | not hot in the profiled run; 'go' ports one function |
| `show_compress_progress` | `app.py:79` | not hot in the profiled run; 'go' ports one function |
| `cli_entry` | `app.py:191` | a command-line entry point: it stays in Python, and 'app front-door' takes the command line over when the whole app moves |
| `App` | `app.py:138` | class: not hot in the profiled run; 'go' ports one function |

Measured with `rust-anything report` on x86_64, 12 cores, Windows: `diff` replays every recorded case, `bench` times them on both sides as callers call them. Reproduce: `rust-anything diff` and `rust-anything bench` in the crate folder.
