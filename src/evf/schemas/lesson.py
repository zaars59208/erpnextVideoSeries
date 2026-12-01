"""Lesson schema - the single contract between script generation, review,
audio, subtitles and the Remotion video engine.

Design rules
------------
* A lesson file is *authored content* (by a human or the LLM, then reviewed).
  Anything measured or derived (audio durations, frame timings, subtitle cues)
  lives in separate build artefacts, so regenerating audio never rewrites the
  reviewed script.
* Every visual is a discriminated union on ``template``; the video engine has
  exactly one React component per template.
* Facts and examples are separated: each scene lists ``claims`` and every
  ``documented`` claim must cite a source from the lesson's ``sources``.
* JSON Schema exported from these models is the source for the TypeScript
  types in ``video/src/generated`` (see ``evf schema export``).
"""

from __future__ import annotations

import datetime as dt
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, field_validator, model_validator

from evf.schemas.common import (
    LESSON_ID_RE,
    BilingualText,
    EnglishText,
    Identifier,
    NonEmptyStr,
    OfficialUrl,
    SeasonEpisode,
    StrictModel,
    UrduText,
)

SCHEMA_VERSION: Literal["1.0"] = "1.0"
DEFAULT_BUSINESS = "Al-Madina Auto Parts"

LessonId = Annotated[str, StringConstraints(pattern=LESSON_ID_RE.pattern)]


# --------------------------------------------------------------------------
# Enums
# --------------------------------------------------------------------------
class Difficulty(StrEnum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class Transition(StrEnum):
    NONE = "none"
    FADE = "fade"
    SLIDE_LEFT = "slide_left"
    SLIDE_UP = "slide_up"
    SCALE = "scale"
    WIPE = "wipe"


class ClaimKind(StrEnum):
    DOCUMENTED = "documented"  # stated by official ERPNext docs -> needs source_ids
    EXAMPLE = "example"  # our Al-Madina Auto Parts illustration
    EXPLANATION = "explanation"  # general teaching / analogy, not an ERPNext fact


class IconName(StrEnum):
    """Icon vocabulary the video engine ships. Keep in sync with video/src/icons."""

    ITEM = "item"
    STOCK = "stock"
    WAREHOUSE = "warehouse"
    CUSTOMER = "customer"
    SUPPLIER = "supplier"
    INVOICE = "invoice"
    ORDER = "order"
    PAYMENT = "payment"
    ACCOUNTING = "accounting"
    REPORT = "report"
    CHART = "chart"
    USER = "user"
    SETTINGS = "settings"
    AUTOMATION = "automation"
    MANUFACTURING = "manufacturing"
    HR = "hr"
    CHECK = "check"
    WARNING = "warning"
    LIGHTBULB = "lightbulb"
    DATABASE = "database"
    CLOUD = "cloud"
    SHOP = "shop"
    TRUCK = "truck"


# --------------------------------------------------------------------------
# Visuals (one per Remotion scene component)
# --------------------------------------------------------------------------
class BulletItem(StrictModel):
    text: BilingualText
    icon: IconName | None = None


class IntroVisual(StrictModel):
    template: Literal["intro"] = "intro"
    headline: BilingualText
    subheadline: BilingualText | None = None


class ChapterVisual(StrictModel):
    template: Literal["chapter"] = "chapter"
    chapter_number: int = Field(ge=1, le=20)
    title: BilingualText


class TitleVisual(StrictModel):
    template: Literal["title"] = "title"
    title: BilingualText
    subtitle: BilingualText | None = None


class BulletListVisual(StrictModel):
    template: Literal["bullet_list"] = "bullet_list"
    heading: BilingualText
    bullets: list[BulletItem] = Field(min_length=1, max_length=6)


class ComparisonColumn(StrictModel):
    title: BilingualText
    points: list[BilingualText] = Field(min_length=1, max_length=5)
    tone: Literal["negative", "neutral", "positive"] = "neutral"


class ComparisonVisual(StrictModel):
    template: Literal["comparison"] = "comparison"
    heading: BilingualText
    left: ComparisonColumn
    right: ComparisonColumn


class WorkflowStep(StrictModel):
    id: Identifier
    label: BilingualText
    icon: IconName | None = None
    doctype: EnglishText | None = Field(
        None, description="Official ERPNext DocType name, e.g. 'Sales Order'."
    )


class WorkflowVisual(StrictModel):
    template: Literal["workflow"] = "workflow"
    heading: BilingualText
    steps: list[WorkflowStep] = Field(min_length=2, max_length=8)

    @model_validator(mode="after")
    def _unique_steps(self) -> WorkflowVisual:
        ids = [s.id for s in self.steps]
        if len(ids) != len(set(ids)):
            raise ValueError("workflow step ids must be unique")
        return self


class DiagramNode(StrictModel):
    id: Identifier
    label: BilingualText
    icon: IconName | None = None


class DiagramEdge(StrictModel):
    source: Identifier
    target: Identifier
    label: BilingualText | None = None


class DiagramVisual(StrictModel):
    template: Literal["diagram"] = "diagram"
    heading: BilingualText
    layout: Literal["hub", "hierarchy", "grid"] = "hub"
    nodes: list[DiagramNode] = Field(min_length=2, max_length=10)
    edges: list[DiagramEdge] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def _edges_reference_nodes(self) -> DiagramVisual:
        ids = {n.id for n in self.nodes}
        if len(ids) != len(self.nodes):
            raise ValueError("diagram node ids must be unique")
        for e in self.edges:
            if e.source not in ids or e.target not in ids:
                raise ValueError(f"edge {e.source}->{e.target} references an unknown node")
        return self


class DataPoint(StrictModel):
    label: BilingualText
    value: NonEmptyStr


class BusinessExampleVisual(StrictModel):
    template: Literal["business_example"] = "business_example"
    heading: BilingualText
    business: NonEmptyStr = DEFAULT_BUSINESS
    scenario: UrduText
    data_points: list[DataPoint] = Field(default_factory=list, max_length=6)


class Metric(StrictModel):
    label: BilingualText
    value: float
    prefix: str = ""
    suffix: str = ""
    decimals: int = Field(0, ge=0, le=2)


class ChartSeriesPoint(StrictModel):
    label: NonEmptyStr
    value: float = Field(ge=0)


class Chart(StrictModel):
    kind: Literal["bar", "line", "donut"]
    title: BilingualText | None = None
    points: list[ChartSeriesPoint] = Field(min_length=2, max_length=12)


class DashboardVisual(StrictModel):
    template: Literal["dashboard"] = "dashboard"
    heading: BilingualText
    metrics: list[Metric] = Field(default_factory=list, max_length=4)
    chart: Chart | None = None


class NormalizedRect(StrictModel):
    """Rectangle in 0..1 coordinates of the recorded frame."""

    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)
    w: float = Field(gt=0, le=1)
    h: float = Field(gt=0, le=1)


