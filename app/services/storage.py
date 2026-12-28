"""Local file storage mirroring Supabase stego-files layout."""

from __future__ import annotations

import uuid
from pathlib import Path

from app.config import get_settings
from app.services.crypto_service import sha256_bytes


def sanitize_filename(name: str) -> str:
    keep = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in name)
    return keep[:180] or "file"


def save_bytes(data: bytes, user_id: str, filename: str, kind: str = "stego") -> tuple[str, str, int]:
    """Save file; return (storage_key, sha256, size)."""
    settings = get_settings()
    safe = sanitize_filename(filename)
    storage_key = f"{user_id}/{uuid.uuid4().hex}_{safe}"
    dest = settings.upload_dir / kind / storage_key
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    return storage_key, sha256_bytes(data), len(data)


def resolve_path(storage_key: str, kind: str = "stego") -> Path:
    settings = get_settings()
    path = (settings.upload_dir / kind / storage_key).resolve()
    root = (settings.upload_dir / kind).resolve()
    if not str(path).startswith(str(root)):
        raise ValueError("Invalid storage key")
    if not path.exists():
        # also try the other kind folder for flexibility
        alt = (settings.upload_dir / "original" / storage_key).resolve()
        if alt.exists() and str(alt).startswith(str((settings.upload_dir / "original").resolve())):
            return alt
        raise FileNotFoundError("File not found")
    return path


def read_bytes(storage_key: str, kind: str = "stego") -> bytes:
    return resolve_path(storage_key, kind).read_bytes()
