"""Auth HTTP routes — register / login / logout / me."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app.gateway.auth import store as auth_store
from app.gateway.auth.deps import default_user_id, resolve_user_id

router = APIRouter(prefix="/api/auth", tags=["auth"])


class CredentialsRequest(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


def _set_auth_cookies(response: Response, access: str, csrf: str) -> None:
    response.set_cookie(
        key=auth_store.ACCESS_COOKIE,
        value=access,
        httponly=True,
        samesite="lax",
        max_age=auth_store.TOKEN_TTL_SECONDS,
        path="/",
    )
    response.set_cookie(
        key=auth_store.CSRF_COOKIE,
        value=csrf,
        httponly=False,
        samesite="lax",
        max_age=auth_store.TOKEN_TTL_SECONDS,
        path="/",
    )


def _clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(auth_store.ACCESS_COOKIE, path="/")
    response.delete_cookie(auth_store.CSRF_COOKIE, path="/")


@router.get("/status")
async def auth_status(request: Request) -> dict:
    bypass = auth_store.auth_bypass_enabled() and not auth_store.has_users()
    uid = resolve_user_id(request)
    return {
        "authenticated": bool(getattr(request.state, "authenticated", False)),
        "auth_bypass": bypass,
        "has_users": auth_store.has_users(),
        "user_id": uid if (getattr(request.state, "authenticated", False) or bypass) else None,
        "default_user_id": default_user_id(),
    }


@router.post("/register")
async def register(body: CredentialsRequest, response: Response) -> dict:
    try:
        user = auth_store.register_user(body.username, body.password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    access, csrf = auth_store.create_session(user.user_id)
    _set_auth_cookies(response, access, csrf)
    return {
        "user_id": user.user_id,
        "username": user.username,
        "created_at": user.created_at,
    }


@router.post("/login")
async def login(body: CredentialsRequest, response: Response) -> dict:
    try:
        user = auth_store.authenticate(body.username, body.password)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    access, csrf = auth_store.create_session(user.user_id)
    _set_auth_cookies(response, access, csrf)
    return {"user_id": user.user_id, "username": user.username}


@router.post("/logout")
async def logout(request: Request, response: Response) -> dict:
    access = request.cookies.get(auth_store.ACCESS_COOKIE)
    auth_store.revoke_session(access)
    _clear_auth_cookies(response)
    return {"ok": True}


@router.get("/me")
async def me(request: Request) -> dict:
    if getattr(request.state, "authenticated", False):
        uid = str(request.state.user_id)
        user = auth_store.get_user(uid)
        return {
            "user_id": uid,
            "username": user.username if user else uid,
            "authenticated": True,
            "auth_bypass": False,
        }
    if auth_store.auth_bypass_enabled() and not auth_store.has_users():
        uid = default_user_id()
        return {
            "user_id": uid,
            "username": uid,
            "authenticated": False,
            "auth_bypass": True,
        }
    raise HTTPException(status_code=401, detail="not authenticated")
