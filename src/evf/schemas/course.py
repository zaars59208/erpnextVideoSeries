"""Course catalogue: seasons and planned lessons, with production status.

The catalogue (content/course/course.yaml) is the backlog for the whole
series. Adding a season or lesson is a data change only - the engine is
untouched.
"""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path
from typing import Literal

import yaml
from pydantic import Field, model_validator

from evf.schemas.common import BilingualText, NonEmptyStr, OfficialUrl, SeasonEpisode, StrictModel
from evf.schemas.lesson import LessonId


class LessonStatus(StrEnum):
    """Production states. Every arrow marked (H) needs a human decision."""

    PLANNED = "planned"
    SCRIPT_DRAFT = "script_draft"  # generated, waiting for review
    SCRIPT_APPROVED = "script_approved"  # (H) reviewer approved the script
    AUDIO_READY = "audio_ready"
    RENDERED = "rendered"  # preview uploaded, QA passed
    VIDEO_APPROVED = "video_approved"  # (H) reviewer approved the video
    PUBLISHED = "published"  # uploaded to YouTube (private/unlisted)


class PlannedLesson(StrictModel):
    lesson_id: LessonId
    title: BilingualText
    source_urls: list[OfficialUrl] = Field(default_factory=list)
    status: LessonStatus = LessonStatus.PLANNED


class Season(StrictModel):
    number: int = Field(ge=1, le=99)
    title: BilingualText
    description: NonEmptyStr
    lessons: list[PlannedLesson] = Field(default_factory=list)


class Course(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    series_title: BilingualText
    producer: NonEmptyStr
    seasons: list[Season] = Field(min_length=1)

    @model_validator(mode="after")
    def _consistent_numbering(self) -> Course:
        numbers = [s.number for s in self.seasons]
        if len(numbers) != len(set(numbers)):
            raise ValueError("season numbers must be unique")
        seen: set[str] = set()
        for season in self.seasons:
            for lesson in season.lessons:
                if lesson.lesson_id in seen:
                    raise ValueError(f"duplicate lesson id {lesson.lesson_id}")
                seen.add(lesson.lesson_id)
                if SeasonEpisode.parse(lesson.lesson_id).season != season.number:
                    raise ValueError(f"{lesson.lesson_id} is listed under season {season.number}")
        return self

    def find_lesson(self, lesson_id: str) -> PlannedLesson | None:
        for season in self.seasons:
            for lesson in season.lessons:
                if lesson.lesson_id == lesson_id:
                    return lesson
        return None


def load_course(path: Path) -> Course:
    with path.open(encoding="utf-8") as fh:
        return Course.model_validate(yaml.safe_load(fh))
