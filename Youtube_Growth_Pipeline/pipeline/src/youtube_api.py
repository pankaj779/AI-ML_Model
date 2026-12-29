"""YouTube login and upload helpers. Upload stays off until the owner confirms."""

from __future__ import annotations

import random
import time
from pathlib import Path
from typing import Any

from .paths import pipeline_dir, root_dir

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]
EXPECTED_CHANNEL_ID = "UCDCgPkbIPyxTcHIxvmshIzg"
SECRETS_DIR = pipeline_dir() / "secrets"
CLIENT_SECRET = SECRETS_DIR / "client_secret.json"
TOKEN_FILE = SECRETS_DIR / "token.json"

RETRIABLE_STATUS = {500, 502, 503, 504}
MAX_RETRIES = 8


def secrets_help() -> str:
    return (
        "Missing Google login file.\n"
        f"Save the Desktop client JSON as:\n  {CLIENT_SECRET}\n"
        "Steps are in README.md under YouTube upload."
    )


def get_youtube():
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise SystemExit(
            "YouTube upload needs extra packages. Run: pip install -r requirements.txt"
        ) from exc

    SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    creds = None
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CLIENT_SECRET.exists():
                raise SystemExit(secrets_help())
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES)
            creds = flow.run_local_server(port=0, prompt="consent")
        TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds)


def signed_in_channel(youtube) -> dict[str, str]:
    response = youtube.channels().list(part="id,snippet", mine=True).execute()
    items = response.get("items") or []
    if not items:
        raise SystemExit("This Google account has no YouTube channel.")
    channel = items[0]
    return {
        "id": channel["id"],
        "title": channel["snippet"].get("title") or "",
    }


def require_channel(youtube, expected_id: str = EXPECTED_CHANNEL_ID) -> dict[str, str]:
    channel = signed_in_channel(youtube)
    if channel["id"] != expected_id:
        raise SystemExit(
            "Signed in to the wrong channel.\n"
            f"Expected {expected_id}, got {channel['id']} ({channel['title']}).\n"
            "Sign in with the Google account that owns @EkSawalTV."
        )
    return channel


def _resumable(request) -> dict[str, Any]:
    from googleapiclient.errors import HttpError

    response = None
    retry = 0
    while response is None:
        try:
            _, response = request.next_chunk()
        except HttpError as err:
            if err.resp.status not in RETRIABLE_STATUS or retry >= MAX_RETRIES:
                raise
            retry += 1
            time.sleep(random.random() * (2**retry))
        except OSError:
            if retry >= MAX_RETRIES:
                raise
            retry += 1
            time.sleep(random.random() * (2**retry))
    if not response or "id" not in response:
        raise SystemExit(f"Upload finished without a video id: {response}")
    return response


def upload_video(
    youtube,
    *,
    path: Path,
    title: str,
    description: str,
    tags: list[str],
    category_id: str,
    privacy: str,
    language: str,
    made_for_kids: bool,
    contains_synthetic_media: bool,
) -> str:
    from googleapiclient.http import MediaFileUpload

    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": tags[:30],
            "categoryId": category_id,
            "defaultLanguage": language,
            "defaultAudioLanguage": language,
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": made_for_kids,
            "containsSyntheticMedia": contains_synthetic_media,
        },
    }
    media = MediaFileUpload(str(path), chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    uploaded = _resumable(request)
    return uploaded["id"]


def wait_until_processed(youtube, video_id: str, timeout_sec: int = 600) -> None:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        response = youtube.videos().list(part="processingDetails,status", id=video_id).execute()
        items = response.get("items") or []
        if items:
            status = (items[0].get("processingDetails") or {}).get("processingStatus")
            if status == "succeeded":
                return
            if status in {"failed", "terminated"}:
                raise SystemExit(f"YouTube could not process video {video_id}: {status}")
        time.sleep(8)
    print(f"Video {video_id} is uploaded. YouTube is still processing it.")


def set_thumbnail(youtube, video_id: str, thumbnail: Path) -> None:
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    try:
        youtube.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(str(thumbnail), mimetype="image/jpeg"),
        ).execute()
    except HttpError as err:
        print(f"Thumbnail was not set ({err.resp.status}). The video itself is uploaded.")
        print("Custom thumbnails need a phone-verified YouTube channel.")


def append_upload_log(line: str) -> None:
    log = root_dir() / "videos" / "upload_log.txt"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
