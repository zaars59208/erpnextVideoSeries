"""Generate a lesson script with Claude, then check it like a reviewer would.

Flow: fetched official pages -> one Claude request with the lesson JSON schema as
structured output -> schema validation, editorial checks, verbatim-quote checks and
catalogue consistency -> if anything fails, the problems go back to Claude in the
same conversation (at most MAX_REPAIRS times). The result is a *draft*: it is
written with status `script_draft` and only a human can approve it.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from evf.generate.prompt import LessonBrief, repair_prompt, system_prompt, user_prompt
from evf.schemas.course import Course
from evf.schemas.lesson import Lesson, OutroVisual
from evf.sources.fetch import SourceDoc
from evf.sources.quotes import quote_problems
from evf.validation import check_lesson

MAX_REPAIRS = 2
DEFAULT_DURATION_S = 360

# USD per million tokens for claude-opus-5-5, from Anthropic's model documentation,
# checked 2026-12-01. Cache writes (5-minute) cost 1.25x input; cache reads 0.05x.
PRICES_PER_MTOK: dict[str, dict[str, float]] = {
    "claude-opus-5-5": {"input": 4.0, "output": 20.0, "cache_write": 5.0, "cache_read": 0.20},
}


class GenerationError(Exception):
    pass


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    cache_write_tokens: int = 0
    cache_read_tokens: int = 0

    def add(self, usage: Any) -> None:
        self.input_tokens += int(getattr(usage, "input_tokens", 0) or 0)
        self.output_tokens += int(getattr(usage, "output_tokens", 0) or 0)
        self.cache_write_tokens += int(getattr(usage, "cache_creation_input_tokens", 0) or 0)
        self.cache_read_tokens += int(getattr(usage, "cache_read_input_tokens", 0) or 0)

    def cost_usd(self, model: str) -> float | None:
        price = PRICES_PER_MTOK.get(model)
        if price is None:
            return None
        return (
            self.input_tokens * price["input"]
            + self.output_tokens * price["output"]
            + self.cache_write_tokens * price["cache_write"]
            + self.cache_read_tokens * price["cache_read"]
        ) / 1_000_000


@dataclass
class GenerationResult:
    lesson: Lesson | None
    attempts: int
    usage: Usage
    model: str
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.lesson is not None and not self.problems


def build_brief(
    course: Course,
    lesson_id: str,
    docs: list[SourceDoc],
    *,
    today: str,
    duration_target_s: int = DEFAULT_DURATION_S,
) -> LessonBrief:
    season = next(
        (s for s in course.seasons if any(x.lesson_id == lesson_id for x in s.lessons)), None
    )
    if season is None:
        raise GenerationError(f"{lesson_id} is not in the course catalogue")
    ordered = [x for s in course.seasons for x in s.lessons]
    pos = next(i for i, x in enumerate(ordered) if x.lesson_id == lesson_id)
    planned = ordered[pos]
    if not planned.source_urls:
        raise GenerationError(f"{lesson_id} has no source_urls in course.yaml")
    by_url = {d.url: d for d in docs}
    missing = [str(u) for u in planned.source_urls if str(u) not in by_url]
    if missing:
        raise GenerationError(f"sources not fetched: {missing}")
    sources = [(f"src{i + 1}", by_url[str(u)]) for i, u in enumerate(planned.source_urls)]
    nxt = ordered[pos + 1] if pos + 1 < len(ordered) else None
    return LessonBrief(
        lesson_id=lesson_id,
        title=planned.title,
        season_title=season.title,
        season_description=season.description,
        duration_target_s=duration_target_s,
        sources=sources,
        previous=[(x.lesson_id, x.title) for x in ordered[:pos]][-6:],
        next_lesson=(nxt.lesson_id, nxt.title) if nxt else None,
        today=today,
    )


def lesson_output_schema() -> dict[str, Any]:
    from anthropic import transform_schema

    return transform_schema(Lesson.model_json_schema(mode="validation"))


def _response_text(message: Any) -> str:
    stop = getattr(message, "stop_reason", None)
    if stop == "refusal":
        raise GenerationError("Claude declined to write this lesson (stop_reason=refusal)")
    if stop == "max_tokens":
        raise GenerationError("the response hit max_tokens before the lesson was complete")
    text = "".join(
        getattr(b, "text", "") for b in message.content if getattr(b, "type", "") == "text"
    )
    if not text.strip():
        raise GenerationError("the response contained no lesson JSON")
    return text


def _extract_json(text: str) -> Any:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(text)


def apply_authoritative_fields(data: dict[str, Any], brief: LessonBrief) -> None:
    """Values the model must not decide: ids, catalogue titles, source metadata, privacy."""
    data["lesson_id"] = brief.lesson_id
    data["title"] = brief.title.model_dump()
    data["sources"] = [
        {
            "id": sid,
            "url": doc.url,
            "title": f"ERPNext Documentation: {doc.title}",
            "retrieved_on": brief.today,
            "updated": doc.updated,
            "sha256": doc.sha256,
        }
        for sid, doc in brief.sources
    ]
    youtube = data.get("youtube")
    if isinstance(youtube, dict):
        youtube["privacy_status"] = "private"


def review_problems(lesson: Lesson, brief: LessonBrief, docs: Mapping[str, SourceDoc]) -> list[str]:
    problems = [str(i) for i in check_lesson(lesson)]
    problems += quote_problems(lesson, docs)
    outro = lesson.scenes[-1].visual
    if isinstance(outro, OutroVisual):
        if brief.next_lesson is None:
            if outro.next_lesson_id:
                problems.append("outro: there is no next lesson; omit next_lesson_id")
        else:
            nid, ntitle = brief.next_lesson
            if outro.next_lesson_id != nid or outro.next_lesson_title != ntitle:
                problems.append(
                    f"outro: next_lesson_id must be {nid} with title "
                    f"{json.dumps(ntitle.model_dump(), ensure_ascii=False)}"
                )
    used = {s.visual.template for s in lesson.scenes}
    for banned in ("screen_recording", "code_explanation"):
        if banned in used:
            problems.append(f"do not use the {banned} template yet")
    return problems


def _validation_messages(exc: ValidationError) -> list[str]:
    out = []
    for err in exc.errors()[:30]:
        loc = ".".join(str(p) for p in err["loc"])
        out.append(f"schema: {loc}: {err['msg']}")
    return out


class LessonGenerator:
    def __init__(
        self,
        client: Any,  # anthropic.Anthropic, or a test double with messages.stream()
        *,
        model: str,
        effort: str = "high",
        max_tokens: int = 64_000,
        structured: bool = True,
    ) -> None:
        self.client = client
        self.model = model
        self.effort = effort
        self.max_tokens = max_tokens
        self.structured = structured

    def _request(self, messages: list[dict[str, Any]]) -> Any:
        output_config: dict[str, Any] = {"effort": self.effort}
        if self.structured:
            output_config["format"] = {"type": "json_schema", "schema": lesson_output_schema()}
        with self.client.messages.stream(
            model=self.model,
            max_tokens=self.max_tokens,
            system=[
                {"type": "text", "text": system_prompt(), "cache_control": {"type": "ephemeral"}}
            ],
            messages=messages,
            output_config=output_config,
        ) as stream:
            return stream.get_final_message()

    def generate(self, brief: LessonBrief) -> GenerationResult:
        docs = {doc.url: doc for _, doc in brief.sources}
        usage = Usage()
        messages: list[dict[str, Any]] = [{"role": "user", "content": user_prompt(brief)}]
        lesson: Lesson | None = None
        problems: list[str] = []
        for attempt in range(1, MAX_REPAIRS + 2):
            message = self._request(messages)
            usage.add(getattr(message, "usage", None))
            lesson, problems = self._check(_response_text(message), brief, docs)
            if lesson is not None and not problems:
                return GenerationResult(lesson, attempt, usage, self.model)
            if attempt <= MAX_REPAIRS:
                messages += [
                    {"role": "assistant", "content": message.content},
                    {"role": "user", "content": repair_prompt(problems)},
                ]
        return GenerationResult(lesson, MAX_REPAIRS + 1, usage, self.model, problems)

    def _check(
        self, text: str, brief: LessonBrief, docs: Mapping[str, SourceDoc]
    ) -> tuple[Lesson | None, list[str]]:
        try:
            data = _extract_json(text)
        except json.JSONDecodeError as exc:
            return None, [f"the output is not valid JSON: {exc}"]
        if not isinstance(data, dict):
            return None, ["the output must be one JSON object (the lesson)"]
        apply_authoritative_fields(data, brief)
        try:
            lesson = Lesson.model_validate(data)
        except ValidationError as exc:
            return None, _validation_messages(exc)
        return lesson, review_problems(lesson, brief, docs)


def write_lesson(lesson: Lesson, content_dir: Path) -> Path:
    path = content_dir / "lessons" / lesson.lesson_id / "lesson.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    data = lesson.model_dump(mode="json", exclude_none=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return path
