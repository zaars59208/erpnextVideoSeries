"""Shared primitives used by the course and lesson schemas."""

from __future__ import annotations

import re
from typing import Annotated
from urllib.parse import urlparse

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from evf.text.urdu import contains_urdu

LESSON_ID_RE = re.compile(r"^S(?P<season>\d{2})E(?P<episode>\d{2})$")

# Official sources we accept as ground truth for "documented" claims.
OFFICIAL_SOURCE_HOSTS = frozenset(
    {"docs.frappe.io", "frappe.io", "erpnext.com", "docs.erpnext.com"}
)


class StrictModel(BaseModel):
    """Base for every schema model: unknown keys are errors, strings are stripped."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        # Serialization-mode JSON Schema marks defaulted fields as required, so the
        # TypeScript side always receives complete objects.
        json_schema_serialization_defaults_required=True,
    )


def _require_urdu(value: str) -> str:
    if not contains_urdu(value):
        raise ValueError("text must contain Urdu (Arabic-script) characters")
    return value


def _official_url(value: str) -> str:
    parsed = urlparse(value)
    if parsed.scheme != "https" or parsed.hostname not in OFFICIAL_SOURCE_HOSTS:
        raise ValueError(
            f"source must be an https URL on an official host {sorted(OFFICIAL_SOURCE_HOSTS)}"
        )
    return value


NonEmptyStr = Annotated[str, StringConstraints(min_length=1)]
URDU_TEXT_DESCRIPTION = (
    "Urdu, written in Urdu script (Arabic letters, like اردو), never English or Roman Urdu. "
    "Official English ERPNext terms may stay in Latin script inside the Urdu sentence."
)
UrduText = Annotated[
    str,
    StringConstraints(min_length=1),
    AfterValidator(_require_urdu),
    # Shown in the JSON Schema, which is also what the generation model reads.
    Field(description=URDU_TEXT_DESCRIPTION),
]
"""Text that must contain Urdu script. English technical terms may be mixed in."""

EnglishText = Annotated[str, StringConstraints(min_length=1)]
OfficialUrl = Annotated[str, AfterValidator(_official_url)]
Identifier = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9_\-]{0,63}$")]
HexColor = Annotated[str, StringConstraints(pattern=r"^#[0-9A-Fa-f]{6}$")]


class BilingualText(StrictModel):
    """On-screen text. ``ur`` is primary; ``en`` keeps the official English term."""

    ur: UrduText
    en: EnglishText | None = Field(
        None, description="The same text in English, keeping the official English term."
    )


class SeasonEpisode(StrictModel):
    season: int = Field(ge=1, le=99)
    episode: int = Field(ge=1, le=99)

    @classmethod
    def parse(cls, lesson_id: str) -> SeasonEpisode:
        m = LESSON_ID_RE.match(lesson_id)
        if not m:
            raise ValueError(f"lesson_id {lesson_id!r} must look like S01E01")
        return cls(season=int(m["season"]), episode=int(m["episode"]))
