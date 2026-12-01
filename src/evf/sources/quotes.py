"""Verbatim-quote checking: every 'documented' claim must be backed by text that
really appears on the official page it cites."""

from __future__ import annotations

import re
from collections.abc import Mapping

from evf.schemas.lesson import ClaimKind, Lesson
from evf.sources.fetch import SourceDoc

_LINK = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
_MARKUP = re.compile(r"[*_`]+")
_SPACE = re.compile(r"\s+")
_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})


def normalize_for_match(text: str) -> str:
    """Markdown to comparable plain text: links keep their label, emphasis and
    code marks are dropped, curly quotes are straightened, whitespace collapses."""
    text = _LINK.sub(r"\1", text)
    text = _MARKUP.sub("", text)
    text = text.translate(_QUOTES)
    return _SPACE.sub(" ", text).strip().casefold()


def quote_in_source(quote: str, doc: SourceDoc) -> bool:
    """True if the quote appears on the page. Every character must match in
    order; only whitespace is allowed to differ, because official pages
    sometimes break a word in their own Markdown (S02E02's selling page has
    "Y\\n\\nes." for "Yes."), which a faithful quote cannot reproduce."""
    needle = normalize_for_match(quote)
    if not needle:
        return False
    hay = normalize_for_match(doc.markdown)
    if needle in hay:
        return True
    return _SPACE.sub("", needle) in _SPACE.sub("", hay)


def quote_problems(lesson: Lesson, docs: Mapping[str, SourceDoc]) -> list[str]:
    """Problems with documented claims, given the fetched pages keyed by URL."""
    by_id = {s.id: str(s.url) for s in lesson.sources}
    problems: list[str] = []
    for scene in lesson.scenes:
        for claim in scene.claims:
            if claim.kind is not ClaimKind.DOCUMENTED:
                continue
            where = f"scene {scene.scene_id}"
            if not claim.quotes:
                problems.append(f"{where}: documented claim has no verbatim quote")
                continue
            cited = [docs[by_id[i]] for i in claim.source_ids if by_id.get(i) in docs]
            if not cited:
                problems.append(f"{where}: cited source(s) {claim.source_ids} were not fetched")
                continue
            for quote in claim.quotes:
                if not any(quote_in_source(quote, doc) for doc in cited):
                    problems.append(f"{where}: quote not found in the cited page: {quote!r}")
    return problems
