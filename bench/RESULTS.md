# Encode benchmark

Reference: 20 s, 1920x1080, 30 fps, testsrc2 + noise. Target: 8.2 MB -> 3230 kbps video + 128 kbps audio.

| Path | Time | Speed vs medium | fps | Size | VMAF (8 s) | Note |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| x264 medium (old default) | 8.5 s | 1.00x | 70.4 | 8.09 MB | 92.93 | baseline |
| x264 fast | 7.3 s | 1.16x | 82.0 | 8.08 MB | 92.05 |  |
| x264 faster (current default) | 5.8 s | 1.46x | 102.6 | 8.10 MB | 92.83 |  |
| x264 veryfast | 5.4 s | 1.57x | 110.7 | 8.11 MB | 91.67 |  |
| x264 superfast | 4.6 s | 1.85x | 130.6 | 8.15 MB | 91.08 |  |
| x264 ultrafast | 3.6 s | 2.39x | 168.6 | 8.12 MB | 90.41 |  |
| x264 medium @ 720p | 7.2 s | 1.18x | 83.1 | 8.03 MB | 88.06 | lower resolution |
| NVENC p7 (best quality) | 3.1 s | 2.72x | 191.5 | 8.62 MB | 94.15 | GTX 1650 |
| NVENC p5 (balanced) | 2.8 s | 3.04x | 214.4 | 8.91 MB | 93.18 | GTX 1650 |
| NVENC p1 (fastest) | 2.8 s | 3.03x | 213.2 | 8.48 MB | 93.97 | GTX 1650 |
| NVENC p5 @ 720p | 2.7 s | 3.13x | 220.8 | 8.71 MB | 89.14 | GTX 1650 + lower resolution |
| stream copy (input already < 10MB) | 0.0 s | 213.00x | - | 0.74 MB | 100.00 | no quality loss, size unchanged |

VMAF is computed on the first 8 seconds against the uncompressed-quality reference.
Stream copy is only valid when the source already fits under Discord's limit;
it does not reduce the file size.
