from __future__ import annotations

import dropbox
from dropbox import DropboxOAuth2Flow
from fastapi import Request, Response

from app.config import settings
from app.session import _serializer, save_session

OAUTH_COOKIE = "dropbox_oauth_csrf"
CSRF_KEY = "dropbox-auth-csrf"


class _OAuthSession:
    """Minimal session backend for DropboxOAuth2Flow."""

    def __init__(self, data: dict | None = None):
        self._data = data or {}

    def __getitem__(self, key: str):
        return self._data[key]

    def __setitem__(self, key: str, value):
        self._data[key] = value

    def get(self, key: str, default=None):
        return self._data.get(key, default)


def _read_oauth_session(request: Request) -> _OAuthSession:
    raw = request.cookies.get(OAUTH_COOKIE)
    if not raw:
        return _OAuthSession()
    try:
        data = _serializer.loads(raw, max_age=600)
        return _OAuthSession(data if isinstance(data, dict) else {})
    except Exception:
        return _OAuthSession()


def _write_oauth_session(response: Response, sess: _OAuthSession) -> None:
    token = _serializer.dumps(sess._data)
    response.set_cookie(OAUTH_COOKIE, token, max_age=600, httponly=True, samesite="lax")


def build_flow(request: Request) -> tuple[DropboxOAuth2Flow, _OAuthSession]:
    sess = _read_oauth_session(request)
    flow = DropboxOAuth2Flow(
        settings.DROPBOX_APP_KEY,
        settings.DROPBOX_APP_SECRET,
        settings.DROPBOX_REDIRECT_URI,
        sess,
        CSRF_KEY,
        token_access_type="offline",
    )
    return flow, sess


def start_authorize(request: Request, response: Response) -> str:
    flow, sess = build_flow(request)
    url = flow.start()
    _write_oauth_session(response, sess)
    return url


def finish_authorize(request: Request, response: Response, code: str) -> dict:
    flow, sess = build_flow(request)
    try:
        oauth = flow.finish(code)
    except dropbox.oauth.BadStateException as e:
        raise ValueError("OAuth state mismatch — начните вход заново") from e
    except dropbox.oauth.NotApprovedException as e:
        raise ValueError("Доступ к Dropbox не разрешён") from e
    finally:
        _write_oauth_session(response, sess)

    data = {
        "access_token": oauth.access_token,
        "refresh_token": oauth.refresh_token,
        "account_id": oauth.account_id,
    }
    save_session(response, data)
    response.delete_cookie(OAUTH_COOKIE)
    return data