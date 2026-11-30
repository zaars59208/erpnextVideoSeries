"""Plan a lesson render: gate on approval, build props, split into chunks.

A 6-minute lesson takes ~25 minutes to render on one standard runner. The
`render-video` workflow therefore renders N frame ranges on N runners in
parallel and joins them losslessly. Frames are deterministic in Remotion, so
the joined file is identical to a single-pass render.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from evf.config import REPO_ROOT
from evf.schemas.course import Course, LessonStatus
from evf.subtitles.cues import build_cues
from evf.timeline import OPENER_S, RenderProps, build_timeline, format_timestamp
from evf.validation import check_lesson, load_lesson

MIN_CHUNK_FRAMES = 900  # 30 s: below this the per-runner setup cost dominates
MAX_CHUNKS = 8

_ORDER = list(LessonStatus)


class RenderGateError(Exception):
    """The lesson may not be rendered (not approved, or not clean)."""


@dataclass(frozen=True)
class Chunk:
    index: int
    start: int  # first frame, inclusive
    end: int  # last frame, inclusive

    @property
    def name(self) -> str:
        return f"chunk-{self.index:02d}"

    @property
    def frames_arg(self) -> str:
        return f"{self.start}-{self.end}"


def plan_chunks(total_frames: int, requested: int) -> list[Chunk]:
    """Split [0, total) into near-equal contiguous inclusive ranges."""
    if total_frames <= 0:
        raise ValueError("total_frames must be positive")
    n = max(1, min(requested, MAX_CHUNKS, total_frames // MIN_CHUNK_FRAMES or 1))
    base, extra = divmod(total_frames, n)
    chunks: list[Chunk] = []
    start = 0
    for i in range(n):
        size = base + (1 if i < extra else 0)
        chunks.append(Chunk(index=i, start=start, end=start + size - 1))
        start += size
    return chunks


def status_at_least(status: LessonStatus, minimum: LessonStatus) -> bool:
    return _ORDER.index(status) >= _ORDER.index(minimum)


def lesson_path(lesson_id: str, content_dir: Path | None = None) -> Path:
    return (content_dir or REPO_ROOT / "content") / "lessons" / lesson_id / "lesson.json"


@dataclass(frozen=True)
class RenderPlan:
    lesson_id: str
    total_frames: int
    duration: str
    chunks: list[Chunk]

    def matrix(self) -> dict[str, list[dict[str, object]]]:
        """GitHub Actions `strategy.matrix` value."""
        return {
            "include": [
                {"index": c.index, "name": c.name, "frames": c.frames_arg} for c in self.chunks
            ]
        }


def prepare_render(
    lesson_id: str,
    course: Course,
    out_dir: Path,
    *,
    chunks: int,
    burn_subtitles: bool,
    fps: int,
    width: int,
    height: int,
    allow_unapproved: bool = False,
    content_dir: Path | None = None,
) -> RenderPlan:
    planned = course.find_lesson(lesson_id)
    if planned is None:
        raise RenderGateError(f"{lesson_id} is not in the course catalogue")
    if not allow_unapproved and not status_at_least(planned.status, LessonStatus.SCRIPT_APPROVED):
        raise RenderGateError(
            f"{lesson_id} is '{planned.status.value}'; a reviewer must approve the script "
            "(status: script_approved) before it is rendered"
        )
    path = lesson_path(lesson_id, content_dir)
    lesson = load_lesson(path)
    issues = check_lesson(lesson)
    if issues:
        raise RenderGateError(
            "lesson has validation issues:\n" + "\n".join(f"  {i}" for i in issues)
        )

    tl = build_timeline(lesson, fps=fps, width=width, height=height, opener_s=OPENER_S)
    props = RenderProps(
        lesson=lesson, timeline=tl, subtitles=build_cues(lesson, tl), burn_subtitles=burn_subtitles
    )
    plan = RenderPlan(
        lesson_id=lesson_id,
        total_frames=tl.total_frames,
        duration=format_timestamp(tl.duration_s),
        chunks=plan_chunks(tl.total_frames, chunks),
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "props.json").write_text(props.model_dump_json(), encoding="utf-8", newline="\n")
    (out_dir / "chapters.txt").write_text(
        "".join(f"{format_timestamp(c.start_s)} {c.title}\n" for c in tl.chapters),
        encoding="utf-8",
        newline="\n",
    )
    (out_dir / "plan.json").write_text(
        json.dumps(
            {
                "lesson_id": plan.lesson_id,
                "total_frames": plan.total_frames,
                "duration": plan.duration,
                "chunks": [asdict(c) for c in plan.chunks],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return plan
