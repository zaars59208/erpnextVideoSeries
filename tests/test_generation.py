"""Phase 5: sources, quote checks, prompt building and the generate-repair loop.

No test calls the real Claude API: a fake client replays canned responses.
"""

from __future__ import annotations

import copy
import datetime as dt
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from evf.config import REPO_ROOT
from evf.generate.generator import (
    GenerationError,
    LessonGenerator,
    Usage,
    build_brief,
    lesson_output_schema,
)
from evf.generate.prompt import TRADEMARK_NOTICE, system_prompt, user_prompt
from evf.schemas.course import LessonStatus, load_course
from evf.schemas.course_edit import set_lesson_status
from evf.schemas.lesson import Lesson
from evf.sources.fetch import SourceDoc, SourceFetchError, fetch_source, parse_markdown_page
from evf.sources.quotes import normalize_for_match, quote_in_source, quote_problems

COURSE_PATH = REPO_ROOT / "content" / "course" / "course.yaml"
S02E01 = REPO_ROOT / "content" / "lessons" / "S02E01" / "lesson.json"
INTRO_URL = "https://docs.frappe.io/erpnext/introduction"

# A small synthetic page in the docs.frappe.io Markdown format (not the real page).
PAGE = """---
title: "Introduction"
space: "ERPNext"
updated: "2026-10-28"
---

## What is ERPNext?

ERPNext is **business management software** that helps companies stay on top of their operations.
Most ERPs are clunky. See [the guide](https://example.org) for more.
"""


def _doc(markdown: str | None = None) -> SourceDoc:
    doc = parse_markdown_page(INTRO_URL, PAGE, dt.date(2026, 12, 1))
    if markdown is None:
        return doc
    return SourceDoc(**{**doc.__dict__, "markdown": markdown})


# ---------------------------------------------------------------- sources
def test_front_matter_is_parsed() -> None:
    doc = _doc()
    assert doc.title == "Introduction"
    assert doc.updated == "2026-10-28"
    assert doc.markdown.startswith("## What is ERPNext?")
    assert len(doc.sha256) == 64
    assert doc.slug == "docs-frappe-io-erpnext-introduction"


def test_only_official_hosts_are_fetched() -> None:
    with pytest.raises(SourceFetchError):
        fetch_source("https://example.com/erpnext")
    with pytest.raises(SourceFetchError):
        fetch_source("http://docs.frappe.io/erpnext/introduction")


def test_quotes_match_through_markdown_and_whitespace() -> None:
    doc = _doc()
    assert quote_in_source("ERPNext is business management software that helps", doc)
    assert quote_in_source("Most ERPs are clunky. See the guide for more.", doc)
    assert quote_in_source("most   ERPS are CLUNKY", doc)
    assert not quote_in_source("ERPNext is free business management software", doc)
    assert normalize_for_match("“Hi”  **there**") == '"hi" there'


