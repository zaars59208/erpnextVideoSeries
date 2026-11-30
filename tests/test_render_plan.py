"""Render planning: approval gate, chunk maths, assembly (FFmpeg part runs in CI only)."""

from __future__ import annotations

import itertools
import json
import subprocess
from pathlib import Path

import pytest

from evf.config import REPO_ROOT
from evf.qa.probe import VideoSpec, check_video
from evf.render.assemble import assemble, concat_list
from evf.render.plan import (
    MIN_CHUNK_FRAMES,
    RenderGateError,
    plan_chunks,
    prepare_render,
    status_at_least,
)
from evf.schemas.course import LessonStatus, load_course
from evf.timeline import RenderProps
from tests.markers import requires_ffmpeg_in_ci

COURSE_PATH = REPO_ROOT / "content" / "course" / "course.yaml"
DIMS = {"fps": 30, "width": 1920, "height": 1080}


@pytest.mark.parametrize("total", [1, 899, 900, 10_467, 54_000])
@pytest.mark.parametrize("requested", [1, 4, 8, 20])
def test_chunks_cover_every_frame_exactly_once(total: int, requested: int) -> None:
    chunks = plan_chunks(total, requested)
    assert chunks[0].start == 0 and chunks[-1].end == total - 1
    for a, b in itertools.pairwise(chunks):
        assert b.start == a.end + 1
    assert sum(c.end - c.start + 1 for c in chunks) == total
    assert 1 <= len(chunks) <= min(requested, 8)
    if len(chunks) > 1:
        assert min(c.end - c.start + 1 for c in chunks) >= MIN_CHUNK_FRAMES


def test_short_video_is_not_split() -> None:
    assert len(plan_chunks(600, 4)) == 1


def test_status_order() -> None:
    assert status_at_least(LessonStatus.SCRIPT_APPROVED, LessonStatus.SCRIPT_APPROVED)
    assert status_at_least(LessonStatus.RENDERED, LessonStatus.SCRIPT_APPROVED)
    assert not status_at_least(LessonStatus.SCRIPT_DRAFT, LessonStatus.SCRIPT_APPROVED)


def test_unapproved_lesson_is_refused(tmp_path: Path) -> None:
    course = load_course(COURSE_PATH)
    planned = course.find_lesson("S02E01")
    assert planned is not None
    draft = course.model_copy(deep=True)
    lesson = draft.find_lesson("S02E01")
    assert lesson is not None
    lesson.status = LessonStatus.SCRIPT_DRAFT
    with pytest.raises(RenderGateError, match="approve"):
        prepare_render("S02E01", draft, tmp_path, chunks=4, burn_subtitles=True, **DIMS)
    # an explicit preview override is possible, and visible in the workflow inputs
    prepare_render(
        "S02E01", draft, tmp_path, chunks=4, burn_subtitles=True, allow_unapproved=True, **DIMS
    )


def test_unknown_lesson_is_refused(tmp_path: Path) -> None:
    with pytest.raises(RenderGateError, match="catalogue"):
        prepare_render(
            "S13E99", load_course(COURSE_PATH), tmp_path, chunks=2, burn_subtitles=False, **DIMS
        )


def test_prepare_render_writes_props_plan_and_chapters(tmp_path: Path) -> None:
    plan = prepare_render(
        "S02E01", load_course(COURSE_PATH), tmp_path, chunks=4, burn_subtitles=True, **DIMS
    )
    props = RenderProps.model_validate_json((tmp_path / "props.json").read_text("utf-8"))
    assert props.burn_subtitles is True
    assert props.timeline.total_frames == plan.total_frames
    assert len(plan.chunks) == 4
    matrix = plan.matrix()["include"]
    assert [m["frames"] for m in matrix] == [c.frames_arg for c in plan.chunks]
    saved = json.loads((tmp_path / "plan.json").read_text("utf-8"))
    assert saved["total_frames"] == plan.total_frames
    chapters = (tmp_path / "chapters.txt").read_text("utf-8").splitlines()
    assert chapters[0].startswith("0:00 ") and len(chapters) >= 3


def test_concat_list_quotes_paths(tmp_path: Path) -> None:
    text = concat_list([tmp_path / "it's.mp4"])
    assert text.startswith("file '") and "'\\''" in text


def test_assemble_refuses_missing_chunks(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        assemble([tmp_path / "nope.mp4"], tmp_path / "out.mp4")


@requires_ffmpeg_in_ci
def test_assembled_chunks_have_exact_frame_count(tmp_path: Path) -> None:
    """Integration: two tiny H.264 clips standing in for chunk renders."""
    parts = []
    for i, frames in enumerate((45, 60)):
        part = tmp_path / f"chunk-{i:02d}.mp4"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=30",
             "-frames:v", str(frames), "-c:v", "libx264", "-pix_fmt", "yuv420p", str(part)],
            check=True,
        )  # fmt: skip
        parts.append(part)
    out = assemble(parts, tmp_path / "final.mp4")
    spec = VideoSpec(
        width=320, height=180, require_audio=False, expected_frames=105, min_bytes=1000
    )
    report = check_video(out, spec)
    assert report.ok, report.failures
