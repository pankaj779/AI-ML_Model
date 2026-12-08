from __future__ import annotations

import json
import subprocess
from pathlib import Path


def run(cmd: list[str]) -> None:
    print(" ", " ".join(cmd[:8]), "…")
    subprocess.run(cmd, check=True)


def media_duration(path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "json",
        str(path),
    ]
    out = subprocess.check_output(cmd, text=True)
    data = json.loads(out)
    return float(data["format"]["duration"])


def make_zoomed_clip(
    image: Path,
    audio: Path,
    out_mp4: Path,
    *,
    width: int = 1280,
    height: int = 720,
    fps: int = 30,
    zoom_end: float = 1.12,
) -> Path:
    """Ken Burns style slow zoom over still + narration audio."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    duration = media_duration(audio)
    frames = max(int(duration * fps) + 1, fps)
    # zoom increases linearly from 1 to zoom_end
    z_expr = f"min(1+({zoom_end}-1)*on/{frames},{zoom_end})"
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},"
        f"zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        f":d={frames}:s={width}x{height}:fps={fps},"
        f"format=yuv420p"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-loop",
        "1",
        "-i",
        str(image),
        "-i",
        str(audio),
        "-vf",
        vf,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "libx264",
        "-tune",
        "stillimage",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    run(cmd)
    return out_mp4


def concat_clips(clips: list[Path], out_mp4: Path) -> Path:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    list_file = out_mp4.with_suffix(".txt")
    lines = [f"file '{c.resolve().as_posix()}'" for c in clips]
    list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    # Re-encode on concat to avoid non-monotonic audio DTS from raw stream copy.
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(list_file),
        "-c:v",
        "libx264",
        "-c:a",
        "aac",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    run(cmd)
    return out_mp4
