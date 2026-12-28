"""Audio PCM-LSB steganography — parity with StegoHub audio.ts.

UI labels ``audio_phase`` / ``audio_echo`` map to the same engine
(matching the TypeScript app, where those names are unused aliases).
"""

from __future__ import annotations

import struct
import wave
from io import BytesIO

import numpy as np

MAGIC = b"STGH"
HEADER_BYTES = 8


def _read_wav_pcm(
    audio_bytes: bytes,
) -> tuple[np.ndarray, int, int, int, np.ndarray | None]:
    """Return channel0, sample_rate, n_channels, sample_width, full_frames_or_None."""
    with wave.open(BytesIO(audio_bytes), "rb") as wf:
        n_channels = wf.getnchannels()
        sample_width = wf.getsampwidth()
        sample_rate = wf.getframerate()
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)

    if sample_width != 2:
        raise ValueError("Only 16-bit PCM WAV is supported. Convert the file to 16-bit WAV.")

    samples = np.frombuffer(raw, dtype="<i2")
    if n_channels > 1:
        frames = samples.reshape(-1, n_channels).copy()
        channel0 = frames[:, 0].copy()
        return channel0, sample_rate, n_channels, sample_width, frames

    channel0 = samples.copy()
    return channel0, sample_rate, n_channels, sample_width, None


def _write_wav(channel0: np.ndarray, sample_rate: int, n_channels: int, other) -> bytes:
    if n_channels == 1:
        interleaved = channel0.astype("<i2")
    else:
        frames = other.copy()
        frames[:, 0] = channel0
        interleaved = frames.reshape(-1).astype("<i2")

    buf = BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(n_channels)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(interleaved.tobytes())
    return buf.getvalue()


def message_to_bytes(message: str) -> bytes:
    payload = message.encode("utf-8")
    length = len(payload)
    header = MAGIC + struct.pack(">I", length)
    return header + payload


def bytes_to_message(data: bytes) -> str:
    if len(data) < HEADER_BYTES:
        raise ValueError("Not enough bytes to contain header")
    if data[:4] != MAGIC:
        raise ValueError(
            "Could not extract message from this audio. Please ensure this file contains hidden data."
        )
    length = struct.unpack(">I", data[4:8])[0]
    payload = data[HEADER_BYTES : HEADER_BYTES + length]
    if len(payload) < length:
        raise ValueError("Incomplete message data")
    return payload.decode("utf-8")


def bytes_to_bits(data: bytes) -> str:
    return "".join(format(b, "08b") for b in data)


def bits_to_bytes(bits: str) -> bytes:
    out = bytearray()
    for i in range(0, len(bits) // 8 * 8, 8):
        out.append(int(bits[i : i + 8], 2))
    return bytes(out)


def audio_capacity_bytes(duration_sec: float) -> int:
    """UI heuristic matching StegoHub: ~10 KB/sec."""
    return max(0, int(duration_sec * 10 * 1024))


def audio_pcm_capacity_bytes(num_samples: int) -> int:
    return max(0, (num_samples // 8) - HEADER_BYTES)


def encode_audio(audio_bytes: bytes, message: str, algorithm: str = "audio_phase") -> bytes:
    del algorithm  # unused — parity with TS
    channel0, sample_rate, n_channels, _, other = _read_wav_pcm(audio_bytes)
    message_bits = bytes_to_bits(message_to_bytes(message))
    if len(message_bits) > channel0.size:
        raise ValueError(
            f"Message too large for this audio file. Capacity: {channel0.size} bits, "
            f"Required: {len(message_bits)} bits"
        )

    pcm = channel0.astype(np.int16).copy()
    pcm_u = pcm.view(np.uint16)
    for i, bit_ch in enumerate(message_bits):
        pcm_u[i] = np.uint16((int(pcm_u[i]) & 0xFFFE) | int(bit_ch))

    return _write_wav(pcm, sample_rate, n_channels, other)


def decode_audio(audio_bytes: bytes, algorithm: str = "audio_phase") -> str:
    del algorithm
    channel0, *_rest = _read_wav_pcm(audio_bytes)
    pcm = channel0.astype(np.int16)

    header_bits = "".join(str(int(pcm[i]) & 1) for i in range(HEADER_BYTES * 8))
    header = bits_to_bytes(header_bits)
    if header[:4] != MAGIC:
        raise ValueError(
            "Could not extract message from this audio. Please ensure this file contains hidden data."
        )
    length = struct.unpack(">I", header[4:8])[0]
    total_bits = (HEADER_BYTES + length) * 8
    if total_bits > pcm.size:
        raise ValueError("Extracted message length exceeds audio capacity")

    all_bits = "".join(str(int(pcm[i]) & 1) for i in range(total_bits))
    return bytes_to_message(bits_to_bytes(all_bits))


def load_audio_meta(audio_bytes: bytes) -> dict:
    channel0, sample_rate, n_channels, sample_width, _ = _read_wav_pcm(audio_bytes)
    duration = channel0.size / float(sample_rate)
    return {
        "sample_rate": sample_rate,
        "channels": n_channels,
        "sample_width": sample_width,
        "samples": int(channel0.size),
        "duration_sec": duration,
        "capacity_bytes_ui": audio_capacity_bytes(duration),
        "capacity_bytes_pcm": audio_pcm_capacity_bytes(int(channel0.size)),
    }
