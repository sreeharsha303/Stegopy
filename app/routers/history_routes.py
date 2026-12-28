import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.deps import get_current_user
from app.models import StegoHistory, User
from app.schemas import FileOut, HistoryOut

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("", response_model=list[HistoryOut])
def list_history(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (
        db.query(StegoHistory)
        .options(
            joinedload(StegoHistory.stego_file),
            joinedload(StegoHistory.original_file),
        )
        .filter(StegoHistory.user_id == user.id)
        .order_by(StegoHistory.created_at.desc())
        .all()
    )
    result: list[HistoryOut] = []
    for row in rows:
        meta = None
        if row.metadata_json:
            try:
                meta = json.loads(row.metadata_json)
            except json.JSONDecodeError:
                meta = {"raw": row.metadata_json}
        result.append(
            HistoryOut(
                id=row.id,
                algorithm=row.algorithm,
                encrypted=row.encrypted,
                file_format=row.file_format,
                metadata=meta,
                created_at=row.created_at,
                stego_file=FileOut.model_validate(row.stego_file) if row.stego_file else None,
                original_file=FileOut.model_validate(row.original_file) if row.original_file else None,
            )
        )
    return result


@router.get("/{history_id}", response_model=HistoryOut)
def get_history(
    history_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    row = (
        db.query(StegoHistory)
        .options(
            joinedload(StegoHistory.stego_file),
            joinedload(StegoHistory.original_file),
        )
        .filter(StegoHistory.id == history_id, StegoHistory.user_id == user.id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="History item not found")
    meta = json.loads(row.metadata_json) if row.metadata_json else None
    return HistoryOut(
        id=row.id,
        algorithm=row.algorithm,
        encrypted=row.encrypted,
        file_format=row.file_format,
        metadata=meta,
        created_at=row.created_at,
        stego_file=FileOut.model_validate(row.stego_file) if row.stego_file else None,
        original_file=FileOut.model_validate(row.original_file) if row.original_file else None,
    )
