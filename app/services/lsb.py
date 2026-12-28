"""Image LSB steganography — parity with StegoHub encodeLSB/decodeLSB."""

from __future__ import annotations

from io import BytesIO

import numpy as np
from PIL import Image

END_MARKER = "<<<END>>>"


def string_to_binary(message: str) -> str:
    """charCodeAt-style packing (0–255 per character), matching the TS client."""
    return "".join(format(ord(ch) & 0xFF, "08b") for ch in message)


def binary_to_string(binary: str) -> str:
    chars: list[str] = []
    for i in range(0, len(binary) - 7, 8):
        byte = binary[i : i + 8]
        chars.append(chr(int(byte, 2)))
    return "".join(chars)


def _rgba_array(image: Image.Image) -> np.ndarray:
    return np.array(image.convert("RGBA"), dtype=np.uint8)


def image_lsb_capacity_bytes(width: int, height: int) -> int:
    return (width * height * 3) // 8


def encode_lsb(image_bytes: bytes, message: str) -> bytes:
    image = Image.open(BytesIO(image_bytes))
    arr = _rgba_array(image)
    h, w, _ = arr.shape
    flat = arr.reshape(-1)

    full = message + END_MARKER
    bits = string_to_binary(full)
    if len(bits) > flat.size:
        raise ValueError("Message too large for this image")

    out = flat.copy()
    bit_index = 0
    for i in range(out.size):
        if i % 4 == 3:
            continue
        if bit_index >= len(bits):
            break
        out[i] = (int(out[i]) & 0xFE) | int(bits[bit_index])
        bit_index += 1

    encoded = out.reshape(h, w, 4)
    result = Image.fromarray(encoded, mode="RGBA").convert("RGB")
    buf = BytesIO()
    result.save(buf, format="PNG")
    return buf.getvalue()


def decode_lsb(image_bytes: bytes) -> str:
    image = Image.open(BytesIO(image_bytes))
    arr = _rgba_array(image)
    flat = arr.reshape(-1)

    bits: list[str] = []
    for i in range(flat.size):
        if i % 4 == 3:
            continue
        bits.append(str(int(flat[i]) & 1))

    message = binary_to_string("".join(bits))
    end = message.find(END_MARKER)
    if end == -1:
        raise ValueError("No hidden message found in this image")
    return message[:end]
