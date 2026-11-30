"""Per-scene review stills and a contact sheet, extracted from a rendered MP4.

For each scene we grab a frame late in its speech window, when every
animated element has appeared, which is the frame a reviewer needs.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from evf.timeline import RenderProps

SETTLE_FRAMES = 15  # stay clear of the exit fade


@dataclass(frozen=True)
class ReviewFrame:
    index: int
    scene_id: str
    template: str
    frame: int


def review_frames(props: RenderProps) -> list[ReviewFrame]:
    frames: list[ReviewFrame] = []
    for i, (scene, ts) in enumerate(zip(props.lesson.scenes, props.timeline.scenes, strict=True)):
        speech_end = ts.audio_start_frame + ts.speech_frames
        local = min(ts.duration_frames - SETTLE_FRAMES, max(speech_end, ts.duration_frames // 2))
        frames.append(
            ReviewFrame(
                index=i + 1,
                scene_id=scene.scene_id,
                template=scene.visual.template,
                frame=ts.start_frame + max(0, local),
            )
        )
    return frames


def extract_stills(
    video: Path, props: RenderProps, out_dir: Path, ffmpeg: str | None = None
) -> list[Path]:
    exe = ffmpeg or shutil.which("ffmpeg")
    if not exe:
        raise FileNotFoundError("ffmpeg not found on PATH")
    out_dir.mkdir(parents=True, exist_ok=True)
    fps = props.timeline.fps
    paths: list[Path] = []
    for rf in review_frames(props):
        target = out_dir / f"{rf.index:02d}_{rf.template}_{rf.scene_id}.jpg"
        subprocess.run(
            [exe, "-v", "error", "-y", "-ss", f"{rf.frame / fps:.3f}", "-i", str(video),
             "-frames:v", "1", "-q:v", "3", str(target)],
            check=True,
        )  # fmt: skip
        paths.append(target)
    return paths


def contact_sheet(
    stills: list[Path], out: Path, columns: int = 4, ffmpeg: str | None = None
) -> Path:
    exe = ffmpeg or shutil.which("ffmpeg")
    if not exe:
        raise FileNotFoundError("ffmpeg not found on PATH")
    if not stills:
        raise ValueError("no stills to tile")
    inputs: list[str] = []
    for s in stills:
        inputs += ["-i", str(s)]
    scaled = "".join(f"[{i}:v]scale=480:-1[s{i}];" for i in range(len(stills)))
    layout = "|".join(f"{(i % columns) * 488}_{(i // columns) * 278}" for i in range(len(stills)))
    labels = "".join(f"[s{i}]" for i in range(len(stills)))
    graph = (
        f"{scaled}{labels}xstack=inputs={len(stills)}:layout={layout}:fill=0x0A1024"
        if len(stills) > 1
        else "[0:v]scale=480:-1"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [exe, "-v", "error", "-y", *inputs, "-filter_complex", graph, "-frames:v", "1", str(out)]
    subprocess.run(cmd, check=True)
    return out
