from __future__ import annotations

import math
from typing import Any

from PIL import Image, ImageDraw


SKIN = (255, 224, 196, 255)
INK = (35, 35, 48, 255)
WHITE = (250, 250, 250, 255)

LOOKS: dict[str, dict[str, Any]] = {
    "sky_boy": {
        "hair": (32, 32, 42, 255),
        "outfit": (46, 104, 176, 255),
        "shirt": (245, 245, 245, 255),
        "pants": (52, 64, 86, 255),
        "shoes": (40, 40, 48, 255),
        "hair_style": "short",
        "outfit_style": "jacket",
    },
    "sky_guide": {
        "hair": (58, 40, 46, 255),
        "outfit": (126, 188, 230, 255),
        "shirt": (236, 246, 255, 255),
        "pants": (70, 78, 110, 255),
        "shoes": (55, 50, 60, 255),
        "hair_style": "long",
        "outfit_style": "hoodie",
    },
}


def look_for(character_id: str, character: dict[str, Any] | None = None) -> dict[str, Any]:
    base = dict(LOOKS.get(character_id) or LOOKS["sky_boy"])
    character = character or {}
    outfit = str(character.get("outfit") or "").lower()
    hair = str(character.get("hair") or "").lower()
    if "hoodie" in outfit:
        base["outfit_style"] = "hoodie"
    if "long" in hair or "shoulder" in hair:
        base["hair_style"] = "long"
    return base


def _mouth(shape: str, size: tuple[int, int] = (54, 28)) -> Image.Image:
    from .talking import draw_mouth

    return draw_mouth(shape, size=size)


def _limb(
    draw: ImageDraw.ImageDraw,
    start: tuple[float, float],
    angle_deg: float,
    length: float,
    width: int,
    color: tuple[int, int, int, int],
) -> tuple[float, float]:
    rad = math.radians(angle_deg)
    end = (start[0] + length * math.sin(rad), start[1] + length * math.cos(rad))
    draw.line([start, end], fill=color, width=width)
    r = width // 2
    draw.ellipse((start[0] - r, start[1] - r, start[0] + r, start[1] + r), fill=color)
    draw.ellipse((end[0] - r, end[1] - r, end[0] + r, end[1] + r), fill=color)
    return end


