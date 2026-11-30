from __future__ import annotations

import copy
from typing import Any

import pytest

_BASE: dict[str, Any] = {
    "lesson_id": "S02E01",
    "title": {"ur": "ERPNext کیا ہے؟", "en": "What is ERPNext?"},
    "duration_target_s": 60,
    "summary": "اس سبق میں ہم ERPNext کا بنیادی تعارف حاصل کریں گے۔",
    "learning_objectives": [{"ur": "ERPNext کو پہچاننا", "en": "Understand ERPNext"}],
    "sources": [
        {
            "id": "intro",
            "url": "https://docs.frappe.io/erpnext/introduction",
            "title": "ERPNext Introduction",
            "retrieved_on": "2026-12-01",
        }
    ],
    "glossary": [{"term": "ERP", "explanation_ur": "کاروبار کے تمام شعبوں کو ایک سسٹم میں چلانا۔"}],
    "scenes": [
        {
            "scene_id": "intro",
            "chapter_title": {"ur": "تعارف", "en": "Introduction"},
            "narration": {
                "text": "السلام علیکم! آج ہم سیکھیں گے کہ ERPNext کیا ہے اور ERP کا مطلب کیا ہے۔"
            },
            "visual": {
                "template": "intro",
                "headline": {"ur": "ERPNext کیا ہے؟", "en": "What is ERPNext?"},
            },
            "min_duration_s": 12,
        },
        {
            "scene_id": "definition",
            "chapter_title": {"ur": "تعریف", "en": "Definition"},
            "narration": {
                "text": "ERPNext ایک open source ERP سسٹم ہے جو کاروبار کے مختلف شعبوں کو ایک جگہ جوڑتا ہے۔"
            },
            "visual": {
                "template": "bullet_list",
                "heading": {"ur": "ERPNext کیا ہے؟", "en": "What is ERPNext?"},
                "bullets": [
                    {"text": {"ur": "اوپن سورس ERP", "en": "Open source ERP"}, "icon": "cloud"}
                ],
            },
            "claims": [
                {
                    "text": "ERPNext is an open source ERP.",
                    "kind": "documented",
                    "source_ids": ["intro"],
                }
            ],
            "min_duration_s": 15,
        },
        {
            "scene_id": "outro",
            "chapter_title": {"ur": "اختتام", "en": "Wrap-up"},
            "narration": {"text": "اگلے سبق میں ہم ERPNext کی اہم خصوصیات دیکھیں گے۔ شکریہ!"},
            "visual": {
                "template": "outro",
                "call_to_action": {"ur": "چینل کو سبسکرائب کریں", "en": "Subscribe"},
                "next_lesson_id": "S02E02",
            },
            "min_duration_s": 12,
        },
    ],
    "youtube": {
        "title": "ERPNext کیا ہے؟ | ERPNext Urdu Course",
        "description": "ERPNext is a trademark of Frappe Technologies. WebPenter is not affiliated with Frappe.",
        "tags": ["ERPNext", "ERPNext Urdu"],
    },
}


@pytest.fixture
def lesson_dict() -> dict[str, Any]:
    return copy.deepcopy(_BASE)
