# Design Decisions

> Records notable design choices and their rationale.
> Add new entries at the top.

---

## 2026-12-06: BornCode rebrand, English UI, and `faster` preset

- **Decision**: Rebrand the app as **BornCode Compress** (logo, icon, colours, installer, MSIX assets), switch all UI/CLI strings to English, and change the x264 preset from `medium` to `faster`. The Explorer item stays the short, functional `Compress to ~9MB` so the menu stays compact.
- **Why**: The brand kit is the product identity; the UI is now English-only for a wider audience. The encode benchmark (20 s 1080p, 8.2 MB target) measured `faster` at 1.46x the speed of `medium` with the same VMAF (92.8 vs 92.9), so it is a free win. NVENC is ~3x faster but needs a supported GPU and overshoots the 8.2 MB target.
- **Impact**: `format_duration()` replaces the Thai formatter; tests and docs use English strings. `dist/app.exe` embeds the logo assets. The MSIX package version is `1.0.4.0`. `bench/encode_bench.py` records the preset/NVENC comparison.

---

## 2026-12-06: Video-only context menu and 5-minute warning

- **Decision**: The Explorer command is registered only for video extensions (MSIX `ItemType` per extension, Inno Setup `SystemFileAssociations\video`, manual `register.reg` per extension), never under `*`. The C++ `GetState()` returns `ECS_HIDDEN` unless every selected item is a video. Videos longer than 5 minutes (`MAX_WARN_DURATION_SECONDS = 300`) ask Yes/No before compression in GUI, CLI, and right-click modes.
- **Why**: A `*` registration made "Compress to ~9MB" appear on documents, folders, and programs. Long videos cannot reach ~8.2 MB without a large quality drop and take much longer to encode, so the user should decide before the process starts.
- **Impact**: Old `*` registry keys must be removed on upgrade. The bitrate validation still runs before the warning, so an impossible video still fails fast with the existing Thai error instead of asking.

## 2026-12-06: Rust port of parse_ffmpeg_time

- **Decision**: Move the per-line FFmpeg progress parser to Rust (`rust/parse-ffmpeg-time-rs`, PyO3) with rust-anything. `app.py` loads it from the generated enable block (moved above `if __name__ == "__main__"` so the running app uses it too) and falls back to Python when the module is absent.
- **Why**: It is the only CPU work the app does while FFmpeg runs. rust-anything recorded 43 cases, `gate` passes, and the report measures 2.6x (1.3 µs → 502 ns per call, bridge included). Overall compression time stays FFmpeg-bound.
- **Impact**: PyInstaller now bundles `_native.pyd`; rebuild with `rust-anything build` after changing `port.rs`. The `.pyd` is git-ignored, so a fresh clone falls back to Python until built.

---

## 2026-07-11: Shared progress popup with thread-safe UI updates

- **Decision**: Extract `build_ffmpeg_command()` (validate + build FFmpeg args) and `show_compress_progress()` (progress window) as shared functions for GUI and CLI modes, still inside app.py. The FFmpeg-reading thread only writes to shared state; widgets update from the main thread via `after()` polling.
- **Why**: The duplicated popup caused a real bug — CLI/right-click mode skipped the too-long-video check and launched FFmpeg with a negative bitrate. The old code also updated Tkinter widgets from a background thread, violating the project's own thread-safety rule.
- **Impact**: CLI/right-click errors now show a dialog (users without a console see failures). Any popup change now happens in one place. app.py stays a single-file monolith.

## 2026-05-16: Obsidian-compatible documentation system

- **Decision**: Install a modular documentation system with hub-and-spoke architecture, migrating content from the monolithic AGENTS.md into focused docs.
- **Why**: AGENTS.md was 47KB — too large for a single AI context window. Modular docs let agents load only what they need. Wiki links enable Obsidian graph navigation.
- **Impact**: All AGENTS.md content is preserved across 10 focused docs. AGENTS.md removed after verification (Phase 4).

## 2026-03-15: 8.2 MB target size (not 10 MB)

- **Decision**: Target output is 8.2 MB, not the full 10 MB Discord Free Tier limit.
- **Why**: Bitrate calculations are approximate because FFmpeg uses variable bitrate encoding. A safety margin prevents output from exceeding the 10 MB hard limit. 8.2 MB was chosen as a practical balance between quality and reliability.
- **Impact**: Anyone tuning `TARGET_FILESIZE_MB` should not exceed ~9.0 MB without accepting risk of Discord rejection.

## 2026-03-15: Single-file architecture (app.py)

- **Decision**: All GUI, CLI, and compression logic lives in a single 282-line Python file.
- **Why**: The application is small enough that a single file is simpler than a package structure. Reduces packaging complexity for PyInstaller. No module imports to manage.
- **Impact**: The file has some code duplication (CLI mode duplicates the progress popup). This is an accepted tradeoff for simplicity.

## 2026-03-15: Tkinter over Qt or web frameworks

- **Decision**: Use Tkinter (Python built-in) for the GUI.
- **Why**: Tkinter requires no external dependencies. The GUI is simple (file pickers, buttons, progress bar). No need for the complexity of Qt or a web stack.
- **Impact**: UI styling is limited to Tkinter's capabilities. Cross-platform look-and-feel varies.

---

Related: [[CLAUDE]] | [[docs/_index]]
