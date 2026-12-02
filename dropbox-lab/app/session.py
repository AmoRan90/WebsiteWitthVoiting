import json
from typing import Any

from fastapi import Request
from itsdangerous import BadSignature, URLSafeTimedSerializer

from app.config import settings

_serializer = URLSafeTimedSerializer(settings.SECRET_KEY, salt="dropbox-lab")
COOKIE = "dropbox_lab"
MAX_AGE = 60 * 60 * 8


def save_session(response, data: dict[str, Any]) -> None:
    token = _serializer.dumps(data)
    response.set_cookie(
        COOKIE,
        token,
        max_age=MAX_AGE,
        httponly=True,
        samesite="lax",
    )


def read_session(request: Request) -> dict[str, Any] | None:
    raw = request.cookies.get(COOKIE)
    if not raw:
        return None
    try:
        data = _serializer.loads(raw, max_age=MAX_AGE)
        return data if isinstance(data, dict) else None
    except BadSignature:
        return None


def clear_session(response) -> None:
    response.delete_cookie(COOKIE)