"""ASGI middleware — set request.state.user_id from cookies / bypass."""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.gateway.auth import store as auth_store
from app.gateway.auth.deps import default_user_id


class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:  # type: ignore[no-untyped-def]
        access = request.cookies.get(auth_store.ACCESS_COOKIE)
        user_id = auth_store.resolve_session(access)
        if user_id:
            request.state.user_id = user_id
            request.state.authenticated = True
        elif auth_store.auth_bypass_enabled() and not auth_store.has_users():
            request.state.user_id = default_user_id()
            request.state.authenticated = False
            request.state.auth_bypass = True
        else:
            request.state.user_id = None
            request.state.authenticated = False
            request.state.auth_bypass = False
        return await call_next(request)
