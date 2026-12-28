from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    username: str | None = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    email: EmailStr
    username: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class FileOut(BaseModel):
    id: str
    filename: str
    storage_key: str
    sha256: str
    size_bytes: int
    created_at: datetime

    model_config = {"from_attributes": True}


class HistoryOut(BaseModel):
    id: str
    algorithm: str
    encrypted: bool
    file_format: str
    metadata: dict[str, Any] | None = None
    created_at: datetime
    stego_file: FileOut | None = None
    original_file: FileOut | None = None


class CapacityOut(BaseModel):
    capacity_bytes: int
    message_bytes: int
    percent_used: float
    ok: bool


class EncodeResponse(BaseModel):
    algorithm: str
    file_format: Literal["image", "audio"]
    encrypted: bool
    sha256: str
    filename: str
    download_url: str
    history_id: str | None = None


class DecodeResponse(BaseModel):
    message: str
    encrypted: bool
    algorithm: str
    sha256: str
