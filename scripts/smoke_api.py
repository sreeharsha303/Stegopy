import io
import json
import urllib.request

import numpy as np
from PIL import Image


def multipart(fields: dict, files: dict) -> tuple[bytes, str]:
    boundary = "----stegopybound"
    body = bytearray()
    for name, value in fields.items():
        body.extend(f"--{boundary}\r\n".encode())
        body.extend(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode())
        body.extend(str(value).encode())
        body.extend(b"\r\n")
    for name, (filename, data, ctype) in files.items():
        body.extend(f"--{boundary}\r\n".encode())
        body.extend(
            f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'.encode()
        )
        body.extend(f"Content-Type: {ctype}\r\n\r\n".encode())
        body.extend(data)
        body.extend(b"\r\n")
    body.extend(f"--{boundary}--\r\n".encode())
    return bytes(body), boundary


def post(url: str, fields: dict, files: dict) -> dict:
    data, boundary = multipart(fields, files)
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())


def main() -> None:
    print("health", urllib.request.urlopen("http://127.0.0.1:8000/api/health").read().decode())
    arr = np.random.randint(0, 255, (64, 64, 3), dtype=np.uint8)
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    png = buf.getvalue()

    enc = post(
        "http://127.0.0.1:8000/api/stego/encode",
        {"message": "hello-api", "algorithm": "lsb"},
        {"file": ("c.png", png, "image/png")},
    )
    print("encode", enc["sha256"][:16], enc["download_url"])
    with urllib.request.urlopen("http://127.0.0.1:8000" + enc["download_url"]) as resp:
        stego = resp.read()
    dec = post(
        "http://127.0.0.1:8000/api/stego/decode",
        {"algorithm": "lsb"},
        {"file": ("e.png", stego, "image/png")},
    )
    print("decode", dec)


if __name__ == "__main__":
    main()
