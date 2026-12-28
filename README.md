<<<<<<< HEAD
# StegoPy

Python remake of **StegoHub** — secure multimedia steganography with AES-GCM encryption and SHA-256 integrity checks.

Built with **FastAPI**, SQLAlchemy (SQLite by default), Pillow/NumPy, and the `cryptography` library.

## Features (parity with StegoHub)

| Feature | Implementation |
|--------|----------------|
| Image LSB | R/G/B LSB, `<<<END>>>` marker |
| Image DCT | 8×8 blocks, JPEG Q-matrix, parity at coeff (4,5) |
| Audio | PCM Int16 LSB with `STGH` + BE length header (WAV). UI labels Phase/Echo map to the same engine (same as the TS app) |
| Encryption | PBKDF2-HMAC-SHA256 (200k) → AES-256-GCM; JSON `{salt,iv,ciphertext}` |
| Integrity | SHA-256 of stego file bytes |
| Auth | Email/password + JWT cookie |
| History | Saved encodes for signed-in users |
| Capacity meter | Live estimate before encode |

## Quick start

```bash
cd D:\Stegopy
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Open http://127.0.0.1:8000

| Route | Purpose |
|-------|---------|
| `/` | Landing page |
| `/workspace` | Encode / decode tools (`?tab=decode` supported) |
| `/auth` | Sign in / register (history) |
| `/profile` | Saved encode history |
| `/docs` | OpenAPI |

## Project layout

```
app/
  main.py              # FastAPI entry
  models.py            # User, FileRecord, StegoHistory
  routers/             # auth, stego, history, pages
  services/            # lsb, dct, audio, crypto, storage
  templates/           # landing, workspace, auth, profile
  static/              # CSS / JS
uploads/               # local file storage (gitignored)
```


## Notes

- Prefer **PNG** for LSB (lossless). JPEG recompression can destroy LSB payloads.
- Audio encode/decode expects **16-bit PCM WAV** input/output.
- Guest users can encode/decode; history requires sign-in.
=======
# Stegopy
Secure Image and Audio Steganography using Python, FastAPI and AES-GCM encryption.
>>>>>>> 9d8a2f2b0daf6b04832591cf36cba665ef10230b
