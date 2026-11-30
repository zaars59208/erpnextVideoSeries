"""Storage abstraction. Pipelines talk to ``StorageBackend``; the concrete
provider (local disk now, Cloudflare R2 in Phase 7) is chosen by config.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, runtime_checkable

from evf.schemas.common import SeasonEpisode


@runtime_checkable
class StorageBackend(Protocol):
    name: str

    def put_file(self, local_path: Path, key: str, *, content_type: str | None = None) -> str:
        """Upload ``local_path`` to ``key``; returns a provider URI for the object."""
        ...

    def get_file(self, key: str, local_path: Path) -> Path: ...

    def exists(self, key: str) -> bool: ...

    def list_keys(self, prefix: str) -> list[str]: ...


@dataclass(frozen=True)
class EpisodeLayout:
    """Canonical object keys for one episode, e.g.

    erpnext-urdu/season-01/episode-01/final.mp4
    """

    prefix: str
    lesson_id: str

    @property
    def root(self) -> str:
        se = SeasonEpisode.parse(self.lesson_id)
        return f"{self.prefix}/season-{se.season:02d}/episode-{se.episode:02d}"

    def key(self, name: str) -> str:
        if ".." in name.split("/"):
            raise ValueError("path traversal is not allowed in object names")
        return f"{self.root}/{name.lstrip('/')}"

    @property
    def final_video(self) -> str:
        return self.key("final.mp4")

    @property
    def preview_video(self) -> str:
        return self.key("preview.mp4")

    @property
    def thumbnail(self) -> str:
        return self.key("thumbnail.png")

    @property
    def urdu_srt(self) -> str:
        return self.key("urdu.srt")

    @property
    def english_srt(self) -> str:
        return self.key("english.srt")

    @property
    def urdu_vtt(self) -> str:
        return self.key("urdu.vtt")

    @property
    def lesson_json(self) -> str:
        return self.key("lesson.json")

    @property
    def metadata_json(self) -> str:
        return self.key("metadata.json")

    @property
    def contact_sheet(self) -> str:
        return self.key("qa/contact-sheet.jpg")
