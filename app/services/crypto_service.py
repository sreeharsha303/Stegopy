"""AES-GCM + PBKDF2 and SHA-256 — parity with StegoHub Web Crypto."""

from __future__ import annotations

import hashlib
import json
import os
from typing import Any

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from app.config import get_settings


def derive_key(password: str, salt: bytes) -> bytes:
    settings = get_settings()
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=settings.pbkdf2_iterations,
    )
    return kdf.derive(password.encode("utf-8"))


def encrypt_with_password(password: str, plaintext: str) -> dict[str, list[int]]:
    salt = os.urandom(16)
    iv = os.urandom(12)
    key = derive_key(password, salt)
    ciphertext = AESGCM(key).encrypt(iv, plaintext.encode("utf-8"), None)
    return {
        "salt": list(salt),
        "iv": list(iv),
        "ciphertext": list(ciphertext),
    }


def decrypt_with_password(password: str, payload: dict[str, Any]) -> str:
    salt = bytes(payload["salt"])
    iv = bytes(payload["iv"])
    ciphertext = bytes(payload["ciphertext"])
    key = derive_key(password, salt)
    plaintext = AESGCM(key).decrypt(iv, ciphertext, None)
    return plaintext.decode("utf-8")


def is_encrypted_payload(text: str) -> dict[str, Any] | None:
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None
    if (
        isinstance(data, dict)
        and isinstance(data.get("salt"), list)
        and isinstance(data.get("iv"), list)
        and isinstance(data.get("ciphertext"), list)
    ):
        return data
    return None


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
