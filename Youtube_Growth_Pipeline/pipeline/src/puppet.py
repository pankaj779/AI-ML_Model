"""Cut-out style 2D characters drawn with Pillow (no GPU, no image API)."""

from __future__ import annotations

import math
from typing import Any

from PIL import Image, ImageDraw

WIDTH, HEIGHT = 380, 560
FEET_Y = 540
# Drawn larger and scaled down, because Pillow shapes have no anti-aliasing.
SS = 2

CX = WIDTH / 2
HEAD_Y = 148
SHOULDER_Y = 238
HIP_Y = 356
THIGH, SHIN = 84, 84
UPPER_ARM, FOREARM = 54, 52
INK = "#2A2230"

LIGHTS = {
    "day": (1.0, 1.0, 1.0),
    "warm": (1.0, 0.86, 0.70),
    "night": (0.88, 0.84, 0.95),
}

DEFAULT_LOOK: dict[str, str] = {
    "skin": "#FBD7B5",
    "hair": "#23232F",
    "eyes": "#5A3A28",
    "outfit": "#2E68B0",
    "accent": "#F4F4F4",
    "pants": "#34405A",
    "shoes": "#E8E8EC",
    "hair_style": "short",
    "outfit_style": "jacket",
}

# Degrees from hanging straight down; positive swings outward and up.
# (left upper, left forearm, right upper, right forearm)
IDLE = (10, 4, 10, 4)
POSES = {
    "neutral": (14, 8, 30, 88),
    "calm": (14, 8, 26, 80),
    "curious": (12, 6, 42, 128),
    "serious": (12, 4, 34, 118),
    "excited": (52, 128, 60, 148),
    "happy": (18, 14, 62, 150),
    "amazed": (44, 134, 44, 134),
    "sad": (4, -8, 4, -8),
    "whisper": (12, 4, 26, -158),
    "scared": (24, -150, 24, -150),
    "angry": (42, -52, 38, 112),
}


def _darker(value: str, k: float = 0.72) -> str:
    return "#" + "".join(f"{int(int(value[i:i + 2], 16) * k):02X}" for i in (1, 3, 5))


def _offset(p: tuple[float, float], angle: float, length: float, side: int = 1) -> tuple[float, float]:
    a = math.radians(angle)
    return (p[0] + side * length * math.sin(a), p[1] + length * math.cos(a))


class _Pen:
    """Draws in unscaled character units, applying scene light and supersampling."""

    def __init__(self, size: tuple[float, float], light: str):
        self.image = Image.new("RGBA", (int(size[0] * SS), int(size[1] * SS)), (0, 0, 0, 0))
        self._draw = ImageDraw.Draw(self.image)
        self._light = LIGHTS[light]

    def color(self, value: str) -> tuple[int, int, int, int]:
        r, g, b = (int(int(value[i : i + 2], 16) * k) for i, k in zip((1, 3, 5), self._light))
        return (r, g, b, 255)

    def ellipse(self, cx: float, cy: float, rx: float, ry: float, fill: str) -> None:
        box = tuple(v * SS for v in (cx - rx, cy - ry, cx + rx, cy + ry))
        self._draw.ellipse(box, fill=self.color(fill))

    def poly(self, points: list[tuple[float, float]], fill: str, outline: str | None = None) -> None:
        pts = [(x * SS, y * SS) for x, y in points]
        self._draw.polygon(pts, fill=self.color(fill))
        if outline:
            self._draw.line([*pts, pts[0], pts[1]], fill=self.color(outline), width=int(2.4 * SS), joint="curve")

    def line(self, points: list[tuple[float, float]], fill: str, width: float) -> None:
        pts = [(x * SS, y * SS) for x, y in points]
        color = self.color(fill)
        self._draw.line(pts, fill=color, width=max(1, int(width * SS)), joint="curve")
        r = width * SS / 2
        for x, y in (pts[0], pts[-1]):
            self._draw.ellipse((x - r, y - r, x + r, y + r), fill=color)

    def arc(self, cx: float, cy: float, rx: float, ry: float, a0: float, a1: float, fill: str, width: float) -> None:
        steps = 24 if a1 - a0 > 200 else 10
        angles = (math.radians(a0 + (a1 - a0) * i / steps) for i in range(steps + 1))
        self.line([(cx + rx * math.cos(a), cy + ry * math.sin(a)) for a in angles], fill, width)


