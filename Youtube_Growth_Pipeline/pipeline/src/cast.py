from __future__ import annotations

from typing import Any

from .emotions import normalize_emotion
from .languages import DEFAULT_VOICES

MAX_ON_SCREEN = 3


def normalize_cast(doc: dict[str, Any]) -> dict[str, Any]:
    characters = {
        cid: {**(raw or {}), "id": cid} for cid, raw in (doc.get("characters") or {}).items()
    }
    if not characters:
        raise SystemExit("characters.yaml needs a 'characters:' section with at least one character")
    return {
        "main": doc.get("main_character_id") or next(iter(characters)),
        "style_lock": (doc.get("style_lock") or "").strip(),
        "characters": characters,
    }


def get_character(cast: dict[str, Any], cid: str) -> dict[str, Any]:
    try:
        return cast["characters"][cid]
    except KeyError:
        known = ", ".join(cast["characters"])
        raise SystemExit(f"Unknown character '{cid}' in script. characters.yaml has: {known}") from None


def voice_for(cast: dict[str, Any], cid: str, lang: str, override: str | None = None) -> str:
    voices = get_character(cast, cid).get("voices") or {}
    return override or voices.get(lang) or DEFAULT_VOICES[lang]


def display_name(cast: dict[str, Any], cid: str, lang: str) -> str:
    names = get_character(cast, cid).get("display_name") or {}
    return str(names.get(lang) or names.get("en") or cid)


def character_prompt(cast: dict[str, Any], scene_prompt: str) -> str:
    """Image prompt for --simple mode, where the main character is part of the picture."""
    main = get_character(cast, cast["main"])
    parts = [cast["style_lock"], main.get("age_look"), main.get("hair"), main.get("outfit"), scene_prompt]
    return ", ".join(p for p in parts if p)


def scene_lines(scene: dict[str, Any], cast: dict[str, Any]) -> list[dict[str, Any]]:
    """Read a scene's dialogue.

    A line is either a mapping (speaker, emotion, text, pause) or the short form
    [speaker, emotion, text] / [speaker, emotion, text, pause].
    """
    raw_lines = scene.get("lines") or [
        {"speaker": scene.get("speaker"), "emotion": scene.get("emotion"), "text": scene.get("narration")}
    ]
    lines = []
    for raw in raw_lines:
        if isinstance(raw, list):
            raw = dict(zip(("speaker", "emotion", "text", "pause"), raw))
        text = str(raw.get("text") or "").strip()
        if not text:
            raise SystemExit(f"Scene {scene.get('id')} has a line without text")
        speaker = str(raw.get("speaker") or cast["main"])
        get_character(cast, speaker)
        lines.append({
            "speaker": speaker,
            "emotion": normalize_emotion(raw.get("emotion")),
            "text": text,
            "pause": float(raw.get("pause") or 0),
        })
    return lines


def on_screen(scene: dict[str, Any], lines: list[dict[str, Any]], cast: dict[str, Any]) -> list[str]:
    """Visible characters, left to right. Speakers are always included.

    Order follows characters.yaml, so nobody swaps sides between scenes.
    """
    wanted = {*(scene.get("on_screen") or []), *(line["speaker"] for line in lines)}
    for cid in wanted:
        get_character(cast, cid)
    ordered = [cid for cid in cast["characters"] if cid in wanted]
    if len(ordered) > MAX_ON_SCREEN:
        raise SystemExit(f"Scene {scene.get('id')} shows {len(ordered)} characters; the limit is {MAX_ON_SCREEN}")
    return ordered
