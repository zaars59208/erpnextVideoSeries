"""Verbatim-quote checking: every 'documented' claim must be backed by text that
really appears on the official page it cites."""

from __future__ import annotations

import re
from collections.abc import Mapping
from difflib import SequenceMatcher
from itertools import pairwise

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


_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_BLOCK_PREFIX = re.compile(r"^\s*(?:#{1,6}\s+|[-*+]\s+|\d+[.)]\s+|>\s*|\|)")
_NEGATIONS = frozenset(
    {"not", "no", "never", "cannot", "can't", "don't", "doesn't", "isn't", "aren't", "won't"}
    | {"shouldn't", "without", "none"}
)
SNAP_MIN_RATIO = 0.9


def _plain(text: str) -> str:
    """Like normalize_for_match but keeps case, so the result can be quoted."""
    text = _LINK.sub(r"\1", text)
    text = _MARKUP.sub("", text)
    return _SPACE.sub(" ", text.translate(_QUOTES)).strip()


def source_passages(doc: SourceDoc) -> list[str]:
    """Quotable passages of a page: each sentence, and each pair of neighbouring
    sentences in the same paragraph, list item or table row."""
    out: list[str] = []
    for block in doc.markdown.split("\n"):
        block = _plain(_BLOCK_PREFIX.sub("", block))
        if not block:
            continue
        sentences = [s for s in _SENTENCE_END.split(block) if s]
        out += sentences
        out += [f"{a} {b}" for a, b in pairwise(sentences)]
    return out


def closest_passage(quote: str, docs: list[SourceDoc]) -> tuple[str, float] | None:
    """The page passage most like the quote, with its similarity (0..1)."""
    needle = normalize_for_match(quote)
    best: tuple[str, float] | None = None
    for doc in docs:
        for passage in source_passages(doc):
            ratio = SequenceMatcher(None, needle, passage.casefold(), autojunk=False).ratio()
            if best is None or ratio > best[1]:
                best = (passage, ratio)
    return best


def _negations(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z']+", text.casefold()) if w in _NEGATIONS}


def snap_quote(quote: str, docs: list[SourceDoc], max_chars: int) -> str | None:
    """The page's exact wording for a quote that is a near miss (a word or two
    changed), or None. Never snaps across a change in negation."""
    found = closest_passage(quote, docs)
    if found is None:
        return None
    passage, ratio = found
    if ratio < SNAP_MIN_RATIO or len(passage) > max_chars:
        return None
    if _negations(passage) != _negations(quote):
        return None
    return passage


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
