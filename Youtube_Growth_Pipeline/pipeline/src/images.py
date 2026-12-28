from __future__ import annotations

import io
import time
import urllib.parse
from pathlib import Path

import requests
from PIL import Image

from .logo_strip import strip_corner_logo

POLLINATIONS_URL = "https://image.pollinations.ai/prompt/{prompt}"
MIN_GAP_SEC = 46
MAX_FAILURES = 8
# The free limit is shared by everyone on the same network, so our turn can take a while.
MAX_WAIT_SEC = 30 * 60

BACKGROUND_STYLE = "2D anime background art, painted scenery, vivid colors, cinematic lighting"

_last_request_at = 0.0


def background_prompt(scene_prompt: str, style: str) -> str:
    # The puppets are drawn on top, so a person in the background would look like a duplicate.
    return f"{style}, {scene_prompt}, empty scenery, no people, no characters, no text"


def _wait_for_slot() -> None:
    remaining = _last_request_at + MIN_GAP_SEC - time.monotonic()
    if _last_request_at and remaining > 0:
        print(f"  waiting {remaining:.0f}s for the free image API")
        time.sleep(remaining)


def fetch_image(prompt: str, out_path: Path, *, seed: int, width: int = 768, height: int = 432) -> None:
    global _last_request_at
    url = POLLINATIONS_URL.format(prompt=urllib.parse.quote(prompt))
    params = {"width": width, "height": height, "seed": seed}
    error = ""
    failures = 0
    deadline = time.monotonic() + MAX_WAIT_SEC
    while failures < MAX_FAILURES and time.monotonic() < deadline:
        _wait_for_slot()
        try:
            resp = requests.get(url, params=params, timeout=120)
            _last_request_at = time.monotonic()
            if resp.status_code == 402:
                error = "free limit is busy on this network"
                pause = int(resp.headers.get("Retry-After", MIN_GAP_SEC)) + 1
                print(f"  {error}, trying again in {pause}s")
                time.sleep(pause)
                _last_request_at = 0.0
                continue
            resp.raise_for_status()
            with Image.open(io.BytesIO(resp.content)) as im:
                image = strip_corner_logo(im)
            # Written under a temporary name so an interrupted save is never reused.
            tmp = out_path.with_suffix(".part")
            image.save(tmp, format="PNG")
            tmp.replace(out_path)
            return
        except (requests.RequestException, OSError) as exc:
            _last_request_at = time.monotonic()
            failures += 1
            error = str(exc)[:160]
            print(f"  image attempt {failures} failed: {error}")
    raise SystemExit(
        f"Could not get {out_path.name} ({error}). Finished images are saved; "
        "run the same command again to continue from here."
    )


def generate_backgrounds(prompts: dict[str, str], out_dir: Path) -> dict[str, Path]:
    """Create one image per scene id, reusing any image already made from the same prompt."""
    paths: dict[str, Path] = {}
    for n, (sid, prompt) in enumerate(prompts.items(), start=1):
        path = out_dir / f"scene_{sid}.png"
        prompt_file = out_dir / f"scene_{sid}.txt"
        paths[sid] = path
        if path.exists() and prompt_file.exists() and prompt_file.read_text(encoding="utf-8") == prompt:
            continue
        print(f"[image {n}/{len(prompts)}] scene {sid}")
        fetch_image(prompt, path, seed=1000 + sum(map(ord, sid)))
        prompt_file.write_text(prompt, encoding="utf-8")
    return paths
