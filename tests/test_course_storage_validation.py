from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from evf.config import REPO_ROOT
from evf.schemas.course import LessonStatus, load_course
from evf.schemas.lesson import Lesson
from evf.storage import EpisodeLayout, LocalStorage, StorageBackend
from evf.validation import Severity, check_lesson


def test_course_catalogue_is_valid() -> None:
    course = load_course(REPO_ROOT / "content" / "course" / "course.yaml")
    assert course.producer == "WebPenter"
    assert [s.number for s in course.seasons] == list(range(1, 14))
    lesson = course.find_lesson("S02E01")
    assert lesson is not None and lesson.status is not LessonStatus.PUBLISHED


def test_episode_layout_matches_storage_convention() -> None:
    layout = EpisodeLayout("erpnext-urdu", "S01E07")
    assert layout.final_video == "erpnext-urdu/season-01/episode-07/final.mp4"
    assert layout.urdu_srt.endswith("episode-07/urdu.srt")
    with pytest.raises(ValueError):
        layout.key("../secrets.txt")


def test_local_storage_round_trip(tmp_path: Path) -> None:
    store = LocalStorage(tmp_path / "bucket")
    assert isinstance(store, StorageBackend)
    src = tmp_path / "a.txt"
    src.write_text("hello", encoding="utf-8")
    key = EpisodeLayout("erpnext-urdu", "S01E01").key("a.txt")
    store.put_file(src, key)
    assert store.exists(key)
    assert store.list_keys("erpnext-urdu") == [key]
    out = store.get_file(key, tmp_path / "out" / "a.txt")
    assert out.read_text(encoding="utf-8") == "hello"
    with pytest.raises(ValueError):
        store.put_file(src, "../escape.txt")


def test_check_lesson_clean_fixture_has_no_errors(lesson_dict: dict[str, Any]) -> None:
    issues = check_lesson(Lesson.model_validate(lesson_dict))
    assert [i for i in issues if i.severity is Severity.ERROR] == []


def test_check_lesson_flags_arabic_lookalikes(lesson_dict: dict[str, Any]) -> None:
    lesson_dict["scenes"][1]["narration"]["text"] = "ERPNext \u0643\u064a\u0627 ہے"
    issues = check_lesson(Lesson.model_validate(lesson_dict))
    assert any(i.severity is Severity.ERROR and "look-alike" in i.message for i in issues)


def test_check_lesson_requires_grounding(lesson_dict: dict[str, Any]) -> None:
    lesson_dict["scenes"][1]["claims"] = []
    issues = check_lesson(Lesson.model_validate(lesson_dict))
    assert any("documented" in i.message for i in issues)


def test_check_lesson_requires_trademark_notice(lesson_dict: dict[str, Any]) -> None:
    lesson_dict["youtube"]["description"] = "Learn ERPNext in Urdu."
    issues = check_lesson(Lesson.model_validate(lesson_dict))
    assert any(i.where == "youtube.description" for i in issues)
