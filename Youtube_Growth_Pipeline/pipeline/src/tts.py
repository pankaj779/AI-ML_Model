from __future__ import annotations

import asyncio
from pathlib import Path

import edge_tts


async def _save(text: str, voice: str, out_path: Path) -> None:
    communicate = edge_tts.Communicate(text=text.strip(), voice=voice)
    await communicate.save(str(out_path))


def synthesize(text: str, out_path: Path, voice: str = "en-US-GuyNeural") -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    asyncio.run(_save(text, voice, out_path))
    return out_path
