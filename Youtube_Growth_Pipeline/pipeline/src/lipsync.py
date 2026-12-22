from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .languages import RHUBARB_RECOGNIZER
from .setup_talking import ensure_rhubarb


def mp3_to_wav(mp3_path: Path, wav_path: Path) -> Path:
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(mp3_path),
        "-ac",
        "1",
        "-ar",
        "16000",
        str(wav_path),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return wav_path


def run_rhubarb(
    wav_path: Path,
    out_json: Path,
    *,
    lang: str,
    dialog_text: str | None = None,
) -> dict:
    binary = ensure_rhubarb()
    out_json.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(binary),
        "-f",
        "json",
        "-o",
        str(out_json),
        "-r",
        RHUBARB_RECOGNIZER.get(lang, "phonetic"),
        "-q",
    ]
    dialog_path = None
    if dialog_text and lang == "en":
        dialog_path = out_json.with_suffix(".dialog.txt")
        dialog_path.write_text(dialog_text.strip() + "\n", encoding="utf-8")
        cmd.extend(["--dialogFile", str(dialog_path)])
    cmd.append(str(wav_path))

    # Rhubarb must run with its own folder as CWD so it can find res/.
    subprocess.run(cmd, check=True, cwd=str(binary.parent))
    return json.loads(out_json.read_text(encoding="utf-8"))


def mouth_at(cues: list[dict], t: float) -> str:
    current = "X"
    for cue in cues:
        start = float(cue.get("start", 0))
        end = float(cue.get("end", start))
        if start <= t < end:
            return str(cue.get("value", "X"))
        if t >= end:
            current = str(cue.get("value", current))
    return current
