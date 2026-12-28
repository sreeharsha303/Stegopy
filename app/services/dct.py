"""DCT image steganography — parity with StegoHub dct.ts."""

from __future__ import annotations

from io import BytesIO

import numpy as np
from PIL import Image

from app.services.lsb import END_MARKER, binary_to_string, string_to_binary

N = 8
QUANTIZATION_MATRIX = np.array(
    [
        16, 11, 10, 16, 24, 40, 51, 61,
        12, 12, 14, 19, 26, 58, 60, 55,
        14, 13, 16, 24, 40, 57, 69, 56,
        14, 17, 22, 29, 51, 87, 80, 62,
        18, 22, 37, 56, 68, 109, 103, 77,
        24, 35, 55, 64, 81, 104, 113, 92,
        49, 64, 78, 87, 103, 121, 120, 101,
        72, 92, 95, 98, 112, 100, 103, 99,
    ],
    dtype=np.float64,
).reshape(8, 8)

TARGET_U, TARGET_V = 4, 5


def _c(u: int) -> float:
    return 1 / np.sqrt(2) if u == 0 else 1.0


def apply_dct(block: np.ndarray) -> np.ndarray:
    output = np.zeros((N, N), dtype=np.float64)
    for u in range(N):
        for v in range(N):
            total = 0.0
            for x in range(N):
                for y in range(N):
                    total += (
                        block[x, y]
                        * np.cos(((2 * x + 1) * u * np.pi) / (2 * N))
                        * np.cos(((2 * y + 1) * v * np.pi) / (2 * N))
                    )
            output[u, v] = 0.25 * _c(u) * _c(v) * total
    return output


def apply_idct(block: np.ndarray) -> np.ndarray:
    output = np.zeros((N, N), dtype=np.float64)
    for x in range(N):
        for y in range(N):
            total = 0.0
            for u in range(N):
                for v in range(N):
                    total += (
                        _c(u)
                        * _c(v)
                        * block[u, v]
                        * np.cos(((2 * x + 1) * u * np.pi) / (2 * N))
                        * np.cos(((2 * y + 1) * v * np.pi) / (2 * N))
                    )
            output[x, y] = 0.25 * total
    return output


def quantize(block: np.ndarray) -> np.ndarray:
    return np.round(block / QUANTIZATION_MATRIX)


def dequantize(block: np.ndarray) -> np.ndarray:
    return block * QUANTIZATION_MATRIX


def image_dct_capacity_bytes(width: int, height: int) -> int:
    blocks = (width // N) * (height // N) * 3
    return blocks // 8


def _process_channels(rgb: np.ndarray, embed_bits: str | None) -> tuple[np.ndarray, str]:
    h, w, _ = rgb.shape
    blocks_y = h // N
    blocks_x = w // N
    out = rgb.copy().astype(np.float64)
    extracted: list[str] = []
    bit_index = 0
    bits = list(embed_bits) if embed_bits is not None else None

    for channel in range(3):
        for by in range(blocks_y):
            for bx in range(blocks_x):
                y0, x0 = by * N, bx * N
                block = out[y0 : y0 + N, x0 : x0 + N, channel] - 128.0
                # Note: TS uses block[y][x] indexing; we match row=y, col=x
                q = quantize(apply_dct(block))

                if bits is not None:
                    if bit_index < len(bits):
                        bit = int(bits[bit_index])
                        coeff = int(round(q[TARGET_U, TARGET_V]))
                        is_even = coeff % 2 == 0
                        if (bit == 1 and is_even) or (bit == 0 and not is_even):
                            q[TARGET_U, TARGET_V] = coeff + (1 if is_even else -1)
                        else:
                            q[TARGET_U, TARGET_V] = coeff
                        bit_index += 1
                else:
                    coeff = int(round(q[TARGET_U, TARGET_V]))
                    extracted.append("0" if coeff % 2 == 0 else "1")

                restored = apply_idct(dequantize(q))
                out[y0 : y0 + N, x0 : x0 + N, channel] = np.clip(
                    np.round(restored + 128.0), 0, 255
                )

    return out.astype(np.uint8), "".join(extracted)


def encode_dct(image_bytes: bytes, message: str) -> bytes:
    image = Image.open(BytesIO(image_bytes)).convert("RGB")
    rgb = np.array(image, dtype=np.uint8)
    h, w, _ = rgb.shape
    bits = string_to_binary(message + END_MARKER)
    max_bits = (w // N) * (h // N) * 3
    if len(bits) > max_bits:
        raise ValueError("Message too large for DCT capacity of this image")

    encoded, _ = _process_channels(rgb, bits)
    result = Image.fromarray(encoded, mode="RGB")
    buf = BytesIO()
    result.save(buf, format="PNG")
    return buf.getvalue()


def decode_dct(image_bytes: bytes) -> str:
    image = Image.open(BytesIO(image_bytes)).convert("RGB")
    rgb = np.array(image, dtype=np.uint8)
    _, binary = _process_channels(rgb, None)
    message = binary_to_string(binary)
    end = message.find(END_MARKER)
    if end == -1:
        raise ValueError("No hidden message found in this image (DCT)")
    return message[:end]
