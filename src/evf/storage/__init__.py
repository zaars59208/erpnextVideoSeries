from __future__ import annotations

from evf.config import Settings, StorageBackendName
from evf.storage.base import EpisodeLayout, StorageBackend
from evf.storage.local import LocalStorage


def get_storage(settings: Settings) -> StorageBackend:
    if settings.storage_backend is StorageBackendName.LOCAL:
        return LocalStorage(settings.build_dir / "storage")
    # Cloudflare R2 backend lands in Phase 7; fail loudly rather than pretend.
    raise NotImplementedError(
        f"storage backend {settings.storage_backend!r} is not implemented yet (Phase 7)"
    )


__all__ = ["EpisodeLayout", "LocalStorage", "StorageBackend", "get_storage"]
