from __future__ import annotations

import json
from typing import Any

import pytest
from pydantic import ValidationError

from evf.schemas.lesson import Lesson


def test_valid_lesson_parses(lesson_dict: dict[str, Any]) -> None:
    lesson = Lesson.model_validate(lesson_dict)
    assert lesson.season_episode.season == 2
    assert lesson.youtube.privacy_status == "private"
    assert lesson.business_context == "Al-Madina Auto Parts"


def test_round_trip_json(lesson_dict: dict[str, Any]) -> None:
    lesson = Lesson.model_validate(lesson_dict)
    again = Lesson.model_validate_json(lesson.model_dump_json())
    assert again == lesson


@pytest.mark.parametrize(
    ("mutate", "fragment"),
    [
        (lambda d: d.update(lesson_id="ERP-001"), "lesson_id"),
        (lambda d: d["scenes"][0]["narration"].update(text="English only"), "Urdu"),
        (lambda d: d["scenes"].reverse(), "first scene"),
        (lambda d: d["scenes"][1].update(scene_id="intro"), "duplicate scene_id"),
        (lambda d: d["scenes"][1]["claims"][0].update(source_ids=[]), "documented"),
        (lambda d: d["scenes"][1]["claims"][0].update(source_ids=["nope"]), "unknown source"),
        (lambda d: d["sources"][0].update(url="https://example.com/erp"), "official host"),
        (lambda d: d["sources"][0].update(url="http://docs.frappe.io/erpnext"), "https"),
        (lambda d: d["youtube"].update(privacy_status="public"), "privacy_status"),
        (lambda d: d["youtube"].update(title="x" * 101), "title"),
        (lambda d: d["youtube"].update(title="ERPNext <b>"), "'<'"),
        (lambda d: d["youtube"].update(tags=["long tag " * 10] * 6), "500"),
        (lambda d: d.update(unexpected_field=1), "unexpected_field"),
        (lambda d: d["scenes"][1]["visual"].update(template="hologram"), "template"),
    ],
)
def test_invalid_lessons_are_rejected(
    lesson_dict: dict[str, Any], mutate: Any, fragment: str
) -> None:
    mutate(lesson_dict)
    with pytest.raises(ValidationError) as exc:
        Lesson.model_validate(lesson_dict)
    assert fragment in str(exc.value)


def test_quiz_index_must_exist(lesson_dict: dict[str, Any]) -> None:
    lesson_dict["scenes"].insert(
        2,
        {
            "scene_id": "quiz",
            "narration": {"text": "آئیے ایک سوال حل کریں۔"},
            "visual": {"template": "quiz", "question_index": 0},
        },
    )
    with pytest.raises(ValidationError, match="question_index"):
        Lesson.model_validate(lesson_dict)


def test_diagram_edges_must_reference_nodes(lesson_dict: dict[str, Any]) -> None:
    lesson_dict["scenes"][1]["visual"] = {
        "template": "diagram",
        "heading": {"ur": "ماڈیولز", "en": "Modules"},
        "nodes": [
            {"id": "selling", "label": {"ur": "فروخت", "en": "Selling"}},
            {"id": "stock", "label": {"ur": "اسٹاک", "en": "Stock"}},
        ],
        "edges": [{"source": "selling", "target": "accounts"}],
    }
    with pytest.raises(ValidationError, match="unknown node"):
        Lesson.model_validate(lesson_dict)


def test_exported_json_schema_is_serialisable() -> None:
    schema = Lesson.model_json_schema()
    assert "scenes" in schema["properties"]
    json.dumps(schema, ensure_ascii=False)
