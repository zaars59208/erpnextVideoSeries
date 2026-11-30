from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from evf.qa.probe import VideoSpec, check_video, evaluate


def _probe(**overrides: Any) -> dict[str, Any]:
    video = {
        "codec_type": "video",
        "codec_name": "h264",
        "width": 1920,
        "height": 1080,
        "avg_frame_rate": "30/1",
        "pix_fmt": "yuv420p",
    }
    audio = {"codec_type": "audio", "codec_name": "aac"}
    video.update(overrides.pop("video", {}))
    streams = [video] + ([] if overrides.pop("no_audio", False) else [audio])
    return {"streams": streams, "format": {"duration": str(overrides.pop("duration", 7.0))}}


@pytest.fixture
def fake_file(tmp_path: Path) -> Path:
    p = tmp_path / "v.mp4"
    p.write_bytes(b"\0" * 100_000)
    return p


def test_good_video_passes(fake_file: Path) -> None:
    r = evaluate(fake_file, _probe(), VideoSpec(expected_duration_s=7))
    assert r.ok, r.failures


@pytest.mark.parametrize(
    ("probe_kwargs", "spec_kwargs", "needle"),
    [
        ({"video": {"width": 1280, "height": 720}}, {}, "resolution"),
        ({"video": {"avg_frame_rate": "25/1"}}, {}, "fps"),
        ({"video": {"pix_fmt": "yuv444p"}}, {}, "pixel format"),
        ({"no_audio": True}, {}, "no audio"),
        ({"duration": 5.0}, {"expected_duration_s": 7.0}, "duration"),
        ({"duration": 0}, {}, "zero"),
    ],
)
def test_spec_violations_are_reported(
    fake_file: Path, probe_kwargs: dict[str, Any], spec_kwargs: dict[str, Any], needle: str
) -> None:
    r = evaluate(fake_file, _probe(**probe_kwargs), VideoSpec(**spec_kwargs))
    assert not r.ok
    assert any(needle in f for f in r.failures), r.failures


def test_silent_video_allowed_when_audio_not_required(fake_file: Path) -> None:
    r = evaluate(fake_file, _probe(no_audio=True), VideoSpec(require_audio=False))
    assert r.ok


def test_tiny_file_fails(tmp_path: Path) -> None:
    p = tmp_path / "empty.mp4"
    p.write_bytes(b"")
    assert not evaluate(p, _probe(), VideoSpec()).ok


def test_missing_file(tmp_path: Path) -> None:
    assert check_video(tmp_path / "nope.mp4", VideoSpec()).failures == ["file does not exist"]


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_real_ffprobe_on_generated_clip(tmp_path: Path) -> None:
    """Integration: a 1-second, 320x180 test clip (tiny; not a production render)."""
    clip = tmp_path / "clip.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=320x180:rate=30:duration=1",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=1",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-shortest",
            str(clip),
        ],
        check=True,
    )
    r = check_video(clip, VideoSpec(width=320, height=180, expected_duration_s=1, min_bytes=1000))
    assert r.ok, r.failures
