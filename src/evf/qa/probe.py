"""Technical QA for rendered video files, based on ffprobe.

A render is not "done" because the renderer exited 0. These checks read the
actual container/streams and compare them with the delivery spec.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class VideoSpec:
    width: int = 1920
    height: int = 1080
    fps: float = 30.0
    video_codec: str = "h264"
    pixel_format: str = "yuv420p"
    audio_codec: str = "aac"
    require_audio: bool = True
    expected_duration_s: float | None = None
    duration_tolerance_s: float = 0.5
    expected_frames: int | None = None  # exact; catches dropped/duplicated frames at chunk joins
    min_bytes: int = 50_000


@dataclass
class ProbeReport:
    path: str
    ok: bool
    failures: list[str] = field(default_factory=list)
    facts: dict[str, Any] = field(default_factory=dict)


def run_ffprobe(path: Path, ffprobe: str | None = None) -> dict[str, Any]:
    exe = ffprobe or shutil.which("ffprobe")
    if not exe:
        raise FileNotFoundError("ffprobe not found on PATH")
    out = subprocess.run(
        [exe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    data: dict[str, Any] = json.loads(out.stdout)
    return data


def evaluate(path: Path, probe: dict[str, Any], spec: VideoSpec) -> ProbeReport:
    report = ProbeReport(path=str(path), ok=True)
    fail = report.failures.append

    size = path.stat().st_size if path.exists() else 0
    report.facts["bytes"] = size
    if size < spec.min_bytes:
        fail(f"file is {size} bytes (< {spec.min_bytes}) - empty or truncated?")

    streams = probe.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)

    if video is None:
        fail("no video stream")
    else:
        w, h = int(video.get("width", 0)), int(video.get("height", 0))
        rate = str(video.get("avg_frame_rate") or "0/1")
        fps = 0.0 if rate.endswith("/0") else float(Fraction(rate))
        report.facts.update(
            width=w,
            height=h,
            fps=round(fps, 3),
            video_codec=video.get("codec_name"),
            pix_fmt=video.get("pix_fmt"),
        )
        if (w, h) != (spec.width, spec.height):
            fail(f"resolution {w}x{h} != {spec.width}x{spec.height}")
        if abs(fps - spec.fps) > 0.01:
            fail(f"fps {fps:.3f} != {spec.fps}")
        if video.get("codec_name") != spec.video_codec:
            fail(f"video codec {video.get('codec_name')} != {spec.video_codec}")
        if video.get("pix_fmt") != spec.pixel_format:
            fail(f"pixel format {video.get('pix_fmt')} != {spec.pixel_format}")
        nb = video.get("nb_frames")
        if nb is not None and str(nb).isdigit():
            report.facts["frames"] = int(nb)
        if spec.expected_frames is not None:
            if "frames" not in report.facts:
                fail("frame count unavailable from the container")
            elif report.facts["frames"] != spec.expected_frames:
                fail(f"{report.facts['frames']} frames != expected {spec.expected_frames}")

    if audio is None:
        if spec.require_audio:
            fail("no audio stream")
    else:
        report.facts["audio_codec"] = audio.get("codec_name")
        if audio.get("codec_name") != spec.audio_codec:
            fail(f"audio codec {audio.get('codec_name')} != {spec.audio_codec}")

    duration = float(probe.get("format", {}).get("duration") or 0.0)
    report.facts["duration_s"] = round(duration, 3)
    if duration <= 0:
        fail("duration is zero")
    elif spec.expected_duration_s is not None and (
        abs(duration - spec.expected_duration_s) > spec.duration_tolerance_s
    ):
        fail(f"duration {duration:.2f}s != expected {spec.expected_duration_s:.2f}s")

    report.ok = not report.failures
    return report


def check_video(path: Path, spec: VideoSpec, ffprobe: str | None = None) -> ProbeReport:
    if not path.is_file():
        return ProbeReport(path=str(path), ok=False, failures=["file does not exist"])
    return evaluate(path, run_ffprobe(path, ffprobe), spec)
