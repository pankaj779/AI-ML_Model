#!/usr/bin/env python3
"""Smoke test: placeholder backgrounds + real voices + 2D characters, one short scene set in EN and HI."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
TMP = ROOT / "videos" / "_smoke" / "images"


def main() -> int:
    TMP.mkdir(parents=True, exist_ok=True)
    colors = ["#4DA3FF", "#7ED957", "#FFC857", "#FF6B6B", "#B388FF", "#4ECDC4"]
    for i, color in enumerate(colors, start=1):
        img = Image.new("RGB", (1280, 720), color)
        draw = ImageDraw.Draw(img)
        draw.rectangle((40, 40, 1240, 680), outline="white", width=6)
        draw.text((80, 80), f"Scene {i:02d}", fill="white")
        img.save(TMP / f"scene_{i:02d}.png")

    cmd = [
        sys.executable,
        str(Path(__file__).resolve().parent / "run_pipeline.py"),
        "--project",
        "sky-blue-why",
        "--images-dir",
        str(TMP),
        "--lang",
        "both",
        "--scenes",
        "01,04",
    ]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
