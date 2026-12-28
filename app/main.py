from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import init_db
from app.routers import auth_routes, history_routes, pages, stego_routes

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="Secure multimedia steganography with AES-GCM and SHA-256 integrity checks.",
    version="1.0.0",
)

static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

app.include_router(pages.router)
app.include_router(auth_routes.router)
app.include_router(stego_routes.router)
app.include_router(history_routes.router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.app_name}
