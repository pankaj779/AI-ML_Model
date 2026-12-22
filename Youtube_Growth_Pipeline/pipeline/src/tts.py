from __future__ import annotations

import asyncio
import time
from pathlib import Path

import edge_tts

FALLBACK_VOICES = {
    "en": ["en-US-GuyNeural", "en-IN-NeerjaNeural", "en-IN-PrabhatNeural"],
    "hi": ["hi-IN-MadhurNeural", "hi-IN-SwaraNeural"],
}


async def _save(text: str, voice: str, out_path: Path) -> None:
    communicate = edge_tts.Communicate(text=text.strip(), voice=voice)
    await communicate.save(str(out_path))


def _lang_guess(voice: str) -> str:
    return "hi" if voice.lower().startswith("hi-") else "en"


def synthesize(text: str, out_path: Path, voice: str = "en-US-GuyNeural") -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    voices = [voice] + [v for v in FALLBACK_VOICES[_lang_guess(voice)] if v != voice]
    last_err: Exception | None = None
    for attempt, candidate in enumerate(voices, start=1):
        for retry in range(1, 4):
            try:
                if out_path.exists():
                    out_path.unlink()
                asyncio.run(_save(text, candidate, out_path))
                if out_path.exists() and out_path.stat().st_size > 0:
                    if candidate != voice:
                        print(f"  TTS fallback voice: {candidate}")
                    return out_path
            except Exception as exc:  # noqa: BLE001
                last_err = exc
                wait = min(2 * retry, 6)
                print(f"  TTS retry {retry} with {candidate}: {exc}")
                time.sleep(wait)
    raise RuntimeError(f"TTS failed after retries: {last_err}")
