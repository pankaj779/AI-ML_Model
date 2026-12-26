from __future__ import annotations

import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .assemble import media_duration
from .emotions import bob_speed_for, normalize_emotion
from .lipsync import mouth_at
from .setup_talking import font_for


MOUTH_COLORS = {
    "fill": (92, 42, 48, 235),
    "lip": (168, 78, 88, 255),
    "teeth": (245, 245, 245, 255),
    "tongue": (196, 96, 110, 255),
}


def _font(path: Path, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(str(path), size=size)
    except OSError:
        return ImageFont.load_default()


def draw_mouth(shape: str, size: tuple[int, int] = (64, 34)) -> Image.Image:
    """Simple anime mouth sprites for Rhubarb A-H/X shapes."""
    w, h = size
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = w // 2, h // 2 + 2

    if shape in {"X", "A"}:
        d.arc((14, 12, w - 14, h - 8), start=20, end=160, fill=MOUTH_COLORS["lip"], width=3)
        return img

    if shape == "B":
        d.rounded_rectangle((18, 14, w - 18, h - 12), radius=8, fill=MOUTH_COLORS["fill"])
        d.rectangle((24, 16, w - 24, 24), fill=MOUTH_COLORS["teeth"])
        return img

    if shape == "C":
        d.ellipse((16, 10, w - 16, h - 6), fill=MOUTH_COLORS["fill"])
        d.rectangle((24, 14, w - 24, 22), fill=MOUTH_COLORS["teeth"])
        return img

    if shape == "D":
        d.ellipse((12, 6, w - 12, h - 2), fill=MOUTH_COLORS["fill"])
        d.ellipse((26, 20, w - 26, h - 8), fill=MOUTH_COLORS["tongue"])
        return img

    if shape == "E":
        d.ellipse((20, 10, w - 20, h - 8), outline=MOUTH_COLORS["lip"], width=3)
        d.ellipse((26, 16, w - 26, h - 12), fill=MOUTH_COLORS["fill"])
        return img

    if shape == "F":
        d.ellipse((24, 12, w - 24, h - 10), fill=MOUTH_COLORS["fill"])
        return img

    if shape == "G":
        d.rounded_rectangle((18, 14, w - 18, h - 12), radius=6, fill=MOUTH_COLORS["fill"])
        d.rectangle((22, 15, w - 22, 23), fill=MOUTH_COLORS["teeth"])
        d.rectangle((24, 24, w - 24, 30), fill=MOUTH_COLORS["lip"])
        return img

    if shape == "H":
        d.ellipse((18, 10, w - 18, h - 6), fill=MOUTH_COLORS["fill"])
        d.polygon([(cx - 8, cy + 2), (cx + 8, cy + 2), (cx, cy - 8)], fill=MOUTH_COLORS["tongue"])
        return img

    d.arc((14, 12, w - 14, h - 8), start=20, end=160, fill=MOUTH_COLORS["lip"], width=3)
    return img


def _wrap_text(text: str, font: ImageFont.ImageFont, max_width: int, draw: ImageDraw.ImageDraw) -> list[str]:
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        trial = f"{current} {word}"
        if draw.textlength(trial, font=font) <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def prepare_host(host_path: Path, size: tuple[int, int] = (280, 340)) -> Image.Image:
    with Image.open(host_path) as im:
        host = im.convert("RGBA")
    host.thumbnail(size, Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    x = (size[0] - host.width) // 2
    y = size[1] - host.height
    canvas.paste(host, (x, y), host)
    # Soft card background so the host stays readable on busy scenes.
    card = Image.new("RGBA", size, (12, 18, 32, 150))
    card.alpha_composite(canvas)
    return card


def _active_line(timeline: list[dict], t: float) -> dict:
    if not timeline:
        return {}
    current = timeline[0]
    for item in timeline:
        if float(item.get("start", 0)) <= t < float(item.get("end", 0)):
            return item
        if t >= float(item.get("end", 0)):
            current = item
    return current


def render_talking_frames(
    *,
    scene_image: Path,
    host_image: Path,
    cues: list[dict],
    duration: float,
    out_dir: Path,
    caption: str,
    lang: str,
    interactive: str | None = None,
    fps: int = 12,
    width: int = 1280,
    height: int = 720,
    host_images: dict[str, Path] | None = None,
    timeline: list[dict] | None = None,
    on_screen: list[str] | None = None,
    cast_characters: dict | None = None,
    speaker_names: dict[str, str] | None = None,
) -> Path:
    from .puppet import render_puppet, stage_positions

    out_dir.mkdir(parents=True, exist_ok=True)
    frames_dir = out_dir / "frames"
    frames_dir.mkdir(exist_ok=True)

    with Image.open(scene_image) as im:
        base = im.convert("RGB").resize((width, height), Image.Resampling.LANCZOS)

    font = _font(font_for(lang), 34 if lang == "en" else 32)
    name_font = _font(font_for(lang), 22 if lang == "en" else 20)
    banner_font = _font(font_for(lang), 30 if lang == "en" else 28)
    total = max(int(math.ceil(duration * fps)), 1)
    timeline = timeline or []
    cast_characters = cast_characters or {}
    speaker_names = speaker_names or {}
    visible = on_screen or []
    if not visible and timeline:
        for item in timeline:
            cid = str(item.get("speaker") or "")
            if cid and cid not in visible:
                visible.append(cid)
    if not visible:
        visible = ["sky_boy"]

    for i in range(total):
        t = i / fps
        active = _active_line(timeline, t)
        speaker = str(active.get("speaker") or visible[0])
        emotion = normalize_emotion(active.get("emotion"))
        line_caption = str(active.get("caption") or caption)
        speaker_name = str(active.get("name") or speaker_names.get(speaker) or "")

        # Slow Ken Burns zoom.
        zoom = 1.0 + 0.08 * (i / max(total - 1, 1))
        zw, zh = int(width * zoom), int(height * zoom)
        zoomed = base.resize((zw, zh), Image.Resampling.LANCZOS)
        left = (zw - width) // 2
        top = (zh - height) // 2
        frame = zoomed.crop((left, top, left + width, top + height)).convert("RGBA")
        # Soft bottom shade so puppets stay readable on busy scenes.
        shade = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shade)
        sd.rectangle((0, height - 430, width, height), fill=(8, 12, 24, 70))
        frame.alpha_composite(shade)

        positions = stage_positions(len(visible), width, height)
        shape = mouth_at(cues, t)
        for idx, cid in enumerate(visible):
            speaking = cid == speaker
            # Listeners look toward the speaker; speaker looks at viewer.
            if speaking:
                look_x, look_y = 0, 0
            else:
                speaker_idx = visible.index(speaker) if speaker in visible else 0
                look_x = -4 if idx > speaker_idx else 4
                look_y = 1
            puppet = render_puppet(
                character_id=cid,
                character=cast_characters.get(cid),
                t=t + idx * 0.35,
                speaking=speaking,
                mouth_shape=shape,
                emotion=emotion if speaking else "calm",
                look_x=look_x,
                look_y=look_y,
                scale=1.0 if speaking or len(visible) == 1 else 0.92,
            )
            px, py = positions[idx]
            # Keep feet above caption bar.
            py = min(py, height - puppet.height - 78)
            frame.alpha_composite(puppet, (px, py))

            label = speaker_names.get(cid) or cid
            tw = draw_tmp = ImageDraw.Draw(frame).textlength(label, font=name_font)
            pad = 10
            lx = px + 24
            ly = max(py - 8, 8)
            ImageDraw.Draw(frame).rounded_rectangle(
                (lx, ly, lx + tw + pad * 2, ly + 28),
                radius=10,
                fill=(15, 40, 80, 210) if speaking else (30, 30, 40, 160),
            )
            ImageDraw.Draw(frame).text((lx + pad, ly + 4), label, font=name_font, fill=(255, 255, 255, 255))

        draw = ImageDraw.Draw(frame)

        # Caption bar
        draw.rectangle((0, height - 70, width, height), fill=(0, 0, 0, 170))
        lines = _wrap_text(line_caption, font, width - 80, draw)
        y = height - 62
        for line in lines[:2]:
            tw = draw.textlength(line, font=font)
            draw.text(((width - tw) / 2, y), line, font=font, fill=(255, 255, 255, 255))
            y += 28

        if interactive and t >= max(duration - 2.2, 0):
            draw.rounded_rectangle((180, 28, width - 180, 92), radius=16, fill=(20, 90, 180, 210))
            q_lines = _wrap_text(interactive, banner_font, width - 400, draw)
            q = q_lines[0] if q_lines else interactive
            tw = draw.textlength(q, font=banner_font)
            draw.text(((width - tw) / 2, 46), q, font=banner_font, fill=(255, 255, 255, 255))

        frame.convert("RGB").save(frames_dir / f"frame_{i:05d}.jpg", quality=90)

    return frames_dir


def frames_to_clip(frames_dir: Path, audio: Path, out_mp4: Path, fps: int = 12) -> Path:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-framerate",
        str(fps),
        "-i",
        str(frames_dir / "frame_%05d.jpg"),
        "-i",
        str(audio),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-shortest",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    return out_mp4


def make_talking_clip(
    *,
    scene_image: Path,
    host_image: Path,
    audio: Path,
    cues_json: dict,
    caption: str,
    lang: str,
    work_dir: Path,
    out_mp4: Path,
    interactive: str | None = None,
    host_images: dict[str, Path] | None = None,
    timeline: list[dict] | None = None,
    on_screen: list[str] | None = None,
    cast_characters: dict | None = None,
    speaker_names: dict[str, str] | None = None,
) -> Path:
    duration = media_duration(audio)
    frames_dir = render_talking_frames(
        scene_image=scene_image,
        host_image=host_image,
        cues=cues_json.get("mouthCues") or [],
        duration=duration,
        out_dir=work_dir,
        caption=caption,
        lang=lang,
        interactive=interactive,
        host_images=host_images,
        timeline=timeline,
        on_screen=on_screen,
        cast_characters=cast_characters,
        speaker_names=speaker_names,
    )
    return frames_to_clip(frames_dir, audio, out_mp4)


def ensure_host_image(path: Path, *, accent: tuple[int, int, int] = (55, 110, 180)) -> Path:
    """Create a simple fallback host if no portrait exists yet."""
    if path.exists() and path.stat().st_size > 1000:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (280, 340), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((70, 30, 210, 180), fill=(255, 224, 196, 255))
    d.ellipse((55, 20, 225, 120), fill=(35, 35, 45, 255))
    d.ellipse((95, 95, 115, 115), fill=(40, 40, 50, 255))
    d.ellipse((165, 95, 185, 115), fill=(40, 40, 50, 255))
    d.rounded_rectangle((60, 175, 220, 330), radius=30, fill=(*accent, 255))
    d.rectangle((115, 175, 165, 250), fill=(245, 245, 245, 255))
    img.save(path)
    return path