def _limb(pen: _Pen, joints: list[tuple[float, float]], width: float, color: str) -> None:
    pen.line(joints, INK, width + 4.5)
    pen.line(joints, color, width)


def _legs(pen: _Pen, look: dict[str, str], hip_y: float, t: float, action: str) -> None:
    if look["outfit_style"] == "saree":
        sway = 3 * math.sin(t * (1.4 if action == "stand" else 7))
        for side in (-1, 1):
            pen.ellipse(CX + side * 18, FEET_Y - 6, 18, 8, look["shoes"])
        skirt = [
            (CX - 46, hip_y - 26), (CX + 46, hip_y - 26),
            (CX + 62 + sway, FEET_Y - 10), (CX - 62 + sway, FEET_Y - 10),
        ]
        pen.poly(skirt, look["outfit"], INK)
        pen.line([(CX - 56 + sway, FEET_Y - 20), (CX + 56 + sway, FEET_Y - 20)], look["accent"], 9)
        for x in (-20, 2, 22):
            pen.line([(CX + x * 0.7, hip_y), (CX + x + sway, FEET_Y - 32)], _darker(look["outfit"], 0.84), 2)
        return

    for side in (-1, 1):
        hip = (CX + side * 19, hip_y)
        if action == "stand":
            # Feet stay planted while the hips breathe, so the character does not slide.
            ankle = (CX + side * 25, FEET_Y - 16)
            knee = (CX + side * 25, (hip_y + ankle[1]) / 2)
            toe = side * 5
        else:
            freq, reach = (11.0, 40) if action == "run" else (6.0, 24)
            phase = t * freq + (0 if side > 0 else math.pi)
            thigh = reach * math.sin(phase)
            shin = thigh - reach * 1.3 * max(0.0, math.cos(phase))
            knee = _offset(hip, thigh, THIGH)
            ankle = _offset(knee, shin, SHIN)
            toe = 7
        _limb(pen, [hip, knee, ankle], 27, look["pants"])
        pen.ellipse(ankle[0] + toe, ankle[1] + 7, 23, 12, INK)
        pen.ellipse(ankle[0] + toe, ankle[1] + 6, 20.5, 9.5, look["shoes"])


def _torso(pen: _Pen, look: dict[str, str], dy: float) -> None:
    top, bottom = SHOULDER_Y - 16 + dy, HIP_Y + 8 + dy
    outfit, accent = look["outfit"], look["accent"]
    shade = _darker(outfit)
    pen.poly(
        [
            (CX - 30, top - 4), (CX + 30, top - 4), (CX + 52, top + 14),
            (CX + 47, bottom), (CX - 47, bottom), (CX - 52, top + 14),
        ],
        outfit, INK,
    )
    if look["outfit_style"] == "jacket":
        pen.poly([(CX - 17, top - 4), (CX + 17, top - 4), (CX + 14, bottom - 2), (CX - 14, bottom - 2)], accent)
        for side in (-1, 1):
            pen.poly([(CX + side * 12, top - 6), (CX + side * 34, top - 3), (CX + side * 22, top + 32)], shade, INK)
            pen.line([(CX + side * 16, top + 30), (CX + side * 14, bottom - 2)], INK, 2)
            pen.line([(CX + side * 25, top + 60), (CX + side * 41, top + 60)], shade, 3)
    elif look["outfit_style"] == "hoodie":
        pen.poly(
            [(CX - 28, bottom - 42), (CX + 28, bottom - 42), (CX + 36, bottom - 12), (CX - 36, bottom - 12)],
            _darker(outfit, 0.88), shade,
        )
        pen.arc(CX, top - 6, 33, 20, 0, 180, shade, 9)
        for side in (-1, 1):
            pen.line([(CX + side * 9, top + 14), (CX + side * 10, top + 40)], accent, 3)
    else:
        pen.poly(
            [(CX - 46, top + 6), (CX - 14, top - 4), (CX + 48, bottom - 22), (CX + 47, bottom), (CX + 6, bottom)],
            _darker(outfit, 0.9), INK,
        )
        pen.line([(CX - 13, top), (CX + 45, bottom - 24)], accent, 6)


