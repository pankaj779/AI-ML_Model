from __future__ import annotations

# Edge TTS rejects acting styles, so emotion is mapped to
# (rate %, pitch Hz, volume %).
EMOTION_TONES: dict[str, tuple[int, int, int]] = {
    "neutral": (0, 0, 0),
    "curious": (4, 4, 2),
    "excited": (12, 8, 8),
    "happy": (8, 6, 4),
    "amazed": (6, 7, 5),
    "calm": (-6, -2, 0),
    "serious": (-8, -3, 0),
    "sad": (-12, -6, -6),
    "whisper": (-10, -2, -15),
    "scared": (10, 10, 4),
    "angry": (10, 3, 12),
}


def normalize_emotion(value: str | None) -> str:
    emotion = (value or "neutral").strip().lower()
    if emotion not in EMOTION_TONES:
        raise SystemExit(f"Unknown emotion '{value}'. Use one of: {', '.join(EMOTION_TONES)}")
    return emotion


def tone_for(emotion: str | None, tune: dict[str, int] | None = None) -> dict[str, str]:
    """Combine the emotion with a character's own permanent voice tuning."""
    rate, pitch, volume = EMOTION_TONES[normalize_emotion(emotion)]
    tune = tune or {}
    return {
        "rate": f"{rate + int(tune.get('rate', 0)):+d}%",
        "pitch": f"{pitch + int(tune.get('pitch', 0)):+d}Hz",
        "volume": f"{volume + int(tune.get('volume', 0)):+d}%",
    }
