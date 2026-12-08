"""Phase 5: sources, quote checks, prompt building and the generate-repair loop.

No test calls the real Groq API: a fake client replays canned responses.
"""

from __future__ import annotations

import copy
import datetime as dt
import json
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from evf.config import REPO_ROOT
from evf.generate.generator import (
    GenerationError,
    LessonGenerator,
    LessonPlan,
    _parse_json,
    _validation_messages,
    build_brief,
    checkpoint_mismatch,
    normalize_plan,
    outro_problems,
    plan_problems,
    scene_output_model,
    scene_problems,
    tidy_ids,
)
from evf.generate.llm import DailyLimitError, GroqJSON, LLMError, OutputError, parse_reset
from evf.generate.prompt import (
    TRADEMARK_NOTICE,
    plan_prompt,
    reference_outline,
    sources_for_plan,
    sources_for_scene,
    split_sections,
    youtube_description,
)
from evf.schemas.course import LessonStatus, load_course
from evf.schemas.course_edit import set_lesson_status
from evf.schemas.lesson import Lesson, Scene
from evf.sources.fetch import SourceDoc, SourceFetchError, fetch_source, parse_markdown_page
from evf.sources.quotes import (
    closest_passage,
    normalize_for_match,
    quote_in_source,
    quote_problems,
    snap_quote,
)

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


def test_quotes_match_across_a_word_the_page_splits() -> None:
    # Real case from docs.frappe.io/erpnext/selling (S02E02 run 46596806202).
    page = "### Can one Sales Order be billed in parts?\n\nY\n\nes. Create multiple Delivery Notes."
    doc = SourceDoc(
        url="https://docs.frappe.io/erpnext/selling",
        title="Selling",
        updated=None,
        retrieved_on="2026-12-01",
        sha256="0" * 64,
        markdown=page,
    )
    assert quote_in_source("Yes. Create multiple Delivery Notes.", doc)
    assert not quote_in_source("Yes. Create several Delivery Notes.", doc)


def _selling_doc(markdown: str) -> SourceDoc:
    return SourceDoc(
        url="https://docs.frappe.io/erpnext/selling",
        title="Selling",
        updated=None,
        retrieved_on="2026-12-02",
        sha256="0" * 64,
        markdown=markdown,
    )


def test_near_miss_quote_snaps_to_the_page_wording() -> None:
    # Real case from S02E02 run 46763258910: the model wrote "and" for ", then".
    doc = _selling_doc(
        "### Reports and analytics\n\nThe workspace includes reports. Start with "
        "[Sales Reports](/erpnext/sales-reports), then select the report that matches the "
        "question you need to answer.\n\n## Good practices\n"
    )
    tail = "select the report that matches the question you need to answer."
    near = f"Start with Sales Reports and {tail}"
    exact = f"Start with Sales Reports, then {tail}"
    assert not quote_in_source(near, doc)
    assert snap_quote(near, [doc], 300) == exact
    assert quote_in_source(exact, doc)
    # far from anything on the page: no snap
    assert snap_quote("ERPNext is free forever", [doc], 300) is None
    # too long for the schema: no snap
    assert snap_quote(near, [doc], 50) is None


def test_snap_never_flips_a_negation() -> None:
    doc = _selling_doc("You can close an undelivered balance when the customer requires it.")
    flipped = "You cannot close an undelivered balance when the customer requires it."
    assert snap_quote(flipped, [doc], 300) is None
    found = closest_passage(flipped, [doc])
    assert found is not None and found[1] > 0.9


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


# ---------------------------------------------------------------- source sections
SECTIONED = """Intro line before any heading.

## What is ERPNext?

ERPNext is business management software.

## Why ERPNext?

### Open source

No vendor lock-in.
"""


def test_split_sections_and_budgets() -> None:
    secs = split_sections("src1", SECTIONED)
    assert [s.ref for s in secs] == ["src1#0", "src1#1", "src1#2"]
    assert secs[2].heading == "Why ERPNext? / Open source"
    assert secs[1].heading == "What is ERPNext?" and "business management" in secs[1].text
    doc = _doc(SECTIONED)
    full = sources_for_plan([("src1", doc)], budget_tokens=2000)
    assert 'ref="src1#2"' in full and "No vendor lock-in." in full
    long_doc = _doc(SECTIONED.replace("No vendor lock-in.", "word " * 3000))
    trimmed = sources_for_plan([("src1", long_doc)], budget_tokens=300)
    assert 'ref="src1#2"' in trimmed and len(trimmed) <= 900 and "[...]" in trimmed
    only = sources_for_scene([("src1", doc)], ["src1#1"], budget_tokens=1000)
    assert "business management" in only and "lock-in" not in only


def test_plan_digest_covers_every_page() -> None:
    """Several long pages: every page and heading appears, openings first (regression)."""
    pages = []
    for n in range(4):
        body = f"Overview of module {n}. " + "word " * 400
        md = body + "".join(f"\n\n## Topic {n}-{k}\n\n" + "text " * 400 for k in range(12))
        pages.append((f"src{n + 1}", _doc(md)))
    digest = sources_for_plan(pages, budget_tokens=1800)
    assert len(digest) <= int(1800 * 2.7)
    for n in range(4):
        assert f"Overview of module {n}." in digest
        assert f'heading="Topic {n}-11"' in digest


