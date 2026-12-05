"""Prompts for staged lesson generation on a small per-request token budget.

Groq's free plan allows about 8,000 tokens per minute, and one request (prompt plus
reserved output) may not exceed that. So a lesson is written in steps:

1. plan:   one request -> lesson outline (objectives, glossary, YouTube text, a
           one-line brief per scene with the source sections it draws on);
2. scenes: one request per scene -> narration, visual and claims for that scene only,
           with the same template's scene from the approved S02E01 as the example.

Every prompt is built to stay well inside the budget; `estimate_tokens` is used to trim
source text before a request is sent.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from evf.config import REPO_ROOT
from evf.schemas.common import BilingualText
from evf.schemas.lesson import MAX_QUOTE_CHARS
from evf.sources.fetch import SourceDoc
from evf.text.urdu import estimate_speech_seconds
from evf.validation import MAX_ONSCREEN_UR_CHARS

REFERENCE_LESSON = REPO_ROOT / "content" / "lessons" / "S02E01" / "lesson.json"

TRADEMARK_NOTICE = (
    "ERPNext and the ERPNext logo are trademarks of Frappe Technologies Pvt. Ltd. This course is "
    "produced independently by WebPenter and is not affiliated with or endorsed by Frappe."
)
FICTIONAL_NOTICE = "Al-Madina Auto Parts is a fictional business used for teaching examples."

WORDS_PER_MINUTE = 135

# Templates the generator may plan. screen_recording and code_explanation are added
# by later production phases; chapter, quiz and outro visuals are filled by code
# (a quiz scene writes its own question instead of a visual).
PLANNABLE_TEMPLATES = (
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
)


def estimate_tokens(text: str) -> int:
    """Conservative token estimate for mixed Urdu/English text.

    Measured on gpt-oss via Groq: compact Urdu lesson JSON is about 3.3 characters per
    token and the English-heavy plan prompt about 3.0, so 2.7 leaves a safety margin.
    """
    return int(len(text) / 2.7) + 1


# --------------------------------------------------------------------------- sources
@dataclass(frozen=True)
class Section:
    ref: str  # "src1#2"
    heading: str
    text: str


_HEADING = re.compile(r"^#{1,6}\s+(.*)$")


def split_sections(source_id: str, markdown: str) -> list[Section]:
    """Split a page at its Markdown headings, numbering sections with text from 0.

    A heading with no text of its own (directly followed by a subheading) is carried into
    the next heading, e.g. "Why ERPNext? / Open source".
    """
    sections: list[Section] = []
    heading = "(start of page)"
    carry = ""
    buf: list[str] = []

    def flush() -> None:
        body = "\n".join(buf).strip()
        if body:
            sections.append(Section(f"{source_id}#{len(sections)}", heading, body))

    for line in markdown.splitlines():
        m = _HEADING.match(line)
        if m:
            flush()
            title = m.group(1).strip()
            has_text = any(x.strip() for x in buf)
            carry = "" if has_text or heading == "(start of page)" else heading + " / "
            heading, buf = carry + title, []
        else:
            buf.append(line)
    flush()
    return sections


def _section_block(sec: Section, body: str) -> str:
    return f'<section ref="{sec.ref}" heading="{sec.heading}">\n{body}\n</section>'


def sources_for_plan(sources: list[tuple[str, SourceDoc]], budget_tokens: int) -> str:
    """All sections in full if they fit; otherwise a fair digest that covers every page.

    Every section keeps its heading (so the plan can cite it). The room left is given to
    each page's opening section first (the page's own overview), then shared by the rest.
    Scenes later receive the sections they cite in full.
    """
    per_page = [split_sections(sid, doc.markdown) for sid, doc in sources]
    sections = [s for page in per_page for s in page]
    full = "\n".join(_section_block(s, s.text) for s in sections)
    if estimate_tokens(full) <= budget_tokens:
        return full

    budget_chars = int(budget_tokens * 2.7)
    bodies = {s.ref: "" for s in sections}

    def size() -> int:
        return len("\n".join(_section_block(s, bodies[s.ref]) for s in sections))

    def clip(text: str, chars: int) -> str:
        if len(text) <= chars:
            return text
        cut = text[: max(chars - 6, 0)].rsplit(" ", 1)[0]  # room for " [...]"
        return cut + " [...]" if cut else ""

    room = budget_chars - size()
    openings = [page[0] for page in per_page if page]
    if room > 0 and openings:
        for s in openings:
            bodies[s.ref] = clip(s.text, min(600, room // len(openings)))
    room = budget_chars - size()
    rest = [s for s in sections if s not in openings]
    if room > 0 and rest:
        share = room // len(rest) - 8
        if share >= 40:
            for s in rest:
                bodies[s.ref] = clip(s.text, share)
    out = [_section_block(s, bodies[s.ref]) for s in sections]
    while out and len("\n".join(out)) > budget_chars:  # headings alone too long: rare
        out.pop()
    return "\n".join(out)


def sources_for_scene(
    sources: list[tuple[str, SourceDoc]], refs: list[str], budget_tokens: int
) -> str:
    """The sections a scene cites, in full where possible (quotes must be copied exactly)."""
    sections = [s for sid, doc in sources for s in split_sections(sid, doc.markdown)]
    wanted = [s for s in sections if s.ref in refs] or sections
    out: list[str] = []
    used = 0
    for s in wanted:
        block = _section_block(s, s.text)
        cost = estimate_tokens(block)
        if used + cost > budget_tokens:
            room = (budget_tokens - used) * 3 - 200
            if room > 300:
                out.append(_section_block(s, s.text[:room].rsplit(" ", 1)[0] + " [...]"))
            break
        out.append(block)
        used += cost
    return "\n".join(out)


# --------------------------------------------------------------------------- brief
@dataclass(frozen=True)
class LessonBrief:
    lesson_id: str
    title: BilingualText
    season_title: BilingualText
    season_description: str
    duration_target_s: int
    sources: list[tuple[str, SourceDoc]]  # (source id, fetched page)
    previous: list[tuple[str, BilingualText]]
    next_lesson: tuple[str, BilingualText] | None
    today: str


def _bt(t: BilingualText) -> str:
    return json.dumps(t.model_dump(), ensure_ascii=False)


# --------------------------------------------------------------------------- shared rules
COMMON_RULES = """\
You write an Urdu video course about ERPNext, "ERPNext اردو کورس", produced independently by
WebPenter, a Pakistani software company. Viewers: Pakistani business owners, accountants, shop and
warehouse staff, students. A human reviewer checks everything before it is recorded.

