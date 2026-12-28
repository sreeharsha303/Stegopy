"""Encode/decode orchestration matching StegoHub algorithms."""

from __future__ import annotations

import json
from enum import Enum
from io import BytesIO

from PIL import Image

from app.services import audio_stego, dct, lsb
from app.services.crypto_service import (
    decrypt_with_password,
    encrypt_with_password,
    is_encrypted_payload,
    sha256_bytes,
)


class StegoAlgorithm(str, Enum):
    LSB = "lsb"
    DCT = "dct"
    AUDIO_PHASE = "audio_phase"
    AUDIO_ECHO = "audio_echo"


class FileFormat(str, Enum):
    IMAGE = "image"
    AUDIO = "audio"


IMAGE_ALGOS = {StegoAlgorithm.LSB, StegoAlgorithm.DCT}
AUDIO_ALGOS = {StegoAlgorithm.AUDIO_PHASE, StegoAlgorithm.AUDIO_ECHO}


def detect_format(filename: str, content_type: str | None = None) -> FileFormat:
    name = filename.lower()
    if any(name.endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp")):
        return FileFormat.IMAGE
    if any(name.endswith(ext) for ext in (".wav", ".mp3", ".ogg", ".flac")):
        return FileFormat.AUDIO
    if content_type:
        if content_type.startswith("image/"):
            return FileFormat.IMAGE
        if content_type.startswith("audio/"):
            return FileFormat.AUDIO
    raise ValueError("Unsupported file type. Use an image or WAV audio file.")


def capacity_for(file_bytes: bytes, file_format: FileFormat, algorithm: StegoAlgorithm) -> int:
    if file_format == FileFormat.IMAGE:
        image = Image.open(BytesIO(file_bytes))
        w, h = image.size
        if algorithm == StegoAlgorithm.DCT:
            return dct.image_dct_capacity_bytes(w, h)
        return lsb.image_lsb_capacity_bytes(w, h)

    meta = audio_stego.load_audio_meta(file_bytes)
    return int(meta["capacity_bytes_ui"])


def prepare_payload(message: str, password: str | None) -> tuple[str, bool]:
    if password:
        payload = encrypt_with_password(password, message)
        return json.dumps(payload, separators=(",", ":")), True
    return message, False


def encode(
    file_bytes: bytes,
    message: str,
    algorithm: StegoAlgorithm,
    file_format: FileFormat,
    password: str | None = None,
) -> tuple[bytes, bool, str, str]:
    """Returns (stego_bytes, encrypted, out_filename_ext, sha256)."""
    payload, encrypted = prepare_payload(message, password)

    if file_format == FileFormat.IMAGE:
        if algorithm not in IMAGE_ALGOS:
            algorithm = StegoAlgorithm.LSB
        if algorithm == StegoAlgorithm.DCT:
            stego = dct.encode_dct(file_bytes, payload)
        else:
            stego = lsb.encode_lsb(file_bytes, payload)
        ext = "png"
    else:
        if algorithm not in AUDIO_ALGOS:
            algorithm = StegoAlgorithm.AUDIO_PHASE
        stego = audio_stego.encode_audio(file_bytes, payload, algorithm.value)
        ext = "wav"

    return stego, encrypted, ext, sha256_bytes(stego)


def decode(
    file_bytes: bytes,
    algorithm: StegoAlgorithm | None,
    file_format: FileFormat,
    password: str | None = None,
) -> tuple[str, bool, str]:
    """Returns (message, was_encrypted, algorithm_used)."""
    raw = ""
    used = algorithm.value if algorithm else "auto"

    if file_format == FileFormat.IMAGE:
        errors: list[str] = []
        order = (
            [algorithm]
            if algorithm in IMAGE_ALGOS
            else [StegoAlgorithm.LSB, StegoAlgorithm.DCT]
        )
        for algo in order:
            try:
                if algo == StegoAlgorithm.DCT:
                    raw = dct.decode_dct(file_bytes)
                else:
                    raw = lsb.decode_lsb(file_bytes)
                used = algo.value
                break
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{algo.value}: {exc}")
        else:
            raise ValueError("No hidden message found. " + "; ".join(errors))
    else:
        order = (
            [algorithm]
            if algorithm in AUDIO_ALGOS
            else [StegoAlgorithm.AUDIO_PHASE, StegoAlgorithm.AUDIO_ECHO]
        )
        last_error: Exception | None = None
        for algo in order:
            try:
                raw = audio_stego.decode_audio(file_bytes, algo.value)
                used = algo.value
                break
            except Exception as exc:  # noqa: BLE001
                last_error = exc
        else:
            raise ValueError(str(last_error) if last_error else "Audio decode failed")

    encrypted_payload = is_encrypted_payload(raw)
    if encrypted_payload is not None:
        if not password:
            raise ValueError("Message is encrypted. Provide the password to decrypt.")
        return decrypt_with_password(password, encrypted_payload), True, used

    return raw, False, used
