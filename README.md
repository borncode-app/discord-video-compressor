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

### Speed modes

- **Auto encoder** — uses **NVENC** when the GPU supports it, otherwise x264 `faster`.
- **Fast mode** — checkbox in the app, or `--fast` in the CLI: 720p · 30 fps.
- **Already small** — a file under 9.5 MB is copied/remuxed without re-encoding.
- Override the encoder with `BORNCODE_ENCODER=nvenc` or `x264`.

---

## Performance

Measured on a 20 s 1080p clip, 8.2 MB target, Ryzen 5 5600 + GTX 1650.
Rerun it with `python bench/encode_bench.py`.

| Path | Time | vs medium | VMAF | Output |
| --- | ---: | ---: | ---: | ---: |
| x264 `medium` (old default) | 8.5 s | 1.00x | 92.9 | 8.09 MB |
| x264 `faster` (fallback) | 5.8 s | 1.46x | 92.8 | 8.10 MB |
| **NVENC p1 (auto default)** | **2.8 s** | **3.03x** | **94.0** | **8.48 MB** |
| **NVENC + Fast mode (720p/30)** | **2.7 s** | **3.1x** | 89.1 | 8.71 MB |
| stream copy (< 9.5 MB input) | 0.04 s | — | 100 | unchanged |

On a real 60 s 720p clip: x264 `medium` 5.7 s, x264 `faster` 5.0 s, **NVENC 2.1 s**
(2.7x vs medium). Encoding time is FFmpeg-bound; the Rust `parse_ffmpeg_time` port saves only the
progress-loop overhead (1.3 µs → 502 ns, 2.6x, 43/43 recorded cases).

---

## Install

1. **Installer** — [download `Setup_BornCodeCompress.exe`](https://github.com/borncode-app/discord-video-compressor/releases/latest/download/Setup_BornCodeCompress.exe) (includes FFmpeg), or
2. **Portable** — [download `BornCodeCompress.exe`](https://github.com/borncode-app/discord-video-compressor/releases/latest/download/BornCodeCompress.exe) and keep `ffmpeg.exe`, `ffprobe.exe` together, or
3. **Windows 11 menu** —

```powershell
powershell -ExecutionPolicy Bypass -File shell_extension\build_msix.ps1 -Install -RestartExplorer
```

The installer is video-only and can create a desktop shortcut.

---

## CLI

```bash
python app.py "C:\Videos\clip.mkv"          # auto encoder
python app.py --fast "C:\Videos\clip.mkv"   # 720p / 30 fps
```

```text
Encoder: NVENC (fast 720p/30)
OK: C:\Videos\clip_compressed_9mb.mp4 (8.08 MB)
```

A file already under 9.5 MB prints `OK (copied, no re-encode)` instead.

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
