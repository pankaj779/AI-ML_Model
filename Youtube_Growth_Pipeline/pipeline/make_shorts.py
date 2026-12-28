#!/usr/bin/env python3
"""Cut vertical Shorts from a finished long video. Does not upload anything."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.paths import episode_work_dir, project_dir, root_dir  # noqa: E402

MAX_SHORT_SEC = 59.0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Make vertical Shorts from a finished video")
    parser.add_argument("--project", default="suraj-24-ghante")
    parser.add_argument("--lang", default="hi")
    parser.add_argument("--short", default=None, help="Only this Short id, e.g. 01")
    return parser.parse_args()


def duration(path: Path) -> float:
    raw = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
        text=True,
    )
    return float(json.loads(raw)["format"]["duration"])


def scene_windows(work: Path) -> dict[str, tuple[float, float]]:
    clips = sorted((work / "clips").glob("scene_*.mp4"))
    clips = [path for path in clips if path.name.count("_") == 1]
    if not clips:
        raise SystemExit(f"No scene clips in {work / 'clips'}. Render the long video first.")
    windows = {}
    cursor = 0.0
    for clip in clips:
        sid = clip.stem.split("_", 1)[1]
        length = duration(clip)
        windows[sid] = (cursor, cursor + length)
        cursor += length
    return windows


def cut_short(source: Path, start: float, end: float, title: str, out_path: Path) -> None:
    length = end - start
    if length > MAX_SHORT_SEC:
        end = start + MAX_SHORT_SEC
        length = MAX_SHORT_SEC
    # Keep the wide story readable: blurred fill behind the original frame.
    safe_title = title.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    font = root_dir() / "pipeline" / "assets" / "fonts" / "NotoSansDevanagari-Bold.ttf"
    font_opt = f":fontfile={font}" if font.exists() else ""
    vf = (
        "split[bg][fg];"
        "[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=18[bg];"
        "[fg]scale=1080:-2[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2,"
        f"drawtext=text='{safe_title}'{font_opt}:fontsize=54:fontcolor=white:borderw=4:bordercolor=black:"
        "x=(w-text_w)/2:y=160"
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(".part.mp4")
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-ss", f"{start:.3f}", "-i", str(source), "-t", f"{length:.3f}",
        "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(tmp),
    ]
    subprocess.run(cmd, check=True)
    tmp.replace(out_path)


def main() -> int:
    args = parse_args()
    pack_path = project_dir(args.project) / f"upload.{args.lang}.yaml"
    pack = yaml.safe_load(pack_path.read_text(encoding="utf-8"))
    source = root_dir() / pack["video"]["file"]
    if not source.exists():
        raise SystemExit(f"Long video not found: {source}")
    work = episode_work_dir(args.project, "part-01", args.lang)
    windows = scene_windows(work)
    out_dir = work / "shorts"
    made = 0
    for item in pack.get("shorts") or []:
        if args.short and item["id"] != args.short:
            continue
        scenes = [str(sid) for sid in item["scenes"]]
        missing = [sid for sid in scenes if sid not in windows]
        if missing:
            raise SystemExit(f"Short {item['id']} needs missing scenes: {missing}")
        start = windows[scenes[0]][0]
        end = windows[scenes[-1]][1]
        out = out_dir / f"short_{item['id']}.mp4"
        print(f"[short {item['id']}] {item['title']} ({end - start:.1f}s)")
        cut_short(source, start, end, item["title"], out)
        made += 1
    if not made:
        raise SystemExit("No Shorts matched.")
    print(f"Made {made} Shorts in {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
