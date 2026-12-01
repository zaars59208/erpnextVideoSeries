"""Editorial quality checks that go beyond schema validity.

Schema errors (pydantic) mean "this file cannot be rendered". The checks here
return *issues* with a severity: ``error`` blocks the pipeline, ``warning``
is shown to the human reviewer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from pydantic import ValidationError

from evf.schemas.common import BilingualText
from evf.schemas.lesson import BulletListVisual, ClaimKind, Lesson
from evf.text.urdu import estimate_speech_seconds, normalize_urdu, urdu_ratio
from evf.timeline import build_timeline, youtube_chapter_problems

MAX_ONSCREEN_UR_CHARS = 70
MAX_SCENE_NARRATION_S = 75
DURATION_TOLERANCE = 0.30


class Severity(StrEnum):
    ERROR = "error"
    WARNING = "warning"


@dataclass(frozen=True)
class Issue:
    severity: Severity
    where: str
    message: str

    def __str__(self) -> str:
        return f"[{self.severity.upper()}] {self.where}: {self.message}"


class LessonLoadError(Exception):
    def __init__(self, path: Path, error: ValidationError | ValueError) -> None:
        super().__init__(f"{path}: {error}")
        self.path = path
        self.error = error


def mentions_term(text: str, term: str) -> bool:
    """Whole-term match, like the video engine: "ERP" does not match inside "ERPNext"."""
    pattern = rf"(?<![A-Za-z0-9]){re.escape(term)}(?![A-Za-z0-9])"
    return re.search(pattern, text, flags=re.IGNORECASE) is not None


def load_lesson(path: Path) -> Lesson:
    try:
        return Lesson.model_validate_json(path.read_text(encoding="utf-8"))
    except (ValidationError, ValueError) as exc:
        raise LessonLoadError(path, exc) from exc


def _onscreen_texts(lesson: Lesson) -> list[tuple[str, BilingualText]]:
    out: list[tuple[str, BilingualText]] = []
    for scene in lesson.scenes:
        v = scene.visual
        if isinstance(v, BulletListVisual):
            out.extend((f"{scene.scene_id}.bullets[{i}]", b.text) for i, b in enumerate(v.bullets))
    return out


def check_lesson(lesson: Lesson) -> list[Issue]:
    issues: list[Issue] = []

    def warn(where: str, msg: str) -> None:
        issues.append(Issue(Severity.WARNING, where, msg))

    def error(where: str, msg: str) -> None:
        issues.append(Issue(Severity.ERROR, where, msg))

    all_narration = " ".join(s.narration.text for s in lesson.scenes)

    for scene in lesson.scenes:
        text = scene.narration.text
        where = scene.scene_id
        if normalize_urdu(text) != text:
            error(where, "narration contains Arabic look-alike letters (run `evf normalize`)")
        ratio = urdu_ratio(text)
        if ratio < 0.5:
            warn(where, f"only {ratio:.0%} of narration letters are Urdu - too much English?")
        est = estimate_speech_seconds(text)
        if est > MAX_SCENE_NARRATION_S:
            warn(where, f"narration is ~{est:.0f}s; split scenes over {MAX_SCENE_NARRATION_S}s")

    for where, txt in _onscreen_texts(lesson):
        if len(txt.ur) > MAX_ONSCREEN_UR_CHARS:
            warn(
                where,
                f"on-screen Urdu text is {len(txt.ur)} chars; keep it under "
                f"{MAX_ONSCREEN_UR_CHARS} - narration carries the detail",
            )

    if not any(c.kind is ClaimKind.DOCUMENTED for s in lesson.scenes for c in s.claims):
        error("lesson", "no scene makes a 'documented' claim - lessons must be grounded in docs")
    for scene in lesson.scenes:
        for claim in scene.claims:
            if claim.kind is ClaimKind.DOCUMENTED and not claim.quotes:
                warn(
                    f"scene {scene.scene_id}",
                    "documented claim has no verbatim quote from its source",
                )

    for term in lesson.glossary:
        if not mentions_term(all_narration, term.term):
            warn(f"glossary.{term.term}", "term is defined but never spoken in the narration")

    timeline = build_timeline(lesson)
    target = lesson.duration_target_s
    if abs(timeline.duration_s - target) > target * DURATION_TOLERANCE:
        warn(
            "lesson",
            f"estimated duration {timeline.duration_s:.0f}s vs target {target}s "
            f"(>{DURATION_TOLERANCE:.0%} off)",
        )
    for problem in youtube_chapter_problems(timeline):
        warn("youtube.chapters", problem)

    if "Frappe" not in lesson.youtube.description:
        warn("youtube.description", "missing the Frappe trademark / non-affiliation notice")

    return issues
