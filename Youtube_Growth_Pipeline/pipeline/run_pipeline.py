#!/usr/bin/env python3
"""Run one episode: script → TTS → images → zoomed MP4."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.assemble import concat_clips, make_zoomed_clip  # noqa: E402
from src.images import generate_scene_images  # noqa: E402
from src.memory import (  # noqa: E402
    append_master_note,
    character_prompt_lock,
    load_project,
    load_script,
)
from src.paths import episode_work_dir  # noqa: E402
from src.tts import synthesize  # noqa: E402


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Youtube Growth Pipeline")
    p.add_argument("--project", required=True, help="Project slug, e.g. sky-blue-why")
    p.add_argument(
        "--script",
        default=None,
        help="Script yaml relative to project folder (default from project.yaml)",
    )
    p.add_argument(
        "--images-dir",
        default=None,
        help="Optional folder of existing scene_*.png images (skip image API)",
    )
    p.add_argument("--skip-images", action="store_true", help="Reuse images already in work dir")
    p.add_argument("--voice", default=None, help="Override Edge TTS voice")
    p.add_argument("--no-pace", action="store_true", help="Do not wait between free image calls")
    return p.parse_args()


def resolve_existing_images(images_dir: Path, scenes: list[dict]) -> list[Path]:
    paths: list[Path] = []
    files = sorted(images_dir.glob("*.png")) + sorted(images_dir.glob("*.jpg"))
    if len(files) < len(scenes):
        raise SystemExit(
            f"Need {len(scenes)} images in {images_dir}, found {len(files)}"
        )
    for i, scene in enumerate(scenes):
        sid = scene.get("id", f"{i+1:02d}")
        preferred = list(images_dir.glob(f"scene_{sid}.*"))
        path = preferred[0] if preferred else files[i]
        paths.append(path)
    return paths


def main() -> int:
    args = parse_args()
    project = load_project(args.project)
    script_rel = args.script
    if not script_rel:
        parts = project.get("parts") or []
        if not parts:
            raise SystemExit("No parts in project.yaml and no --script given")
        script_rel = parts[0]["script_file"]

    script = load_script(args.project, script_rel)
    part_id = script.get("part_id", "part-01")
    scenes = script.get("scenes") or []
    if not scenes:
        raise SystemExit("Script has no scenes")

    voice = args.voice or project.get("voice") or "en-US-GuyNeural"
    work = episode_work_dir(args.project, part_id)
    images_out = work / "images"
    audio_out = work / "audio"
    clips_out = work / "clips"

    print(f"Project: {args.project}")
    print(f"Part:    {part_id}")
    print(f"Work:    {work}")

    # 1) Images
    if args.images_dir:
        image_paths = resolve_existing_images(Path(args.images_dir), scenes)
        # Copy into work dir for provenance
        copied: list[Path] = []
        for i, src in enumerate(image_paths, start=1):
            dest = images_out / f"scene_{scenes[i-1].get('id', f'{i:02d}')}{src.suffix.lower()}"
            shutil.copy2(src, dest)
            copied.append(dest)
        image_paths = copied
    elif args.skip_images:
        image_paths = resolve_existing_images(images_out, scenes)
    else:
        lock = character_prompt_lock(project.get("_characters") or {})
        image_paths = generate_scene_images(
            scenes,
            images_out,
            lock,
            pace=not args.no_pace,
        )

    # 2) Per-scene TTS + zoom clips
    clip_paths: list[Path] = []
    for i, scene in enumerate(scenes):
        sid = scene.get("id", f"{i+1:02d}")
        narration = (scene.get("narration") or "").strip()
        if not narration:
            raise SystemExit(f"Scene {sid} missing narration")
        audio_path = audio_out / f"scene_{sid}.mp3"
        print(f"[tts] scene {sid}")
        synthesize(narration, audio_path, voice=voice)
        clip_path = clips_out / f"scene_{sid}.mp4"
        print(f"[assemble] scene {sid}")
        # Alternate slight zoom direction feel by flipping end zoom a bit
        zoom_end = 1.12 if i % 2 == 0 else 1.08
        make_zoomed_clip(image_paths[i], audio_path, clip_path, zoom_end=zoom_end)
        clip_paths.append(clip_path)

    # 3) Concat final
    final_path = work / f"{args.project}_{part_id}.mp4"
    print("[concat] final video")
    concat_clips(clip_paths, final_path)

    note = (
        f"Rendered `{args.project}/{part_id}` → `{final_path.relative_to(work.parents[1])}`"
    )
    try:
        append_master_note(note)
    except OSError:
        pass

    print("\nDONE")
    print(final_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
