<div align="center">

# 🎬 Compress to ~9MB

**Drop any video under Discord's 10MB limit — right from the Windows 11 right-click menu.**

[![Rust](https://img.shields.io/badge/Rust-hot%20path-000000?style=for-the-badge&logo=rust)](https://www.rust-lang.org/)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Windows 11](https://img.shields.io/badge/Windows-11-0078D6?style=for-the-badge&logo=windows11&logoColor=white)](https://www.microsoft.com/windows/windows-11)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-bundled-007808?style=for-the-badge&logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

Smart bitrate calculation · GUI + CLI · Windows 11 context menu · Rust-accelerated progress parser

</div>

---

## Why this exists

Discord Free Tier caps uploads at **10 MB**. This tool takes a video of any length, calculates the
bitrate that lands just under the limit (**~8.2 MB** target), and encodes it with FFmpeg — in one
click, or one right-click.

> **Verified with real recordings, not guesses:** the FFmpeg progress parser is a Rust port checked
> by [`rust-anything`](https://github.com/erkamyaman/rust-anything) against **43 recorded cases**
> (including error paths). All 43 match, and the parser is **2.6x faster** than the Python version.

---

## Table of contents

- [Right-click on Windows 11 (primary)](#right-click-on-windows-11-primary)
- [Demo](#demo)
- [Rust port and measured performance](#rust-port-and-measured-performance)
- [The 5-minute warning](#the-5-minute-warning)
- [GUI mode](#gui-mode)
- [CLI mode](#cli-mode)
- [How the bitrate is calculated](#how-the-bitrate-is-calculated)
- [Install](#install)
- [Build from source](#build-from-source)
- [Troubleshooting](#troubleshooting)
- [License](#license)

---

## Right-click on Windows 11 (primary)

Right-click a video in File Explorer and choose **Compress to ~9MB**. It appears **directly in the
Windows 11 modern menu** — you do **not** need to open *Show more options* first.

![Windows 11 right-click menu on a video](docs/demo/context-menu-video.png)

### Only video files get the menu

The menu is registered **per video extension**. It never appears on documents, folders, shortcuts,
or programs — no more "Compress to ~9MB" on a `.txt` file:

![Right-clicking a text file shows no Compress entry](docs/demo/context-menu-non-video.png)

Supported extensions:

| Container | Extensions |
| --- | --- |
| MP4 / M4V | `.mp4` `.m4v` |
| Matroska | `.mkv` |
| AVI | `.avi` |
| QuickTime | `.mov` |
| WebM | `.webm` |
| Windows Media | `.wmv` |
| Flash | `.flv` |
| Transport stream | `.ts` `.mts` `.m2ts` |
| MPEG | `.mpg` `.mpeg` |
| Mobile / Ogg | `.3gp` `.ogv` |

Two layers enforce this:

1. `shell_extension/AppxManifest.xml` lists the extensions above (there is no `*` entry).
2. `CompressVideoExtension.cpp` re-checks the selected path in `GetState()` and returns
   `ECS_HIDDEN` for anything that is not a video, even if a shell asks for the command directly.

The output is always `{name}_compressed_9mb.mp4` next to the source file. A progress window shows
the live percentage and has a **ยกเลิก (Cancel)** button.

---

## Demo

| Main window | Compression progress |
| --- | --- |
| ![Main window](docs/demo/main-window.png) | ![Progress window](docs/demo/progress.png) |

| Long-video warning | Finished |
| --- | --- |
| ![Warning for a video over 5 minutes](docs/demo/long-video-warning.png) | ![Success dialog](docs/demo/success.png) |

CLI mode:

![CLI compression](docs/demo/cli.png)

The screenshots are captured from the actual application on Windows 11.

---

## Rust port and measured performance

The per-line progress parser (`parse_ffmpeg_time`) is ported to Rust with
[`rust-anything`](https://github.com/erkamyaman/rust-anything) and loaded through PyO3:

- `rust/parse-ffmpeg-time-rs/` — the Rust crate, generated bindings, and 43 recorded cases.
- `app.py` — loads the compiled module from the marked enable block; falls back to Python if the
  module is missing, so a fresh clone still runs.
- `rust/bench/` — the headless workloads used to profile the hot loop.

Measured with `rust-anything report`:

| Function | Original (Python) | Rust | Speedup |
| --- | ---: | ---: | ---: |
| `parse_ffmpeg_time` | 1.3 µs / call | 502 ns / call | **2.6x** |
| Recorded behavior cases | — | **43 / 43 match** | exact |

### What that means in practice

- FFmpeg still does the heavy lifting. **Wall-clock compression time is FFmpeg-bound**, so a 2-hour
  encode will not become twice as fast.
- What changed is the work Python does *while* FFmpeg runs: every progress line is parsed to update
  the bar. That loop is now Rust, so long videos with thousands of progress lines spend less time
  in Python and the UI stays responsive.
- The fallback rate in the rust-anything report is **0%**: every recorded case runs in Rust.

Verify it yourself:

```bash
rust-anything diff rust/parse-ffmpeg-time-rs     # 43/43
rust-anything gate rust/parse-ffmpeg-time-rs     # fmt, clippy, tests, API, behavior
rust-anything bench rust/parse-ffmpeg-time-rs    # original vs Rust
```

`RUST_ANYTHING_UNIT_PARSE_FFMPEG_TIME=original` (or `RUST_ANYTHING_MODE=old`) runs the Python
version for one session.

---

## The 5-minute warning

Videos longer than **5 minutes** cannot reach ~8.2 MB without dropping quality hard, and the encode
takes noticeably longer. Before starting, the app now asks:

![Warning dialog for videos over 5 minutes](docs/demo/long-video-warning.png)

- **Yes** continues with the calculated bitrate.
- **No** exits without running FFmpeg.
- Videos too long for even a positive video bitrate still fail fast with the existing Thai error.

This applies to the right-click menu, the GUI, and the CLI.

---

## GUI mode

```bash
python app.py
```

1. Pick the source video.
2. The output path is filled in automatically (`{name}_compressed_9mb.mp4`).
3. Press **เริ่มบีบอัดให้ได้ ~9MB**.
4. Watch the percentage, cancel any time, and get the final size when it finishes.

The GUI uses only the Python standard library (Tkinter) and the bundled `ffmpeg.exe` /
`ffprobe.exe`.

---

## CLI mode

```bash
python app.py "C:\Videos\clip.mkv"
```

Output:

```text
FFmpeg: ... -b:v 994k ... "C:\Videos\clip_compressed_9mb.mp4"
OK: C:\Videos\clip_compressed_9mb.mp4 (8.06 MB)
```

Drag a file onto `app.exe`, or use the right-click menu, and you get the same CLI path with a
progress window (there is no console to look at).

Exit codes: `0` success, `1` cancelled / not found, `2` error.

---

## How the bitrate is calculated

```text
target_total_kbps = (8.2 MB × 8 × 1024) / duration_seconds
video_kbps        = target_total_kbps - 128 kbps (audio)
```

Example for a 60-second clip:

```text
(8.2 × 8 × 1024) / 60 = 1122 kbps
1122 − 128            = 994 kbps video
```

The target is 8.2 MB, not 9.9 MB, because FFmpeg's average bitrate is approximate and the container
adds overhead. The safety margin keeps the file under Discord's hard 10 MB limit. Very long videos
can produce a negative bitrate; those fail with a clear Thai error instead of launching FFmpeg with
invalid arguments.

---

## Install

### Option 1 — Installer (recommended for end users)

1. Download `Setup_Compress9MB.exe` from Releases.
2. Run it (administrator).
3. Optional: desktop icon, and the right-click entry (video files only).

### Option 2 — Portable

Place `app.exe`, `ffmpeg.exe`, and `ffprobe.exe` in the same folder and run `app.exe`.

### Option 3 — Windows 11 modern context menu (MSIX)

The MSIX sparse package provides the Windows 11 menu shown above:

```powershell
powershell -ExecutionPolicy Bypass -File shell_extension\build_msix.ps1 -Install -RestartExplorer
```

The script builds the DLL, packs the manifest + DLL + stub + assets, signs with the bundled
self-signed certificate, installs the package for the current user, and restarts Explorer. The
certificate must be trusted in **Trusted Root Certification Authorities** (the script imports it
when it is missing; that step needs administrator).

> The modern menu and the Inno Setup registry entry can coexist. Both are video-only.

---

## Build from source

### Python app

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m PyInstaller --noconfirm VideoCompressor9MB.spec
# -> dist/app.exe
```

The spec bundles the compiled Rust module (`_native.pyd`) so the shipped exe uses Rust for
`parse_ffmpeg_time`. If the `.pyd` is not built, the app falls back to Python.

### Rust module

```bash
rust-anything build rust/parse-ffmpeg-time-rs
```

Requires a Rust toolchain (MSVC on Windows). `rust-anything record` / `diff` / `gate` reproduce the
43-case check.

### Shell extension

```bash
cd shell_extension
build_cpp.bat
powershell -ExecutionPolicy Bypass -File build_msix.ps1
```

See [`docs/integrations/shell-extension.md`](docs/integrations/shell-extension.md) for the full
registration, signing, and troubleshooting guide.

---

## Project layout

```text
app.py                         GUI + CLI + compression logic
rust/parse-ffmpeg-time-rs/     Rust port + recorded cases + report
rust/bench/                    profiling workloads and inputs
shell_extension/               C++ IExplorerCommand DLL + MSIX package
docs/                          architecture, features, integrations, reference
tests/                         pytest suite (FFmpeg mocked)
VideoCompressor9MB.spec        PyInstaller spec (outputs app.exe)
setup_compress9mb.iss          Inno Setup installer (legacy menu, video-only)
```

---

## Troubleshooting

| Problem | Fix |
| --- | --- |
| "ไม่พบ FFmpeg/ffprobe" | Put `ffmpeg.exe` and `ffprobe.exe` next to `app.exe`, or add FFmpeg to `PATH`. |
| Menu does not appear on a video | Restart Explorer. Confirm the MSIX package is installed (`Get-AppxPackage *Compress*`) and the extension is in the list above. |
| Menu appears on non-video files | An old build registered under `*`. Delete `HKEY_LOCAL_MACHINE\Software\Classes\*\shell\CompressVideo` and reinstall the current MSIX/installer. |
| "ยาวเกินไปสำหรับงบขนาดไฟล์" | The video cannot fit ~8.2 MB even at a positive video bitrate. Trim it or raise `TARGET_FILESIZE_MB`. |
| Output is still over 10 MB | FFmpeg overshoots on some sources; lower `TARGET_FILESIZE_MB` to 7.8–8.0. |
| Rust module missing | Run `rust-anything build rust/parse-ffmpeg-time-rs`; without it the app uses the Python fallback. |

---

## License

MIT — see [LICENSE](LICENSE).

Built with AI assistance; logic, requirements, and verification by the author.
