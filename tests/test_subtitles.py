from __future__ import annotations

import itertools
from typing import Any

from evf.schemas.lesson import Lesson
from evf.subtitles.cues import MAX_CHARS, build_cues, split_narration
from evf.timeline import build_timeline


def test_split_on_urdu_sentence_marks() -> None:
    text = "ERPNext کیا ہے؟ یہ ایک ERP سسٹم ہے۔ آئیے دیکھتے ہیں!"
    assert split_narration(text) == ["ERPNext کیا ہے؟", "یہ ایک ERP سسٹم ہے۔", "آئیے دیکھتے ہیں!"]


def test_latin_full_stop_inside_terms_is_not_a_boundary() -> None:
    text = "قیمت Rs. 1,500 ہے اور ویب سائٹ erpnext.com ہے۔"
    assert split_narration(text) == [text]


def test_long_sentences_are_wrapped() -> None:
    long = "، ".join(["المدینہ آٹو پارٹس میں ہر روز بہت سی Sales Invoice بنتی ہیں"] * 4) + "۔"
    chunks = split_narration(long)
    assert len(chunks) > 1
    assert all(len(c) <= MAX_CHARS for c in chunks)
    assert " ".join(chunks).replace(" ", "") == long.replace(" ", "")


def test_cues_stay_inside_their_scene_and_are_ordered(lesson_dict: dict[str, Any]) -> None:
    lesson = Lesson.model_validate(lesson_dict)
    tl = build_timeline(lesson)
    cues = build_cues(lesson, tl)
    assert cues
    for cue in cues:
        assert cue.end_frame > cue.start_frame
    for a, b in itertools.pairwise(cues):
        assert b.start_frame >= a.start_frame
    first_scene = tl.scenes[0]
    assert cues[0].start_frame == first_scene.start_frame + first_scene.audio_start_frame
