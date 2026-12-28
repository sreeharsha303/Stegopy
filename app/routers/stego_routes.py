import json
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_optional_user
from app.models import FileRecord, StegoHistory, User
from app.schemas import CapacityOut, DecodeResponse, EncodeResponse
from app.services import stego as stego_service
from app.services.crypto_service import sha256_bytes
from app.services.storage import read_bytes, resolve_path, save_bytes

router = APIRouter(prefix="/api/stego", tags=["stego"])


@router.post("/capacity", response_model=CapacityOut)
async def capacity(
    file: UploadFile = File(...),
    algorithm: str = Form("lsb"),
    message: str = Form(""),
):
    data = await file.read()
    try:
        file_format = stego_service.detect_format(file.filename or "file", file.content_type)
        algo = stego_service.StegoAlgorithm(algorithm)
        cap = stego_service.capacity_for(data, file_format, algo)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    msg_bytes = len(message.encode("utf-8"))
    percent = (msg_bytes / cap * 100) if cap else 100.0
    return CapacityOut(
        capacity_bytes=cap,
        message_bytes=msg_bytes,
        percent_used=round(percent, 2),
        ok=msg_bytes <= cap,
    )


@router.post("/encode", response_model=EncodeResponse)
async def encode(
    file: UploadFile = File(...),
    message: str = Form(...),
    algorithm: str = Form("lsb"),
    password: str | None = Form(None),
    save_history: bool = Form(True),
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    if not message:
        raise HTTPException(status_code=400, detail="Message is required")

    data = await file.read()
    try:
        file_format = stego_service.detect_format(file.filename or "file", file.content_type)
        algo = stego_service.StegoAlgorithm(algorithm)
        stego_bytes, encrypted, ext, digest = stego_service.encode(
            data, message, algo, file_format, password or None
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    out_name = f"encoded_{int(datetime.utcnow().timestamp())}.{ext}"
    history_id = None
    storage_key = ""

    if user and save_history:
        orig_key, orig_hash, orig_size = save_bytes(
            data, user.id, file.filename or f"original.{ext}", kind="original"
        )
        original = FileRecord(
            user_id=user.id,
            filename=file.filename or "original",
            storage_key=orig_key,
            sha256=orig_hash,
            size_bytes=orig_size,
        )
        db.add(original)
        db.flush()

        stego_key, stego_hash, stego_size = save_bytes(stego_bytes, user.id, out_name, kind="stego")
        storage_key = stego_key
        stego_row = FileRecord(
            user_id=user.id,
            filename=out_name,
            storage_key=stego_key,
            sha256=stego_hash,
            size_bytes=stego_size,
        )
        db.add(stego_row)
        db.flush()

        history = StegoHistory(
            user_id=user.id,
            original_file_id=original.id,
            stego_file_id=stego_row.id,
            algorithm=algo.value,
            encrypted=encrypted,
            file_format=file_format.value,
            metadata_json=json.dumps(
                {"filename": out_name, "hash": digest, "fileFormat": file_format.value}
            ),
        )
        db.add(history)
        db.commit()
        db.refresh(history)
        history_id = history.id
        download_url = f"/api/stego/download/{stego_key}?kind=stego"
    else:
        # ephemeral save under anonymous folder
        storage_key, digest, _ = save_bytes(stego_bytes, "anonymous", out_name, kind="stego")
        download_url = f"/api/stego/download/{storage_key}?kind=stego"

    return EncodeResponse(
        algorithm=algo.value,
        file_format=file_format.value,
        encrypted=encrypted,
        sha256=digest,
        filename=out_name,
        download_url=download_url,
        history_id=history_id,
    )


@router.post("/decode", response_model=DecodeResponse)
async def decode(
    file: UploadFile = File(...),
    algorithm: str | None = Form(None),
    password: str | None = Form(None),
):
    data = await file.read()
    try:
        file_format = stego_service.detect_format(file.filename or "file", file.content_type)
        algo = stego_service.StegoAlgorithm(algorithm) if algorithm else None
        message, encrypted, used = stego_service.decode(data, algo, file_format, password or None)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return DecodeResponse(
        message=message,
        encrypted=encrypted,
        algorithm=used,
        sha256=sha256_bytes(data),
    )


@router.get("/download/{storage_key:path}")
def download(storage_key: str, kind: str = "stego"):
    try:
        path = resolve_path(storage_key, kind=kind)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FileResponse(path, filename=path.name)