def _arms(pen: _Pen, look: dict[str, str], dy: float, pose: tuple[float, ...], pointing: bool) -> None:
    for side, upper, fore in ((-1, pose[0], pose[1]), (1, pose[2], pose[3])):
        shoulder = (CX + side * 45, SHOULDER_Y + 6 + dy)
        elbow = _offset(shoulder, upper, UPPER_ARM, side)
        wrist = _offset(elbow, fore, FOREARM, side)
        palm = _offset(wrist, fore, 9, side)
        if side > 0 and pointing:
            tip = _offset(wrist, fore, 27, side)
            pen.line([palm, tip], INK, 11)
            pen.line([palm, tip], look["skin"], 7)
        pen.ellipse(*palm, 14, 14, INK)
        pen.ellipse(*palm, 11.8, 11.8, look["skin"])
        _limb(pen, [shoulder, elbow, wrist], 21, look["outfit"])


def _mouth(pen: _Pen, x: float, y: float, shape: str, speaking: bool, emotion: str) -> None:
    if not speaking or shape in {"X", "A"}:
        if emotion in {"sad", "scared"}:
            pen.arc(x, y + 7, 10, 6, 205, 335, INK, 2.6)
        elif emotion in {"serious", "angry"}:
            pen.line([(x - 9, y + 2), (x + 9, y + 2)], INK, 2.6)
        else:
            pen.arc(x, y - 3, 12, 7, 20, 160, INK, 2.6)
        return
    rx, ry = {
        "B": (12, 5), "C": (13, 9), "D": (15, 14), "E": (10, 10), "F": (6, 7), "G": (12, 5), "H": (12, 10),
    }.get(shape, (12, 8))
    pen.ellipse(x, y + 2, rx + 2, ry + 2, INK)
    pen.ellipse(x, y + 2, rx, ry, "#7A2B35")
    if shape in {"B", "G"}:
        pen.ellipse(x, y + 1, rx - 1.5, 3, "#FFFFFF")
    elif ry >= 9:
        pen.ellipse(x, y + 2 + ry * 0.55, rx * 0.62, ry * 0.4, "#E0808A")


def _eyes(pen: _Pen, look: dict[str, str], gaze: float, blink: bool, emotion: str) -> None:
    grow = 1.14 if emotion in {"amazed", "scared"} else 1.0
    k = 0.86 if emotion == "scared" else 1.0
    y = HEAD_Y + 12
    for side in (-1, 1):
        x = CX + side * 28
        if blink:
            pen.arc(x, y - 2, 14, 9, 15, 165, INK, 3.4)
        else:
            rx, ry = 14.5 * grow, 17.5 * grow
            ix = x + gaze * 4.5
            pen.ellipse(x, y, rx + 1.2, ry + 1.2, INK)
            pen.ellipse(x, y + 1, rx, ry, "#FFFFFF")
            pen.ellipse(ix, y + 1.5, 10.5 * k, 14 * k, _darker(look["eyes"], 0.6))
            pen.ellipse(ix, y + 5, 8 * k, 9 * k, look["eyes"])
            pen.ellipse(ix, y + 1, 4.8 * k, 7 * k, "#17121C")
            pen.ellipse(ix - 3.6, y - 5, 3.9, 4.6, "#FFFFFF")
            pen.ellipse(ix + 3.8, y + 7, 2, 2.2, "#FFFFFF")
            pen.arc(x, y + 1, rx + 1, ry + 1, 200, 340, INK, 4.6)
        inner, outer = {
            "sad": (-7, 2), "scared": (-8, 2), "angry": (4, -6), "serious": (2, -3),
            "amazed": (-7, -6), "curious": (-3, -6 if side > 0 else 0),
        }.get(emotion, (-2, 0))
        by = y - 27
        pen.line([(x - side * 11, by + inner), (x + side * 12, by + outer)], _darker(look["hair"], 0.9), 4)
    if look.get("glasses"):
        for side in (-1, 1):
            pen.arc(CX + side * 28, y, 20, 20, 0, 360, "#6B4A2B", 3)
        pen.line([(CX - 8, y - 2), (CX + 8, y - 2)], "#6B4A2B", 3)