class Highlight(StrictModel):
    at_s: float = Field(ge=0)
    duration_s: float = Field(2.0, gt=0)
    rect: NormalizedRect
    label: BilingualText | None = None
    zoom: float = Field(1.0, ge=1.0, le=3.0)


class ScreenRecordingVisual(StrictModel):
    template: Literal["screen_recording"] = "screen_recording"
    heading: BilingualText | None = None
    recording_id: Identifier = Field(description="Demo script id under demos/ (Phase 8).")
    highlights: list[Highlight] = Field(default_factory=list)


class CodeVisual(StrictModel):
    template: Literal["code_explanation"] = "code_explanation"
    heading: BilingualText
    language: Literal["python", "javascript", "json", "bash", "sql", "jinja"]
    code: NonEmptyStr
    highlight_lines: list[int] = Field(default_factory=list)


class QuizVisual(StrictModel):
    template: Literal["quiz"] = "quiz"
    question_index: int = Field(ge=0, description="Index into lesson.quiz")
    reveal_answer: bool = True


class SummaryVisual(StrictModel):
    template: Literal["summary"] = "summary"
    heading: BilingualText
    points: list[BilingualText] = Field(min_length=1, max_length=6)


class OutroVisual(StrictModel):
    template: Literal["outro"] = "outro"
    call_to_action: BilingualText
    next_lesson_id: LessonId | None = None
    next_lesson_title: BilingualText | None = None


Visual = Annotated[
    IntroVisual
    | ChapterVisual
    | TitleVisual
    | BulletListVisual
    | ComparisonVisual
    | WorkflowVisual
    | DiagramVisual
    | BusinessExampleVisual
    | DashboardVisual
    | ScreenRecordingVisual
    | CodeVisual
    | QuizVisual
    | SummaryVisual
    | OutroVisual,
    Field(discriminator="template"),
]


# --------------------------------------------------------------------------
# Narration, claims, scenes
# --------------------------------------------------------------------------
class Pronunciation(StrictModel):
    """How TTS should say an English term, e.g. 'ERPNext' -> 'E R P Next'."""

    term: EnglishText
    say_as: NonEmptyStr


class Narration(StrictModel):
    text: UrduText = Field(description="Spoken Urdu. Keep official English terms in Latin script.")
    pronunciations: list[Pronunciation] = Field(default_factory=list)
    pause_after_s: float = Field(0.4, ge=0, le=3)


MAX_QUOTE_CHARS = 300


class Claim(StrictModel):
    text: NonEmptyStr
    kind: ClaimKind
    source_ids: list[Identifier] = Field(default_factory=list)
    quotes: list[Annotated[str, StringConstraints(min_length=3, max_length=MAX_QUOTE_CHARS)]] = (
        Field(
            default_factory=list,
            description=(
                "Short verbatim extracts from the cited source(s) that support a 'documented' "
                "claim. Checked word for word against the fetched official page."
            ),
        )
    )

    @model_validator(mode="after")
    def _documented_needs_source(self) -> Claim:
        if self.kind is ClaimKind.DOCUMENTED and not self.source_ids:
            raise ValueError("a 'documented' claim must cite at least one source id")
        return self


