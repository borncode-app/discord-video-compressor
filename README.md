<div align="center">

<img src="assets/brand/borncode-video-horizontal.png" width="360" alt="BornCode">

# Compress to ~9MB

**Windows 11 right-click · GUI · CLI — get any video under Discord's 10 MB limit.**

[![Rust](https://img.shields.io/badge/Rust-hot%20path-000000?style=for-the-badge&logo=rust)](https://www.rust-lang.org/)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Windows 11](https://img.shields.io/badge/Windows-11-0078D6?style=for-the-badge&logo=windows11&logoColor=white)](https://www.microsoft.com/windows/windows-11)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

</div>

---

## Right-click on Windows 11

**Compress to ~9MB** appears directly in the modern menu — no *Show more options*.
It is registered **only for video files**, so documents, folders, and programs never show it.

![Right-click menu on a video](docs/demo/context-menu-video.png)

| A text file | Video over 5 minutes |
| --- | --- |
| ![No menu on a text file](docs/demo/context-menu-non-video.png) | ![5-minute warning](docs/demo/long-video-warning.png) |

Supported: `.mp4` `.m4v` `.mkv` `.avi` `.mov` `.webm` `.wmv` `.flv` `.ts` `.mts` `.m2ts` `.mpg` `.mpeg` `.3gp` `.ogv`

Output is always `{name}_compressed_9mb.mp4` next to the source. Cancelling (or closing) the
progress window stops FFmpeg and deletes the unfinished output.

---

## App

![Main window](docs/demo/main-window.png)

| Progress | Done |
| --- | --- |
| ![Progress](docs/demo/progress.png) | ![Success](docs/demo/success.png) |

---

## Performance

Measured on a 20 s 1080p clip, 8.2 MB target, Ryzen 5 5600 + GTX 1650.
Rerun it with `python bench/encode_bench.py`.

| Path | Time | vs medium | VMAF | Output | Note |
| --- | ---: | ---: | ---: | ---: | --- |
| x264 `medium` (old default) | 8.5 s | 1.00x | 92.9 | 8.09 MB | baseline |
| **x264 `faster` (current default)** | **5.8 s** | **1.46x** | **92.8** | **8.10 MB** | same quality, free speed |
| x264 `veryfast` | 5.4 s | 1.57x | 91.7 | 8.11 MB | |
| x264 `ultrafast` | 3.6 s | 2.39x | 90.4 | 8.12 MB | quality drop |
| **NVENC p1** | **2.8 s** | **3.03x** | **94.0** | **8.48 MB** | NVIDIA GPU |
| NVENC p5 | 2.8 s | 3.04x | 93.2 | 8.91 MB | overshoots 8.2 MB |
| stream copy | 0.04 s | — | 100 | unchanged | only if input already < 10 MB |

The default is now `-preset faster`: **46% faster** with the same measured quality. NVENC is ~3x faster but needs a supported GPU and can overshoot the 8.2 MB target. Encoding time is FFmpeg-bound; the app's Rust parser saves only the progress-loop overhead (1.3 µs → 502 ns, 2.6x, 43/43 recorded cases).

---

## Install

1. **Installer** — run `Setup_BornCodeCompress.exe` from Releases, or
2. **Portable** — keep `app.exe`, `ffmpeg.exe`, `ffprobe.exe` together, or
3. **Windows 11 menu** —

```powershell
powershell -ExecutionPolicy Bypass -File shell_extension\build_msix.ps1 -Install -RestartExplorer
```

The installer is video-only and can create a desktop shortcut.

---

## CLI

```bash
python app.py "C:\Videos\clip.mkv"
```

```text
OK: C:\Videos\clip_compressed_9mb.mp4 (8.08 MB)
```

![CLI](docs/demo/cli.png)

Exit codes: `0` success · `1` cancelled · `2` error.

---

## Build

```bash
python -m pip install -r requirements-dev.txt
python -m PyInstaller --noconfirm VideoCompressor9MB.spec   # -> dist/app.exe
rust-anything gate rust/parse-ffmpeg-time-rs                 # Rust parser: 43/43
```

Requires Python 3.12, FFmpeg binaries in the repo root, and (for the shell extension) Visual Studio Build Tools + Windows SDK.

---

## Design

BornCode soft glass, blue and white: see [DESIGN.md](DESIGN.md). Logo and brand kit: [borncode-app/borncode-logo](https://github.com/borncode-app/borncode-logo).

## License

MIT — see [LICENSE](LICENSE).
