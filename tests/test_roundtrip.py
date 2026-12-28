"""Basic encode/decode round-trip checks."""

from io import BytesIO

import numpy as np
from PIL import Image

from app.services import audio_stego, dct, lsb
from app.services.crypto_service import decrypt_with_password, encrypt_with_password
from app.services.stego import FileFormat, StegoAlgorithm, decode, encode


def _make_png(w=64, h=64) -> bytes:
    arr = np.random.randint(0, 255, (h, w, 3), dtype=np.uint8)
    img = Image.fromarray(arr, mode="RGB")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_wav(seconds=1.0, rate=8000) -> bytes:
    n = int(seconds * rate)
    t = np.linspace(0, seconds, n, endpoint=False)
    samples = (0.2 * np.sin(2 * np.pi * 440 * t) * 32767).astype("<i2")
    import wave

    buf = BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(samples.tobytes())
    return buf.getvalue()


def test_lsb_roundtrip():
    msg = "hello stegopy"
    stego = lsb.encode_lsb(_make_png(), msg)
    assert lsb.decode_lsb(stego) == msg


def test_dct_roundtrip():
    msg = "dct-ok"
    stego = dct.encode_dct(_make_png(128, 128), msg)
    assert dct.decode_dct(stego) == msg


def test_audio_roundtrip():
    msg = "audio secret"
    stego = audio_stego.encode_audio(_make_wav(), msg, "audio_phase")
    assert audio_stego.decode_audio(stego, "audio_echo") == msg


def test_crypto_payload():
    payload = encrypt_with_password("pass123", "secret")
    assert decrypt_with_password("pass123", payload) == "secret"


def test_orchestrator_encrypted_image():
    cover = _make_png()
    stego, encrypted, ext, digest = encode(
        cover, "top secret", StegoAlgorithm.LSB, FileFormat.IMAGE, password="pw"
    )
    assert encrypted and ext == "png" and len(digest) == 64
    message, was_enc, used = decode(stego, StegoAlgorithm.LSB, FileFormat.IMAGE, password="pw")
    assert message == "top secret" and was_enc and used == "lsb"
