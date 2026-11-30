"""Join chunk renders into the final MP4 without re-encoding.

Every chunk is an H.264 stream with identical encoder settings that starts on a
keyframe, so the concat demuxer with stream copy joins them losslessly.
`+faststart` moves the index to the front for streaming and YouTube processing.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
from pathlib import Path


def concat_list(chunks: list[Path]) -> str:
    lines = []
    for chunk in chunks:
        escaped = chunk.resolve().as_posix().replace("'", "'\\''")
        lines.append(f"file '{escaped}'")
    return "\n".join(lines) + "\n"


def assemble(chunks: list[Path], out: Path, ffmpeg: str | None = None) -> Path:
    if not chunks:
        raise ValueError("no chunks to assemble")
    missing = [c for c in chunks if not c.is_file()]
    if missing:
        raise FileNotFoundError(f"missing chunk(s): {missing}")
    exe = ffmpeg or shutil.which("ffmpeg")
    if not exe:
        raise FileNotFoundError("ffmpeg not found on PATH")
    out.parent.mkdir(parents=True, exist_ok=True)
    listing = out.with_suffix(".concat.txt")
    listing.write_text(concat_list(chunks), encoding="utf-8", newline="\n")
    try:
        subprocess.run(
            [exe, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
             "-c", "copy", "-movflags", "+faststart", str(out)],
            check=True,
        )  # fmt: skip
    finally:
        listing.unlink(missing_ok=True)
    return out


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()
