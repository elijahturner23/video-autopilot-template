"""Google Drive access with your own account (OAuth refresh token).

Needs env: GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GOOGLE_REFRESH_TOKEN.
"""
import html
import io
import os
import re
from functools import lru_cache

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload, MediaIoBaseUpload

FOLDER = "application/vnd.google-apps.folder"
DOC = "application/vnd.google-apps.document"


@lru_cache
def svc():
    creds = Credentials(
        None,
        refresh_token=os.environ["GOOGLE_REFRESH_TOKEN"],
        client_id=os.environ["GOOGLE_CLIENT_ID"],
        client_secret=os.environ["GOOGLE_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token",
        scopes=["https://www.googleapis.com/auth/drive"],
    )
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def children(folder_id, mime=None):
    q = f"'{folder_id}' in parents and trashed = false"
    if mime:
        q += f" and mimeType {'contains' if mime.endswith('/') else '='} '{mime}'"
    out, token = [], None
    while True:
        r = svc().files().list(q=q, fields="nextPageToken, files(id, name, mimeType, size, modifiedTime, webViewLink, videoMediaMetadata)",
                               pageToken=token, orderBy="createdTime").execute()
        out += r["files"]
        token = r.get("nextPageToken")
        if not token:
            return out


def download(file_id, path):
    req = svc().files().get_media(fileId=file_id)
    with open(path, "wb") as f:
        dl = MediaIoBaseDownload(f, req, chunksize=64 * 1024 * 1024)
        done = False
        while not done:
            _, done = dl.next_chunk()
    return path


def upload(path, parent, name=None, mime="video/mp4"):
    media = MediaFileUpload(str(path), mimetype=mime, resumable=True, chunksize=32 * 1024 * 1024)
    return svc().files().create(body={"name": name or os.path.basename(path), "parents": [parent]},
                                media_body=media, fields="id, webViewLink").execute()


def replace(file_id, path, mime="video/mp4"):
    media = MediaFileUpload(str(path), mimetype=mime, resumable=True)
    return svc().files().update(fileId=file_id, media_body=media, fields="id, webViewLink").execute()


def make_folder(name, parent):
    return svc().files().create(body={"name": name, "mimeType": FOLDER, "parents": [parent]},
                                fields="id, webViewLink").execute()


def write_doc(name, parent, text, doc_id=None, description=None):
    """Create (or overwrite) a Google Doc so it can be edited in the browser.

    `description` is hidden metadata; we keep Claude's original caption there.
    """
    media = doc_media(text)
    body = {"description": description} if description is not None else {}
    if doc_id:
        return svc().files().update(fileId=doc_id, body=body, media_body=media).execute()
    return svc().files().create(body={"name": name, "mimeType": DOC, "parents": [parent], **body},
                                media_body=media, fields="id, webViewLink").execute()


def get(file_id, fields="name, description, appProperties"):
    return svc().files().get(fileId=file_id, fields=fields).execute()


def set_props(file_id, props):
    return svc().files().update(fileId=file_id, body={"appProperties": props}).execute()


def doc_media(text):
    """The text as HTML with every non-ASCII character escaped. Drive reads a plain-text *update* of a Doc as
    Latin-1 whatever charset it is given ("50–70%" became "50â€“70%"), so nothing non-ASCII is sent at all."""
    lines = (html.escape(line, quote=False) for line in text.split("\n"))
    body = '<html><head><meta charset="utf-8"></head><body><p>' + "<br>".join(lines) + "</p></body></html>"
    return MediaIoBaseUpload(io.BytesIO(body.encode("ascii", "xmlcharrefreplace")), mimetype="text/html")


def unmangle(text):
    """Undo UTF-8 that was read as Windows-1252 (docs written before doc_media): "â€“" -> "–"."""
    if not re.search("[\u00c2-\u00c3\u00e2][\u0080-\u00bf\u2018-\u203a\u0152-\u0178\u20ac]", text):
        return text
    try:
        return text.encode("cp1252").decode("utf-8")
    except UnicodeError:
        return text


def read_doc(doc_id):
    data = svc().files().export(fileId=doc_id, mimeType="text/plain").execute()
    return unmangle(data.decode("utf-8-sig").strip())


def move(file_id, new_parent):
    old = ",".join(svc().files().get(fileId=file_id, fields="parents").execute()["parents"])
    return svc().files().update(fileId=file_id, addParents=new_parent, removeParents=old,
                                fields="id").execute()