def _lesson_dict() -> dict[str, Any]:
    data = json.loads(S02E01.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def test_quote_problems_flag_unfound_and_missing_quotes() -> None:
    data = _lesson_dict()
    claims = [c for s in data["scenes"] for c in s.get("claims", [])]
    first = next(c for c in claims if c["kind"] == "documented")
    first["quotes"] = ["ERPNext is business management software that helps"]
    lesson = Lesson.model_validate(data)
    problems = quote_problems(lesson, {INTRO_URL: _doc()})
    # every other documented claim quotes text that is not in the synthetic page
    assert problems and all("quote not found" in p for p in problems)

    data2 = copy.deepcopy(data)
    for s in data2["scenes"]:
        for c in s.get("claims", []):
            c.pop("quotes", None)
    problems2 = quote_problems(Lesson.model_validate(data2), {INTRO_URL: _doc()})
    assert all("no verbatim quote" in p for p in problems2)


# ---------------------------------------------------------------- prompts
def test_system_prompt_is_stable_and_carries_the_rules() -> None:
    a, b = system_prompt(), system_prompt()
    assert a == b  # identical across lessons, so the prompt cache hits
    assert TRADEMARK_NOTICE in a
    assert '"lesson_id": "S02E01"' in a  # the reference lesson


def test_brief_and_user_prompt() -> None:
    course = load_course(COURSE_PATH)
    brief = build_brief(course, "S02E02", [_doc()], today="2026-12-01")
    assert brief.next_lesson is not None and brief.next_lesson[0] == "S02E03"
    assert ("S02E01", course.find_lesson("S02E01").title) in brief.previous  # type: ignore[union-attr]
    prompt = user_prompt(brief)
    assert f'url="{INTRO_URL}"' in prompt
    assert "## What is ERPNext?" in prompt


def test_brief_requires_sources() -> None:
    course = load_course(COURSE_PATH)
    with pytest.raises(GenerationError, match="source_urls"):
        build_brief(course, "S01E01", [], today="2026-12-01")
    with pytest.raises(GenerationError, match="not fetched"):
        build_brief(course, "S02E02", [], today="2026-12-01")


def test_output_schema_is_api_compatible() -> None:
    schema = lesson_output_schema()
    text = json.dumps(schema)
    assert '"oneOf"' not in text

    def objects(node: Any) -> list[dict[str, Any]]:
        found = []
        if isinstance(node, dict):
            if node.get("type") == "object":
                found.append(node)
            for v in node.values():
                found += objects(v)
        elif isinstance(node, list):
            for v in node:
                found += objects(v)
        return found

    assert all(o.get("additionalProperties") is False for o in objects(schema))


# ---------------------------------------------------------------- generator
class FakeStream:
    def __init__(self, message: Any) -> None:
        self.message = message

    def __enter__(self) -> FakeStream:
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def get_final_message(self) -> Any:
        return self.message


class FakeClient:
    def __init__(self, texts: list[str], stop_reason: str = "end_turn") -> None:
        self.texts = texts
        self.stop_reason = stop_reason
        self.calls: list[dict[str, Any]] = []
        self.messages = self

    def stream(self, **kwargs: Any) -> FakeStream:
        self.calls.append(copy.deepcopy({k: v for k, v in kwargs.items() if k != "system"}))
        self.calls[-1]["system"] = kwargs["system"]
        text = self.texts[len(self.calls) - 1]
        usage = SimpleNamespace(
            input_tokens=1000,
            output_tokens=20000,
            cache_creation_input_tokens=15000 if len(self.calls) == 1 else 0,
            cache_read_input_tokens=0 if len(self.calls) == 1 else 15000,
        )
        content = [SimpleNamespace(type="text", text=text)]
        return FakeStream(
            SimpleNamespace(content=content, usage=usage, stop_reason=self.stop_reason)
        )


def _brief_for_s02e01(markdown: str) -> Any:
    course = load_course(COURSE_PATH)
    return build_brief(course, "S02E01", [_doc(markdown)], today="2026-12-01")


def _real_page_text() -> str:
    """Build a page that contains every quote S02E01 uses (stand-in for the fetched page)."""
    data = _lesson_dict()
    quotes = [q for s in data["scenes"] for c in s.get("claims", []) for q in c.get("quotes", [])]
    return "\n\n".join(quotes)


def _as_model_output(data: dict[str, Any]) -> str:
    data = copy.deepcopy(data)
    data["sources"] = [{"id": "src1", "url": INTRO_URL, "title": "x", "retrieved_on": "2026-01-01"}]
    for s in data["scenes"]:
        for c in s.get("claims", []):
            c["source_ids"] = ["src1"] if c.get("source_ids") else []
    return json.dumps(data, ensure_ascii=False)


def test_generation_succeeds_first_time_and_forces_authoritative_fields() -> None:
    client = FakeClient([_as_model_output(_lesson_dict())])
    gen = LessonGenerator(client, model="claude-opus-5-5")
    result = gen.generate(_brief_for_s02e01(_real_page_text()))
    assert result.ok, result.problems
    assert result.attempts == 1
    assert result.lesson is not None
    src = result.lesson.sources[0]
    assert src.sha256 is not None and src.retrieved_on == dt.date(2026, 12, 1)
    assert result.lesson.youtube.privacy_status == "private"
    call = client.calls[0]
    assert call["model"] == "claude-opus-5-5"
    assert call["output_config"]["effort"] == "high"
    assert call["output_config"]["format"]["type"] == "json_schema"
    assert call["system"][0]["cache_control"] == {"type": "ephemeral"}


def test_generation_repairs_after_feedback() -> None:
    bad = _lesson_dict()
    bad["scenes"][2]["claims"][0]["quotes"] = ["ERPNext is free forever"]  # not in the page
    client = FakeClient([_as_model_output(bad), _as_model_output(_lesson_dict())])
    result = LessonGenerator(client, model="claude-opus-5-5").generate(
        _brief_for_s02e01(_real_page_text())
    )
    assert result.ok and result.attempts == 2
    repair = client.calls[1]["messages"]
    assert repair[1]["role"] == "assistant"
    assert "quote not found" in repair[2]["content"]
    assert result.usage.cache_read_tokens == 15000


def test_generation_gives_up_after_repairs() -> None:
    client = FakeClient(["not json"] * 3)
    result = LessonGenerator(client, model="claude-opus-5-5").generate(
        _brief_for_s02e01(_real_page_text())
    )
    assert not result.ok and result.attempts == 3
    assert "not valid JSON" in result.problems[0]


@pytest.mark.parametrize("stop", ["refusal", "max_tokens"])
def test_refusal_and_truncation_are_errors(stop: str) -> None:
    client = FakeClient(["{}"], stop_reason=stop)
    with pytest.raises(GenerationError):
        LessonGenerator(client, model="claude-opus-5-5").generate(
            _brief_for_s02e01(_real_page_text())
        )


def test_cost_estimate() -> None:
    usage = Usage(
        input_tokens=1_000_000, output_tokens=1_000_000, cache_write_tokens=0, cache_read_tokens=0
    )
    assert usage.cost_usd("claude-opus-5-5") == pytest.approx(24.0)
    assert usage.cost_usd("unknown-model") is None


# ---------------------------------------------------------------- catalogue edits
def test_set_lesson_status_edits_one_line(tmp_path: Path) -> None:
    path = tmp_path / "course.yaml"
    original = COURSE_PATH.read_text(encoding="utf-8")
    path.write_text(original, encoding="utf-8")
    set_lesson_status(path, "S02E02", LessonStatus.SCRIPT_DRAFT)
    set_lesson_status(path, "S02E01", LessonStatus.RENDERED)
    course = load_course(path)
    assert course.find_lesson("S02E02").status is LessonStatus.SCRIPT_DRAFT  # type: ignore[union-attr]
    assert course.find_lesson("S02E01").status is LessonStatus.RENDERED  # type: ignore[union-attr]
    edited = path.read_text(encoding="utf-8")
    assert edited.count("\n") == original.count("\n") + 1  # comments and layout kept
    with pytest.raises(KeyError):
        set_lesson_status(path, "S09E99", LessonStatus.SCRIPT_DRAFT)
