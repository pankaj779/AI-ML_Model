from __future__ import annotations

import time
import urllib.parse
from pathlib import Path

import requests
from PIL import Image

# Free Classic API: no key. Pace requests (about 45s apart) to avoid 402.
POLLINATIONS_URL = "https://image.pollinations.ai/prompt/{prompt}"
MIN_GAP_SEC = 46


def build_prompt(scene_prompt: str, character_lock: str) -> str:
    return (
        f"{character_lock}, {scene_prompt}, "
        "anime style, high quality, single scene, no text, no collage, no watermark text"
    )


def fetch_image(
    prompt: str,
    out_path: Path,
    *,
    width: int = 768,
    height: int = 432,
    seed: int = 42,
    timeout: int = 120,
) -> Path:
    """Download one image from Pollinations free endpoint."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    encoded = urllib.parse.quote(prompt)
    url = POLLINATIONS_URL.format(prompt=encoded)
    params = {"width": width, "height": height, "seed": seed, "nologo": "true"}

    last_err: Exception | None = None
    for attempt in range(1, 6):
        try:
            resp = requests.get(url, params=params, timeout=timeout)
            if resp.status_code == 402:
                wait_for = int(resp.headers.get("Retry-After", MIN_GAP_SEC))
                print(f"  rate limited; waiting {wait_for}s (attempt {attempt})")
                time.sleep(wait_for + 1)
                continue
            resp.raise_for_status()
            ctype = resp.headers.get("content-type", "")
            if "image" not in ctype and not resp.content.startswith(b"\xff\xd8"):
                raise RuntimeError(f"Unexpected response type: {ctype[:80]}")
            out_path.write_bytes(resp.content)
            # Normalize to PNG for FFmpeg friendliness
            if out_path.suffix.lower() != ".png":
                png_path = out_path.with_suffix(".png")
            else:
                png_path = out_path
            with Image.open(out_path) as im:
                im.convert("RGB").save(png_path, format="PNG")
            if png_path != out_path and out_path.exists():
                out_path.unlink(missing_ok=True)
            return png_path
        except Exception as exc:  # noqa: BLE001 - retry network/API blips
            last_err = exc
            print(f"  image attempt {attempt} failed: {exc}")
            time.sleep(min(15 * attempt, 60))
    raise RuntimeError(f"Failed to fetch image after retries: {last_err}")


def generate_host_portrait(out_path: Path, character_lock: str, *, seed: int = 77) -> Path:
    prompt = (
        f"{character_lock}, 2D anime illustration, cel shaded, close-up portrait, "
        "front facing, looking at viewer, friendly expression, closed mouth, "
        "plain soft background, no photorealism, no text, no collage"
    )
    return fetch_image(prompt, out_path, width=512, height=512, seed=seed)


def generate_scene_images(
    scenes: list[dict],
    out_dir: Path,
    character_lock: str,
    *,
    seed_base: int = 1000,
    pace: bool = True,
) -> list[Path]:
    paths: list[Path] = []
    for idx, scene in enumerate(scenes, start=1):
        sid = scene.get("id", f"{idx:02d}")
        prompt = build_prompt(scene["image_prompt"], character_lock)
        out_path = out_dir / f"scene_{sid}.png"
        print(f"[image] scene {sid}")
        path = fetch_image(prompt, out_path, seed=seed_base + idx)
        paths.append(path)
        if pace and idx < len(scenes):
            print(f"  pacing {MIN_GAP_SEC}s for free image API…")
            time.sleep(MIN_GAP_SEC)
    return paths
