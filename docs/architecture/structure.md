# App Architecture

> Single-file Tkinter application with GUI, CLI, and FFmpeg integration.

---

## Overview

The entire application lives in `app.py` — a 229-line Python file containing six helper functions, one GUI class, and one CLI entry function. The architecture prioritizes simplicity over modularity: no packages, no imports beyond stdlib + Tkinter, no configuration files.

## Context Snapshot

- Single file: `app.py` (229 lines)
- No package structure, no external Python dependencies at runtime
- Two modes: GUI (Tkinter) and CLI (command-line argument)
- Threading for FFmpeg progress tracking (background thread + Tkinter main loop)
- Thai-language UI throughout

## When to Read This

### Trigger

- Modifying the application structure or adding a new subsystem
- Understanding how GUI, CLI, and FFmpeg threads interact
- Onboarding to understand the codebase layout

### Read With

- `docs/features/compression-workflow.md` [[docs/features/compression-workflow]] — the core compression logic
- `docs/features/entry-modes.md` [[docs/features/entry-modes]] — how users invoke the app
- `docs/integrations/ffmpeg.md` [[docs/integrations/ffmpeg]] — FFmpeg integration details

## Code Structure

```text
app.py
├── Constants (lines 6-8)
│   ├── TARGET_FILESIZE_MB = 8.2
│   ├── AUDIO_BITRATE_KBPS = 128
│   └── MIN_VIDEO_BITRATE_KBPS = 64
│
├── Helper Functions (lines 10-77)
│   ├── calculate_video_bitrate()   — bitrate formula (target size / duration)
│   ├── get_ffmpeg_path()           — locate FFmpeg binary (app dir → system PATH → None)
│   ├── get_video_duration()        — extract duration via ffprobe
│   ├── parse_ffmpeg_time()         — parse `time=` progress lines into seconds
│   ├── build_ffmpeg_command()      — validate bitrate + build FFmpeg args (shared)
│   └── compress_once()             — run FFmpeg synchronously (no progress UI)
│
├── show_compress_progress() (lines 79-136)
│   └── shared progress window + cancel, used by both GUI and CLI modes
│
├── App Class (lines 138-189)
│   ├── __init__()                  — create Tkinter GUI window
│   ├── pick_in() / pick_out()      — file selection dialogs
│   └── run()                       — start compression from GUI
│
└── Entry Points (lines 191-228)
    ├── cli_entry()                 — CLI mode (standalone progress window + dialogs)
    └── __main__                    — select mode based on sys.argv
```

## Key Files

| File | Role |
|------|------|
| `app.py` | All application code — GUI, CLI, compression logic |
| `rust/parse-ffmpeg-time-rs/` | Rust port of `parse_ffmpeg_time()` (PyO3), gated by rust-anything |
| `rust/bench/` | Profiling workloads and recorded inputs for the Rust port |
| `VideoCompressor9MB.spec` | PyInstaller build configuration |
| `setup_compress9mb.iss` | Inno Setup installer script with context menu registration |
| `shell_extension/` | Native C++ COM DLL for Windows 11 context menu |

## Main Workflow

```text
User Input
├── Right-Click Context Menu ──┐
├── GUI Window ────────────────┤
└── CLI / Drag-Drop ───────────┤
                               ▼
                    ┌─────────────────────┐
                    │  get_ffmpeg_path()  │
                    │  Validate FFmpeg    │
                    └────────┬────────────┘
                             ▼
                    ┌─────────────────────┐
                    │ get_video_duration() │
                    │ via ffprobe          │
                    └────────┬────────────┘
                             ▼
                    ┌─────────────────────┐
                    │  Bitrate Calculation │
                    │  (target / duration) │
                    └────────┬────────────┘
                             ▼
                    ┌─────────────────────┐
                    │  FFmpeg Execution    │
                    │  (threaded)          │
                    │  Progress tracking   │
                    └────────┬────────────┘
                             ▼
                    ┌─────────────────────┐
                    │  Output File         │
                    │  ~8.2 MB MP4         │
                    └─────────────────────┘
```

