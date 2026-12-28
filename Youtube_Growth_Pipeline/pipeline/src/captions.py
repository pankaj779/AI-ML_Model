"""On-screen text as an ASS subtitle file burned in by FFmpeg.

FFmpeg shapes Devanagari correctly on every OS. Pillow only does so when the
FriBiDi library is installed, which Windows does not include.
"""

from __future__ import annotations

import re
from pathlib import Path

MAX_CHARS = 62

HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,{font},42,&H00FFFFFF,&H00201418,&H90000000,-1,1,3.5,1.5,2,150,150,22,1
Style: Badge,{font},34,&H00FFFFFF,&H30302018,&H00000000,-1,3,10,0,7,36,36,30,1
Style: Banner,{font},38,&H00201418,&H1033C4FF,&H00000000,-1,3,12,0,8,120,120,34,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

NAME_COLORS = ("&H0066D9FF", "&H00FFC98A", "&H00B4A5FF")


def _stamp(seconds: float) -> str:
    cs = max(0, round(seconds * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _clean(text: str) -> str:
    return text.replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ")


def split_caption(text: str, limit: int = MAX_CHARS) -> list[str]:
    """Break a long line into short captions, preferring sentence and comma boundaries."""
    phrases = re.findall(r"[^।?!…,.—]+[।?!…,.—]*\s*", text) or [text]
    chunks: list[str] = []
    for phrase in phrases:
        if chunks and len(chunks[-1]) + len(phrase) <= limit:
            chunks[-1] += phrase
            continue
        words = phrase.split()
        current = ""
        for word in words:
            if current and len(current) + len(word) + 1 > limit:
                chunks.append(current)
                current = word
            else:
                current = f"{current} {word}".strip()
        chunks.append(current + " ")
    return [c.strip() for c in chunks if c.strip()]


def write_captions(
    out_path: Path,
    *,
    lang: str,
    timeline: list[dict],
    duration: float,
    name_colors: dict[str, str],
    badge: str | None = None,
    banner: str | None = None,
) -> None:
    font = "Noto Sans Devanagari" if lang == "hi" else "Noto Sans"
    events: list[str] = []

    def add(style: str, start: float, end: float, text: str) -> None:
        events.append(f"Dialogue: 0,{_stamp(start)},{_stamp(end)},{style},,0,0,0,,{text}")

    for line in timeline:
        chunks = split_caption(line["text"])
        total = sum(map(len, chunks))
        cursor = line["start"]
        for i, chunk in enumerate(chunks):
            end = cursor + (line["end"] - line["start"]) * len(chunk) / total
            text = _clean(chunk)
            if i == 0 and name_colors:
                text = f"{{\\c{name_colors[line['speaker']]}&}}{_clean(line['name'])}: {{\\c&H00FFFFFF&}}{text}"
            add("Caption", cursor, end, text)
            cursor = end
    if badge:
        add("Badge", 0, duration, _clean(badge))
    if banner:
        add("Banner", max(0.0, duration - 3.2), duration, _clean(banner))
    out_path.write_text(HEADER.format(font=font) + "\n".join(events) + "\n", encoding="utf-8")
