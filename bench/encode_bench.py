"""Encode benchmark: compare every faster-than-medium FFmpeg path.

Reference clip: 20 s, 1920x1080, 30 fps, testsrc2 plus temporal/spatial noise
(so the encoder has real detail to spend bits on).  The target bitrate is the
same formula the app uses for an 8.2 MB output.

Run from the repository root:

    python bench/encode_bench.py

Writes bench/results.json and bench/RESULTS.md.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FFMPEG = os.path.join(ROOT, "ffmpeg.exe")
FFPROBE = os.path.join(ROOT, "ffprobe.exe")
BENCH = os.path.join(ROOT, "bench")
OUT = os.path.join(BENCH, "out")
REFERENCE = os.path.join(BENCH, "reference.mp4")
SMALL = os.path.join(BENCH, "small.mp4")

DURATION = 20.0
FPS = 30
TARGET_MB = 8.2
AUDIO_KBPS = 128
VIDEO_KBPS = int((TARGET_MB * 8 * 1024) / DURATION - AUDIO_KBPS)
FRAMES = int(DURATION * FPS)

CONFIGS = [
    # key, label, video args, notes
    ("x264_medium", "x264 medium (old default)", ["-c:v", "libx264", "-preset", "medium"], "baseline"),
    ("x264_fast", "x264 fast", ["-c:v", "libx264", "-preset", "fast"], ""),
    ("x264_faster", "x264 faster (current default)", ["-c:v", "libx264", "-preset", "faster"], ""),
    ("x264_veryfast", "x264 veryfast", ["-c:v", "libx264", "-preset", "veryfast"], ""),
    ("x264_superfast", "x264 superfast", ["-c:v", "libx264", "-preset", "superfast"], ""),
    ("x264_ultrafast", "x264 ultrafast", ["-c:v", "libx264", "-preset", "ultrafast"], ""),
    ("x264_720p", "x264 medium @ 720p", ["-c:v", "libx264", "-preset", "medium", "-vf", "scale=-2:720"], "lower resolution"),
    ("nvenc_p7", "NVENC p7 (best quality)", ["-c:v", "h264_nvenc", "-preset", "p7", "-rc", "vbr", "-tune", "hq"], "GTX 1650"),
    ("nvenc_p5", "NVENC p5 (balanced)", ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-tune", "hq"], "GTX 1650"),
    ("nvenc_p1", "NVENC p1 (fastest)", ["-c:v", "h264_nvenc", "-preset", "p1", "-rc", "vbr", "-tune", "hq"], "GTX 1650"),
    ("nvenc_720p", "NVENC p5 @ 720p", ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-tune", "hq", "-vf", "scale=-2:720"], "GTX 1650 + lower resolution"),
]


def run(cmd: list[str], **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, **kwargs)


def make_reference() -> None:
    if os.path.exists(REFERENCE):
        return
    print("Generating 20 s 1080p reference clip ...", flush=True)
    run(
        [
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"testsrc2=size=1920x1080:rate={FPS}",
            "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
            "-t", str(DURATION),
            "-vf", "noise=alls=10:allf=t+u",
            "-c:v", "libx264", "-preset", "medium", "-crf", "16",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
            REFERENCE,
        ],
        check=True,
    )


def make_small() -> None:
    if os.path.exists(SMALL):
        return
    print("Generating a small already-under-10MB clip ...", flush=True)
    run(
        [
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30",
            "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
            "-t", "5", "-c:v", "libx264", "-preset", "medium", "-crf", "30",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k",
            SMALL,
        ],
        check=True,
    )


def vmaf(dist: str, ref: str, log: str, seconds: int = 8) -> float | None:
    """VMAF of a short prefix; both inputs are scaled back to 1080p."""
    log_name = os.path.basename(log)
    result = run(
        [
            FFMPEG, "-hide_banner", "-loglevel", "error",
            "-i", dist, "-i", ref,
            "-lavfi", (
                "[0:v]scale=1920:1080:flags=bicubic,format=yuv420p[dist];"
                "[1:v]scale=1920:1080:flags=bicubic,format=yuv420p[ref];"
                f"[dist][ref]libvmaf=log_path={log_name}:log_fmt=json"
            ),
            "-t", str(seconds), "-an", "-f", "null", "NUL",
        ],
        cwd=OUT,
    )
    log_path = os.path.join(OUT, log_name)
    if result.returncode != 0 or not os.path.exists(log_path):
        return None
    try:
        with open(log_path, encoding="utf-8") as handle:
            data = json.load(handle)
        return float(data["pooled_metrics"]["vmaf"]["mean"])
    except (KeyError, ValueError, json.JSONDecodeError):
        return None


def main() -> int:
    if not os.path.exists(FFMPEG):
        print(f"ffmpeg not found at {FFMPEG}", file=sys.stderr)
        return 2
    os.makedirs(OUT, exist_ok=True)
    make_reference()
    make_small()

    results = []
    for key, label, video_args, note in CONFIGS:
        output = os.path.join(OUT, f"{key}.mp4")
        if os.path.exists(output):
            os.remove(output)
        cmd = [
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-i", REFERENCE,
            *video_args,
            "-b:v", f"{VIDEO_KBPS}k",
            "-vsync", "0",
            "-c:a", "aac", "-b:a", f"{AUDIO_KBPS}k",
            output,
        ]
        print(f"Encoding {label} ...", flush=True)
        started = time.perf_counter()
        proc = run(cmd)
        elapsed = time.perf_counter() - started
        if proc.returncode != 0 or not os.path.exists(output):
            results.append({
                "key": key, "label": label, "note": note,
                "error": (proc.stderr or "").strip()[-400:],
            })
            print(f"  FAILED: {proc.returncode}", flush=True)
            continue

        size_mb = os.path.getsize(output) / (1024 * 1024)
        log = os.path.join(OUT, f"{key}.vmaf.json")
        score = vmaf(output, REFERENCE, log)
        results.append({
            "key": key,
            "label": label,
            "note": note,
            "seconds": round(elapsed, 2),
            "fps": round(FRAMES / elapsed, 1),
            "size_mb": round(size_mb, 2),
            "vmaf": round(score, 2) if score is not None else None,
            "output": os.path.relpath(output, ROOT),
        })
        print(f"  {elapsed:.1f}s  {size_mb:.2f} MB  VMAF={score}", flush=True)

    # Stream copy: only valid when the input already fits; measures the ceiling.
    copy_output = os.path.join(OUT, "copy.mp4")
    if os.path.exists(copy_output):
        os.remove(copy_output)
    started = time.perf_counter()
    copy_proc = run([
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-i", SMALL, "-c", "copy", copy_output,
    ])
    copy_seconds = time.perf_counter() - started
    if copy_proc.returncode == 0 and os.path.exists(copy_output):
        results.append({
            "key": "copy",
            "label": "stream copy (input already < 10MB)",
            "note": "no quality loss, size unchanged",
            "seconds": round(copy_seconds, 2),
            "size_mb": round(os.path.getsize(copy_output) / (1024 * 1024), 2),
            "vmaf": 100.0,
            "output": os.path.relpath(copy_output, ROOT),
        })

    baseline = next((r["seconds"] for r in results if r["key"] == "x264_medium" and "seconds" in r), None)
    for item in results:
        if "seconds" in item and baseline:
            item["speedup"] = round(baseline / item["seconds"], 2)

    with open(os.path.join(BENCH, "results.json"), "w", encoding="utf-8") as handle:
        json.dump({
            "reference": os.path.relpath(REFERENCE, ROOT),
            "duration": DURATION,
            "fps": FPS,
            "video_kbps": VIDEO_KBPS,
            "target_mb": TARGET_MB,
            "results": results,
        }, handle, ensure_ascii=False, indent=2)

    write_markdown(results, baseline)
    print("Wrote bench/results.json and bench/RESULTS.md", flush=True)
    return 0


def write_markdown(results: list[dict], baseline: float | None) -> None:
    lines = [
        "# Encode benchmark",
        "",
        f"Reference: {DURATION:.0f} s, 1920x1080, {FPS} fps, testsrc2 + noise. "
        f"Target: {TARGET_MB} MB -> {VIDEO_KBPS} kbps video + {AUDIO_KBPS} kbps audio.",
        "",
        "| Path | Time | Speed vs medium | fps | Size | VMAF (8 s) | Note |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for item in results:
        if "error" in item:
            lines.append(f"| {item['label']} | failed | - | - | - | - | {item['note']} |")
            continue
        speed = f"{item.get('speedup', 1):.2f}x" if item.get("speedup") else "-"
        vmaf = f"{item['vmaf']:.2f}" if item.get("vmaf") is not None else "-"
        lines.append(
            f"| {item['label']} | {item['seconds']:.1f} s | {speed} | "
            f"{item.get('fps', '-')} | {item['size_mb']:.2f} MB | {vmaf} | {item['note']} |"
        )
    lines += [
        "",
        "VMAF is computed on the first 8 seconds against the uncompressed-quality reference.",
        "Stream copy is only valid when the source already fits under Discord's limit;",
        "it does not reduce the file size.",
        "",
    ]
    with open(os.path.join(BENCH, "RESULTS.md"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))


if __name__ == "__main__":
    raise SystemExit(main())
