from __future__ import annotations

from typing import Any


DEFAULT_VOICES = {
    "sky_boy": {"en": "en-US-GuyNeural", "hi": "hi-IN-MadhurNeural"},
    "sky_guide": {"en": "en-IN-NeerjaNeural", "hi": "hi-IN-SwaraNeural"},
}


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def normalize_cast(characters_doc: dict[str, Any]) -> dict[str, Any]:
    """Support both old single-character sheets and new multi-character cast."""
    cast = _as_dict(characters_doc.get("characters"))
    if not cast and characters_doc.get("main_character"):
        main = _as_dict(characters_doc.get("main_character"))
        cast = {
            "sky_boy": {
                **main,
                "id": "sky_boy",
                "display_name": {
                    "en": main.get("name", "Sky Boy"),
                    "hi": main.get("name_hi", "स्काई"),
                },
            }
        }

    normalized: dict[str, dict[str, Any]] = {}
    for cid, raw in cast.items():
        item = _as_dict(raw)
        voices = _as_dict(item.get("voices")) or DEFAULT_VOICES.get(cid, {})
        display = item.get("display_name")
        if not isinstance(display, dict):
            display = {
                "en": item.get("name", cid),
                "hi": item.get("name_hi", item.get("name", cid)),
            }
        normalized[cid] = {
            **item,
            "id": cid,
            "voices": voices,
            "display_name": display,
        }

    main_id = characters_doc.get("main_character_id") or next(iter(normalized), "sky_boy")
    return {
        "main_character_id": main_id,
        "style_lock": (characters_doc.get("style_lock") or "").strip(),
        "characters": normalized,
    }


def get_character(cast_doc: dict[str, Any], speaker: str | None) -> dict[str, Any]:
    chars = cast_doc.get("characters") or {}
    cid = (speaker or cast_doc.get("main_character_id") or "sky_boy").strip()
    if cid not in chars:
        # Fall back to main character instead of crashing a whole render.
        cid = cast_doc.get("main_character_id") or next(iter(chars), "sky_boy")
    if cid not in chars:
        return {
            "id": "sky_boy",
            "name": "Sky Boy",
            "voices": DEFAULT_VOICES["sky_boy"],
            "display_name": {"en": "Sky Boy", "hi": "स्काई"},
        }
    return chars[cid]


def voice_for_character(
    cast_doc: dict[str, Any],
    speaker: str | None,
    lang: str,
    override: str | None = None,
) -> str:
    if override:
        return override
    character = get_character(cast_doc, speaker)
    voices = character.get("voices") or {}
    if voices.get(lang):
        return str(voices[lang])
    defaults = DEFAULT_VOICES.get(character.get("id", ""), {})
    if defaults.get(lang):
        return defaults[lang]
    return "hi-IN-MadhurNeural" if lang == "hi" else "en-US-GuyNeural"


def display_name(cast_doc: dict[str, Any], speaker: str | None, lang: str) -> str:
    character = get_character(cast_doc, speaker)
    names = character.get("display_name") or {}
    return str(names.get(lang) or names.get("en") or character.get("name") or character.get("id"))


def prompt_lock_for(cast_doc: dict[str, Any], speaker: str | None = None) -> str:
    character = get_character(cast_doc, speaker)
    style = cast_doc.get("style_lock", "")
    bits = [
        style,
        character.get("age_look", ""),
        f"hair: {character.get('hair', '')}" if character.get("hair") else "",
        f"outfit: {character.get('outfit', '')}" if character.get("outfit") else "",
        "consistent character",
    ]
    return ", ".join(b for b in bits if b)


def scene_lines(scene: dict[str, Any], cast_doc: dict[str, Any]) -> list[dict[str, str]]:
    """Normalize a scene into spoken lines with speaker + emotion."""
    raw_lines = scene.get("lines")
    lines: list[dict[str, str]] = []
    if isinstance(raw_lines, list) and raw_lines:
        for item in raw_lines:
            if not isinstance(item, dict):
                continue
            text = str(item.get("text") or item.get("narration") or "").strip()
            if not text:
                continue
            speaker = str(item.get("speaker") or scene.get("speaker") or cast_doc["main_character_id"])
            lines.append(
                {
                    "speaker": speaker,
                    "emotion": str(item.get("emotion") or scene.get("emotion") or "neutral"),
                    "text": text,
                }
            )
    if lines:
        return lines

    narration = str(scene.get("narration") or "").strip()
    if not narration:
        return []
    return [
        {
            "speaker": str(scene.get("speaker") or cast_doc["main_character_id"]),
            "emotion": str(scene.get("emotion") or "neutral"),
            "text": narration,
        }
    ]


def spoken_text(lines: list[dict[str, str]]) -> str:
    return " ".join(line["text"] for line in lines).strip()


def scene_on_screen(
    scene: dict[str, Any],
    lines: list[dict[str, str]],
    cast_doc: dict[str, Any],
) -> list[str]:
    """Who should be visible in this scene."""
    raw = scene.get("on_screen")
    ordered: list[str] = []
    if isinstance(raw, list) and raw:
        for item in raw:
            cid = str(item).strip()
            if cid and cid not in ordered:
                ordered.append(cid)
    for line in lines:
        cid = line.get("speaker") or cast_doc.get("main_character_id")
        if cid and cid not in ordered:
            ordered.append(str(cid))
    if not ordered:
        ordered.append(str(cast_doc.get("main_character_id") or "sky_boy"))
    # Keep staging readable: max 3 puppets.
    return ordered[:3]
