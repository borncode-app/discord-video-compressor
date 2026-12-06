# Entry Modes

> Three ways users can invoke the application: GUI, CLI, and right-click context menu.

---

## Overview

The application supports three distinct entry paths, all leading to the same compression workflow. Each mode has different initialization, window setup, and output behavior, but shares the same core logic (bitrate calculation + FFmpeg execution).

## Context Snapshot

- Mode selection happens in `__main__` based on `sys.argv`
- GUI mode: full Tkinter window with file pickers
- CLI mode: standalone progress window + console output
- Context menu: invokes CLI mode with the right-clicked file path
- All modes use the same `get_ffmpeg_path()` and `compress_once()` functions

## When to Read This

### Trigger

- Adding a new entry mode or modifying existing ones
- Changing how the app is invoked (new CLI flags, new shortcuts)
- Debugging startup or argument parsing issues
- Working on context menu or drag-drop integration

### Read With

- `docs/architecture/structure.md` [[docs/architecture/structure]] — overall code structure and threading model
- `docs/integrations/shell-extension.md` [[docs/integrations/shell-extension]] — how the context menu is registered
- `docs/features/compression-workflow.md` [[docs/features/compression-workflow]] — what happens after entry

## Mode 1: GUI Application

**Triggered by:** running `python app.py` with no arguments (or double-clicking the executable)

**Entry point:** the `__main__` block → `root = tk.Tk()` → `App(root)` → `root.mainloop()`

**Flow:**
1. Create Tkinter root window (520x540 pixels)
2. `App.__init__()` calls `get_ffmpeg_path()` - shows error if not found
3. User selects input file via file dialog → output path auto-generated
4. Optional: tick **Fast mode (720p · 30 fps)**
5. Click "Compress to ~9MB" → `App.run()` starts
6. Files under 9.5 MB are copied/remuxed without re-encoding
7. Otherwise the encoder is auto-selected (NVENC, else x264 `faster`)
8. If the video is longer than 5 minutes, `confirm_long_video()` asks first
9. Progress popup appears as `tk.Toplevel` (child of main window)
10. On completion: message box with file path and size

**Key files:** `app.py` (`App`, `brand_button`, `show_compress_progress`)

## Mode 2: CLI / Drag-Drop

**Triggered by:** `python app.py "path/to/video.mp4"` (or dragging a file onto the executable). Add `--fast` for 720p / 30 fps.

**Entry point:** `__main__` block → `cli_entry(path, fast_mode)`

**Flow:**
1. Get FFmpeg path - print error and exit(1) if not found
2. Auto-generate output path: `{input_name}_compressed_9mb.mp4` in same directory
3. If the source is under 9.5 MB, copy/remux it and exit(0) with `OK (copied, no re-encode)`
4. Detect the encoder: NVENC if a test encode succeeds, else x264 `faster`
5. Calculate bitrate and build the FFmpeg command (optionally 720p/30)
6. If the video is longer than 5 minutes, ask Yes/No; No exits with code 1
7. Create standalone `tk.Tk()` progress window (not Toplevel)
8. Run FFmpeg in background thread with Rust progress parsing
9. On success: print `OK: {output_path} ({size_mb:.2f} MB)` → dialog → exit(0)
10. On cancel: stop FFmpeg, delete the unfinished output, print "Compression cancelled" → exit(1)
11. On error: print `ERR: {error}` → exit(2)

**Key difference from GUI mode:** This mode creates its own `tk.Tk()` root instead of a child
`tk.Toplevel`; both modes share `show_compress_progress()` and `parse_ffmpeg_time()`.

**Key files:** `app.py` (`cli_entry`, `copy_or_remux`, `detect_h264_encoder`)

## Mode 3: Right-Click Context Menu

**Triggered by:** right-clicking a video file in Windows Explorer → "Compress to ~9MB"

**Mechanism:**
1. The Inno Setup installer writes video-only registry keys under
   `HKEY_LOCAL_MACHINE\Software\Classes\SystemFileAssociations\video\shell\CompressTo9MB`
2. The registry command invokes `app.exe "%1"` where `%1` is the right-clicked file path
3. This passes through to CLI mode (`cli_entry(sys.argv[1])`), including the 5-minute warning

**Alternative (Windows 11):** The C++ COM shell extension (`shell_extension/`) adds the same menu
item directly to the modern Windows 11 context menu. The MSIX manifest lists only video
extensions (no `*`), and `GetState()` hides the command for any non-video selection. See
[[docs/integrations/shell-extension]] for details.

**Key files:** `setup_compress9mb.iss` (registry keys), `shell_extension/CompressVideoExtension.cpp` (COM DLL)

## Entry Point Code

```python
# app.py __main__
if __name__ == "__main__":
    if len(sys.argv) >= 2:
        cli_entry(sys.argv[1])     # CLI mode
    else:
        root = tk.Tk()
        App(root)
        root.mainloop()            # GUI mode
```

## File Selection

### GUI Mode
- `pick_in()`: file dialog with video filter (`*.mp4;*.mkv;*.avi;*.mov;*.webm`)
- Auto-generates output filename: `{original_name}_compressed_9mb.mp4` in same directory
- `pick_out()`: save dialog to customize output location

### CLI Mode
- Input file comes from `sys.argv[1]`
- Output auto-generated: `{original_name}_compressed_9mb.mp4` in same directory
- No file dialog shown

## Supported Video Formats

The GUI file picker offers the five common containers:

| Format | Extension |
|--------|-----------|
| MPEG-4 | `.mp4` |
| Matroska | `.mkv` |
| AVI | `.avi` |
| QuickTime | `.mov` |
| WebM | `.webm` |

The Windows 11 right-click menu additionally appears for `.m4v`, `.wmv`, `.flv`, `.ts`, `.mts`,
`.m2ts`, `.mpg`, `.mpeg`, `.3gp`, and `.ogv`. CLI mode accepts any path FFmpeg can open.

Output is always `.mp4` regardless of input format.

## Troubleshooting

### App crash on drag-drop

| Cause | Solution |
|-------|----------|
| Unicode characters in path (Thai, Chinese) | Ensure the system locale supports UTF-8 |
| Spaces in file path | The file path should be quoted; check if Windows passes quotes correctly |

### Context menu not appearing

See [[docs/integrations/shell-extension]] for full troubleshooting steps. Common causes: missing admin rights during install, Windows Defender blocking, or Explorer needing restart.

---

Related: [[docs/architecture/structure]] | [[docs/features/compression-workflow]] | [[docs/integrations/shell-extension]] | [[docs/integrations/ffmpeg]]
