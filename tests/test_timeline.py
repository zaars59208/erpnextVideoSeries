from __future__ import annotations

from typing import Any

import pytest

from evf.schemas.lesson import Lesson
from evf.timeline import (
    AudioManifest,
    build_timeline,
    format_timestamp,
    youtube_chapter_problems,
)


def _audio(durations: dict[str, float]) -> AudioManifest:
    return AudioManifest.model_validate(
        {
            "lesson_id": "S02E01",
            "scenes": {
                sid: {"file": f"{sid}.wav", "duration_s": d, "source": "human"}
                for sid, d in durations.items()
            },
        }
    )


def test_scenes_are_contiguous(lesson_dict: dict[str, Any]) -> None:
    tl = build_timeline(Lesson.model_validate(lesson_dict), fps=30)
    assert tl.opener_frames == 210
    cursor = tl.opener_frames
    for s in tl.scenes:
        assert s.start_frame == cursor
        cursor += s.duration_frames
    assert tl.total_frames == cursor


def test_audio_drives_duration_and_can_exceed_minimum(lesson_dict: dict[str, Any]) -> None:
    lesson = Lesson.model_validate(lesson_dict)
    tl = build_timeline(lesson, fps=30, audio=_audio({"intro": 5, "definition": 40, "outro": 3}))
    by_id = {s.scene_id: s for s in tl.scenes}
    # 0.35 lead-in + 40 s audio + 0.4 pause = 40.75 s -> 1223 frames (ceil)
    assert by_id["definition"].duration_frames == 1223
    assert by_id["definition"].timing_source == "audio"
    assert by_id["definition"].audio_file == "definition.wav"
    # Short audio never shrinks a scene below its minimum.
    assert by_id["outro"].duration_frames == 12 * 30
    assert by_id["outro"].timing_source == "minimum"


def test_missing_audio_for_a_scene_is_an_error(lesson_dict: dict[str, Any]) -> None:
    with pytest.raises(ValueError, match="missing scenes"):
        build_timeline(Lesson.model_validate(lesson_dict), audio=_audio({"intro": 5}))


def test_wrong_lesson_audio_is_rejected(lesson_dict: dict[str, Any]) -> None:
    manifest = _audio({"intro": 5}).model_copy(update={"lesson_id": "S09E09"})
    with pytest.raises(ValueError, match="S09E09"):
        build_timeline(Lesson.model_validate(lesson_dict), audio=manifest)


def test_chapters_follow_youtube_rules(lesson_dict: dict[str, Any]) -> None:
    tl = build_timeline(Lesson.model_validate(lesson_dict), fps=30)
    assert tl.chapters[0].start_s == 0
    assert len(tl.chapters) == 3
    assert youtube_chapter_problems(tl) == []


def test_short_chapters_are_reported(lesson_dict: dict[str, Any]) -> None:
    lesson_dict["scenes"][1]["min_duration_s"] = 4
    tl = build_timeline(Lesson.model_validate(lesson_dict), fps=30)
    assert any("shorter than 10 s" in p for p in youtube_chapter_problems(tl))


def test_format_timestamp() -> None:
    assert format_timestamp(0) == "0:00"
    assert format_timestamp(75.9) == "1:15"
    assert format_timestamp(3725) == "1:02:05"


def test_without_opener_scenes_start_at_zero(lesson_dict: dict[str, Any]) -> None:
    tl = build_timeline(Lesson.model_validate(lesson_dict), fps=30, opener_s=0)
    assert tl.opener_frames == 0
    assert tl.scenes[0].start_frame == 0


def test_first_chapter_covers_the_opener(lesson_dict: dict[str, Any]) -> None:
    tl = build_timeline(Lesson.model_validate(lesson_dict), fps=30)
    assert tl.chapters[0].start_s == 0
    assert tl.chapters[0].title.startswith("تعارف")
    # Second chapter starts where its scene starts (after opener + intro scene).
    assert tl.chapters[1].start_s == tl.scenes[1].start_frame / 30


def test_speech_frames_come_from_audio(lesson_dict: dict[str, Any]) -> None:
    lesson = Lesson.model_validate(lesson_dict)
    tl = build_timeline(lesson, fps=30, audio=_audio({"intro": 5, "definition": 40, "outro": 3}))
    assert tl.scenes[1].speech_frames == 1200
    assert tl.scenes[1].audio_start_frame == 11
