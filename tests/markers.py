"""Shared pytest markers."""

from __future__ import annotations

import os
import shutil

import pytest

# FFmpeg integration tests only run in CI (GitHub Actions sets CI=true) or when
# explicitly requested - media processing never runs on a developer laptop by default.
requires_ffmpeg_in_ci = pytest.mark.skipif(
    shutil.which("ffmpeg") is None
    or not (os.environ.get("CI") or os.environ.get("EVF_RUN_FFMPEG_TESTS")),
    reason="FFmpeg integration tests run in CI only (set EVF_RUN_FFMPEG_TESTS=1 to force)",
)