# ---------------------------------------------------------------- prompts
def test_plan_prompt_carries_rules_outline_and_sources() -> None:
    course = load_course(COURSE_PATH)
    brief = build_brief(course, "S02E01", [_doc()], today="2026-12-01")
    assert brief.next_lesson is not None and brief.next_lesson[0] == "S02E02"
    prompt = plan_prompt(brief, sources_for_plan(brief.sources, 1800), reference_outline())
    assert "Do not fill gaps from memory" in prompt
    assert "central_hub [title]" in prompt  # the S02E01 outline
    assert 'ref="src1#0"' in prompt
    assert len(prompt) // 3 + 4500 < 8000  # fits the free plan with the plan output budget


def test_youtube_footer_is_added_by_code() -> None:
    text = youtube_description("اردو سطر", "English line <b>", [INTRO_URL])
    assert TRADEMARK_NOTICE in text and INTRO_URL in text and "fictional" in text
    assert "<" not in text and ">" not in text


def test_brief_requires_sources() -> None:
    course = load_course(COURSE_PATH)
    with pytest.raises(GenerationError, match="source_urls"):
        build_brief(course, "S01E01", [], today="2026-12-01")
    with pytest.raises(GenerationError, match="not fetched"):
        build_brief(course, "S02E02", [], today="2026-12-01")


def test_scene_output_models_exist_for_every_plannable_template() -> None:
    for template in ("intro", "chapter", "bullet_list", "diagram", "outro"):
        schema = scene_output_model(template).model_json_schema()
        assert set(schema["properties"]) == {"narration", "visual", "claims"}
    quiz = scene_output_model("quiz").model_json_schema()
    assert set(quiz["properties"]) == {"narration", "question", "claims"}


