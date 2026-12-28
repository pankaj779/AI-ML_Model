from __future__ import annotations

import math
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter

from .emotions import normalize_emotion
from .lipsync import mouth_at
from .logo_strip import strip_corner_logo
from .puppet import FEET_Y, HEIGHT, LIGHTS, WIDTH, render_puppet

W, H = 1280, 720
FPS = 12
EASE_SEC = 0.35

# shot: (character scale, y of the feet). A close shot crops the legs below the frame.
# A diagram shot keeps characters small and at the edges, so the picture can explain.
SHOTS = {"wide": (1.1, 662), "close": (1.5, 930), "diagram": (0.8, 640)}
ACTIONS = ("stand", "walk", "run")
CENTERS = {1: (0.30,), 2: (0.25, 0.75), 3: (0.17, 0.5, 0.83)}
DIAGRAM_CENTERS = {1: (0.09,), 2: (0.09, 0.91)}


def _ease(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def _camera_box(size: tuple[int, int], progress: float, index: int, action: str, shot: str) -> tuple[float, ...]:
    """Crop window for a slow camera move; alternates so consecutive scenes feel different."""
    w, h = size
    if shot == "diagram":
        return (0, 0, w, h)
    if action in {"run", "walk"}:
        zoom, cx, cy = 1.35, 0.38 + 0.24 * progress, 0.5
    else:
        p = progress if index % 2 == 0 else 1 - progress
        zoom = 1.04 + 0.12 * _ease(p)
        cx = 0.5 + (0.018 if index % 3 == 0 else -0.018) * (2 * progress - 1)
        cy = 0.48
    bw, bh = w / zoom, h / zoom
    left = min(max(cx * w - bw / 2, 0), w - bw)
    top = min(max(cy * h - bh / 2, 0), h - bh)
    return (left, top, left + bw, top + bh)


def _bottom_shade() -> Image.Image:
    alpha = Image.new("L", (1, H), 0)
    for y in range(H):
        alpha.putpixel((0, y), int(165 * _ease((y - H * 0.62) / (H * 0.38))))
    shade = Image.new("RGBA", (W, H), (8, 8, 18, 255))
    shade.putalpha(alpha.resize((W, H)))
    return shade


def _foot_shadow(scale: float) -> Image.Image:
    size = (int(190 * scale), int(44 * scale))
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse((14, 10, size[0] - 14, size[1] - 10), fill=(0, 0, 0, 120))
    return img.filter(ImageFilter.GaussianBlur(6))


def _with_glow(puppet: Image.Image) -> Image.Image:
    """Moonlit edge, so dark hair and clothes stay visible against a night sky."""
    alpha = puppet.getchannel("A").filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2.5))
    glow = Image.new("RGBA", puppet.size, (165, 190, 245, 255))
    glow.putalpha(alpha.point(lambda a: int(a * 0.62)))
    glow.alpha_composite(puppet)
    return glow


def _load_background(path: Path) -> Image.Image:
    with Image.open(path) as im:
        image = im.convert("RGB")
    # Custom diagram slides live in the project folder and have no API logo.
    if "backgrounds" not in path.parts:
        image = strip_corner_logo(image)
    scale = max(W / image.width, H / image.height)
    image = image.resize((round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS)
    left, top = (image.width - W) // 2, (image.height - H) // 2
    return image.crop((left, top, left + W, top + H))


def render_scene(
    *,
    background: Path,
    audio: Path,
    captions: Path,
    fonts_dir: Path,
    out_mp4: Path,
    duration: float,
    cues: list[dict],
    timeline: list[dict],
    visible: list[str],
    characters: dict[str, dict[str, Any]],
    scene: dict[str, Any],
    index: int,
) -> None:
    action = scene.get("action") or "stand"
    light = scene.get("light") or "day"
    shot = scene.get("shot") or "wide"
    mood = normalize_emotion(scene.get("mood") or "calm")
    for field, value, allowed in (("shot", shot, SHOTS), ("light", light, LIGHTS), ("action", action, ACTIONS)):
        if value not in allowed:
            raise SystemExit(f"Scene {scene.get('id')}: unknown {field} '{value}'. Use: {', '.join(allowed)}")

    base = _load_background(background)
    shade = _bottom_shade()
    scale, feet_y = SHOTS[shot]
    if len(visible) == 3:
        scale *= 0.9
    shadow = _foot_shadow(scale)
    layout = DIAGRAM_CENTERS if shot == "diagram" else CENTERS
    if len(visible) not in layout:
        raise SystemExit(f"Scene {scene.get('id')}: a diagram shot fits at most 2 characters")
    centers = [c * W for c in layout[len(visible)]]
    total = max(1, round(duration * FPS))

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_mp4.with_suffix(".part.mp4")
    # Relative names inside cwd avoid escaping Windows drive colons in the filter string.
    ass = f"ass={captions.name}:fontsdir={fonts_dir.name}"
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(audio.resolve()), "-vf", f"{ass},format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "24",
        "-c:a", "aac", "-b:a", "160k", "-shortest", str(tmp.resolve()),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, cwd=captions.parent)
    try:
        for i in range(total):
            t = i / FPS
            line = next((x for x in timeline if x["start"] <= t < x["end"]), None)
            box = _camera_box(base.size, i / max(total - 1, 1), index, action, shot)
            frame = base.resize((W, H), Image.Resampling.BILINEAR, box=box).convert("RGBA")
            frame.alpha_composite(shade)

            for slot, cid in enumerate(visible):
                speaking = line is not None and line["speaker"] == cid
                energy = 1.0
                if speaking:
                    energy = _ease((t - line["start"]) / EASE_SEC) * _ease((line["end"] - t) / EASE_SEC)
                gaze = 0.0
                if line is not None and not speaking and line["speaker"] in visible:
                    gaze = math.copysign(1.0, visible.index(line["speaker"]) - slot)
                puppet = render_puppet(
                    characters[cid],
                    t=t,
                    speaking=speaking,
                    mouth=mouth_at(cues, t) if speaking else "X",
                    emotion=line["emotion"] if speaking else mood,
                    gaze=gaze,
                    energy=energy,
                    action=action,
                    light=light,
                    # The right-hand character gestures toward the middle, not off screen.
                    flip=action == "stand" and centers[slot] > W / 2,
                    scale=scale,
                )
                if light == "night":
                    puppet = _with_glow(puppet)
                x = int(centers[slot] - WIDTH * scale / 2)
                y = int(feet_y - FEET_Y * scale)
                if shot != "close":
                    frame.alpha_composite(shadow, (int(centers[slot] - shadow.width / 2), feet_y - shadow.height // 2))
                visible_h = min(int(HEIGHT * scale), H - y)
                src_x = max(0, -x)
                src_w = min(puppet.width, W - x)
                frame.alpha_composite(puppet.crop((src_x, 0, src_w, visible_h)), (max(0, x), y))
            proc.stdin.write(frame.convert("RGB").tobytes())
    except BrokenPipeError:
        pass
    finally:
        proc.stdin.close()
        code = proc.wait()
    if code:
        raise SystemExit(f"FFmpeg failed while making scene {scene.get('id')}")
    tmp.replace(out_mp4)
