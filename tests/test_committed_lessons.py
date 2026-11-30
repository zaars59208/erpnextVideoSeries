"""Every committed lesson must be production-clean and agree with the course catalogue."""

from __future__ import annotations

from pathlib import Path

import pytest

from evf.config import REPO_ROOT
from evf.review import render_review_sheet
from evf.schemas.course import LessonStatus, load_course
from evf.schemas.lesson import ClaimKind, OutroVisual
from evf.timeline import build_timeline, youtube_chapter_problems
from evf.validation import check_lesson, load_lesson

LESSONS = sorted((REPO_ROOT / "content" / "lessons").glob("*/lesson.json"))
COURSE = load_course(REPO_ROOT / "content" / "course" / "course.yaml")


def test_there_is_at_least_one_lesson() -> None:
    assert LESSONS, "content/lessons/*/lesson.json"


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.parent.name)
def test_lesson_has_no_issues_at_all(path: Path) -> None:
    lesson = load_lesson(path)
    assert path.parent.name == lesson.lesson_id
    assert check_lesson(lesson) == []
    assert youtube_chapter_problems(build_timeline(lesson)) == []


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.parent.name)
def test_lesson_matches_catalogue(path: Path) -> None:
    lesson = load_lesson(path)
    planned = COURSE.find_lesson(lesson.lesson_id)
    assert planned is not None, f"{lesson.lesson_id} is not in course.yaml"
    assert planned.status is not LessonStatus.PLANNED, "update the status in course.yaml"
    assert planned.title == lesson.title
    cited = {str(s.url) for s in lesson.sources}
    assert {str(u) for u in planned.source_urls} <= cited

    outro = lesson.scenes[-1].visual
    assert isinstance(outro, OutroVisual)
    if outro.next_lesson_id:
        nxt = COURSE.find_lesson(outro.next_lesson_id)
        assert nxt is not None
        assert outro.next_lesson_title == nxt.title


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.parent.name)
def test_every_scene_is_accounted_for(path: Path) -> None:
    """Content scenes carry claims; documented claims cite a source; the example
    business is never presented as documentation."""
    lesson = load_lesson(path)
    for scene in lesson.scenes:
        if scene.visual.template in {"chapter", "outro"}:
            continue
        assert scene.claims, f"{scene.scene_id}: add claims"
        for claim in scene.claims:
            if claim.kind is ClaimKind.DOCUMENTED:
                assert claim.source_ids
            if scene.visual.template == "business_example":
                assert claim.kind is not ClaimKind.DOCUMENTED


@pytest.mark.parametrize("path", LESSONS, ids=lambda p: p.parent.name)
def test_review_sheet_is_up_to_date(path: Path) -> None:
    lesson = load_lesson(path)
    sheet = path.with_name("REVIEW.md")
    expected = render_review_sheet(lesson, build_timeline(lesson))
    assert sheet.exists() and sheet.read_text(encoding="utf-8") == expected, (
        f"run: evf review {path.relative_to(REPO_ROOT).as_posix()}"
    )


def test_description_lists_trademark_notice_and_sources() -> None:
    for path in LESSONS:
        lesson = load_lesson(path)
        desc = lesson.youtube.description
        assert "not affiliated with or endorsed by Frappe" in desc
        for src in lesson.sources:
            assert str(src.url) in desc
