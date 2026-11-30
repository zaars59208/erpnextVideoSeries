"""Subtitle cues from narration.

Baseline timing (used until Phase 6 adds TTS word boundaries / forced
alignment): each scene's speech window is divided between its chunks in
proportion to their character length. Chunks are sentences, and sentences
longer than two subtitle lines are split at Urdu commas or word boundaries.
"""

from __future__ import annotations

import re

from evf.schemas.lesson import Lesson
from evf.timeline import SubtitleCue, Timeline

MAX_CHARS = 84  # two lines of ~42 characters
MIN_CUE_FRAMES = 24  # never flash a cue for less than ~0.8 s

# Urdu full stop, Urdu question mark, Latin ! and ?. A Latin "." is not a
# boundary because it appears inside terms such as "Rs. 1,500" or "erpnext.com".
_SENTENCE_END = re.compile(r"(?<=[۔؟!?])\s+")
_URDU_COMMA = "،"


def _wrap(sentence: str, limit: int) -> list[str]:
    if len(sentence) <= limit:
        return [sentence]
    # Prefer splitting after an Urdu comma near the middle.
    parts = [p.strip() for p in sentence.split(_URDU_COMMA)]
    if len(parts) > 1:
        chunks: list[str] = []
        current = ""
        for i, part in enumerate(parts):
            piece = part + (_URDU_COMMA if i < len(parts) - 1 else "")
            candidate = f"{current} {piece}".strip()
            if current and len(candidate) > limit:
                chunks.append(current)
                current = piece
            else:
                current = candidate
        chunks.append(current)
        return [c for chunk in chunks for c in _wrap_words(chunk, limit)]
    return _wrap_words(sentence, limit)


def _wrap_words(text: str, limit: int) -> list[str]:
    words, chunks, current = text.split(), [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and len(candidate) > limit:
            chunks.append(current)
            current = word
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


def split_narration(text: str, limit: int = MAX_CHARS) -> list[str]:
    sentences = [s.strip() for s in _SENTENCE_END.split(text.strip()) if s.strip()]
    return [chunk for s in sentences for chunk in _wrap(s, limit)]


def build_cues(lesson: Lesson, timeline: Timeline) -> list[SubtitleCue]:
    by_id = {s.scene_id: s for s in lesson.scenes}
    cues: list[SubtitleCue] = []
    for ts in timeline.scenes:
        chunks = split_narration(by_id[ts.scene_id].narration.text)
        if not chunks:
            continue
        start = ts.start_frame + ts.audio_start_frame
        window = ts.speech_frames
        scene_end = ts.start_frame + ts.duration_frames
        total_chars = sum(len(c) for c in chunks)
        cursor = float(start)
        for i, chunk in enumerate(chunks):
            share = window * len(chunk) / total_chars
            begin = round(cursor)
            end = round(cursor + share) if i < len(chunks) - 1 else start + window
            end = min(max(end, begin + MIN_CUE_FRAMES), scene_end)
            cues.append(SubtitleCue(start_frame=begin, end_frame=end, text=chunk))
            cursor += share
    return cues