def render_puppet(
    *,
    character_id: str,
    character: dict[str, Any] | None,
    t: float,
    speaking: bool,
    mouth_shape: str,
    emotion: str,
    look_x: int,
    look_y: int = 0,
    scale: float = 1.0,
) -> Image.Image:
    look = look_for(character_id, character)
    canvas = Image.new("RGBA", (300, 540), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    bob = int((5 if speaking else 2) * math.sin(t * (3.4 if speaking else 2.0)))
    step = 8 * math.sin(t * (3.0 if speaking else 1.5))
    blink = ((t * 2.1) + (0.4 if character_id == "sky_guide" else 0.0)) % 3.2 < 0.12

    # 0 deg = down. Negative = screen-left, positive = screen-right.
    if speaking and emotion in {"happy", "excited"}:
        left_arm, right_arm = -28, 78 + 18 * math.sin(t * 8)
    elif speaking and emotion in {"curious", "amazed", "serious"}:
        left_arm, right_arm = -22, 52
    elif speaking:
        left_arm, right_arm = -24, 30
    else:
        left_arm = -16 - 5 * math.sin(t * 2.0)
        right_arm = 16 + 5 * math.sin(t * 2.0 + 0.8)

    # Legs
    hip_y = 350 + bob
    left_foot = _limb(d, (128, hip_y), 6 + step, 120, 18, look["pants"])
    right_foot = _limb(d, (172, hip_y), -6 - step, 120, 18, look["pants"])
    d.ellipse((left_foot[0] - 18, left_foot[1] - 8, left_foot[0] + 20, left_foot[1] + 14), fill=look["shoes"])
    d.ellipse((right_foot[0] - 20, right_foot[1] - 8, right_foot[0] + 18, right_foot[1] + 14), fill=look["shoes"])

    # Body
    body_top = 230 + bob
    if look["outfit_style"] == "hoodie":
        d.rounded_rectangle((88, body_top, 212, 365 + bob), radius=30, fill=look["outfit"])
        d.pieslice((112, body_top - 18, 188, body_top + 36), 200, 340, fill=look["outfit"])
    else:
        d.rounded_rectangle((90, body_top, 210, 365 + bob), radius=26, fill=look["outfit"])
        d.rectangle((132, body_top, 168, 320 + bob), fill=look["shirt"])

    # Arms on top of the body so gestures stay visible.
    left_shoulder = (92, body_top + 22)
    right_shoulder = (208, body_top + 22)
    left_hand = _limb(d, left_shoulder, left_arm, 86, 16, look["outfit"])
    right_hand = _limb(d, right_shoulder, right_arm, 86, 16, look["outfit"])
    d.ellipse((left_hand[0] - 13, left_hand[1] - 13, left_hand[0] + 13, left_hand[1] + 13), fill=SKIN)
    d.ellipse((right_hand[0] - 13, right_hand[1] - 13, right_hand[0] + 13, right_hand[1] + 13), fill=SKIN)

    # Neck + hair behind head. Keep head attached to body.
    head_top = 112 + bob
    d.rectangle((136, head_top + 108, 164, body_top + 8), fill=SKIN)
    if look["hair_style"] == "long":
        d.ellipse((78, head_top - 8, 222, head_top + 150), fill=look["hair"])
        d.rounded_rectangle((72, head_top + 55, 108, head_top + 175), radius=16, fill=look["hair"])
        d.rounded_rectangle((192, head_top + 55, 228, head_top + 175), radius=16, fill=look["hair"])
    else:
        d.ellipse((82, head_top - 16, 218, head_top + 78), fill=look["hair"])

    # Head
    d.ellipse((92, head_top + 8, 208, head_top + 128), fill=SKIN)

    # Bangs that do not cover the eyes
    if look["hair_style"] == "long":
        d.pieslice((92, head_top - 2, 208, head_top + 70), 200, 340, fill=look["hair"])
    else:
        d.polygon(
            [
                (100, head_top + 42),
                (118, head_top + 8),
                (132, head_top + 40),
                (150, head_top + 4),
                (168, head_top + 40),
                (186, head_top + 10),
                (200, head_top + 44),
            ],
            fill=look["hair"],
        )

    # Eyes
    eye_y = head_top + 62
    left_eye = (128, eye_y)
    right_eye = (172, eye_y)
    if blink:
        d.line((116, eye_y, 140, eye_y), fill=INK, width=3)
        d.line((160, eye_y, 184, eye_y), fill=INK, width=3)
    else:
        for cx, cy in (left_eye, right_eye):
            d.ellipse((cx - 13, cy - 11, cx + 13, cy + 11), fill=WHITE, outline=INK, width=2)
            px = cx + max(-5, min(5, look_x))
            py = cy + max(-3, min(3, look_y))
            d.ellipse((px - 5, py - 6, px + 5, py + 6), fill=INK)
            d.ellipse((px - 1, py - 3, px + 2, py), fill=WHITE)

    # Brows
    if emotion in {"curious", "amazed"}:
        d.arc((114, eye_y - 24, 142, eye_y - 8), 200, 340, fill=INK, width=2)
        d.arc((158, eye_y - 24, 186, eye_y - 8), 200, 340, fill=INK, width=2)
    elif emotion in {"serious", "angry"}:
        d.line((116, eye_y - 18, 140, eye_y - 14), fill=INK, width=2)
        d.line((160, eye_y - 14, 184, eye_y - 18), fill=INK, width=2)
    elif emotion == "sad":
        d.line((116, eye_y - 14, 140, eye_y - 18), fill=INK, width=2)
        d.line((160, eye_y - 18, 184, eye_y - 14), fill=INK, width=2)

    mouth = _mouth(mouth_shape if speaking else "X")
    canvas.alpha_composite(mouth, (123, head_top + 88))

    if scale != 1.0:
        canvas = canvas.resize(
            (int(canvas.width * scale), int(canvas.height * scale)),
            Image.Resampling.LANCZOS,
        )
    return canvas


def stage_positions(count: int, width: int, height: int) -> list[tuple[int, int]]:
    if count <= 1:
        return [(36, height - 575)]
    if count == 2:
        return [(10, height - 575), (width - 320, height - 575)]
    return [(8, height - 575), (width // 2 - 150, height - 575), (width - 318, height - 575)][:count]
