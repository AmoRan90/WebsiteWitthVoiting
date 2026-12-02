from __future__ import annotations

import urllib.parse
from pathlib import Path

import dropbox
from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates

from app import dropbox_api
from app.config import settings
from app.oauth_flow import finish_authorize, start_authorize
from app.session import clear_session, read_session

BASE = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE / "templates"))
templates.env.filters["urlquote"] = lambda s: urllib.parse.quote(str(s), safe="")

app = FastAPI(title="Dropbox Lab", version="1.0")


def _token(request: Request) -> str | None:
    sess = read_session(request)
    if not sess:
        return None
    return sess.get("access_token")


def _ctx(request: Request, **extra):
    return {"request": request, **extra}


def _flash(request: Request) -> str | None:
    return request.query_params.get("msg")


def _err(request: Request) -> str | None:
    return request.query_params.get("err")


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    if _token(request):
        return RedirectResponse("/dashboard", status_code=303)
    configured = bool(settings.DROPBOX_APP_KEY and settings.DROPBOX_APP_SECRET)
    return templates.TemplateResponse(
        "home.html",
        _ctx(request, configured=configured, msg=_flash(request), err=_err(request)),
    )


@app.get("/oauth/start")
def oauth_start(request: Request):
    if not settings.DROPBOX_APP_KEY:
        return RedirectResponse("/?err=Заполните+DROPBOX_APP_KEY+в+.env", status_code=303)
    response = RedirectResponse("", status_code=303)
    url = start_authorize(request, response)
    response.headers["location"] = url
    return response


@app.get("/oauth/callback")
def oauth_callback(request: Request, code: str | None = None, error: str | None = None):
    if error:
        return RedirectResponse(f"/?err={urllib.parse.quote(error)}", status_code=303)
    if not code:
        return RedirectResponse("/?err=Нет+кода+авторизации", status_code=303)
    response = RedirectResponse("/dashboard?msg=Вход+выполнен", status_code=303)
    try:
        finish_authorize(request, response, code)
    except ValueError as e:
        response = RedirectResponse(f"/?err={urllib.parse.quote(str(e))}", status_code=303)
    return response


@app.get("/logout")
def logout():
    r = RedirectResponse("/?msg=Выход", status_code=303)
    clear_session(r)
    return r


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    if not _token(request):
        return RedirectResponse("/", status_code=303)
    try:
        dbx = dropbox_api.client(_token(request))
        info = dropbox_api.account_info(dbx)
        space = dropbox_api.space_usage(dbx)
    except dropbox.exceptions.AuthError:
        r = RedirectResponse("/?err=Токен+недействителен", status_code=303)
        clear_session(r)
        return r
    return templates.TemplateResponse(
        "dashboard.html",
        _ctx(request, info=info, space=space, msg=_flash(request)),
    )


@app.get("/browse", response_class=HTMLResponse)
def browse(request: Request, path: str = ""):
    if not _token(request):
        return RedirectResponse("/", status_code=303)
    dbx = dropbox_api.client(_token(request))
    try:
        items = dropbox_api.list_folder(dbx, path)
    except dropbox.exceptions.ApiError as e:
        return RedirectResponse(
            f"/browse?err={urllib.parse.quote(str(e))}",
            status_code=303,
        )
    parent = "/" + "/".join(path.strip("/").split("/")[:-1]) if path and path != "/" else ""
    if parent == "/":
        parent = ""
    return templates.TemplateResponse(
        "browse.html",
        _ctx(request, path=path or "/", items=items, parent=parent, err=_err(request)),
    )


@app.post("/folders/create")
def folder_create(request: Request, parent: str = Form(""), name: str = Form(...)):
    if not _token(request):
        return RedirectResponse("/", status_code=303)
    parent = parent.rstrip("/")
    new_path = f"{parent}/{name}".replace("//", "/")
    dbx = dropbox_api.client(_token(request))
    try:
        dropbox_api.create_folder(dbx, new_path)
        msg = "Папка создана"
    except dropbox.exceptions.ApiError as e:
        msg = str(e)
    q = urllib.parse.urlencode({"path": parent or "/", "msg": msg})
    return RedirectResponse(f"/browse?{q}", status_code=303)


@app.post("/delete")
def delete_item(request: Request, path: str = Form(...), back: str = Form("/browse")):
    if not _token(request):
        return RedirectResponse("/", status_code=303)
    dbx = dropbox_api.client(_token(request))
    try:
        dropbox_api.delete_path(dbx, path)
        msg = "Удалено"
    except dropbox.exceptions.ApiError as e:
        msg = str(e)
    sep = "&" if "?" in back else "?"
    return RedirectResponse(f"{back}{sep}msg={urllib.parse.quote(msg)}", status_code=303)


