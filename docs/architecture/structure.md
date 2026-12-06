# App Architecture

> Single-file Tkinter application with a Rust progress parser, a CLI, and a Windows 11 context menu.

---

## Overview

`app.py` contains all Python logic: helpers, the GUI class, the shared progress window, and the CLI
entry point. There are no third-party runtime dependencies; FFmpeg is an external process, and the
hot progress parser is a small PyO3 module under `rust/`.

## Context Snapshot

- Single Python file, English UI, BornCode branding
- Two modes: GUI (Tkinter) and CLI (argument or right-click)
- FFmpeg progress parsing runs in Rust when the compiled module is present
- PyInstaller bundles the app, brand assets, and the Rust extension

## When to Read This

- Changing the app structure, threading, or entry modes
- Locating a function before editing it
- Understanding how the Rust parser is loaded

Read with:

- `docs/features/compression-workflow.md` [[docs/features/compression-workflow]]
- `docs/features/entry-modes.md` [[docs/features/entry-modes]]
- `docs/integrations/ffmpeg.md` [[docs/integrations/ffmpeg]]
- `DESIGN.md` [[DESIGN]]

## Code Structure

```text
app.py
├── Constants
│   ├── TARGET_FILESIZE_MB, AUDIO_BITRATE_KBPS, MIN_VIDEO_BITRATE_KBPS
│   ├── MAX_WARN_DURATION_SECONDS (300)
│   └── BRAND_* colours and BRAND_TITLE
├── Brand helpers
│   ├── resource_path()             asset path for source and PyInstaller
│   ├── ui_font()                   Noto Sans Thai → Leelawadee UI → Segoe UI
│   ├── apply_brand_icon()          window icon
│   ├── brand_button() / brand_entry()
├── Compression helpers
│   ├── calculate_video_bitrate()   target size / duration
│   ├── get_ffmpeg_path()           app dir → system PATH → None
│   ├── get_video_duration()        ffprobe
│   ├── parse_ffmpeg_time()         Rust (PyO3) with Python fallback
│   ├── format_duration()           "1 h 2 min" / "2 min 5 sec"
│   ├── confirm_long_video()        > 5 minutes asks first
│   ├── build_ffmpeg_command()      validate + build args (x264 `faster`)
│   └── compress_once()             synchronous encode
├── show_compress_progress()        shared modal progress window
├── App                             main window + file pickers + run()
├── cli_entry()                     CLI / right-click path
└── __main__                        GUI when no argument, CLI otherwise
```

## Entry Flow

```text
Right-click / drag-drop ─┐
GUI window ──────────────┼──> get_video_duration()
CLI argument ────────────┘         │
                                   v
                         build_ffmpeg_command()
                                   │
                    > 5 min? ask ──┤
                                   v
                         show_compress_progress()
                                   │
                         FFmpeg → parse_ffmpeg_time()
                                   │
                         {name}_compressed_9mb.mp4
```

## Threading

The progress window starts one background thread that reads FFmpeg stdout. That thread only writes
to a shared `state` dict; the Tk main thread updates widgets from `after()` polling. This keeps
Tkinter calls on the main thread. Cancel sets the flag and terminates FFmpeg.

## Rust Parser

`rust/parse-ffmpeg-time-rs/` is a PyO3 crate generated and gated by rust-anything. `app.py` loads it
from the marked enable block above `if __name__ == "__main__"`, so both the GUI and CLI use it.
When the `.pyd` is missing, the Python implementation is used. `rust-anything gate` checks 43
recorded cases and the API surface.

## Key Files

| File | Role |
| --- | --- |
| `app.py` | GUI, CLI, compression logic, brand tokens |
| `rust/parse-ffmpeg-time-rs/` | Rust progress parser + recorded cases |
| `bench/encode_bench.py` | Encode comparison (x264 presets, NVENC, copy) |
| `assets/brand/` | Logo, app icon, window assets |
| `VideoCompressor9MB.spec` | PyInstaller build (outputs `dist/app.exe`) |
| `setup_compress9mb.iss` | Inno Setup installer (video-only legacy keys) |
| `shell_extension/` | C++ `IExplorerCommand` DLL + MSIX packaging |
| `docs/demo/` | README screenshots |

---

Related: [[docs/features/compression-workflow]] | [[docs/features/entry-modes]] | [[docs/integrations/ffmpeg]] | [[docs/integrations/shell-extension]] | [[DESIGN]]