# ---------------------------------------------------------------- fake Groq
class FakeGroq:
    """Stands in for groq.Groq: chat.completions.with_raw_response.create(...)."""

    def __init__(self, respond: Any, headers: dict[str, str] | None = None) -> None:
        self.respond = respond
        self.headers = headers or {
            "x-ratelimit-remaining-tokens": "7900",
            "x-ratelimit-reset-tokens": "1s",
        }
        self.calls: list[dict[str, Any]] = []
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(with_raw_response=SimpleNamespace(create=self.create))
        )

    def create(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        out = self.respond(kwargs, len(self.calls))
        if isinstance(out, Exception):
            raise out
        text, finish = out if isinstance(out, tuple) else (out, "stop")
        completion = SimpleNamespace(
            choices=[SimpleNamespace(finish_reason=finish, message=SimpleNamespace(content=text))],
            usage=SimpleNamespace(
                prompt_tokens=2000,
                completion_tokens=1500,
                completion_tokens_details=SimpleNamespace(reasoning_tokens=900),
            ),
        )
        return SimpleNamespace(headers=self.headers, parse=lambda: completion)


class StatusError(Exception):
    def __init__(self, status: int, headers: dict[str, str] | None = None, body: Any = None):
        super().__init__(f"HTTP {status}")
        self.status_code = status
        self.response = SimpleNamespace(headers=headers or {})
        self.body = body


def _llm(fake: FakeGroq, **kw: Any) -> tuple[GroqJSON, list[float]]:
    slept: list[float] = []
    clock = iter(range(0, 10_000, 1))
    llm = GroqJSON(fake, sleep=slept.append, clock=lambda: float(next(clock)), **kw)
    return llm, slept


SCHEMA: dict[str, Any] = {"type": "object"}


# ---------------------------------------------------------------- llm wrapper
def test_parse_reset() -> None:
    assert parse_reset("27.562s") == pytest.approx(27.562)
    assert parse_reset("1m26.4s") == pytest.approx(86.4)
    assert parse_reset("2h3m") == pytest.approx(7380)
    assert parse_reset("250ms") == pytest.approx(0.25)
    assert parse_reset(None) == 0


def test_llm_request_shape_and_usage() -> None:
    fake = FakeGroq(lambda kw, n: '{"a": 1}')
    llm, _ = _llm(fake, reasoning_effort="high")
    assert llm.complete("hi", schema=SCHEMA, name="x", max_completion_tokens=100) == '{"a": 1}'
    call = fake.calls[0]
    assert call["model"] == "openai/gpt-oss-120b"
    assert call["reasoning_effort"] == "high"
    assert call["response_format"]["type"] == "json_schema"
    assert call["response_format"]["json_schema"]["name"] == "x"
    assert llm.usage.requests == 1 and llm.usage.reasoning_tokens == 900


def test_llm_refuses_requests_over_the_minute_budget() -> None:
    llm, _ = _llm(FakeGroq(lambda kw, n: "{}"))
    with pytest.raises(LLMError, match="per minute"):
        llm.complete("x" * 9000, schema=SCHEMA, name="x", max_completion_tokens=5000)


def test_llm_paces_on_headers() -> None:
    fake = FakeGroq(
        lambda kw, n: "{}",
        headers={"x-ratelimit-remaining-tokens": "1000", "x-ratelimit-reset-tokens": "30s"},
    )
    llm, slept = _llm(fake)
    llm.complete("x", schema=SCHEMA, name="x", max_completion_tokens=3000)
    llm.complete("x", schema=SCHEMA, name="x", max_completion_tokens=3000)
    assert len(slept) == 1 and 25 < slept[0] < 31


def test_llm_waits_on_short_429_and_stops_on_daily_limit() -> None:
    fake = FakeGroq(
        lambda kw, n: StatusError(429, {"retry-after": "7"}) if n == 1 else "{}",
    )
    llm, slept = _llm(fake)
    assert llm.complete("x", schema=SCHEMA, name="x", max_completion_tokens=10) == "{}"
    assert slept == [8.0]

    daily = FakeGroq(lambda kw, n: StatusError(429, {"retry-after": "5400"}))
    llm2, _ = _llm(daily)
    with pytest.raises(DailyLimitError, match="90 minutes"):
        llm2.complete("x", schema=SCHEMA, name="x", max_completion_tokens=10)


def test_llm_413_truncation_and_json_failures() -> None:
    llm, _ = _llm(FakeGroq(lambda kw, n: StatusError(413)))
    with pytest.raises(LLMError, match="too large"):
        llm.complete("x", schema=SCHEMA, name="x", max_completion_tokens=10)
    llm2, _ = _llm(FakeGroq(lambda kw, n: ("{", "length")))
    with pytest.raises(OutputError, match="cut off"):
        llm2.complete("x", schema=SCHEMA, name="x", max_completion_tokens=10)
    bad = StatusError(
        400, body={"error": {"code": "json_validate_failed", "failed_generation": '{"x":'}}
    )
    llm3, _ = _llm(FakeGroq(lambda kw, n: bad))
    assert llm3.complete("x", schema=SCHEMA, name="x", max_completion_tokens=10) == '{"x":'
    empty = StatusError(
        400, body={"error": {"code": "json_validate_failed", "message": "does not match"}}
    )
    llm4, _ = _llm(FakeGroq(lambda kw, n: empty))
    with pytest.raises(OutputError, match="did not follow the JSON schema"):
        llm4.complete("x", schema=SCHEMA, name="x", max_completion_tokens=10)


def test_truncated_scene_is_retried_with_low_effort() -> None:
    plan, scenes = _plan_from_s02e01(), _scene_outputs()
    good = _responder(plan, scenes)
    state = {"cut": False}

    def respond(kw: dict[str, Any], n: int) -> Any:
        if kw["response_format"]["json_schema"]["name"] == "scene_title" and not state["cut"]:
            state["cut"] = True
            return ("{", "length")
        return good(kw, n)

    fake = FakeGroq(respond)
    llm, _ = _llm(fake)
    result = LessonGenerator(llm).generate(_brief())
    assert result.ok, result.problems
    assert result.repairs == 1
    retry = next(
        c
        for i, c in enumerate(fake.calls)
        if i > 0 and fake.calls[i - 1]["response_format"]["json_schema"]["name"] == "scene_title"
    )
    assert retry["reasoning_effort"] == "low"
    assert "cut off" in retry["messages"][0]["content"]


# ---------------------------------------------------------------- generator
def _real_page_text() -> str:
    """A page that contains every quote S02E01 uses (stand-in for the fetched page)."""
    data = _lesson_dict()
    quotes = [q for s in data["scenes"] for c in s.get("claims", []) for q in c.get("quotes", [])]
    return "\n\n".join(quotes)


def _plan_from_s02e01() -> dict[str, Any]:
    data = _lesson_dict()
    scenes = []
    for s in data["scenes"]:
        documented = any(c["kind"] == "documented" for c in s.get("claims", []))
        item: dict[str, Any] = {
            "scene_id": s["scene_id"],
            "template": s["visual"]["template"],
            "brief": f"Scene {s['scene_id']}",
            "sections": ["src1#0"] if documented else [],
            "seconds": int(s["min_duration_s"]),
        }
        if "chapter_title" in s:
            item["chapter_title"] = s["chapter_title"]
        scenes.append(item)
    return {
        "summary": data["summary"],
        "learning_objectives": data["learning_objectives"],
        "glossary": data["glossary"],
        "youtube_title": data["youtube"]["title"],
        "youtube_description_ur": "اردو تعارف",
        "youtube_description_en": "English intro",
        "youtube_tags": data["youtube"]["tags"],
        "scenes": scenes,
    }


def _scene_outputs() -> list[dict[str, Any]]:
    data = _lesson_dict()
    out = []
    for s in data["scenes"]:
        claims = [
            {**c, "source_ids": ["src1"]} if c.get("source_ids") else c for c in s.get("claims", [])
        ]
        if s["visual"]["template"] == "quiz":
            # a quiz scene writes its question (as {ur, en} explanation here: coerced to Urdu)
            question = copy.deepcopy(data["quiz"][s["visual"]["question_index"]])
            question["explanation"] = {"ur": question["explanation"], "en": "why"}
            out.append({"narration": s["narration"], "question": question, "claims": claims})
        else:
            out.append({"narration": s["narration"], "visual": s["visual"], "claims": claims})
    return out


def _brief() -> Any:
    course = load_course(COURSE_PATH)
    seconds = sum(s["seconds"] for s in _plan_from_s02e01()["scenes"])
    return build_brief(
        course, "S02E01", [_doc(_real_page_text())], today="2026-12-01", duration_target_s=seconds
    )


def _responder(
    plan: dict[str, Any], scenes: list[dict[str, Any]], bad_first: int | None = None
) -> Callable[[dict[str, Any], int], str]:
    queue = list(scenes)
    state = {"bad_sent": False}

    def respond(kw: dict[str, Any], n: int) -> str:
        if kw["response_format"]["json_schema"]["name"] == "lesson_plan":
            return json.dumps(plan, ensure_ascii=False)
        if (
            bad_first is not None
            and len(scenes) - len(queue) == bad_first
            and not state["bad_sent"]
        ):
            state["bad_sent"] = True
            broken = copy.deepcopy(queue[0])
            doc_claim = next(c for c in broken["claims"] if c["kind"] == "documented")
            doc_claim["quotes"] = ["ERPNext is free forever"]
            return json.dumps(broken, ensure_ascii=False)
        return json.dumps(queue.pop(0), ensure_ascii=False)

    return respond


def test_normalize_plan_fixes_lengths_and_chapters() -> None:
    raw = _plan_from_s02e01()
    for s in raw["scenes"]:
        s.pop("chapter_title", None)
    raw["scenes"][2]["chapter_title"] = {"ur": "باب", "en": "Chapter"}
    plan = LessonPlan.model_validate(raw)
    normalize_plan(plan, 360)
    titled = [s.scene_id for s in plan.scenes if s.chapter_title is not None]
    assert titled == ["intro", "central_hub", "quiz_open_source"]
    total = sum(s.seconds for s in plan.scenes)
    assert abs(total - 360) <= 360 * 0.05 + len(plan.scenes)  # rounding
    assert max(s.seconds for s in plan.scenes) <= 40


def test_plan_checks() -> None:
    brief = _brief()
    plan = LessonPlan.model_validate(_plan_from_s02e01())
    assert plan_problems(plan, brief) == []
    bad = _plan_from_s02e01()
    bad["scenes"] = bad["scenes"][:-1]  # no outro
    bad["scenes"][3]["sections"] = ["src9#9"]
    problems = plan_problems(LessonPlan.model_validate(bad), brief)
    assert any("outro" in p for p in problems)
    assert any("unknown section refs" in p for p in problems)


def test_generation_end_to_end_with_code_owned_fields() -> None:
    fake = FakeGroq(_responder(_plan_from_s02e01(), _scene_outputs()))
    llm, _ = _llm(fake)
    result = LessonGenerator(llm).generate(_brief())
    assert result.ok, result.problems
    lesson = result.lesson
    assert lesson is not None
    assert len(fake.calls) == 1 + len(lesson.scenes)  # one plan + one per scene
    assert result.repairs == 0
    src = lesson.sources[0]
    assert src.id == "src1" and src.sha256 is not None
    assert src.retrieved_on == dt.date(2026, 12, 1)
    assert lesson.youtube.privacy_status == "private"
    assert TRADEMARK_NOTICE in lesson.youtube.description
    outro = lesson.scenes[-1].visual
    assert outro.template == "outro" and outro.next_lesson_id == "S02E02"  # type: ignore[union-attr,unused-ignore]
    chapters = [s.visual for s in lesson.scenes if s.visual.template == "chapter"]
    assert [c.chapter_number for c in chapters] == [1, 2, 3]  # type: ignore[union-attr,unused-ignore]
    # the quiz comes from the quiz scenes, in order, with explanations coerced to Urdu
    original = Lesson.model_validate(_lesson_dict())
    assert lesson.quiz == original.quiz
    quiz_visuals = [s.visual for s in lesson.scenes if s.visual.template == "quiz"]
    assert [v.question_index for v in quiz_visuals] == [0, 1]  # type: ignore[union-attr,unused-ignore]
    assert quote_problems(lesson, {INTRO_URL: _doc(_real_page_text())}) == []
    # every request fits the free plan
    for call in fake.calls:
        prompt = call["messages"][0]["content"]
        assert len(prompt) // 3 + call["max_completion_tokens"] < 8000


def test_generation_repairs_a_scene_with_an_unfound_quote() -> None:
    fake = FakeGroq(_responder(_plan_from_s02e01(), _scene_outputs(), bad_first=2))
    llm, _ = _llm(fake)
    result = LessonGenerator(llm).generate(_brief())
    assert result.ok, result.problems
    assert result.repairs == 1
    repair_prompt = fake.calls[4]["messages"][0]["content"]
    assert "quote not found word for word" in repair_prompt
    assert "ERPNext is free forever" in repair_prompt


def test_al_madina_scene_relabels_its_claims_and_keeps_erpnext_facts() -> None:
    # S02E02 run 3 failed 5 repairs on a business_example scene marking claims documented.
    data = _lesson_dict()
    raw = next(s for s in data["scenes"] if s["visual"]["template"] == "business_example")
    quote = next(
        q for s in data["scenes"] for c in s.get("claims", []) for q in c.get("quotes", [])
    )
    raw = copy.deepcopy(raw)
    raw["claims"] = [
        {
            "text": "Al-Madina Auto Parts bills a service job",
            "kind": "documented",
            "source_ids": ["src1"],
            "quotes": ["not on the page at all"],
        },
        {
            "text": "المدینہ آٹو پارٹس سروس بیچتا ہے",
            "kind": "documented",
            "source_ids": ["src1"],
            "quotes": [quote],
        },
        {
            "text": "An ERPNext fact",
            "kind": "documented",
            "source_ids": ["src1"],
            "quotes": [quote],
        },
    ]
    scene = Scene.model_validate(raw)
    notes: list[str] = []
    assert scene_problems(scene, {"src1": _doc(_real_page_text())}, notes=notes) == []
    kinds = [c.kind.value for c in scene.claims]
    assert kinds == ["example", "example", "documented"]
    assert scene.claims[0].source_ids == [] and scene.claims[0].quotes == []
    assert scene.claims[2].quotes == [quote]
    assert len(notes) == 2 and all("relabelled 'example'" in n for n in notes)
    # an ERPNext fact in an Al-Madina scene still needs a real quote
    scene.claims[2].quotes = ["ERPNext is free forever"]
    assert scene_problems(scene, {"src1": _doc(_real_page_text())})


def test_generation_corrects_a_near_miss_quote_without_a_repair() -> None:
    scenes = _scene_outputs()
    i, claim = next(
        (i, c) for i, s in enumerate(scenes) for c in s["claims"] if c["kind"] == "documented"
    )
    exact = claim["quotes"][0]
    words = exact.split()
    assert len(words) >= 12, "needs a long quote so one dropped word stays a near miss"
    claim["quotes"][0] = " ".join(words[:5] + words[6:])  # drop one word
    fake = FakeGroq(_responder(_plan_from_s02e01(), scenes))
    llm, _ = _llm(fake)
    result = LessonGenerator(llm).generate(_brief())
    assert result.ok, result.problems
    assert result.repairs == 0
    assert result.lesson is not None
    fixed = [q for c in result.lesson.scenes[i].claims for q in c.quotes]
    assert normalize_for_match(exact) in [normalize_for_match(q) for q in fixed]
    assert any("quote corrected to the page's exact wording" in w for w in result.warnings)


def test_generation_gives_up_and_writes_nothing() -> None:
    def respond(kw: dict[str, Any], n: int) -> str:
        if kw["response_format"]["json_schema"]["name"] == "lesson_plan":
            return json.dumps(_plan_from_s02e01(), ensure_ascii=False)
        return "not json"

    fake = FakeGroq(respond)
    llm, _ = _llm(fake)
    result = LessonGenerator(llm).generate(_brief())
    assert not result.ok and result.lesson is None
    # each scene: 2 repairs, then a fresh attempt with 1 repair; 3 such scenes, then stop
    assert result.repairs == 3 * 4
    assert len(fake.calls) == 1 + 3 * 5
    assert "not valid JSON" in result.problems[0]
    assert any("stopped after 3 scenes in a row failed" in p for p in result.problems)


# ---------------------------------------------------------------- resilience and resume
def _scene_id_of(kw: dict[str, Any]) -> str:
    prompt = str(kw["messages"][0]["content"])
    return prompt.split("(`", 1)[1].split("`", 1)[0]


def _by_scene(broken: dict[str, int] | None = None) -> Callable[[dict[str, Any], int], str]:
    """Answers each scene request with that scene's S02E01 output. A scene in `broken`
    gets unusable output for its first N requests (N = -1: always)."""
    plan = _plan_from_s02e01()
    outputs = dict(zip([s["scene_id"] for s in plan["scenes"]], _scene_outputs(), strict=True))
    seen: dict[str, int] = {}
    broken = broken or {}

    def respond(kw: dict[str, Any], n: int) -> str:
        if kw["response_format"]["json_schema"]["name"] == "lesson_plan":
            return json.dumps(plan, ensure_ascii=False)
        sid = _scene_id_of(kw)
        seen[sid] = seen.get(sid, 0) + 1
        limit = broken.get(sid, 0)
        if limit == -1 or seen[sid] <= limit:
            return "not json"
        return json.dumps(outputs[sid], ensure_ascii=False)

    return respond


def _saver() -> tuple[list[dict[str, Any]], Callable[[dict[str, Any]], None]]:
    saved: list[dict[str, Any]] = []
    return saved, lambda c: saved.append(json.loads(json.dumps(c, ensure_ascii=False)))


def test_a_failed_scene_does_not_stop_the_run_and_resume_redoes_only_it() -> None:
    ids = [s["scene_id"] for s in _plan_from_s02e01()["scenes"]]
    bad = ids[4]
    fake = FakeGroq(_by_scene({bad: -1}))
    llm, _ = _llm(fake)
    saved, save = _saver()
    transcript: list[dict[str, Any]] = []
    result = LessonGenerator(llm, record=transcript.append, save=save).generate(_brief())

    assert not result.ok and result.lesson is None
    assert any(p.startswith(f"scene {bad}: ") for p in result.problems)
    assert f"{len(ids) - 1} of {len(ids)} scenes are done" in result.problems[-1]
    checkpoint = saved[-1]
    assert set(checkpoint["scenes"]) == set(ids) - {bad}
    # every request is in the transcript, with what was wrong
    assert len(transcript) == len(fake.calls)
    bad_entries = [e for e in transcript if e["label"].startswith(bad)]
    assert len(bad_entries) == 5 and bad_entries[-1]["label"] == f"{bad} (fresh)"
    assert all(e["response"] == "not json" and e["problems"] for e in bad_entries)
    assert "an earlier attempt at this scene was rejected" in bad_entries[3]["prompt"]

    # resume: no plan request, only the failed scene is written again
    fake2 = FakeGroq(_by_scene())
    llm2, _ = _llm(fake2)
    again = LessonGenerator(llm2).generate(_brief(), resume=checkpoint)
    assert again.ok, again.problems
    assert [_scene_id_of(c) for c in fake2.calls] == [bad]
    # a resumed run that stops at once still keeps every earlier finished scene
    saved3, save3 = _saver()

    def daily_limit(kw: dict[str, Any], n: int) -> Exception:
        return StatusError(429, {"retry-after": "7200"})

    with pytest.raises(DailyLimitError):
        LessonGenerator(_llm(FakeGroq(daily_limit))[0], save=save3).generate(
            _brief(), resume=checkpoint
        )
    assert set(saved3[-1]["scenes"]) == set(ids) - {bad}
    full = LessonGenerator(_llm(FakeGroq(_by_scene()))[0]).generate(_brief())
    assert again.lesson == full.lesson


def test_a_fresh_attempt_fixes_what_repairs_could_not() -> None:
    ids = [s["scene_id"] for s in _plan_from_s02e01()["scenes"]]
    fake = FakeGroq(_by_scene({ids[2]: 3}))
    llm, _ = _llm(fake)
    result = LessonGenerator(llm).generate(_brief())
    assert result.ok, result.problems
    assert result.repairs == 3
    fresh = [
        c for c in fake.calls if "an earlier attempt at this scene" in c["messages"][0]["content"]
    ]
    assert len(fresh) == 1
    assert fresh[0].get("reasoning_effort") == "medium"  # full effort, not the repair's low


def test_checkpoint_is_only_resumed_for_the_same_lesson_and_pages() -> None:
    saved, save = _saver()
    LessonGenerator(_llm(FakeGroq(_by_scene()))[0], save=save).generate(_brief())
    checkpoint = saved[-1]
    brief = _brief()
    assert checkpoint_mismatch(checkpoint, brief) is None
    assert "another version" in str(checkpoint_mismatch({**checkpoint, "version": 0}, brief))
    assert "S01E01" in str(checkpoint_mismatch({**checkpoint, "lesson_id": "S01E01"}, brief))
    changed = {**checkpoint, "sources": {INTRO_URL: "f" * 64}}
    assert "pages changed" in str(checkpoint_mismatch(changed, brief))
    moved = {**checkpoint, "duration_target_s": 999}
    assert "duration" in str(checkpoint_mismatch(moved, brief))
    # a mismatched checkpoint is ignored: the plan is requested again
    fake = FakeGroq(_by_scene())
    result = LessonGenerator(_llm(fake)[0]).generate(brief, resume=changed)
    assert result.ok
    assert fake.calls[0]["response_format"]["json_schema"]["name"] == "lesson_plan"


def test_schema_problems_say_what_was_written_and_how_to_fix_it() -> None:
    from pydantic import ValidationError

    raw = {
        "narration": {"text": "یہ ایک مثال ہے"},
        "visual": {
            "template": "business_example",
            "heading": {"ur": "مثال", "en": "Example"},
            "scenario": "Al-Madina sells brake pads to a workshop",
            "data_points": [{"label": {"ur": "Qty", "en": "Qty"}, "value": "10"}],
        },
        "claims": [],
    }
    with pytest.raises(ValidationError) as caught:
        scene_output_model("business_example").model_validate(raw)
    messages = _validation_messages(caught.value)
    assert len(messages) == 2
    assert all("Urdu script" in m and "not English or Roman Urdu" in m for m in messages)
    assert any("you wrote 'Al-Madina sells brake pads" in m for m in messages)


def test_model_schema_tells_which_fields_are_urdu() -> None:
    """The model reads the JSON schema: Urdu-only fields must say so there (run #4 of S02E02
    wrote `scenario` and data point labels in English because nothing told it otherwise)."""
    schema = scene_output_model("business_example").model_json_schema()
    defs = schema["$defs"]
    scenario = defs["BusinessExampleVisual"]["properties"]["scenario"]
    label_ur = defs["BilingualText"]["properties"]["ur"]
    for field_schema in (scenario, label_ur):
        assert "Urdu script" in field_schema["description"]
        assert "never English" in field_schema["description"]


def test_scene_prompt_asks_for_urdu_script_up_front() -> None:
    from evf.generate.prompt import SceneContext, scene_prompt

    ctx = SceneContext(
        brief=_brief(),
        objectives=["objective"],
        glossary_terms=["Sales Invoice"],
        outline=["intro", "standard_goods_sale"],
        index=1,
        scene_id="standard_goods_sale",
        template="business_example",
        scene_brief="Al-Madina sells brake pads",
        seconds=20,
        previous_narration=None,
        example=None,
        sources_text="",
    )
    prompt = scene_prompt(ctx)
    assert "`scenario`" in prompt and "never in English or Roman Urdu" in prompt
    assert "`label.ur` an Urdu word" in prompt


def _four_sources() -> dict[str, SourceDoc]:
    base = _doc()
    return {
        f"src{i}": SourceDoc(**{**base.__dict__, "url": f"https://docs.frappe.io/erpnext/{p}"})
        for i, p in enumerate(["selling", "buying", "stock", "accounting-introduction"], 1)
    }


def test_source_ids_written_as_section_refs_are_fixed_by_code() -> None:
    """Run #5 of S02E02 failed: claims cited `src4#2` (the section ref) as a source id."""
    raw = {
        "narration": {"text": "اکاؤنٹنگ کے اہم فیچرز دیکھتے ہیں"},
        "visual": {
            "template": "bullet_list",
            "heading": {"ur": "اکاؤنٹنگ", "en": "Accounting"},
            "bullets": [{"text": {"ur": "جنرل لیجر", "en": "General Ledger"}}],
        },
        "claims": [
            {"text": "a", "kind": "documented", "source_ids": ["src4#2"], "quotes": []},
            {"text": "b", "kind": "documented", "source_ids": ["[SRC4]", "src4"], "quotes": []},
            {"text": "c", "kind": "documented", "source_ids": "src 4", "quotes": []},
            {
                "text": "d",
                "kind": "documented",
                "source_ids": ["https://docs.frappe.io/erpnext/accounting-introduction"],
                "quotes": [],
            },
            {"text": "e", "kind": "documented", "source_ids": ["src9#1"], "quotes": []},
        ],
    }
    data = tidy_ids(raw, _four_sources())
    assert [c["source_ids"] for c in data["claims"]] == [
        ["src4"],
        ["src4"],
        ["src4"],
        ["src4"],
        ["src9#1"],  # unknown: left for the checks to name, never guessed
    ]
    scene_output_model("bullet_list").model_validate({**data, "claims": data["claims"][:4]})


def test_workflow_and_diagram_ids_are_slugged_consistently() -> None:
    data = tidy_ids(
        {
            "visual": {
                "steps": [{"id": "Sales Order"}, {"id": "Delivery-Note!"}],
                "nodes": [{"id": "Sales Order"}, {"id": "Customer"}],
                "edges": [{"source": "Customer", "target": "Sales Order"}],
            }
        },
        {},
    )
    v = data["visual"]
    assert [s["id"] for s in v["steps"]] == ["sales_order", "delivery-note"]
    assert [n["id"] for n in v["nodes"]] == ["sales_order", "customer"]
    assert v["edges"] == [{"source": "customer", "target": "sales_order"}]


def test_id_pattern_errors_are_explained_in_words() -> None:
    from pydantic import ValidationError

    from evf.schemas.lesson import Claim

    with pytest.raises(ValidationError) as caught:
        Claim.model_validate({"text": "x", "kind": "documented", "source_ids": ["src 4 & 5"]})
    (message,) = _validation_messages(caught.value)
    assert "short id" in message and "not a section ref" in message


def test_ids_icons_edges_and_quotes_that_break_the_schema_are_tidied() -> None:
    data = tidy_ids(
        {
            "visual": {
                "steps": [{"id": "order", "icon": "Invoice"}, {"id": "Order", "icon": "rocket"}],
                "nodes": [{"id": "a"}, {"id": "b"}],
                "edges": [{"source": "a", "target": "b"}, {"source": "a", "target": "zzz"}],
            },
            "claims": [
                {"text": "x", "kind": "documented", "quotes": ["ok quote", "x" * 2000, "a"]},
            ],
        },
        _four_sources(),
    )
    v = data["visual"]
    assert v["steps"] == [{"id": "order", "icon": "invoice"}, {"id": "order_2"}]
    assert v["edges"] == [{"source": "a", "target": "b"}]
    claim = data["claims"][0]
    assert claim["source_ids"] == ["src1", "src2", "src3", "src4"]
    assert claim["quotes"] == ["ok quote"]


def _documented_scene_id() -> str:
    plan = _plan_from_s02e01()
    for planned, out in zip(plan["scenes"], _scene_outputs(), strict=True):
        if any(c["kind"] == "documented" for c in out["claims"]):
            return str(planned["scene_id"])
    raise AssertionError("S02E01 has documented claims")


def test_a_quote_that_never_matches_is_kept_for_the_reviewer_not_failed() -> None:
    """Last resort: after every attempt the scene is kept, the claim is no longer passed
    off as documented, and the reviewer is told exactly what to check."""
    plan = _plan_from_s02e01()
    outputs = dict(zip([s["scene_id"] for s in plan["scenes"]], _scene_outputs(), strict=True))
    bad = _documented_scene_id()
    broken = copy.deepcopy(outputs[bad])
    claim = next(c for c in broken["claims"] if c["kind"] == "documented")
    claim["quotes"] = ["ERPNext is free forever"]
    seen = {"bad": 0}

    def respond(kw: dict[str, Any], n: int) -> str:
        if kw["response_format"]["json_schema"]["name"] == "lesson_plan":
            return json.dumps(plan, ensure_ascii=False)
        sid = _scene_id_of(kw)
        if sid != bad:
            return json.dumps(outputs[sid], ensure_ascii=False)
        seen["bad"] += 1
        # the first answer has the right shape; later ones are not even JSON
        return json.dumps(broken, ensure_ascii=False) if seen["bad"] == 1 else "not json"

    result = LessonGenerator(_llm(FakeGroq(respond))[0]).generate(_brief())
    assert result.ok, result.problems
    assert seen["bad"] == 5  # 2 repairs, then a fresh attempt with 1 repair
    assert result.lesson is not None
    scene = next(s for s in result.lesson.scenes if s.scene_id == bad)
    kept = next(c for c in scene.claims if c.text == claim["text"])
    assert kept.kind.value == "explanation" and kept.quotes == [] and kept.source_ids == []
    flagged = [w for w in result.warnings if w.startswith(f"scene {bad}: CHECK: UNVERIFIED")]
    assert len(flagged) == 1 and claim["text"] in flagged[0]


def test_a_scene_without_claims_is_repaired_then_flagged_for_the_reviewer() -> None:
    """S02E02 run 6 shipped a scene with no claims, which failed CI on the lesson PR."""
    plan = _plan_from_s02e01()
    outputs = dict(zip([s["scene_id"] for s in plan["scenes"]], _scene_outputs(), strict=True))
    bad = _documented_scene_id()
    bare = {**copy.deepcopy(outputs[bad]), "claims": []}

    def respond(kw: dict[str, Any], n: int) -> str:
        if kw["response_format"]["json_schema"]["name"] == "lesson_plan":
            return json.dumps(plan, ensure_ascii=False)
        sid = _scene_id_of(kw)
        return json.dumps(bare if sid == bad else outputs[sid], ensure_ascii=False)

    result = LessonGenerator(_llm(FakeGroq(respond))[0]).generate(_brief())
    assert result.ok, result.problems
    assert result.lesson is not None
    scene = next(s for s in result.lesson.scenes if s.scene_id == bad)
    assert len(scene.claims) == 1 and scene.claims[0].kind.value != "documented"
    assert scene.claims[0].text.startswith("CHECK:")
    assert any(w.startswith(f"scene {bad}: CHECK: UNVERIFIED scene") for w in result.warnings)


def test_a_scene_that_never_has_the_right_shape_still_fails() -> None:
    ids = [s["scene_id"] for s in _plan_from_s02e01()["scenes"]]
    result = LessonGenerator(_llm(FakeGroq(_by_scene({ids[3]: -1})))[0]).generate(_brief())
    assert not result.ok and result.lesson is None


def test_plan_must_teach_every_source_page() -> None:
    """S02E02 run 6 planned only the Selling page of a four-module tour."""
    course = load_course(COURSE_PATH)
    brief = build_brief(
        course, "S02E02", list(_four_sources().values()), today="2026-12-05", duration_target_s=330
    )
    plan = LessonPlan.model_validate(_plan_from_s02e01())
    problems = plan_problems(plan, brief)
    assert any("['src2', 'src3', 'src4'] are never cited" in p for p in problems)


def test_outro_must_name_the_real_next_lesson() -> None:
    course = load_course(COURSE_PATH)
    brief = build_brief(
        course, "S02E02", list(_four_sources().values()), today="2026-12-05", duration_target_s=330
    )
    outro = Lesson.model_validate(_lesson_dict()).scenes[-1]
    wrong = outro.model_copy(
        update={"narration": outro.narration.model_copy(update={"text": "اگلے سبق میں Buying"})}
    )
    assert outro_problems(wrong, brief) and "Frappe Framework" in outro_problems(wrong, brief)[0]
    title = brief.next_lesson[1].ur  # type: ignore[index]
    right = outro.model_copy(
        update={"narration": outro.narration.model_copy(update={"text": f"اگلا سبق: {title}"})}
    )
    assert outro_problems(right, brief) == []


def test_dash_look_alikes_become_plain_hyphens() -> None:
    assert _parse_json('{"a": "Al' + chr(0x2011) + 'Madina"}') == {"a": "Al-Madina"}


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
