from __future__ import annotations

import asyncio
import hashlib
import time
from pathlib import Path

import edge_tts

MAX_ATTEMPTS = 6


def synthesize(text: str, cache_dir: Path, voice: str, tone: dict[str, str]) -> Path:
    """Speak one line. Identical lines are cached so a re-run only makes what is missing."""
    key = "|".join([voice, tone["rate"], tone["pitch"], tone["volume"], text])
    out_path = cache_dir / f"{hashlib.sha1(key.encode('utf-8')).hexdigest()[:16]}.mp3"
    if out_path.exists():
        return out_path

    tmp = out_path.with_suffix(".part")
    error = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            asyncio.run(edge_tts.Communicate(text=text, voice=voice, **tone).save(str(tmp)))
            if tmp.stat().st_size > 0:
                tmp.replace(out_path)
                return out_path
            error = "empty audio"
        except Exception as exc:  # noqa: BLE001 - edge-tts raises many network error types
            error = str(exc)[:160]
        print(f"  voice attempt {attempt} failed: {error}")
        time.sleep(3 * attempt)
    # Switching to another voice would change the character's identity mid-video, so stop instead.
    raise SystemExit(f"Voice {voice} is not responding ({error}). Run the same command again to continue.")
