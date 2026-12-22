from __future__ import annotations

from typing import Any

SUPPORTED = ("en", "hi")

DEFAULT_VOICES = {
    "en": "en-US-GuyNeural",
    "hi": "hi-IN-MadhurNeural",
}

RHUBARB_RECOGNIZER = {
    "en": "pocketSphinx",
    "hi": "phonetic",
}


def normalize_lang(value: str | None) -> str:
    lang = (value or "en").strip().lower()
    if lang in {"both", "all"}:
        return "both"
    if lang not in SUPPORTED:
        raise SystemExit(f"Unsupported language '{value}'. Use: en, hi, both")
    return lang


def expand_langs(value: str | None) -> list[str]:
    lang = normalize_lang(value)
    return list(SUPPORTED) if lang == "both" else [lang]


def voice_for(project: dict[str, Any], lang: str, override: str | None = None) -> str:
    if override:
        return override
    voices = project.get("voices") or {}
    if isinstance(voices, dict) and voices.get(lang):
        return str(voices[lang])
    if lang == "en" and project.get("voice"):
        return str(project["voice"])
    return DEFAULT_VOICES[lang]


def script_for(project: dict[str, Any], lang: str, override: str | None = None) -> str:
    if override:
        return override
    scripts = project.get("scripts") or {}
    if isinstance(scripts, dict) and scripts.get(lang):
        return str(scripts[lang])
    parts = project.get("parts") or []
    if not parts:
        raise SystemExit("No parts in project.yaml and no --script given")
    part = parts[0]
    by_lang = part.get("script_files") or {}
    if isinstance(by_lang, dict) and by_lang.get(lang):
        return str(by_lang[lang])
    if lang == "en" and part.get("script_file"):
        return str(part["script_file"])
    raise SystemExit(f"No script configured for language '{lang}'")
