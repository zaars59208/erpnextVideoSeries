"""The scene gallery fixture must stay valid and exercise every scene template."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import get_args

from evf.config import REPO_ROOT
from evf.qa.stills import contact_sheet, extract_stills, review_frames
from evf.schemas.lesson import Visual
from evf.subtitles.cues import build_cues
from evf.timeline import RenderProps, build_timeline
from evf.validation import Severity, check_lesson, load_lesson
from tests.markers import requires_ffmpeg_in_ci

GALLERY = REPO_ROOT / "content" / "fixtures" / "scene-gallery.json"
GALLERY_PROPS = REPO_ROOT / "video" / "src" / "fixtures" / "scene-gallery.props.json"


def _all_templates() -> set[str]:
    union = get_args(Visual)[0]
    return {model.model_fields["template"].default for model in get_args(union)}


def test_gallery_is_valid_and_covers_every_template() -> None:
    lesson = load_lesson(GALLERY)
    assert not [i for i in check_lesson(lesson) if i.severity is Severity.ERROR]
    used = {s.visual.template for s in lesson.scenes}
    assert used == _all_templates(), f"missing: {_all_templates() - used}"


def test_committed_gallery_props_are_up_to_date() -> None:
    lesson = load_lesson(GALLERY)
    tl = build_timeline(lesson)
    expected = RenderProps(lesson=lesson, timeline=tl, subtitles=build_cues(lesson, tl))
    committed = RenderProps.model_validate_json(GALLERY_PROPS.read_text(encoding="utf-8"))
    assert committed == expected, (
        "run: evf timeline content/fixtures/scene-gallery.json --out "
        + str(GALLERY_PROPS.relative_to(REPO_ROOT))
    )


def test_review_frames_fall_inside_their_scene() -> None:
    props = RenderProps.model_validate_json(GALLERY_PROPS.read_text(encoding="utf-8"))
    for rf, ts in zip(review_frames(props), props.timeline.scenes, strict=True):
        assert ts.start_frame <= rf.frame < ts.start_frame + ts.duration_frames


@requires_ffmpeg_in_ci
def test_stills_and_contact_sheet_from_tiny_clip(tmp_path: Path) -> None:
    """Integration: tiny 160x90 clip standing in for a render (not a production render)."""
    props = RenderProps.model_validate_json(GALLERY_PROPS.read_text(encoding="utf-8"))
    seconds = props.timeline.duration_s
    clip = tmp_path / "clip.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
         f"testsrc=size=160x90:rate=30:duration={seconds:.2f}", "-pix_fmt", "yuv420p", str(clip)],
        check=True,
    )  # fmt: skip
    stills = extract_stills(clip, props, tmp_path / "stills")
    assert len(stills) == len(props.lesson.scenes)
    assert all(p.stat().st_size > 0 for p in stills)
    sheet = contact_sheet(stills, tmp_path / "sheet.jpg")
    assert sheet.stat().st_size > 0
