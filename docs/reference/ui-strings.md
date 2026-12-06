# UI Strings

> English UI text used by the app, the CLI, and the Windows context menu.

---

## Context Snapshot

- All user-facing strings are English (see `.claude/rules/ui-language.md`)
- Brand name: **BornCode**
- Output files use `{name}_compressed_9mb.mp4`

## Main Window

| String | Source | Context |
| --- | --- | --- |
| `BornCode Video Compressor (~9MB)` | `app.py` | Window title |
| `Compress videos for Discord • Right-click on Windows 11` | `app.py` | Header tagline |
| `Source video` | `app.py` | Input label |
| `Choose file` | `app.py` | Input button |
| `Output video` | `app.py` | Output label |
| `Save location` | `app.py` | Output button |
| `Compress to ~9MB` | `app.py` | Primary button |
| `Fast mode (720p · 30 fps)` | `app.py` | Optional checkbox |
| `Status: Ready` | `app.py` | Initial status |
| `Status: Already under 10 MB — copying…` | `app.py` | Copy fast path |
| `Status: Compressing with NVENC…` / `x264` | `app.py` | Encoder in status |
| `Status: Compressing…` | `app.py` | While FFmpeg runs |
| `Finished: {mb:.2f} MB` | `app.py` | Success status |
| `Compression cancelled` | `app.py` | Cancel status |

## Dialogs

| String | Source | Context |
| --- | --- | --- |
| `BornCode • Incomplete information` | `app.py` | Missing file title |
| `Please choose both a source and an output file.` | `app.py` | Missing file message |
| `BornCode • Compression successful` | `app.py` | Success title |
| `BornCode • Already small enough` | `app.py` | Copy fast path title |
| `Copied without re-encoding.` | `app.py` | Copy fast path body |
| `BornCode • FFmpeg error` | `app.py` | FFmpeg failure title |
| `BornCode • Error` | `app.py` | Generic error title |
| `FFmpeg/ffprobe not found` | `app.py` | Missing dependency |

## Long-Video Warning

| String | Source | Context |
| --- | --- | --- |
| `BornCode • Video over 5 minutes` | `app.py` | Warning title |
| `This video is {duration} long (over 5 min).` | `app.py` | Body |
| `Compression may take a while and quality may drop. Continue?` | `app.py` | Question |
| `45 sec` / `2 min 5 sec` / `1 h 2 min` | `app.py` | `format_duration()` |

## Progress Window

| String | Source | Context |
| --- | --- | --- |
| `BornCode • Compressing…` | `app.py` | Window title |
| `Compressing…` | `app.py` | Header |
| `Cancel` | `app.py` | Cancel button |
| `{percent}%` | `app.py` | Progress label |

## File Dialogs

| String | Context |
| --- | --- |
| `Select video file` | Open dialog title |
| `Output location` | Save dialog title |
| `Video` / `All` / `MP4` | File-type filters |

## CLI

| String | Context |
| --- | --- |
| `FFmpeg/ffprobe not found` | Missing dependency, exit 1 |
| `[Warning] Very low video bitrate: {v_kbps:.2f} kbps` | Low bitrate warning |
| `Cancelled: user declined a video over 5 minutes` | Warning declined, exit 1 |
| `OK: {out} ({mb:.2f} MB)` | Success, exit 0 |
| `OK (copied, no re-encode): {out} ({mb:.2f} MB)` | Input already under 9.5 MB |
| `Encoder: NVENC` / `Encoder: NVENC (fast 720p/30)` / `Encoder: x264` | Encoder line |
| `Compression cancelled` | Cancelled in progress, exit 1 |
| `ERR: {e}` | Failure, exit 2 |

## Windows Context Menu

| String | Source | Context |
| --- | --- | --- |
| `Compress to ~9MB` | `shell_extension/CompressVideoExtension.cpp` | Menu item |
| `BornCode: compress a video to ~9MB for Discord` | `shell_extension/CompressVideoExtension.cpp` | Tooltip |
| `BornCode Compress` | `setup_compress9mb.iss`, `AppxManifest.xml` | Installed app name |

---

Related: [[CLAUDE]] | [[docs/features/entry-modes]] | [[docs/reference/constants]] | [[README]]
