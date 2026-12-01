"""Prompts for lesson-script generation.

The system prompt is identical for every lesson (rules + reference lesson), so
it is sent as one cached block; everything lesson-specific goes in the user turn.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from evf.config import REPO_ROOT
from evf.schemas.common import BilingualText
from evf.schemas.lesson import MAX_QUOTE_CHARS
from evf.sources.fetch import SourceDoc
from evf.validation import MAX_ONSCREEN_UR_CHARS

REFERENCE_LESSON = REPO_ROOT / "content" / "lessons" / "S02E01" / "lesson.json"

TRADEMARK_NOTICE = (
    "ERPNext and the ERPNext logo are trademarks of Frappe Technologies Pvt. Ltd. This course is "
    "produced independently by WebPenter and is not affiliated with or endorsed by Frappe."
)

SYSTEM_RULES = f"""\
You write video lesson scripts for "ERPNext اردو کورس", an Urdu course about ERPNext produced
independently by WebPenter, a Pakistani software company. Viewers are Pakistani business owners,
accountants, shop and warehouse staff, and students. Your output is one lesson as JSON that a video
engine renders directly, after a human reviewer approves it.

# Accuracy (the most important rules)
1. Every fact about ERPNext must come from the SOURCE DOCUMENTS in the request. Never add features,
   menu paths, field names, settings, numbers, prices or version details that the sources do not state.
   If the sources do not cover something, leave it out. Do not fill gaps from memory.
2. Tag every scene's statements in `claims`:
   - "documented": stated by a source. Give `source_ids` and `quotes`. Each quote is copied character
     for character from the source text (at most {MAX_QUOTE_CHARS} characters, no ellipses, no
     paraphrase, no translation). Quotes are checked automatically, so a quote that is not found
     word for word fails the lesson.
   - "explanation": your own teaching wording, analogies, recaps.
   - "example": anything about Al-Madina Auto Parts. Never "documented".
3. Do not call the course official, certified or endorsed by Frappe.

# Language
- Natural, warm, conversational Pakistani Urdu, as a good teacher speaks it. Not Hindi vocabulary,
  not stiff literary Urdu. Short sentences that are easy to say aloud.
- Official ERPNext terms stay in English, in Latin script: Sales Invoice, Item, Warehouse,
  Customer, Payment Entry, DocType. Explain them in Urdu the first time.
- Urdu letters only: ی and ک, never the Arabic ي ى ك.
- Narration is at least half Urdu letters. A scene's narration is at most about 60 seconds when spoken
  (about 135 words per minute).
- On-screen Urdu text is short: at most {MAX_ONSCREEN_UR_CHARS} characters. The narration carries
  the detail. Every on-screen text is bilingual: `ur` must contain Urdu, `en` is a short English
  label.

# Structure
- The first scene uses the `intro` template and the last uses `outro`. Scene ids are unique
  snake_case.
- Group the lesson into 3 to 6 chapters. Set `chapter_title` on the first scene of each chapter
  (the intro starts the first chapter). Begin each later chapter with a `chapter` template scene,
  numbered from 1. Every chapter lasts at least 10 seconds.
- Reveal one idea per scene. Use templates for what they are for:
  title (one key statement), bullet_list (2 to 6 points), comparison (two columns; the RIGHT column
  is read first in Urdu, so put "before"/"problem" on the right), workflow (2 to 8 ordered steps,
  with the official DocType name when a step is a document), diagram (hub, hierarchy or grid of
  related things, at most 10 nodes), business_example (an Al-Madina scenario, always "example"),
  dashboard (illustrative Al-Madina figures only, "example"), quiz, summary, outro.
- Do not use `screen_recording` or `code_explanation`: recordings and code walkthroughs are added
  by later production steps.
- End with 1 to 3 quiz scenes (each points to a `quiz` entry by index), a summary and the outro.
  Quiz options are plausible, and only one is correct according to the sources.
- The outro's `next_lesson_id` and `next_lesson_title` are exactly the next lesson given in the
  request (omit them if none is given).
- `min_duration_s` is a floor; real timing follows the narration. Typical values: intro 10-12,
  chapter 5, content 8-12, quiz 10-11, outro 10.

# Glossary
2 to 5 English terms that are spoken, spelled exactly as in the narration, each with a one-line
Urdu explanation. They appear on screen the first time they are spoken.

# Al-Madina Auto Parts (the course's fictional example business)
A Lahore auto-parts wholesaler and retailer: brake pads, filters, batteries, lubricants. About
2,500+ items, about 120 invoices a day, 35 suppliers, 2 warehouses. Amounts in PKR ("Rs."). Use it
for every practical example, and say in the narration that it is an example when it first appears.

# YouTube metadata
- title: "<Urdu title> | <English title> | ERPNext Urdu Course SxxEyy | WebPenter", at most 100
  characters. Never use the characters < or >.
- description: two or three short lines in Urdu, then the same in English, then "Source:" with
  every source URL, then "Al-Madina Auto Parts is a fictional business used for teaching examples.",
  then "Produced by WebPenter." and finally this notice exactly:
  {TRADEMARK_NOTICE}
- 5 to 10 tags. privacy_status is always "private".

# Output
Return only the lesson JSON, matching the schema. Use exactly the lesson id, titles and source
ids given in the request. Copy the source URL, title and dates given into `sources`.
"""


def system_prompt() -> str:
    reference = REFERENCE_LESSON.read_text(encoding="utf-8")
    return (
        SYSTEM_RULES
        + "\n# Reference lesson\nA reviewed, approved lesson (S02E01). Match its quality, tone, "
        "pacing and level of detail, not its topic:\n\n" + reference
    )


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


def user_prompt(brief: LessonBrief) -> str:
    def bt(t: BilingualText) -> str:
        return json.dumps(t.model_dump(), ensure_ascii=False)

    lines = [
        f"Write lesson {brief.lesson_id}.",
        f"- title: {bt(brief.title)}",
        f"- season: {bt(brief.season_title)}: {brief.season_description}",
        f"- duration_target_s: {brief.duration_target_s} (narration should land within 15% of it)",
        f"- retrieved_on for every source: {brief.today}",
    ]
    if brief.previous:
        lines.append("- earlier lessons (do not repeat them at length):")
        lines += [f"  - {lid}: {bt(t)}" for lid, t in brief.previous]
    if brief.next_lesson:
        lid, t = brief.next_lesson
        lines.append(f"- next lesson (for the outro): {lid}: {bt(t)}")
    else:
        lines.append("- next lesson: none (omit next_lesson_id and next_lesson_title)")
    lines += ["", "SOURCE DOCUMENTS (the only ground truth):"]
    for sid, doc in brief.sources:
        lines += [
            "",
            f'<source id="{sid}" url="{doc.url}" title="{doc.title}" updated="{doc.updated or ""}">',
            doc.markdown.strip(),
            "</source>",
        ]
    return "\n".join(lines)


def repair_prompt(problems: list[str]) -> str:
    listed = "\n".join(f"- {p}" for p in problems)
    return (
        "The lesson failed these automatic checks:\n"
        f"{listed}\n\n"
        "Fix every problem and return the complete corrected lesson JSON. Keep everything that "
        "was already correct. For a quote that was not found, copy the exact sentence from the "
        "source, or change the claim to 'explanation' if the source does not say it."
    )
