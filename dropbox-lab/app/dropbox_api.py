from __future__ import annotations

import dropbox
from dropbox.files import SearchOptions, WriteMode
from dropbox.sharing import SharedLinkSettings


def client(access_token: str) -> dropbox.Dropbox:
    return dropbox.Dropbox(oauth2_access_token=access_token)


def account_info(dbx: dropbox.Dropbox) -> dict:
    acc = dbx.users_get_current_account()
    return {
        "name": acc.name.display_name,
        "email": acc.email,
        "account_id": acc.account_id,
        "country": acc.country,
        "locale": acc.locale,
    }


def space_usage(dbx: dropbox.Dropbox) -> dict:
    u = dbx.users_get_space_usage()
    used = u.used
    if u.allocation.is_team():
        total = u.allocation.get_team().allocated
    else:
        total = u.allocation.get_individual().allocated
    return {
        "used": used,
        "total": total,
        "used_h": _fmt(used),
        "total_h": _fmt(total),
        "free_h": _fmt(total - used),
    }


def _fmt(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.1f} {unit}" if unit != "B" else f"{n} {unit}"
        n /= 1024
    return f"{n:.1f} PB"


def list_folder(dbx: dropbox.Dropbox, path: str) -> list[dict]:
    path = path or ""
    res = dbx.files_list_folder(path)
    items = []
    while True:
        for e in res.entries:
            items.append(
                {
                    "name": e.name,
                    "path": e.path_display,
                    "is_folder": isinstance(e, dropbox.files.FolderMetadata),
                    "size": getattr(e, "size", None),
                    "modified": str(getattr(e, "client_modified", "")),
                }
            )
        if not res.has_more:
            break
        res = dbx.files_list_folder_continue(res.cursor)
    items.sort(key=lambda x: (not x["is_folder"], x["name"].lower()))
    return items


def metadata(dbx: dropbox.Dropbox, path: str) -> dict:
    m = dbx.files_get_metadata(path)
    out = {
        "name": m.name,
        "path": m.path_display,
        "id": m.id,
        "is_folder": isinstance(m, dropbox.files.FolderMetadata),
    }
    if isinstance(m, dropbox.files.FileMetadata):
        out["size"] = m.size
        out["size_h"] = _fmt(m.size)
        out["modified"] = str(m.client_modified)
        out["content_hash"] = m.content_hash
    return out


def create_folder(dbx: dropbox.Dropbox, path: str) -> None:
    dbx.files_create_folder_v2(path)


def delete_path(dbx: dropbox.Dropbox, path: str) -> None:
    dbx.files_delete_v2(path)


def move_path(dbx: dropbox.Dropbox, from_path: str, to_path: str) -> None:
    dbx.files_move_v2(from_path, to_path)


def copy_path(dbx: dropbox.Dropbox, from_path: str, to_path: str) -> None:
    dbx.files_copy_v2(from_path, to_path)


def upload_file(dbx: dropbox.Dropbox, path: str, data: bytes, overwrite: bool = True) -> None:
    mode = WriteMode.overwrite if overwrite else WriteMode.add
    dbx.files_upload(data, path, mode=mode)


def download_file(dbx: dropbox.Dropbox, path: str) -> tuple[bytes, str]:
    meta, resp = dbx.files_download(path)
    return resp.content, meta.name


def create_shared_link(dbx: dropbox.Dropbox, path: str) -> str:
    try:
        link = dbx.sharing_create_shared_link_with_settings(path, SharedLinkSettings())
        return link.url
    except dropbox.exceptions.ApiError as e:
        if e.error.is_shared_link_already_exists():
            links = dbx.sharing_list_shared_links(path=path).links
            if links:
                return links[0].url
        raise


def list_shared_links(dbx: dropbox.Dropbox) -> list[dict]:
    res = dbx.sharing_list_shared_links()
    items = []
    for link in res.links:
        items.append(
            {
                "url": link.url,
                "name": link.name,
                "path": link.path_lower,
            }
        )
    return items


def search(dbx: dropbox.Dropbox, query: str, search_content: bool) -> list[dict]:
    opts = SearchOptions(filename_only=not search_content)
    res = dbx.files_search_v2(query=query, options=opts)
    matches = []
    for m in res.matches:
        md = m.metadata.get_metadata()
        if md is None:
            continue
        matches.append(
            {
                "name": md.name,
                "path": md.path_display,
                "is_folder": isinstance(md, dropbox.files.FolderMetadata),
            }
        )
    return matches