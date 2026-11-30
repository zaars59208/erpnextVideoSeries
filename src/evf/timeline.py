"""Turn a lesson (+ optional measured audio) into a frame-accurate timeline.

Timing principle: narration drives the picture. When a scene has measured
audio, its duration is ``lead_in + audio + pause_after`` (never shorter than
``min_duration_s``). Without audio (e.g. a silent design preview) we fall back
to a words-per-minute estimate so the layout can still be reviewed.

The resulting ``RenderProps`` JSON is passed to Remotion as ``inputProps``.
"""

from __future__ import annotations

import math
from enum import StrEnum
from pathlib import Path

from pydantic import Field

from evf.schemas.common import Identifier, StrictModel
from evf.schemas.lesson import Lesson
from evf.text.urdu import estimate_speech_seconds

LEAD_IN_S = 0.35  # breathing room before narration starts in each scene


class AudioSource(StrEnum):
    TTS = "tts"
    HUMAN = "human"


class SceneAudio(StrictModel):
    file: str = Field(description="Path relative to the lesson's build/audio directory.")
    duration_s: float = Field(gt=0)
    source: AudioSource


class AudioManifest(StrictModel):
    lesson_id: str
    scenes: dict[Identifier, SceneAudio]


class TimelineScene(StrictModel):
    scene_id: str
    start_frame: int = Field(ge=0)
    duration_frames: int = Field(gt=0)
    audio_file: str | None = None
    audio_start_frame: int = Field(0, ge=0, description="Offset inside the scene.")
    timing_source: str  # "audio" | "estimate" | "minimum"


class Chapter(StrictModel):
    start_s: float
    title: str


class Timeline(StrictModel):
    fps: int
    width: int
    height: int
    total_frames: int
    scenes: list[TimelineScene]
    chapters: list[Chapter]

    @property
    def duration_s(self) -> float:
        return self.total_frames / self.fps


class RenderProps(StrictModel):
    """Exactly what the Remotion ``Lesson`` composition receives."""

    lesson: Lesson
    timeline: Timeline


def _frames(seconds: float, fps: int) -> int:
    return max(1, math.ceil(seconds * fps - 1e-9))


def build_timeline(
    lesson: Lesson,
    *,
    fps: int = 30,
    width: int = 1920,
    height: int = 1080,
    audio: AudioManifest | None = None,
) -> Timeline:
    if audio is not None and audio.lesson_id != lesson.lesson_id:
        raise ValueError(f"audio manifest is for {audio.lesson_id}, not {lesson.lesson_id}")

    scenes: list[TimelineScene] = []
    chapters: list[Chapter] = []
    cursor = 0
    for scene in lesson.scenes:
        scene_audio = audio.scenes.get(scene.scene_id) if audio else None
        if scene_audio is not None:
            wanted = LEAD_IN_S + scene_audio.duration_s + scene.narration.pause_after_s
            source = "audio"
        else:
            wanted = (
                LEAD_IN_S
                + estimate_speech_seconds(scene.narration.text)
                + scene.narration.pause_after_s
            )
            source = "estimate"
        if wanted < scene.min_duration_s:
            wanted, source = scene.min_duration_s, "minimum"

        duration = _frames(wanted, fps)
        scenes.append(
            TimelineScene(
                scene_id=scene.scene_id,
                start_frame=cursor,
                duration_frames=duration,
                audio_file=scene_audio.file if scene_audio else None,
                audio_start_frame=_frames(LEAD_IN_S, fps) if scene_audio else 0,
                timing_source=source,
            )
        )
        if scene.chapter_title is not None:
            ct = scene.chapter_title
            title = f"{ct.ur} | {ct.en}" if ct.en else ct.ur
            chapters.append(Chapter(start_s=cursor / fps, title=title))
        cursor += duration

    if audio is not None:
        missing = {s.scene_id for s in lesson.scenes} - set(audio.scenes)
        if missing:
            raise ValueError(f"audio manifest is missing scenes: {sorted(missing)}")

    if chapters and chapters[0].start_s > 0:
        chapters.insert(0, Chapter(start_s=0.0, title="تعارف | Introduction"))

    return Timeline(
        fps=fps, width=width, height=height, total_frames=cursor, scenes=scenes, chapters=chapters
    )


def youtube_chapter_problems(timeline: Timeline) -> list[str]:
    """YouTube only shows chapters if: first at 0:00, >= 3 chapters, each >= 10 s."""
    ch = timeline.chapters
    if not ch:
        return ["no chapters defined (set chapter_title on scenes)"]
    problems: list[str] = []
    if ch[0].start_s != 0:
        problems.append("first chapter must start at 0:00")
    if len(ch) < 3:
        problems.append(f"YouTube needs at least 3 chapters, found {len(ch)}")
    ends = [c.start_s for c in ch[1:]] + [timeline.duration_s]
    for c, end in zip(ch, ends, strict=True):
        if end - c.start_s < 10:
            problems.append(f"chapter '{c.title}' is shorter than 10 s")
    return problems


def format_timestamp(seconds: float) -> str:
    s = int(seconds)
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"


def load_audio_manifest(path: Path) -> AudioManifest:
    return AudioManifest.model_validate_json(path.read_text(encoding="utf-8"))
