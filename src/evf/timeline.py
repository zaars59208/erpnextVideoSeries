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
OPENER_S = 7.0  # video/src/compositions/SeriesOpener.tsx (SERIES_OPENER_FRAMES / fps)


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
    audio_start_frame: int = Field(
        0, ge=0, description="Speech starts at this offset in the scene."
    )
    speech_frames: int = Field(gt=0, description="Measured (audio) or estimated speech length.")
    timing_source: str  # "audio" | "estimate" | "minimum"


class Chapter(StrictModel):
    start_s: float
    title: str


class Timeline(StrictModel):
    fps: int
    width: int
    height: int
    total_frames: int
    opener_frames: int = Field(ge=0, description="Series opener before the first scene.")
    scenes: list[TimelineScene]
    chapters: list[Chapter]

    @property
    def duration_s(self) -> float:
        return self.total_frames / self.fps


class SubtitleCue(StrictModel):
    start_frame: int = Field(ge=0)
    end_frame: int = Field(gt=0)
    text: str


class RenderProps(StrictModel):
    """Exactly what the Remotion ``Lesson`` composition receives."""

    lesson: Lesson
    timeline: Timeline
    subtitles: list[SubtitleCue] = Field(default_factory=list)
    burn_subtitles: bool = False
    recordings: dict[Identifier, str] = Field(
        default_factory=dict,
        description="recording_id -> file under video/public/recordings/ (Phase 8).",
    )


def _frames(seconds: float, fps: int) -> int:
    return max(1, math.ceil(seconds * fps - 1e-9))


def build_timeline(
    lesson: Lesson,
    *,
    fps: int = 30,
    width: int = 1920,
    height: int = 1080,
    audio: AudioManifest | None = None,
    opener_s: float = OPENER_S,
) -> Timeline:
    if audio is not None and audio.lesson_id != lesson.lesson_id:
        raise ValueError(f"audio manifest is for {audio.lesson_id}, not {lesson.lesson_id}")

    scenes: list[TimelineScene] = []
    chapters: list[Chapter] = []
    opener_frames = round(opener_s * fps)
    cursor = opener_frames
    for scene in lesson.scenes:
        scene_audio = audio.scenes.get(scene.scene_id) if audio else None
        if scene_audio is not None:
            speech_s = scene_audio.duration_s
            source = "audio"
        else:
            speech_s = estimate_speech_seconds(scene.narration.text)
            source = "estimate"
        wanted = LEAD_IN_S + speech_s + scene.narration.pause_after_s
        if wanted < scene.min_duration_s:
            wanted, source = scene.min_duration_s, "minimum"

        duration = _frames(wanted, fps)
        scenes.append(
            TimelineScene(
                scene_id=scene.scene_id,
                start_frame=cursor,
                duration_frames=duration,
                audio_file=scene_audio.file if scene_audio else None,
                audio_start_frame=_frames(LEAD_IN_S, fps),
                speech_frames=_frames(speech_s, fps),
                timing_source=source,
            )
        )
        if scene.chapter_title is not None:
            ct = scene.chapter_title
            title = f"{ct.ur} | {ct.en}" if ct.en else ct.ur
            # The opener belongs to the first chapter, so it starts at 0:00.
            start = 0.0 if not chapters and scene is lesson.scenes[0] else cursor / fps
            chapters.append(Chapter(start_s=start, title=title))
        cursor += duration

    if audio is not None:
        missing = {s.scene_id for s in lesson.scenes} - set(audio.scenes)
        if missing:
            raise ValueError(f"audio manifest is missing scenes: {sorted(missing)}")

    if chapters and chapters[0].start_s > 0:
        chapters.insert(0, Chapter(start_s=0.0, title="تعارف | Introduction"))

    return Timeline(
        fps=fps,
        width=width,
        height=height,
        total_frames=cursor,
        opener_frames=opener_frames,
        scenes=scenes,
        chapters=chapters,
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