def _cap(grow: float = 0) -> list[tuple[float, float]]:
    angles = (math.radians(deg) for deg in range(180, 361, 12))
    return [(CX + (74 + grow) * math.cos(a), HEAD_Y + 6 + (80 + grow) * math.sin(a)) for a in angles]


def _back_hair(pen: _Pen, look: dict[str, str]) -> None:
    hair, hy = look["hair"], HEAD_Y
    if look["hair_style"] == "long":
        pen.poly(
            [*_cap(4), (CX + 82, hy + 66), (CX + 66, hy + 112), (CX - 66, hy + 112), (CX - 82, hy + 66)],
            hair, INK,
        )
    elif look["hair_style"] == "bun":
        pen.ellipse(CX + 40, hy - 72, 31, 28, INK)
        pen.ellipse(CX + 40, hy - 72, 28.5, 25.5, hair)
    else:
        pen.poly([*_cap(3), (CX + 70, hy + 34), (CX - 70, hy + 34)], hair, INK)


def _front_hair(pen: _Pen, look: dict[str, str]) -> None:
    hair, hy = look["hair"], HEAD_Y
    if look["hair_style"] == "short":
        fringe = [
            (72, 26), (62, -10), (52, 4), (42, -20), (24, 0), (8, -24),
            (-10, 2), (-26, -22), (-42, 4), (-54, -14), (-62, 6), (-72, 26),
        ]
        tuft = [(CX - 14, hy - 70), (CX - 2, hy - 96), (CX + 8, hy - 76), (CX + 26, hy - 92), (CX + 30, hy - 66)]
        pen.poly(tuft, hair, INK)
    elif look["hair_style"] == "long":
        fringe = [(76, 74), (62, 62), (58, 4), (34, -28), (6, -46), (-16, -26), (-48, 0), (-60, 60), (-76, 74)]
    else:
        fringe = [(72, 22), (60, -8), (34, -34), (2, -50), (-32, -34), (-60, -8), (-72, 22)]
    pen.poly([*_cap(), *((CX + x, hy + y) for x, y in fringe)], hair, INK)
    pen.arc(CX, hy + 4, 52, 58, 215, 262, look.get("hair_shine") or "#4A4A62", 6)
    if look.get("clip"):
        pen.line([(CX + 40, hy - 26), (CX + 58, hy - 10)], look["clip"], 7)


def _head(
    look: dict[str, str],
    light: str,
    *,
    gaze: float,
    blink: bool,
    emotion: str,
    mouth: str,
    speaking: bool,
    tilt: float,
) -> list[Image.Image]:
    """Return [back hair, face] layers sharing one rotation around the neck."""
    back = _Pen((WIDTH, 300), light)
    _back_hair(back, look)

    pen = _Pen((WIDTH, 300), light)
    for side in (-1, 1):
        pen.ellipse(CX + side * 67, HEAD_Y + 16, 11, 14, INK)
        pen.ellipse(CX + side * 66, HEAD_Y + 16, 9, 12, look["skin"])
    outline = []
    for deg in range(0, 360, 10):
        sx, sy = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        jaw = 1 - 0.24 * max(0.0, sy) ** 2
        outline.append((CX + 67 * sx * jaw, HEAD_Y + 4 + 68 * sy))
    pen.poly(outline, look["skin"], INK)
    for side in (-1, 1):
        pen.ellipse(CX + side * 44, HEAD_Y + 35, 10, 5.5, "#F5B39B")
    _eyes(pen, look, gaze, blink, emotion)
    pen.line([(CX, HEAD_Y + 30), (CX + 2, HEAD_Y + 33)], _darker(look["skin"], 0.7), 2.6)
    _mouth(pen, CX, HEAD_Y + 47, mouth, speaking, emotion)
    if look.get("wrinkles"):
        crease = _darker(look["skin"], 0.78)
        pen.arc(CX + 22, HEAD_Y + 44, 9, 12, -50, 50, crease, 2)
        pen.arc(CX - 22, HEAD_Y + 44, 9, 12, 130, 230, crease, 2)
    _front_hair(pen, look)
    if look.get("bindi"):
        pen.ellipse(CX, HEAD_Y - 18, 4, 4, look["bindi"])

    pivot = (CX * SS, (HEAD_Y + 60) * SS)
    return [
        layer.rotate(tilt, resample=Image.Resampling.BILINEAR, center=pivot)
        for layer in (back.image, pen.image)
    ]