class Scene(StrictModel):
    scene_id: Identifier
    chapter_title: BilingualText | None = Field(
        None, description="Set on the first scene of a YouTube chapter."
    )
    narration: Narration
    visual: Visual
    claims: list[Claim] = Field(default_factory=list)
    min_duration_s: float = Field(4.0, ge=1, le=120)
    transition_in: Transition = Transition.FADE


# --------------------------------------------------------------------------
# Lesson-level blocks
# --------------------------------------------------------------------------
class SourceReference(StrictModel):
    id: Identifier
    url: OfficialUrl
    title: NonEmptyStr
    retrieved_on: dt.date
    updated: dt.date | None = Field(None, description="The page's own 'updated' date, if given.")
    sha256: str | None = Field(
        None, pattern=r"^[0-9a-f]{64}$", description="Hash of the fetched page text."
    )


class GlossaryTerm(StrictModel):
    term: EnglishText
    explanation_ur: UrduText


class QuizQuestion(StrictModel):
    question: BilingualText
    options: list[BilingualText] = Field(min_length=2, max_length=4)
    correct_index: int = Field(ge=0)
    explanation: UrduText

    @model_validator(mode="after")
    def _index_in_range(self) -> QuizQuestion:
        if self.correct_index >= len(self.options):
            raise ValueError("correct_index is out of range for options")
        return self


def _youtube_tags_length(tags: list[str]) -> int:
    # YouTube counts a tag containing spaces as if it were wrapped in quotes,
    # plus one separator character between tags.
    total = sum(len(t) + (2 if " " in t else 0) for t in tags)
    return total + max(len(tags) - 1, 0)


class YouTubeMetadata(StrictModel):
    title: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    description: Annotated[str, StringConstraints(min_length=1, max_length=5000)]
    tags: list[NonEmptyStr] = Field(default_factory=list)
    category_id: str = "27"  # Education
    default_language: str = "ur"
    # Generation may only ever produce private/unlisted. Making a video public
    # is a separate, human-approved step (publish-youtube workflow).
    privacy_status: Literal["private", "unlisted"] = "private"

    @field_validator("title", "description")
    @classmethod
    def _no_angle_brackets(cls, v: str) -> str:
        if "<" in v or ">" in v:
            raise ValueError("YouTube rejects '<' and '>' in titles and descriptions")
        return v

    @field_validator("tags")
    @classmethod
    def _tags_budget(cls, v: list[str]) -> list[str]:
        if _youtube_tags_length(v) > 500:
            raise ValueError("tags exceed YouTube's 500 character budget")
        return v


class Lesson(StrictModel):
    schema_version: Literal["1.0"] = SCHEMA_VERSION
    lesson_id: LessonId
    title: BilingualText
    language: Literal["ur"] = "ur"
    difficulty: Difficulty = Difficulty.BEGINNER
    duration_target_s: int = Field(ge=60, le=1800)
    summary: UrduText
    business_context: NonEmptyStr = DEFAULT_BUSINESS
    learning_objectives: list[BilingualText] = Field(min_length=1, max_length=8)
    prerequisites: list[LessonId] = Field(default_factory=list)
    sources: list[SourceReference] = Field(min_length=1)
    glossary: list[GlossaryTerm] = Field(default_factory=list)
    scenes: list[Scene] = Field(min_length=3, max_length=80)
    quiz: list[QuizQuestion] = Field(default_factory=list, max_length=10)
    youtube: YouTubeMetadata

    @property
    def season_episode(self) -> SeasonEpisode:
        return SeasonEpisode.parse(self.lesson_id)

    @model_validator(mode="after")
    def _structural_integrity(self) -> Lesson:
        scene_ids = [s.scene_id for s in self.scenes]
        dupes = {i for i in scene_ids if scene_ids.count(i) > 1}
        if dupes:
            raise ValueError(f"duplicate scene_id(s): {sorted(dupes)}")

        if self.scenes[0].visual.template != "intro":
            raise ValueError("the first scene must use the 'intro' template")
        if self.scenes[-1].visual.template != "outro":
            raise ValueError("the last scene must use the 'outro' template")

        source_ids = [s.id for s in self.sources]
        if len(source_ids) != len(set(source_ids)):
            raise ValueError("source ids must be unique")
        known = set(source_ids)
        for scene in self.scenes:
            for claim in scene.claims:
                missing = set(claim.source_ids) - known
                if missing:
                    raise ValueError(
                        f"{scene.scene_id}: claim cites unknown source id(s) {sorted(missing)}"
                    )
            if isinstance(scene.visual, QuizVisual) and scene.visual.question_index >= len(
                self.quiz
            ):
                raise ValueError(f"{scene.scene_id}: quiz question_index out of range")

        if self.lesson_id in self.prerequisites:
            raise ValueError("a lesson cannot be its own prerequisite")
        return self