## Component Interaction

```text
┌──────────────┐     ┌──────────────┐
│  User Input  │     │  File System │
│  (video)     │     │              │
└──────┬───────┘     └──────┬───────┘
       │                    │
       ▼                    │
  ┌──────────┐              │
  │  app.py  │              │
  └────┬─────┘              │
       │                    │
       ▼         ▼          ▼
  ┌─────────┐ ┌────────┐ ┌────────┐
  │ ffprobe │ │ ffmpeg │ │Tkinter │
  │  .exe   │ │  .exe  │ │  GUI   │
  └─────────┘ └────────┘ └────────┘
       │          │           │
       └──────────┴───────────┘
                  │
                  ▼
          ┌──────────────┐
          │ Output File  │
          │  (~8.2 MB)   │
          └──────────────┘
```

## Threading Model

The progress window (`show_compress_progress()`) uses two threads:

1. **Main thread** — runs the Tkinter event loop and owns all widgets; a `poll()` callback scheduled via `win.after(100, ...)` reads shared state and updates the progress bar/label
2. **Background thread** — runs the FFmpeg process, parses each stdout line with `parse_ffmpeg_time()`, and writes the computed percentage into a shared `state` dict (never touches widgets)

`win.grab_set()` makes the window modal. GUI mode passes `parent` and blocks on `parent.wait_window(win)`; CLI mode passes no parent, so the function creates its own `tk.Tk()` root and blocks on `mainloop()`. The cancel button sets `state['cancelled']` and terminates the FFmpeg process; `poll()` then stops the progress bar and destroys the window from the main thread.

## Rust Port

`parse_ffmpeg_time()` is ported to Rust (`rust/parse-ffmpeg-time-rs/`, PyO3) with
rust-anything. `app.py` loads the compiled module from the marked block at the end of
the file, so the FFmpeg progress loop calls the Rust function when the module is built.
The port keeps the original's behavior, including `None` for lines without `time=`
and the same errors for non-string input.

- Verified: 43/43 recorded cases match; `rust-anything gate` passes.
- Measured: 2.1x faster than Python for the progress-parsing loop, bridge included.
- Rebuild: `rust-anything build rust/parse-ffmpeg-time-rs` (requires the Rust toolchain).
- Fallback: set `RUST_ANYTHING_UNIT_PARSE_FFMPEG_TIME=original` or `RUST_ANYTHING_MODE=old`.
- Workloads: `python rust/bench/parse_workload.py` profiles the parser;
  `python rust/bench/workload.py rust/bench/sample.mp4` runs the real compression pipeline headlessly.
- Regenerate/verify: `rust-anything record`, `diff`, `bench`, `gate` on the crate.

The remaining application code (GUI, FFmpeg invocation, bitrate calculation) is still
Python; moving the whole app to a standalone Rust binary is the next, larger step.


## How to Extend

**Adding a new GUI widget:**
1. Add the widget in `App.__init__()` (lines 123-140)
2. If it affects compression, update `App.run()` (lines 156-180)
3. Add any new Thai strings to `docs/reference/thai-glossary.md`

**Adding a new CLI flag:**
1. Modify the `__main__` block (lines 277-281) to parse new arguments
2. Pass new arguments to `cli_entry()` or a new entry function

**Adding a new compression mode:**
1. Modify or extend `compress_once()` (lines 39-55)
2. Update the bitrate calculation formula if needed
3. Document new constants in `docs/reference/constants.md`

## Decision Trace

- **Decision**: Single-file monolith over package structure
- **Why**: ~230 lines is manageable in one file. Avoids import complexity, reduces PyInstaller configuration, and simplifies the build.
- **Impact**: GUI and CLI share `build_ffmpeg_command()` and `show_compress_progress()`; the earlier popup duplication was removed in 2026-07 (see [[decisions]]).

---

Related: [[docs/features/compression-workflow]] | [[docs/features/entry-modes]] | [[docs/integrations/ffmpeg]] | [[docs/project/overview]]
