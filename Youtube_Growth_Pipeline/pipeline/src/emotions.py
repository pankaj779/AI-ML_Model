from __future__ import annotations

# Free Edge TTS cannot do true acting styles, so emotion is mapped to
# rate / pitch / volume. This is the reliable free way to change tone.
EMOTION_PRESETS: dict[str, dict[str, str]] = {
    "neutral": {"rate": "+0%", "pitch": "+0Hz", "volume": "+0%"},
    "curious": {"rate": "+4%", "pitch": "+4Hz", "volume": "+2%"},
    "excited": {"rate": "+12%", "pitch": "+8Hz", "volume": "+8%"},
    "happy": {"rate": "+8%", "pitch": "+6Hz", "volume": "+4%"},
    "amazed": {"rate": "+6%", "pitch": "+7Hz", "volume": "+5%"},
    "calm": {"rate": "-6%", "pitch": "-2Hz", "volume": "-2%"},
    "serious": {"rate": "-8%", "pitch": "-3Hz", "volume": "+0%"},
    "sad": {"rate": "-12%", "pitch": "-6Hz", "volume": "-8%"},
    "whisper": {"rate": "-10%", "pitch": "-2Hz", "volume": "-18%"},
    "angry": {"rate": "+10%", "pitch": "+3Hz", "volume": "+12%"},
}

BOB_SPEED = {
    "neutral": 3.0,
    "curious": 3.4,
    "excited": 4.4,
    "happy": 3.8,
    "amazed": 3.6,
    "calm": 2.2,
    "serious": 2.4,
    "sad": 1.8,
    "whisper": 1.6,
    "angry": 4.6,
}


def normalize_emotion(value: str | None) -> str:
    emotion = (value or "neutral").strip().lower()
    return emotion if emotion in EMOTION_PRESETS else "neutral"


def tone_for(emotion: str | None) -> dict[str, str]:
    return dict(EMOTION_PRESETS[normalize_emotion(emotion)])


def bob_speed_for(emotion: str | None) -> float:
    return float(BOB_SPEED[normalize_emotion(emotion)])