@app.post("/move")
def move_item(
    request: Request,
    from_path: str = Form(...),
    to_path: str = Form(...),
    back: str = Form("/browse"),
):
    if not _token(request):
        return RedirectResponse("/", status_code=303)
    dbx = dropbox_api.client(_token(request))
    try:
        dropbox_api.move_path(dbx, from_path, to_path)
        msg = "Перемещено"
    except dropbox.exceptions.ApiError as e:
        msg = str(e)
    sep = "&" if "?" in back else "?"
    return RedirectResponse(f"{back}{sep}msg={urllib.parse.quote(msg)}", status_code=303)


@app.post("/copy")
def copy_item(
    request: Request,
    from_path: str = Form(...),
    to_path: str = Form(...),
    back: str = Form("/browse"),
):
    if not _token(request):
        return RedirectResponse("/", status_code=303)
    dbx = dropbox_api.client(_token(request))
    try:
        dropbox_api.copy_path(dbx, from_path, to_path)
        msg = "Скопировано"
    except dropbox.exceptions.ApiError as e:
        msg = str(e)
    sep = "&" if "?" in back else "?"
    return RedirectResponse(f"{back}{sep}msg={urllib.parse.quote(msg)}", status_code=303)


@app.post("/upload")
async def upload(
    request: Request,
    parent: str = Form(""),
    file: UploadFile = File(...),
    overwrite: str = Form("1"),
):
    if not _token(request):
        return RedirectResponse("/", status_code=303)
    parent = parent.rstrip("/")
    dest = f"{parent}/{file.filename}".replace("//", "/")
    data = await file.read()
    dbx = dropbox_api.client(_token(request))
    try:
        dropbox_api.upload_file(dbx, dest, data, overwrite=overwrite == "1")
        msg = "Файл загружен"
    except dropbox.exceptions.ApiError as e:
        msg = str(e)
    q = urllib.parse.urlencode({"path": parent or "/", "msg": msg})
    return RedirectResponse(f"/browse?{q}", status_code=303)


@app.get("/download")
def download(request: Request, path: str):
    if not _token(request):
        return RedirectResponse("/", status_code=303)
    dbx = dropbox_api.client(_token(request))
    try:
        content, name = dropbox_api.download_file(dbx, path)
    except dropbox.exceptions.ApiError as e:
        return RedirectResponse(f"/browse?err={urllib.parse.quote(str(e))}", status_code=303)
    return Response(
        content=content,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )


@app.get("/meta", response_class=HTMLResponse)
def meta(request: Request, path: str):
    if not _token(request):
        return RedirectResponse("/", status_code=303)
    dbx = dropbox_api.client(_token(request))
    try:
        info = dropbox_api.metadata(dbx, path)
    except dropbox.exceptions.ApiError as e:
        return RedirectResponse(f"/browse?err={urllib.parse.quote(str(e))}", status_code=303)
    return templates.TemplateResponse("meta.html", _ctx(request, info=info))


@app.get("/share", response_class=HTMLResponse)
def share_page(request: Request):
    if not _token(request):
        return RedirectResponse("/", status_code=303)
    dbx = dropbox_api.client(_token(request))
    links = dropbox_api.list_shared_links(dbx)
    return templates.TemplateResponse(
        "share.html",
        _ctx(request, links=links, msg=_flash(request), err=_err(request)),
    )


@app.post("/share/create")
def share_create(request: Request, path: str = Form(...)):
    if not _token(request):
        return RedirectResponse("/", status_code=303)
    dbx = dropbox_api.client(_token(request))
    try:
        url = dropbox_api.create_shared_link(dbx, path)
        q = urllib.parse.urlencode({"msg": f"Ссылка: {url}"})
        return RedirectResponse(f"/share?{q}", status_code=303)
    except dropbox.exceptions.ApiError as e:
        return RedirectResponse(f"/share?err={urllib.parse.quote(str(e))}", status_code=303)


@app.get("/search", response_class=HTMLResponse)
def search_page(request: Request, q: str = "", content: str = ""):
    if not _token(request):
        return RedirectResponse("/", status_code=303)
    results: list[dict] = []
    if q.strip():
        dbx = dropbox_api.client(_token(request))
        try:
            results = dropbox_api.search(dbx, q.strip(), search_content=content == "1")
        except dropbox.exceptions.ApiError as e:
            return templates.TemplateResponse(
                "search.html",
                _ctx(request, q=q, results=[], err=str(e)),
            )
    return templates.TemplateResponse(
        "search.html",
        _ctx(request, q=q, content_search=content == "1", results=results),
    )