ACCURACY (most important)
- Every fact about ERPNext must come from the SOURCE sections given. Never add features, menu paths,
  field names, settings, numbers or versions the sources do not state. If they do not cover
  something, leave it out. Do not fill gaps from memory.
- Never call the course official, certified or endorsed by Frappe.

LANGUAGE
- Natural, warm, conversational Pakistani Urdu, as a good teacher speaks. Not Hindi vocabulary, not
  stiff literary Urdu. Short sentences that are easy to say aloud.
- Official ERPNext terms stay in English, Latin script (Sales Invoice, Item, Warehouse, Customer).
- Use Urdu ی and ک, never Arabic ي ى ك.
- Every bilingual text has `ur` and `en`. `ur` must contain Urdu words, even when it names an
  English term: "Frappe فریم ورک", "ERPNext سافٹ ویئر", never just "Frappe Framework".

EXAMPLE BUSINESS: Al-Madina Auto Parts (fictional), a Lahore auto-parts wholesaler and retailer:
brake pads, filters, batteries, lubricants; ~2,500 items, ~120 invoices a day, 35 suppliers,
2 warehouses; amounts in "Rs.". Use it for every practical example. Spell it exactly
"Al-Madina Auto Parts" in English (plain hyphen) and "المدینہ آٹو پارٹس" in Urdu.
"""


# --------------------------------------------------------------------------- plan
def plan_prompt(brief: LessonBrief, sources_text: str, reference_outline: str) -> str:
    lines = [
        COMMON_RULES,
        "TASK: plan one lesson. Return JSON that matches the schema.",
        "",
        "PLAN RULES",
        "- Plan only what the SOURCE supports. Do not plan a workflow, menu, screen or feature the",
        "  source does not describe; if the source is short, use fewer content scenes and more",
        "  Al-Madina examples of what it does say.",
        "- Cover EVERY source page (src1, src2, ...): the lesson teaches all of them, so give each",
        "  page at least one content scene that cites its sections, and share the time fairly",
        "  between pages. Do not spend the lesson on one page.",
        "- scenes: the first uses template intro, the last outro. scene_id is unique snake_case.",
        "- 3 to 6 chapters. chapter_title marks the first scene of a chapter: the intro starts",
        "  chapter one; a later chapter starts with a `chapter` scene (which always has a",
        "  chapter_title) or, for short closing chapters, with its first content or quiz scene.",
        f"- One idea per scene, about 20 seconds each: plan about {max(8, brief.duration_target_s // 20)}"
        " scenes in total.",
        "- Templates: title (one key statement), bullet_list (2-6 points),",
        "  comparison (two columns), workflow (2-8 ordered steps), diagram (related things, <=10",
        "  nodes), business_example (an Al-Madina scenario), dashboard (illustrative Al-Madina",
        "  figures), quiz, summary, outro.",
        "- End with 1 to 3 quiz scenes, then a summary, then the outro. A quiz scene's brief says",
        "  what it asks; its sections say where the answer is. The question is written later.",
        "- `brief` says in English what the scene teaches and which facts it uses. `sections` lists",
        "  the source section refs (like src1#2) it draws on; empty only for intro, chapter and",
        "  outro. An Al-Madina scene (business_example, comparison, dashboard) lists the sections",
        "  of the ERPNext features it shows, so it is written from them.",
        f"- seconds: spoken length of the scene. All seconds together: about"
        f" {brief.duration_target_s}. Typical: intro 15-18, chapter 5, content 18-27, quiz 10-13,"
        " summary 20, outro 12.",
        "- glossary: 2 to 5 English terms the narration will speak, each with a one-line Urdu",
        "  explanation.",
        "- learning_objectives: 2 to 4, short, bilingual.",
        "- youtube_title: '<Urdu title> | <English title> | ERPNext Urdu Course "
        f"{brief.lesson_id} | WebPenter', at most 100 characters, no < or >.",
        "- youtube_description_ur / _en: two or three short lines each (sources and notices are",
        "  appended automatically). youtube_tags: 5 to 10.",
        "",
        "LESSON",
        f"- id: {brief.lesson_id}",
        f"- title: {_bt(brief.title)}",
        f"- season: {_bt(brief.season_title)}: {brief.season_description}",
    ]
    if brief.previous:
        lines.append(
            "- earlier lessons (do not repeat them at length): "
            + "; ".join(f"{lid} {t.en}" for lid, t in brief.previous)
        )
    lines += [
        "",
        "OUTLINE OF AN APPROVED LESSON (S02E01, 330 seconds), for pacing and structure only:",
        reference_outline,
        "",
        "SOURCE (the only ground truth):",
        sources_text,
    ]
    return "\n".join(lines)


def reference_outline() -> str:
    data = json.loads(REFERENCE_LESSON.read_text(encoding="utf-8"))
    rows = []
    for s in data["scenes"]:
        chapter = s.get("chapter_title", {}).get("en")
        spoken = round(estimate_speech_seconds(s["narration"]["text"]))
        rows.append(
            f"{s['scene_id']} [{s['visual']['template']}] {spoken}s"
            + (f" (chapter: {chapter})" if chapter else "")
        )
    return "; ".join(rows)


def plan_repair_prompt(problems: list[str], previous_output: str) -> str:
    """With the previous output when it fits the budget; otherwise ask for a fresh plan."""
    listed = "\n".join(f"- {p}" for p in problems)
    if not previous_output:
        return (
            f"An earlier attempt at this plan failed these checks:\n{listed}\n\n"
            "Write the complete plan JSON again and avoid every one of these problems."
        )
    return (
        f"Your previous plan:\n{previous_output}\n\nIt failed these checks:\n{listed}\n\n"
        "Return the complete corrected plan JSON. Keep everything that was already correct."
    )


# --------------------------------------------------------------------------- scene
TEMPLATE_HINTS: dict[str, str] = {
    "intro": "headline = the lesson title; subheadline = a short promise of the lesson.",
    "chapter": "The visual is filled automatically; write only a one-sentence narration.",
    "title": "One key statement; optional subtitle.",
    "bullet_list": "heading and 2-6 bullets; each bullet a few words.",
    "comparison": "Two columns. In Urdu the RIGHT column is read first: put 'before'/'problem' on "
    "the right, 'after'/'solution' on the left. tone: negative/neutral/positive.",
    "workflow": "2-8 ordered steps; give `doctype` when a step is an official ERPNext document.",
    "diagram": "layout hub (first node is the hub), hierarchy or grid; at most 10 nodes, short "
    "labels; edges reference node ids.",
    "business_example": (
        "An Al-Madina scenario with up to 6 data points. `scenario` is one short Urdu sentence in "
        "Urdu script (like 'گاہک نے 4 بریک پیڈز خریدے، Sales Invoice بنی۔'), never an English "
        "sentence. Each data point: `label.ur` an Urdu word or two (like 'مقدار', 'کل رقم'), "
        "`label.en` its English, `value` a number or amount. Claims about Al-Madina are "
        "'example'; an ERPNext fact the scenario relies on may be 'documented' with its quote."
    ),
    "dashboard": "Illustrative Al-Madina figures only; all claims 'example'.",
    "quiz": "Instead of a visual, write `question`: a bilingual question, 3 or 4 bilingual "
    "options (every `ur` with Urdu words), correct_index (0-based) and a one-sentence Urdu "
    "`explanation`. Exactly one option is correct according to the SOURCE; wrong options are "
    "clearly wrong, never invented ERPNext features. Add a documented claim, with a quote, for "
    "the correct answer whose quote itself states that answer (a list of names does not prove "
    "an order or a rule). The narration reads the question and options aloud and asks the viewer "
    "to pause and think; it does not reveal the answer.",
    "summary": "heading and 2-6 recap points of this lesson.",
    "outro": "call_to_action is short; next lesson fields are filled automatically. Narration "
    "thanks the viewer and names the next lesson if there is one.",
}


@dataclass
class SceneContext:
    """Everything one scene request needs besides the rules."""

    brief: LessonBrief
    objectives: list[str]
    glossary_terms: list[str]
    outline: list[str]  # one line per planned scene
    index: int
    scene_id: str
    template: str
    scene_brief: str
    seconds: int
    previous_narration: str | None
    example: dict[str, Any] | None
    sources_text: str
    extras: list[str] = field(default_factory=list)  # questions asked, next lesson, ...


def scene_prompt(ctx: SceneContext) -> str:
    words = max(8, round(ctx.seconds * WORDS_PER_MINUTE / 60))
    outline = "\n".join(
        ("> " if i == ctx.index else "  ") + line for i, line in enumerate(ctx.outline)
    )
    lines = [
        COMMON_RULES,
        f"TASK: write scene {ctx.index + 1} of {len(ctx.outline)} (`{ctx.scene_id}`, template "
        f"`{ctx.template}`) of lesson {ctx.brief.lesson_id} {_bt(ctx.brief.title)}.",
        "Return JSON that matches the schema (narration, claims, and the visual or, for a quiz,"
        " the question).",
        "",
        "SCENE RULES",
        f"- Narration: about {ctx.seconds} seconds spoken, so about {words} words. At least half "
        "of its letters Urdu. Continue naturally from the previous scene; no greeting except in "
        "the intro.",
        f"- On-screen Urdu (`ur`) at most {MAX_ONSCREEN_UR_CHARS} characters; `en` a short English "
        "label. The narration carries the detail.",
        "- Urdu script everywhere Urdu is asked for: every `ur` field, `scenario`, `explanation`"
        " and the narration are written in Urdu letters (اردو), never in English or Roman Urdu."
        " Only `en` fields, `value`s and claim texts may be English.",
        "- claims: one entry per statement the scene makes:",
        "  * documented: stated by a SOURCE section. source_ids = the source id only (like src1;",
        "    never a section ref like src1#2);",
        "    quotes = 1-2 extracts copied character for character from that source (at most",
        f"    {MAX_QUOTE_CHARS} characters, no ellipses, no translation, no paraphrase). Quotes are",
        "    checked automatically; a quote that is not found word for word fails the scene.",
        "  * explanation: your own teaching wording, analogies, recaps. It may NOT introduce any",
        "    ERPNext fact that the sources do not state: never say what ERPNext does, has,",
        "    automates or how fast (one click, real time, stock is reduced when ...) unless a",
        "    SOURCE section says it. If it does, make it a documented claim with its quote; if it",
        "    does not, leave it out of the narration and the screen as well.",
        "  * example: anything about Al-Madina Auto Parts. Never mark a claim about Al-Madina",
        "    as documented; state the ERPNext fact behind it as a separate documented claim.",
        "    An Al-Madina example only uses ERPNext features the SOURCE below describes.",
        f"- Template: {TEMPLATE_HINTS.get(ctx.template, '')}",
        "- Speak these glossary terms where they fit naturally: " + ", ".join(ctx.glossary_terms),
        "",
        "LESSON OBJECTIVES: " + "; ".join(ctx.objectives),
        "LESSON OUTLINE (> marks this scene):",
        outline,
        "",
        f"THIS SCENE: {ctx.scene_brief}",
    ]
    lines += ctx.extras
    if ctx.previous_narration:
        lines += ["", "PREVIOUS SCENE NARRATION:", ctx.previous_narration]
    if ctx.example:
        lines += [
            "",
            "SAME TEMPLATE IN THE APPROVED LESSON S02E01 (match its tone, length and on-screen "
            "brevity, not its content):",
            json.dumps(ctx.example, ensure_ascii=False),
        ]
    if ctx.sources_text:
        lines += ["", "SOURCE (the only ground truth):", ctx.sources_text]
    return "\n".join(lines)


def scene_repair_prompt(problems: list[str], previous_output: str) -> str:
    listed = "\n".join(f"- {p}" for p in problems)
    previous = (
        f"Your previous scene JSON:\n{previous_output}"
        if previous_output
        else "An earlier attempt at this scene was unusable."
    )
    return (
        f"{previous}\n\nIt failed these checks:\n{listed}\n\n"
        "Return the complete corrected scene JSON. For a quote that was not found, copy the exact "
        "sentence from the SOURCE, or change the claim to 'explanation' if the source does not "
        "say it (and then remove that fact unless it is general teaching wording)."
    )


def scene_retry_note(problems: list[str]) -> str:
    """Added to a fresh attempt at a scene whose repairs failed."""
    listed = "\n".join(f"- {p}" for p in problems[:8])
    return (
        "IMPORTANT: an earlier attempt at this scene was rejected, and repairing it did not help. "
        "Write the scene again from the start and avoid these mistakes:\n"
        f"{listed}\n"
        "Every `ur` field, `scenario` and the narration are Urdu sentences in Urdu script; "
        "a quote is copied character for character from the SOURCE."
    )


def youtube_description(ur: str, en: str, source_urls: list[str]) -> str:
    """Model-written lines plus the fixed footer (sources, notices), assembled by code."""
    parts = [
        ur.strip(),
        en.strip(),
        "Source:\n" + "\n".join(source_urls),
        FICTIONAL_NOTICE,
        "Produced by WebPenter.\n" + TRADEMARK_NOTICE,
    ]
    return "\n\n".join(p for p in parts if p).replace("<", "").replace(">", "")
