#!/usr/bin/env python3
"""Prepare or upload one YouTube video, or its Shorts. Nothing uploads without --confirm-upload."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.paths import project_dir, root_dir  # noqa: E402
from src.youtube_api import (  # noqa: E402
    append_upload_log,
    get_youtube,
    require_channel,
    set_thumbnail,
    upload_video,
    wait_until_processed,
)

PRIVACY = ("private", "unlisted", "public")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="YouTube upload for the growth pipeline")
    parser.add_argument("--project", default="suraj-24-ghante")
    parser.add_argument("--lang", default="hi")
    parser.add_argument("--auth", action="store_true", help="Sign in to YouTube and stop")
    parser.add_argument("--shorts", action="store_true", help="Upload the prepared Shorts instead of the long video")
    parser.add_argument("--short", default=None, help="Upload only this Short id, e.g. 01")
    parser.add_argument("--privacy", choices=PRIVACY, default=None, help="Override the upload file privacy")
    parser.add_argument(
        "--confirm-upload",
        action="store_true",
        help="Required before anything is sent to YouTube",
    )
    return parser.parse_args()


def load_pack(project: str, lang: str) -> dict:
    path = project_dir(project) / f"upload.{lang}.yaml"
    if not path.exists():
        raise SystemExit(f"Missing upload pack: {path}")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def probe(path: Path) -> dict:
    raw = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height", "-show_entries", "format=duration",
            "-of", "json", str(path),
        ],
        text=True,
    )
    data = json.loads(raw)
    stream = data["streams"][0]
    return {
        "width": int(stream["width"]),
        "height": int(stream["height"]),
        "duration": float(data["format"]["duration"]),
    }


def resolve(rel: str) -> Path:
    path = Path(rel)
    return path if path.is_absolute() else root_dir() / path


def print_plan(kind: str, title: str, path: Path, privacy: str, extra: str = "") -> None:
    info = probe(path)
    print(f"{kind}: {title}")
    print(f"  file: {path}")
    print(f"  size: {info['width']}x{info['height']}, {info['duration']:.1f}s")
    print(f"  privacy if uploaded: {privacy}")
    if extra:
        print(f"  {extra}")


def short_jobs(pack: dict, project: str, lang: str, only: str | None) -> list[dict]:
    jobs = []
    for item in pack.get("shorts") or []:
        if only and item["id"] != only:
            continue
        path = root_dir() / "videos" / project / "part-01" / lang / "shorts" / f"short_{item['id']}.mp4"
        jobs.append({**item, "path": path})
    if only and not jobs:
        raise SystemExit(f"No Short id {only} in the upload pack")
    return jobs


def main() -> int:
    args = parse_args()
    pack = load_pack(args.project, args.lang)
    privacy = args.privacy or pack.get("privacy") or "private"
    if privacy not in PRIVACY:
        raise SystemExit(f"privacy must be one of {PRIVACY}")

    if args.auth:
        youtube = get_youtube()
        channel = require_channel(youtube, pack.get("channel_id"))
        print(f"Signed in to {channel['title']} ({channel['id']})")
        return 0

    if args.shorts or args.short:
        jobs = short_jobs(pack, args.project, args.lang, args.short)
        missing = [job["path"] for job in jobs if not job["path"].exists()]
        if missing:
            raise SystemExit(
                "Shorts are not made yet. Run:\n"
                f"  python make_shorts.py --project {args.project} --lang {args.lang}"
            )
        for job in jobs:
            info = probe(job["path"])
            if info["height"] < info["width"]:
                raise SystemExit(f"{job['path'].name} is not vertical, so YouTube will not treat it as a Short")
            if info["duration"] > 180:
                raise SystemExit(f"{job['path'].name} is longer than 3 minutes")
            print_plan("Short", job["title"], job["path"], privacy)
        if not args.confirm_upload:
            print("\nDry run only. Nothing was uploaded.")
            print("Upload later with --confirm-upload, and only after you say go.")
            return 0
    else:
        video = pack["video"]
        path = resolve(video["file"])
        if not path.exists():
            raise SystemExit(f"Video file not found: {path}")
        thumb = resolve(video["thumbnail"]) if video.get("thumbnail") else None
        print_plan("Video", video["title"], path, privacy, f"thumbnail: {thumb}")
        if thumb and not thumb.exists():
            raise SystemExit(f"Thumbnail not found: {thumb}")
        if not args.confirm_upload:
            print("\nDry run only. Nothing was uploaded.")
            print("Upload later with --confirm-upload, and only after you say go.")
            return 0
        jobs = []

    youtube = get_youtube()
    channel = require_channel(youtube, pack.get("channel_id"))
    print(f"Uploading to {channel['title']} ({channel['id']}) as {privacy}")

    common = dict(
        tags=list(pack["video"].get("tags") or []),
        category_id=str(pack.get("category_id") or "27"),
        privacy=privacy,
        language=pack.get("language") or args.lang,
        made_for_kids=bool(pack.get("made_for_kids", False)),
        contains_synthetic_media=bool(pack.get("contains_synthetic_media", True)),
    )

    if args.shorts or args.short:
        for job in jobs:
            description = (
                f"{job['title']}\n\nपूरी कहानी चैनल पर देखो।\n\n"
                "#Shorts #सूरज #HindiScience #एकसवाल"
            )
            video_id = upload_video(
                youtube,
                path=job["path"],
                title=job["title"],
                description=description,
                **common,
            )
            wait_until_processed(youtube, video_id)
            url = f"https://youtube.com/shorts/{video_id}"
            print(f"Uploaded Short {job['id']}: {url}")
            append_upload_log(f"{datetime.now():%Y-%m-%d %H:%M}  short {job['id']}  {privacy}  {url}")
        return 0

    video = pack["video"]
    path = resolve(video["file"])
    video_id = upload_video(
        youtube,
        path=path,
        title=video["title"],
        description=video["description"].strip(),
        **common,
    )
    wait_until_processed(youtube, video_id)
    thumb = resolve(video["thumbnail"]) if video.get("thumbnail") else None
    if thumb and thumb.exists():
        set_thumbnail(youtube, video_id, thumb)
    url = f"https://youtu.be/{video_id}"
    print(f"Uploaded: {url}")
    append_upload_log(f"{datetime.now():%Y-%m-%d %H:%M}  video  {privacy}  {url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
