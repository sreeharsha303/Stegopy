from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.deps import get_optional_user
from app.models import User

router = APIRouter(tags=["pages"])
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent.parent / "templates"))


@router.get("/", response_class=HTMLResponse)
def home(request: Request, user: User | None = Depends(get_optional_user)):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"user": user, "active": "home"},
    )


@router.get("/workspace", response_class=HTMLResponse)
def workspace_page(
    request: Request,
    tab: str = "encode",
    user: User | None = Depends(get_optional_user),
):
    active_tab = "decode" if tab == "decode" else "encode"
    return templates.TemplateResponse(
        request=request,
        name="workspace.html",
        context={"user": user, "active": "workspace", "tab": active_tab},
    )


@router.get("/auth", response_class=HTMLResponse)
def auth_page(request: Request, user: User | None = Depends(get_optional_user)):
    return templates.TemplateResponse(
        request=request,
        name="auth.html",
        context={"user": user, "active": "auth"},
    )


@router.get("/profile", response_class=HTMLResponse)
def profile_page(request: Request, user: User | None = Depends(get_optional_user)):
    return templates.TemplateResponse(
        request=request,
        name="profile.html",
        context={"user": user, "active": "profile"},
    )