def _paste_shifted(canvas: Image.Image, layer: Image.Image, dy: int) -> None:
    if dy >= 0:
        canvas.alpha_composite(layer, (0, dy))
    else:
        canvas.alpha_composite(layer, (0, 0), (0, -dy))


def render_puppet(
    character: dict[str, Any],
    *,
    t: float,
    speaking: bool,
    mouth: str,
    emotion: str,
    gaze: float = 0.0,
    energy: float = 1.0,
    action: str = "stand",
    light: str = "day",
    flip: bool = False,
    scale: float = 1.0,
) -> Image.Image:
    """Draw one character. `energy` (0..1) blends from the idle pose into the talking pose."""
    look = {**DEFAULT_LOOK, **(character.get("look") or {})}
    # Offsets each character's idle motion so they do not blink and sway in unison.
    seed = sum(map(ord, str(character.get("id", "")))) % 7

    dy = -abs(6 * math.sin(t * 11)) if action == "run" else 2.2 * math.sin(t * 2.2 + seed)
    if speaking and action == "stand":
        dy += 1.8 * energy * math.sin(t * 6.5)

    if action == "stand":
        target = POSES[emotion] if speaking else IDLE
        sway = 6 * energy * math.sin(t * 5.2) if speaking else 0.0
        breathe = 2 * math.sin(t * 1.7 + seed)
        shiver = 2.5 * math.sin(t * 31) if emotion == "scared" else 0.0
        pose = tuple(
            idle + (aim - idle) * energy + breathe + shiver + (sway if i % 2 else sway * 0.4)
            for i, (idle, aim) in enumerate(zip(IDLE, target))
        )
    else:
        reach, bend, freq = (46, 70, 11) if action == "run" else (24, 14, 6)
        swing = reach * math.sin(t * freq)
        pose = (-swing, -swing - bend, -swing, -swing + bend)

    tilt = 2.6 * math.sin(t * 1.5 + seed)
    if speaking:
        tilt += energy * (2.2 * math.sin(t * 3.1) + (4 if emotion == "curious" else 0))

    back, face = _head(
        look, light, gaze=-gaze if flip else gaze, blink=(t + seed * 0.6) % 3.4 < 0.17,
        emotion=emotion, mouth=mouth, speaking=speaking, tilt=tilt,
    )
    pen = _Pen((WIDTH, HEIGHT), light)
    shift = int(dy * SS)
    _paste_shifted(pen.image, back, shift)
    _legs(pen, look, HIP_Y + dy, t, action)
    neck = [(CX, HEAD_Y + 60 + dy), (CX, SHOULDER_Y - 8 + dy)]
    _limb(pen, neck, 26, _darker(look["skin"], 0.88))
    _torso(pen, look, dy)
    _paste_shifted(pen.image, face, shift)
    pointing = speaking and action == "stand" and energy > 0.5 and emotion in {"curious", "serious", "angry"}
    _arms(pen, look, dy, pose, pointing)

    image = pen.image.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if flip else pen.image
    return image.resize((int(WIDTH * scale), int(HEIGHT * scale)), Image.Resampling.BILINEAR)
