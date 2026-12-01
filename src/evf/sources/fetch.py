"""Fetch official ERPNext documentation pages as Markdown.

docs.frappe.io serves a page's Markdown source (with YAML front matter) when
asked for `text/markdown`, which is far more reliable than scraping HTML.

Fetched pages are kept under `build/sources/` (git-ignored) and travel with the
workflow run as an artifact. They are not committed: the repository only keeps
short quotes, the URL, the page's own `updated` date and a sha256 of the text.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlparse

import yaml

from evf.schemas.common import OFFICIAL_SOURCE_HOSTS

USER_AGENT = "evf-docs-extractor/0.1 (+educational course tooling)"
TIMEOUT_S = 30
MAX_BYTES = 2_000_000


class SourceFetchError(Exception):
    pass


@dataclass(frozen=True)
class SourceDoc:
    url: str
    title: str
    updated: str | None
    retrieved_on: str
    sha256: str
    markdown: str  # body without front matter

    @property
    def slug(self) -> str:
        return source_slug(self.url)


def source_slug(url: str) -> str:
    parsed = urlparse(url)
    path = re.sub(r"[^a-z0-9]+", "-", f"{parsed.netloc}{parsed.path}".lower()).strip("-")
    return path or "source"


def split_front_matter(text: str) -> tuple[dict[str, object], str]:
    if text.startswith("---"):
        parts = text.split("\n---", 1)
        if len(parts) == 2:
            meta = yaml.safe_load(parts[0].lstrip("-\n")) or {}
            body = parts[1].split("\n", 1)[1] if "\n" in parts[1] else ""
            if isinstance(meta, dict):
                return {str(k): v for k, v in meta.items()}, body
    return {}, text


def _check_official(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in OFFICIAL_SOURCE_HOSTS:
        raise SourceFetchError(f"not an official documentation URL: {url}")


def parse_markdown_page(url: str, text: str, retrieved_on: dt.date) -> SourceDoc:
    meta, body = split_front_matter(text)
    title = str(meta.get("title") or "").strip()
    if not title:
        heading = re.search(r"^#{1,2}\s+(.+)$", body, flags=re.MULTILINE)
        title = heading.group(1).strip() if heading else url
    updated = meta.get("updated")
    return SourceDoc(
        url=url,
        title=title,
        updated=str(updated) if updated else None,
        retrieved_on=retrieved_on.isoformat(),
        sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        markdown=body.strip() + "\n",
    )


def fetch_source(url: str, *, today: dt.date | None = None) -> SourceDoc:
    _check_official(url)
    request = urllib.request.Request(
        url, headers={"Accept": "text/markdown", "User-Agent": USER_AGENT}
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
            ctype = response.headers.get("Content-Type", "")
            raw = response.read(MAX_BYTES + 1)
    except OSError as exc:
        raise SourceFetchError(f"could not fetch {url}: {exc}") from exc
    if len(raw) > MAX_BYTES:
        raise SourceFetchError(f"{url} is larger than {MAX_BYTES} bytes")
    if "markdown" not in ctype:
        raise SourceFetchError(f"{url} returned {ctype or 'no content type'}, expected Markdown")
    return parse_markdown_page(url, raw.decode("utf-8"), today or dt.date.today())


def save_source(doc: SourceDoc, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{doc.slug}.json"
    path.write_text(
        json.dumps(asdict(doc), ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return path


def load_source(path: Path) -> SourceDoc:
    data = json.loads(path.read_text(encoding="utf-8"))
    return SourceDoc(**data)
