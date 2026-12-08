"""Generate a lesson script with Groq in small steps, checking each step like a reviewer.

Flow (each request stays inside the free plan's 8,000 tokens per minute):

1. plan    one request -> outline, objectives, glossary, quiz, YouTube text, and a brief
           plus the cited source sections for every scene. Checked; repaired up to twice.
2. scenes  one request per scene, in order. Each scene is checked on its own (schema, Urdu
           letters, narration length, on-screen length, claims, verbatim quotes against the
           official page) and repaired up to twice.
3. lesson  code assembles the lesson: ids, titles, sources, chapter/quiz/outro visuals, the
           YouTube footer and privacy are set by code, never by the model. Then the full
           lesson checks run. Errors block; warnings go to the human reviewer.

The result is a *draft*: it is written with status `script_draft`; only a human approves it.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import Any, Literal, TypeVar, get_args

from pydantic import BaseModel, ConfigDict, Field, ValidationError, create_model, model_validator

from evf.generate.llm import GroqJSON, OutputError, Usage
from evf.generate.prompt import (
    REFERENCE_LESSON,
    LessonBrief,
    SceneContext,
    estimate_tokens,
    plan_prompt,
    plan_repair_prompt,
    reference_outline,
    scene_prompt,
    scene_repair_prompt,
    scene_retry_note,
    sources_for_plan,
    sources_for_scene,
    split_sections,
    youtube_description,
)
from evf.schemas.common import BilingualText, Identifier, UrduText
from evf.schemas.course import Course
from evf.schemas.lesson import (
    MAX_QUOTE_CHARS,
    BulletListVisual,
    ChapterVisual,
    Claim,
    ClaimKind,
    Difficulty,
    GlossaryTerm,
    IconName,
    Lesson,
    Narration,
    OutroVisual,
    QuizQuestion,
    QuizVisual,
    Scene,
    Visual,
    YouTubeMetadata,
)
from evf.sources.fetch import SourceDoc
from evf.sources.quotes import closest_passage, quote_in_source, snap_quote
from evf.text.urdu import estimate_speech_seconds, normalize_urdu, urdu_ratio
from evf.validation import (
    MAX_ONSCREEN_UR_CHARS,
    MAX_SCENE_NARRATION_S,
    Severity,
    check_lesson,
    mentions_term,
)

MAX_REPAIRS = 2
MAX_FAILED_IN_A_ROW = 3  # then the problem is not one scene: stop and save the allowance
DEFAULT_DURATION_S = 360
DURATION_SLACK = 0.20

# Output budgets per request. Prompt + output must stay under the per-minute limit.
PLAN_MAX_OUTPUT = 5_000  # capped further by the room the prompt leaves
PLAN_EFFORT = "low"  # an outline needs little reasoning; scenes use the chosen effort
MAX_MIN_DURATION_S = 12.0  # scene floor; real timing follows the narration
INTRO_CHAPTER = BilingualText(ur="تعارف", en="Introduction")
QUIZ_CHAPTER = BilingualText(ur="سوالات اور خلاصہ", en="Quiz & Summary")
SCENE_MAX_OUTPUT = 3_200
PLAN_SOURCE_BUDGET = 1_800  # tokens of source text in the plan prompt
SCENE_SOURCE_BUDGET = 1_500
MIN_REPAIR_OUTPUT = 1_500
FRESH_OUTPUT_ROOM = 3_800  # below this, repairs drop the echoed previous output

T = TypeVar("T")


class GenerationError(Exception):
    pass


TemplateName = Literal[
    "intro",
    "chapter",
    "title",
    "bullet_list",
    "comparison",
    "workflow",
    "diagram",
    "business_example",
    "dashboard",
    "quiz",
    "summary",
    "outro",
]


class _Out(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class _PlanOut(BaseModel):
    # The plan is our own intermediate format: stray keys the model adds are ignored.
    # Lesson content (scenes) stays strict.
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)


class PlannedScene(_PlanOut):
    scene_id: Identifier
    template: TemplateName
    chapter_title: BilingualText | None = None
    brief: str = Field(min_length=3, max_length=500)
    sections: list[str] = Field(default_factory=list)
    seconds: int = Field(ge=3, le=70)


class LessonPlan(_PlanOut):
    summary: UrduText
    difficulty: Difficulty = Difficulty.BEGINNER
    learning_objectives: list[BilingualText] = Field(min_length=1, max_length=8)
    glossary: list[GlossaryTerm] = Field(default_factory=list, max_length=6)
    youtube_title: str = Field(min_length=1, max_length=100)
    youtube_description_ur: str = Field(min_length=1, max_length=1500)
    youtube_description_en: str = Field(min_length=1, max_length=1500)
    youtube_tags: list[str] = Field(min_length=1, max_length=15)
    scenes: list[PlannedScene] = Field(min_length=5, max_length=30)


class QuizSceneOut(_Out):
    """A quiz scene writes its own question; the visual (question_index) is set by code."""

    narration: Narration
    question: QuizQuestion
    claims: list[Claim] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def _coerce_explanation(cls, data: Any) -> Any:
        """Models sometimes give the explanation as {ur, en}; the schema wants Urdu."""
        q = data.get("question") if isinstance(data, dict) else None
        exp = q.get("explanation") if isinstance(q, dict) else None
        if isinstance(exp, dict) and isinstance(exp.get("ur"), str):
            q["explanation"] = exp["ur"]  # type: ignore[index]
        return data


@cache
def scene_output_model(template: str) -> type[BaseModel]:
    if template == "quiz":
        return QuizSceneOut
    visual_cls = next(
        cls
        for cls in get_args(get_args(Visual)[0])
        if cls.model_fields["template"].default == template
    )
    model: type[BaseModel] = create_model(
        f"Scene_{template}",
        __base__=_Out,
        narration=(Narration, ...),
        visual=(visual_cls, ...),
        claims=(list[Claim], Field(default_factory=list)),
    )
    return model


@dataclass
class GenerationResult:
    lesson: Lesson | None
    usage: Usage
    model: str
    problems: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    repairs: int = 0

    @property
    def ok(self) -> bool:
        return self.lesson is not None and not self.problems


# --------------------------------------------------------------------------- brief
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


# --------------------------------------------------------------------------- checks
_URDU_FIELD_HINT = (
    "must be written in Urdu script (Arabic letters, like اردو), not English or Roman Urdu; "
    "English ERPNext terms may stay inside the Urdu sentence"
)

_ID_HINT = (
    "must be a short id: lowercase letters, digits, _ or - (like src1 or sales_order); "
    "for source_ids use the source id alone, not a section ref like src1#2"
)


def _validation_messages(exc: ValidationError, prefix: str = "schema") -> list[str]:
    """Readable problems for a repair: where, what is wrong, and what was written."""
    out = []
    for err in exc.errors()[:20]:
        loc = ".".join(str(p) for p in err["loc"])
        msg = err["msg"]
        if "must contain Urdu" in msg:
            msg = _URDU_FIELD_HINT
        elif "should match pattern" in msg and "a-z0-9" in msg:
            msg = _ID_HINT
        given = err.get("input")
        if isinstance(given, str) and given:
            msg += f" (you wrote {given[:80]!r})"
        out.append(f"{prefix}: {loc}: {msg}")
    return out


def _youtube(plan: LessonPlan, brief: LessonBrief) -> YouTubeMetadata:
    return YouTubeMetadata(
        title=plan.youtube_title,
        description=youtube_description(
            plan.youtube_description_ur,
            plan.youtube_description_en,
            [doc.url for _, doc in brief.sources],
        ),
        tags=plan.youtube_tags,
        privacy_status="private",
    )


FIXED_LENGTH_TEMPLATES = frozenset({"intro", "chapter", "quiz", "outro"})
MAX_SCALED_SCENE_S = 40  # longer scenes carry too much; the plan needs more scenes instead


def normalize_plan(plan: LessonPlan, target_s: int) -> None:
    """Fixes that need no model.

    - The intro always starts the first chapter.
    - With fewer than 3 chapters, the first quiz starts a "Quiz & Summary" chapter (as in S02E01).
    - Scene lengths are scaled so they add up to the target (models are poor at sums); intro,
      chapter, quiz and outro keep their lengths.
    """
    first = plan.scenes[0]
    if first.template == "intro" and first.chapter_title is None:
        first.chapter_title = INTRO_CHAPTER
    if sum(1 for s in plan.scenes if s.chapter_title is not None) < 3:
        quiz = next((s for s in plan.scenes if s.template == "quiz"), None)
        if quiz is not None and quiz.chapter_title is None:
            quiz.chapter_title = QUIZ_CHAPTER
    fixed = sum(s.seconds for s in plan.scenes if s.template in FIXED_LENGTH_TEMPLATES)
    flexible = [s for s in plan.scenes if s.template not in FIXED_LENGTH_TEMPLATES]
    current = sum(s.seconds for s in flexible)
    if flexible and current > 0 and abs(fixed + current - target_s) > target_s * 0.05:
        factor = max(target_s - fixed, len(flexible) * 8) / current
        for s in flexible:
            s.seconds = max(6, min(MAX_SCALED_SCENE_S, round(s.seconds * factor)))


def plan_problems(plan: LessonPlan, brief: LessonBrief) -> list[str]:
    problems: list[str] = []
    scenes = plan.scenes
    if scenes[0].template != "intro":
        problems.append("the first scene must use the intro template")
    if scenes[-1].template != "outro":
        problems.append("the last scene must use the outro template")
    ids = [s.scene_id for s in scenes]
    if len(ids) != len(set(ids)):
        problems.append("scene_id values must be unique")
    if scenes[0].chapter_title is None:
        problems.append("the intro scene must have a chapter_title (it starts chapter 1)")
    for s in scenes[1:]:
        if s.template == "chapter" and s.chapter_title is None:
            problems.append(f"{s.scene_id}: a chapter scene needs a chapter_title")
    chapters = sum(1 for s in scenes if s.chapter_title is not None)
    if not 3 <= chapters <= 6:
        problems.append(f"plan has {chapters} chapters; use 3 to 6")

    quizzes = sum(1 for s in scenes if s.template == "quiz")
    if not 1 <= quizzes <= 3:
        problems.append(f"plan has {quizzes} quiz scenes; use 1 to 3")
    if len(scenes) >= 3 and [s.template for s in scenes[-2:]] != ["summary", "outro"]:
        problems.append("the last two scenes must be summary then outro")

    total = sum(s.seconds for s in scenes)
    target = brief.duration_target_s
    if abs(total - target) > target * DURATION_SLACK:
        problems.append(
            f"scene seconds add up to {total}; aim for about {target}. Add content scenes "
            "(one idea each, about 20 seconds) rather than making scenes longer"
        )

    refs = {sec.ref for sid, doc in brief.sources for sec in split_sections(sid, doc.markdown)}
    for s in scenes:
        unknown = [r for r in s.sections if r not in refs]
        if unknown:
            problems.append(f"{s.scene_id}: unknown section refs {unknown}")
    if not any(s.sections for s in scenes):
        problems.append("no scene cites a source section; the lesson must teach from the source")
    cited_pages = {r.split("#", 1)[0] for s in scenes for r in s.sections}
    uncited = [sid for sid, _ in brief.sources if sid not in cited_pages]
    if uncited:
        problems.append(
            f"source page(s) {uncited} are never cited: the lesson must teach every page, so add "
            "or change content scenes to cite their sections (keep the total length)"
        )
    if not 2 <= len(plan.glossary) <= 5:
        problems.append("glossary needs 2 to 5 terms")
    try:
        _youtube(plan, brief)
    except ValidationError as exc:
        problems += _validation_messages(exc, "youtube")
    return problems


def _check_quotes(claim: Claim, cited: list[SourceDoc], notes: list[str] | None) -> list[str]:
    """Problems with a documented claim's quotes. A near miss (a word or two off)
    is replaced by the page's exact wording and noted for the human reviewer;
    for anything else the problem names the closest passage, for the repair."""
    problems: list[str] = []
    for i, quote in enumerate(claim.quotes):
        if any(quote_in_source(quote, doc) for doc in cited):
            continue
        snapped = snap_quote(quote, cited, MAX_QUOTE_CHARS)
        if snapped is not None:
            claim.quotes[i] = snapped
            if notes is not None:
                notes.append(
                    f"quote corrected to the page's exact wording: {quote!r} -> {snapped!r}"
                )
            continue
        problem = f"quote not found word for word in the source: {quote!r}"
        near = closest_passage(quote, cited)
        if near is not None and near[1] >= 0.5:
            problem += f"; the closest text on the page is: {near[0]!r}"
        problems.append(problem)
    return problems


# Chapter cards and the outro say nothing that needs a claim; every other scene does.
_NO_CLAIM_TEMPLATES = frozenset({"chapter", "outro"})

# Al-Madina Auto Parts in Latin or Urdu script (المدینہ / مدینہ and spelling variants).
_ABOUT_EXAMPLE_BUSINESS = re.compile(r"al[\s-]*madina|مدین", re.IGNORECASE)


def scene_problems(
    scene: Scene,
    source_ids: Mapping[str, SourceDoc],
    *,
    notes: list[str] | None = None,
) -> list[str]:
    problems: list[str] = []
    text = scene.narration.text
    ratio = urdu_ratio(text)
    if ratio < 0.5:
        problems.append(f"only {ratio:.0%} of narration letters are Urdu; write more in Urdu")
    est = estimate_speech_seconds(text)
    if est > MAX_SCENE_NARRATION_S:
        problems.append(f"narration is about {est:.0f}s; keep it under {MAX_SCENE_NARRATION_S}s")
    v = scene.visual
    if v.template not in _NO_CLAIM_TEMPLATES and not scene.claims:
        problems.append(
            "the scene has no claims; add at least one claim for what the narration says "
            "('documented' with a verbatim quote and source id, or 'explanation' / 'example')"
        )
    if isinstance(v, BulletListVisual):
        for i, b in enumerate(v.bullets):
            if len(b.text.ur) > MAX_ONSCREEN_UR_CHARS:
                problems.append(
                    f"bullet {i + 1} Urdu text is {len(b.text.ur)} characters; keep it under "
                    f"{MAX_ONSCREEN_UR_CHARS}"
                )
    for claim in scene.claims:
        unknown = [i for i in claim.source_ids if i not in source_ids]
        if unknown:
            problems.append(f"claim cites unknown source id(s) {unknown}; use {sorted(source_ids)}")
            continue
        if claim.kind is not ClaimKind.DOCUMENTED:
            continue
        if _ABOUT_EXAMPLE_BUSINESS.search(claim.text):
            # Al-Madina is fictional, so a claim about it is an example by definition.
            claim.kind, claim.source_ids, claim.quotes = ClaimKind.EXAMPLE, [], []
            if notes is not None:
                notes.append(f"claim about Al-Madina relabelled 'example': {claim.text!r}")
            continue
        if not claim.quotes:
            problems.append(f"documented claim has no verbatim quote: {claim.text!r}")
            continue
        cited = [source_ids[i] for i in claim.source_ids]
        problems += _check_quotes(claim, cited, notes)
    return problems


def salvage_scene(
    scene: Scene, source_ids: Mapping[str, SourceDoc], problems: list[str]
) -> tuple[Scene, list[str]]:
    """Keep a scene that is valid lesson JSON but still fails a check after every attempt.

    Nothing unverified is passed off as documented: a 'documented' claim keeps only the
    quotes found on its page; with none left it becomes an 'explanation' and is listed for
    the reviewer. Every other problem (Urdu share, narration or bullet length) is only a
    warning in the lesson checks, so it is listed for the reviewer as it is.
    Returns the scene and the notes for the reviewer.
    """
    notes: list[str] = []
    claims: list[Claim] = []
    for claim in scene.claims:
        known = [i for i in claim.source_ids if i in source_ids]
        kind, quotes = claim.kind, list(claim.quotes)
        if kind is ClaimKind.DOCUMENTED:
            cited = [source_ids[i] for i in known]
            good = [q for q in quotes if any(quote_in_source(q, doc) for doc in cited)]
            if known and good:
                if len(good) < len(quotes):
                    notes.append(
                        f"dropped quote(s) not found on the page: "
                        f"{[q for q in quotes if q not in good]} (claim {claim.text!r})"
                    )
                quotes = good
            else:
                kind, known, quotes = ClaimKind.EXPLANATION, [], []
                notes.append(
                    f"UNVERIFIED claim: no quote could be matched to the official page, so it "
                    f"was relabelled 'explanation'. Check it against the page or remove it "
                    f"from the narration: {claim.text!r}"
                )
        elif known != claim.source_ids:
            notes.append(f"dropped unknown source id(s) from claim {claim.text!r}")
        claims.append(
            Claim.model_validate(
                {"text": claim.text, "kind": kind, "source_ids": known, "quotes": quotes}
            )
        )
    if not claims and scene.visual.template not in _NO_CLAIM_TEMPLATES:
        # The committed-lesson checks need a claim on every content scene; never invent a
        # documented one, only mark the scene for the reviewer.
        example = scene.visual.template == "business_example"
        claims.append(
            Claim(
                text="CHECK: the generator wrote no claim for this scene; review its narration.",
                kind=ClaimKind.EXAMPLE if example else ClaimKind.EXPLANATION,
            )
        )
        notes.append(
            "UNVERIFIED scene: no claims were written, so a placeholder "
            f"'{claims[0].kind.value}' claim was added. Check the narration against the pages."
        )
    notes += [
        p
        for p in problems
        if not p.startswith(
            (
                "quote not found",
                "documented claim has no",
                "claim cites unknown",
                "the scene has no claims",
            )
        )
    ]
    return scene.model_copy(update={"claims": claims}), notes


def _bt_plain(t: BilingualText) -> str:
    return f"{t.ur} ({t.en})"


def outro_problems(scene: Scene, brief: LessonBrief) -> list[str]:
    """The outro must name the real next lesson (models invent one from the topic)."""
    if scene.visual.template != "outro" or brief.next_lesson is None:
        return []
    title = brief.next_lesson[1]
    spoken = normalize_urdu(scene.narration.text).casefold()
    names = [normalize_urdu(title.ur).casefold(), (title.en or "").casefold()]
    if any(n and n in spoken for n in names):
        return []
    return [
        f"the outro must name the next lesson by its title {title.ur!r} ({title.en}); "
        "do not describe a different next lesson"
    ]


# --------------------------------------------------------------------------- examples
@cache
def _reference_scenes() -> dict[str, dict[str, Any]]:
    data = json.loads(REFERENCE_LESSON.read_text(encoding="utf-8"))
    out: dict[str, dict[str, Any]] = {}
    for s in data["scenes"]:
        template = s["visual"]["template"]
        if template in out:
            continue
        claims = [
            {**c, "source_ids": ["src1"]} if c.get("source_ids") else c for c in s.get("claims", [])
        ]
        if template == "quiz":
            question = data["quiz"][s["visual"]["question_index"]]
            out[template] = {"narration": s["narration"], "question": question, "claims": claims}
        else:
            out[template] = {"narration": s["narration"], "visual": s["visual"], "claims": claims}
    return out


_HYPHENS = str.maketrans({"\u2010": "-", "\u2011": "-", "\u2012": "-"})


def _parse_json(text: str) -> Any:
    # Non-breaking and other dash look-alikes become a plain hyphen ("Al-Madina").
    text = normalize_urdu(text.strip()).translate(_HYPHENS)
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(text)


# --------------------------------------------------------------------------- id tidying
# Ids are bookkeeping, not content: fixing their spelling in code is safer than spending a
# repair (and the free plan's allowance) on it.
_SOURCE_ID_RE = re.compile(r"\bsrc\s*[-_ ]?\s*(\d+)", re.IGNORECASE)
_NOT_ID_CHARS = re.compile(r"[^a-z0-9_\-]+")


def _source_id(raw: Any, known: Mapping[str, SourceDoc]) -> Any:
    """`src4#2` (a section ref), `[src4]`, `SRC4` or the page URL -> `src4`, when unambiguous."""
    if not isinstance(raw, str):
        return raw
    text = raw.strip()
    if text in known:
        return text
    low = text.lower()
    for sid, doc in known.items():
        if doc.url.rstrip("/").lower() in low:
            return sid
    m = _SOURCE_ID_RE.search(low)
    if m and f"src{int(m[1])}" in known:
        return f"src{int(m[1])}"
    return raw  # left as written: the checks name it and list the valid ids


def _slug(raw: Any) -> Any:
    """`Sales Order` -> `sales_order`: a valid id, and the same for a node and its edges."""
    if not isinstance(raw, str):
        return raw
    slug = _NOT_ID_CHARS.sub("_", raw.strip().lower()).strip("_-")[:64]
    return slug or raw


def tidy_ids(data: Any, known: Mapping[str, SourceDoc]) -> Any:
    """Fix the spelling of ids in a scene the model wrote, before it is validated."""
    if not isinstance(data, dict):
        return data
    for claim in data.get("claims") or []:
        if not isinstance(claim, dict):
            continue
        ids = claim.get("source_ids")
        if isinstance(ids, str):
            ids = [ids]
        if isinstance(ids, list):
            tidy: list[Any] = []
            for raw in ids:
                sid = _source_id(raw, known)
                if sid not in tidy:
                    tidy.append(sid)
            claim["source_ids"] = tidy
        if claim.get("kind") == ClaimKind.DOCUMENTED.value and not claim.get("source_ids"):
            # Cite every page; the quote check then finds (or fails to find) the passage.
            claim["source_ids"] = list(known)
        quotes = claim.get("quotes")
        if isinstance(quotes, list):
            # A quote too long or too short for the schema would fail the whole scene;
            # without it the claim fails the quote check instead, which can be repaired.
            claim["quotes"] = [
                q
                for q in quotes
                if not isinstance(q, str) or 3 <= len(q.strip()) <= MAX_QUOTE_CHARS
            ]
    visual = data.get("visual")
    if isinstance(visual, dict):
        _drop_unknown_icons(visual)
    if isinstance(visual, dict):
        for key in ("steps", "nodes"):
            for item in visual.get(key) or []:
                if isinstance(item, dict) and "id" in item:
                    item["id"] = _slug(item["id"])
        for key in ("steps", "nodes"):
            _dedupe_ids(visual.get(key))
        for edge in visual.get("edges") or []:
            if isinstance(edge, dict):
                for end in ("source", "target"):
                    if end in edge:
                        edge[end] = _slug(edge[end])
        nodes = visual.get("nodes")
        edges = visual.get("edges")
        if isinstance(nodes, list) and isinstance(edges, list):
            # An arrow to a box that does not exist cannot be drawn: leave it out.
            node_ids = {n.get("id") for n in nodes if isinstance(n, dict)}
            visual["edges"] = [
                e
                for e in edges
                if not isinstance(e, dict)
                or (e.get("source") in node_ids and e.get("target") in node_ids)
            ][:20]
    return data


_ICONS = {i.value for i in IconName}


def _drop_unknown_icons(node: Any) -> None:
    """Icons are optional decoration: one the video engine does not ship is removed."""
    if isinstance(node, dict):
        icon = node.get("icon")
        if isinstance(icon, str):
            fixed = _slug(icon)
            if fixed in _ICONS:
                node["icon"] = fixed
            else:
                node.pop("icon")
        for value in node.values():
            _drop_unknown_icons(value)
    elif isinstance(node, list):
        for value in node:
            _drop_unknown_icons(value)


def _dedupe_ids(items: Any) -> None:
    """Repeated step or node ids get a numeric suffix (`order`, `order_2`)."""
    if not isinstance(items, list):
        return
    seen: set[Any] = set()
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            continue
        base, n = item["id"], 2
        while item["id"] in seen:
            item["id"] = f"{base[:60]}_{n}"
            n += 1
        seen.add(item["id"])


# --------------------------------------------------------------------------- checkpoint
CHECKPOINT_VERSION = 1


def checkpoint_mismatch(data: dict[str, Any], brief: LessonBrief) -> str | None:
    """Why a saved checkpoint cannot be resumed for this brief, or None if it can."""
    if data.get("version") != CHECKPOINT_VERSION:
        return "it was written by another version of the generator"
    if data.get("lesson_id") != brief.lesson_id:
        return f"it is for {data.get('lesson_id')}, not {brief.lesson_id}"
    if data.get("duration_target_s") != brief.duration_target_s:
        return "the target duration changed"
    if data.get("sources") != {doc.url: doc.sha256 for _, doc in brief.sources}:
        return "the official pages changed since it was made"
    if "plan" not in data:
        return "it has no plan"
    try:
        LessonPlan.model_validate(data["plan"])
    except ValidationError:
        return "its plan no longer validates"
    return None


# --------------------------------------------------------------------------- generator
class LessonGenerator:
    """Plan, then one request per scene. Every exchange can be recorded (`record`), and
    progress is handed to `save` after the plan and after each finished scene, so a run
    that fails part-way can be resumed: finished scenes are reused, failed ones redone."""

    def __init__(
        self,
        llm: GroqJSON,
        *,
        log: Callable[[str], None] = lambda _m: None,
        record: Callable[[dict[str, Any]], None] = lambda _e: None,
        save: Callable[[dict[str, Any]], None] = lambda _c: None,
    ) -> None:
        self.llm = llm
        self.log = log
        self.record = record
        self.save = save
        self.repairs = 0
        self.notes: list[str] = []  # for the human reviewer
        self.questions: dict[str, QuizQuestion] = {}  # quiz scene id -> its question

    # ---- one request with up to MAX_REPAIRS follow-ups
    def _with_repairs(
        self,
        label: str,
        prompt: str,
        *,
        schema: dict[str, Any],
        name: str,
        max_output: int,
        check: Callable[[str], tuple[T | None, list[str]]],
        repair: Callable[[list[str], str], str],
        effort: str | None = None,
        max_repairs: int = MAX_REPAIRS,
    ) -> tuple[T | None, list[str]]:
        problems: list[str] = []
        value: T | None = None
        # The last answer that parsed: a later attempt that is not even JSON must not
        # throw it away, because a usable answer can still be salvaged by the caller.
        best: tuple[T, list[str]] | None = None
        current = prompt
        for attempt in range(max_repairs + 1):
            if attempt:
                self.repairs += 1
                self.log(f"{label}: repair {attempt}: {'; '.join(problems)[:600]}")
            # Repairs carry the previous output, so give them what room is left, and ask for
            # less reasoning: the problems to fix are spelled out.
            budget = min(max_output, self.llm.tpm_limit - estimate_tokens(current) - 200)
            if budget < MIN_REPAIR_OUTPUT:
                if best is not None:
                    return best
                return value, problems or ["the request is too large for the free plan"]
            try:
                text = self.llm.complete(
                    current,
                    schema=schema,
                    name=name,
                    max_completion_tokens=budget,
                    reasoning_effort=effort,
                )
            except OutputError as exc:
                value, problems, text = None, [str(exc)], ""
            else:
                value, problems = check(text)
            self.record(
                {
                    "label": label,
                    "attempt": attempt,
                    "effort": effort or self.llm.reasoning_effort,
                    "prompt": current,
                    "response": text,
                    "problems": problems,
                }
            )
            if value is not None and not problems:
                return value, []
            if value is not None:
                best = (value, problems)
            current = prompt + "\n\n" + repair(problems, text)
            room = self.llm.tpm_limit - estimate_tokens(current) - 200
            if room < min(max_output, FRESH_OUTPUT_ROOM):
                # Echoing the previous output would leave too little room to answer.
                current = prompt + "\n\n" + repair(problems, "")
            effort = "low"
        if value is None and best is not None:
            return best
        return value, problems

    # ---- plan
    def make_plan(self, brief: LessonBrief) -> tuple[LessonPlan | None, list[str]]:
        prompt = plan_prompt(
            brief, sources_for_plan(brief.sources, PLAN_SOURCE_BUDGET), reference_outline()
        )

        def check(text: str) -> tuple[LessonPlan | None, list[str]]:
            try:
                plan = LessonPlan.model_validate(_parse_json(text))
            except json.JSONDecodeError as exc:
                return None, [f"the output is not valid JSON: {exc}"]
            except ValidationError as exc:
                return None, _validation_messages(exc)
            normalize_plan(plan, brief.duration_target_s)
            return plan, plan_problems(plan, brief)

        return self._with_repairs(
            "plan",
            prompt,
            schema=LessonPlan.model_json_schema(),
            name="lesson_plan",
            max_output=PLAN_MAX_OUTPUT,
            check=check,
            repair=plan_repair_prompt,
            effort=PLAN_EFFORT,
        )

    # ---- one scene
    def make_scene(
        self,
        ctx: SceneContext,
        planned: PlannedScene,
        fix: Callable[[Scene], Scene],
        source_ids: Mapping[str, SourceDoc],
    ) -> tuple[Scene | None, list[str]]:
        model = scene_output_model(planned.template)
        asked: dict[int, QuizQuestion] = {}  # id(scene) -> the question it was parsed with

        def check(text: str) -> tuple[Scene | None, list[str]]:
            question: QuizQuestion | None = None
            try:
                out = model.model_validate(tidy_ids(_parse_json(text), source_ids))
                if isinstance(out, QuizSceneOut):
                    # The visual is replaced by the fixer; keep the question for lesson.quiz.
                    question = out.question
                    visual: Any = QuizVisual(question_index=0)
                else:
                    visual = out.visual  # type: ignore[attr-defined]
                scene = fix(
                    Scene(
                        scene_id=planned.scene_id,
                        chapter_title=planned.chapter_title,
                        narration=out.narration,  # type: ignore[attr-defined]
                        visual=visual,
                        claims=out.claims,  # type: ignore[attr-defined]
                        min_duration_s=min(float(planned.seconds), MAX_MIN_DURATION_S),
                    )
                )
            except json.JSONDecodeError as exc:
                return None, [f"the output is not valid JSON: {exc}"]
            except ValidationError as exc:
                return None, _validation_messages(exc)
            if question is not None:
                asked[id(scene)] = question
            notes: list[str] = []
            problems = scene_problems(scene, source_ids, notes=notes)
            problems += outro_problems(scene, ctx.brief)
            if not problems:
                self.notes += [f"scene {planned.scene_id}: {n}" for n in notes]
            return scene, problems

        def keep(scene: Scene) -> Scene:
            if id(scene) in asked:
                self.questions[planned.scene_id] = asked[id(scene)]
            return scene

        schema = model.model_json_schema()
        scene, problems = self._with_repairs(
            planned.scene_id,
            scene_prompt(ctx),
            schema=schema,
            name=f"scene_{planned.template}",
            max_output=SCENE_MAX_OUTPUT,
            check=check,
            repair=scene_repair_prompt,
        )
        if scene is not None and not problems:
            return keep(scene), []
        # Repairs tend to repeat a mistake. Start over at full effort, warned about it.
        self.log(f"{planned.scene_id}: repairs did not fix it; one fresh attempt")
        self.repairs += 1
        fresh, fresh_problems = self._with_repairs(
            f"{planned.scene_id} (fresh)",
            scene_prompt(ctx) + "\n\n" + scene_retry_note(problems),
            schema=schema,
            name=f"scene_{planned.template}",
            max_output=SCENE_MAX_OUTPUT,
            check=check,
            repair=scene_repair_prompt,
            max_repairs=1,
        )
        if fresh is not None and not fresh_problems:
            return keep(fresh), []
        # Last resort: a scene that has the right shape is kept, and what is still wrong
        # goes to the human reviewer, rather than failing the whole lesson over it.
        usable, left = (fresh, fresh_problems) if fresh is not None else (scene, problems)
        if usable is None:
            return None, fresh_problems or problems
        salvaged, notes = salvage_scene(usable, source_ids, left)
        self.log(f"{planned.scene_id}: kept for the reviewer to check: {'; '.join(notes)[:600]}")
        self.notes += [f"scene {planned.scene_id}: CHECK: {n}" for n in notes]
        keep(usable)  # its quiz question, if any
        return salvaged, []

    # ---- whole lesson
    def generate(
        self, brief: LessonBrief, *, resume: dict[str, Any] | None = None
    ) -> GenerationResult:
        self.repairs = 0
        self.notes = []
        self.questions = {}
        source_ids = {sid: doc for sid, doc in brief.sources}

        done: dict[str, dict[str, Any]] = {}  # scene id -> finished scene from a checkpoint
        plan: LessonPlan | None = None
        if resume is not None:
            reason = checkpoint_mismatch(resume, brief)
            if reason:
                self.log(f"resume: not used ({reason}); starting from scratch")
            else:
                plan = LessonPlan.model_validate(resume["plan"])
                done = dict(resume.get("scenes", {}))
                self.log(f"resume: reusing the plan and {len(done)} finished scene(s)")
        if plan is None:
            self.log("plan: requesting the lesson outline")
            plan, problems = self.make_plan(brief)
            if plan is None or problems:
                return self._result(None, [f"plan: {p}" for p in problems])
        self.log(f"plan: {len(plan.scenes)} scenes")
        checkpoint: dict[str, Any] = {
            "version": CHECKPOINT_VERSION,
            "lesson_id": brief.lesson_id,
            "duration_target_s": brief.duration_target_s,
            "sources": {doc.url: doc.sha256 for _, doc in brief.sources},
            "plan": plan.model_dump(mode="json"),
            # Earlier finished scenes stay saved even if this run stops before reaching them.
            "scenes": dict(done),
        }
        self.save(checkpoint)
        failed: dict[str, list[str]] = {}
        in_a_row = 0
        stopped = ""

        outline = [f"{s.scene_id} [{s.template}] {s.brief}" for s in plan.scenes]
        examples = _reference_scenes()
        objectives = [o.en or o.ur for o in plan.learning_objectives]
        terms = [g.term for g in plan.glossary]
        scenes: list[Scene] = []
        chapter_no = 0
        quiz_no = -1
        for i, planned in enumerate(plan.scenes):
            extras: list[str] = []
            if planned.template == "chapter":
                chapter_no += 1
            if planned.template == "quiz":
                quiz_no += 1
                asked = [q.question.en or q.question.ur for q in self.questions.values()]
                if asked:
                    extras.append(
                        "QUESTIONS ALREADY ASKED (ask something else): " + "; ".join(asked)
                    )
            if planned.template == "outro":
                extras.append(
                    f"NEXT LESSON: {brief.next_lesson[0]} {_bt_plain(brief.next_lesson[1])}. "
                    f"The narration names it with its Urdu title exactly as written here "
                    f"({brief.next_lesson[1].ur}) and says nothing else about its content."
                    if brief.next_lesson
                    else "NEXT LESSON: none (this is the last lesson)"
                )
            ctx = SceneContext(
                brief=brief,
                objectives=objectives,
                glossary_terms=terms,
                outline=outline,
                index=i,
                scene_id=planned.scene_id,
                template=planned.template,
                scene_brief=planned.brief,
                seconds=planned.seconds,
                previous_narration=scenes[-1].narration.text if scenes else None,
                example=examples.get(planned.template),
                # Quiz scenes always see the source: their answer must come from it.
                sources_text=sources_for_scene(brief.sources, planned.sections, SCENE_SOURCE_BUDGET)
                if planned.sections or planned.template == "quiz"
                else "",
                extras=extras,
            )
            fix = _fixer(planned, chapter_no, quiz_no, brief)
            label = f"scene {i + 1}/{len(plan.scenes)}: {planned.scene_id} [{planned.template}]"
            reused = self._reuse(done.get(planned.scene_id), planned, fix)
            if reused is not None:
                self.log(f"{label}: reused from the previous run")
                scene = reused
            else:
                self.log(label)
                made, problems = self.make_scene(ctx, planned, fix, source_ids)
                if made is None or problems:
                    # Keep going: one run then shows every problem, and the finished
                    # scenes are kept for the next run.
                    failed[planned.scene_id] = problems or ["no usable output"]
                    self.log(f"{planned.scene_id}: FAILED: {'; '.join(failed[planned.scene_id])}")
                    in_a_row += 1
                    if in_a_row >= MAX_FAILED_IN_A_ROW:
                        stopped = (
                            f"stopped after {in_a_row} scenes in a row failed; the problem is "
                            "probably not specific to one scene (see transcript.jsonl)"
                        )
                        self.log(stopped)
                        break
                    continue
                scene = made
            in_a_row = 0
            scenes.append(scene)
            checkpoint["scenes"][planned.scene_id] = {
                "scene": scene.model_dump(mode="json", exclude_none=True),
                "question": self.questions[planned.scene_id].model_dump(mode="json")
                if planned.scene_id in self.questions
                else None,
                "notes": [n for n in self.notes if n.startswith(f"scene {planned.scene_id}:")],
            }
            self.save(checkpoint)

        if failed:
            problems = [f"scene {sid}: {p}" for sid, ps in failed.items() for p in ps]
            if stopped:
                problems.append(stopped)
            problems.append(
                f"{len(scenes)} of {len(plan.scenes)} scenes are done and saved in the "
                "checkpoint; resuming writes only the others"
            )
            return self._result(None, problems)
        return self._assemble(brief, plan, scenes)

    def _reuse(
        self, saved: dict[str, Any] | None, planned: PlannedScene, fix: Callable[[Scene], Scene]
    ) -> Scene | None:
        """A finished scene from a checkpoint, if it still fits this plan slot."""
        if not saved:
            return None
        try:
            scene = fix(Scene.model_validate(saved["scene"]))
            question = (
                QuizQuestion.model_validate(saved["question"]) if saved.get("question") else None
            )
        except (KeyError, ValidationError):
            return None
        if scene.visual.template != planned.template or (
            planned.template == "quiz" and question is None
        ):
            return None
        if question is not None:
            self.questions[planned.scene_id] = question
        self.notes += [str(n) for n in saved.get("notes", [])]
        return scene

    def _assemble(
        self, brief: LessonBrief, plan: LessonPlan, scenes: list[Scene]
    ) -> GenerationResult:
        narration = " ".join(s.narration.text for s in scenes)
        glossary = [g for g in plan.glossary if mentions_term(narration, g.term)]
        warnings = list(self.notes) + [
            f"glossary term {g.term!r} was never spoken, so it was dropped"
            for g in plan.glossary
            if g not in glossary
        ]
        try:
            lesson = Lesson.model_validate(
                {
                    "lesson_id": brief.lesson_id,
                    "title": brief.title,
                    "difficulty": plan.difficulty,
                    "duration_target_s": brief.duration_target_s,
                    "summary": plan.summary,
                    "learning_objectives": plan.learning_objectives,
                    "sources": [
                        {
                            "id": sid,
                            "url": doc.url,
                            "title": f"ERPNext Documentation: {doc.title}",
                            "retrieved_on": brief.today,
                            "updated": doc.updated,
                            "sha256": doc.sha256,
                        }
                        for sid, doc in brief.sources
                    ],
                    "glossary": glossary,
                    "scenes": scenes,
                    "quiz": [
                        self.questions[s.scene_id] for s in scenes if s.visual.template == "quiz"
                    ],
                    "youtube": _youtube(plan, brief),
                }
            )
        except ValidationError as exc:
            return self._result(None, _validation_messages(exc, "lesson"))
        issues = check_lesson(lesson)
        errors = [str(i) for i in issues if i.severity is Severity.ERROR]
        warnings += [str(i) for i in issues if i.severity is Severity.WARNING]
        return self._result(lesson, errors, warnings)

    def _result(
        self, lesson: Lesson | None, problems: list[str], warnings: list[str] | None = None
    ) -> GenerationResult:
        return GenerationResult(
            lesson=lesson,
            usage=self.llm.usage,
            model=self.llm.model,
            problems=problems,
            warnings=warnings or [],
            repairs=self.repairs,
        )


def _fixer(
    planned: PlannedScene, chapter_no: int, quiz_no: int, brief: LessonBrief
) -> Callable[[Scene], Scene]:
    """Visual fields decided by code, not by the model."""

    def fix(scene: Scene) -> Scene:
        v = scene.visual
        if planned.template == "chapter" and planned.chapter_title is not None:
            v = ChapterVisual(chapter_number=chapter_no, title=planned.chapter_title)
        elif planned.template == "quiz":
            v = QuizVisual(question_index=quiz_no, reveal_answer=True)
        elif isinstance(v, OutroVisual):
            nid, ntitle = brief.next_lesson if brief.next_lesson else (None, None)
            v = OutroVisual(
                call_to_action=v.call_to_action, next_lesson_id=nid, next_lesson_title=ntitle
            )
        return scene.model_copy(update={"visual": v})

    return fix


def write_lesson(lesson: Lesson, content_dir: Path) -> Path:
    path = content_dir / "lessons" / lesson.lesson_id / "lesson.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    data = lesson.model_dump(mode="json", exclude_none=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return path
