#!/usr/bin/env python3
"""Run one episode: script → TTS → images → talking host MP4."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.assemble import concat_clips, make_zoomed_clip  # noqa: E402
from src.images import generate_host_portrait, generate_scene_images  # noqa: E402
from src.languages import expand_langs, script_for, voice_for  # noqa: E402
from src.lipsync import mp3_to_wav, run_rhubarb  # noqa: E402
from src.memory import (  # noqa: E402
    append_master_note,
    character_prompt_lock,
    load_project,
    load_script,
)
from src.paths import episode_root_dir, episode_work_dir  # noqa: E402
from src.setup_talking import ensure_talking_tools  # noqa: E402
from src.talking import ensure_host_image, make_talking_clip  # noqa: E402
from src.tts import synthesize  # noqa: E402


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Youtube Growth Pipeline")
    p.add_argument("--project", required=True, help="Project slug, e.g. sky-blue-why")
    p.add_argument(
        "--lang",
        default="en",
        help="en, hi, or both",
    )
    p.add_argument(
        "--script",
        default=None,
        help="Script yaml relative to project folder (overrides language default)",
    )
    p.add_argument(
        "--images-dir",
        default=None,
        help="Optional folder of existing scene_*.png images (skip image API)",
    )
    p.add_argument("--skip-images", action="store_true", help="Reuse images already in work dir")
    p.add_argument("--voice", default=None, help="Override Edge TTS voice")
    p.add_argument("--no-pace", action="store_true", help="Do not wait between free image calls")
    p.add_argument(
        "--simple",
        action="store_true",
        help="Old mode: zoom-only scenes, no talking host",
    )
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


def prepare_images(
    *,
    args: argparse.Namespace,
    scenes: list[dict],
    images_out: Path,
    character_lock: str,
) -> list[Path]:
    if args.images_dir:
        image_paths = resolve_existing_images(Path(args.images_dir), scenes)
        copied: list[Path] = []
        for i, src in enumerate(image_paths, start=1):
            dest = images_out / f"scene_{scenes[i - 1].get('id', f'{i:02d}')}{src.suffix.lower()}"
            shutil.copy2(src, dest)
            copied.append(dest)
        return copied
    existing = list(images_out.glob("scene_*.png")) + list(images_out.glob("scene_*.jpg"))
    if args.skip_images or len(existing) >= len(scenes):
        return resolve_existing_images(images_out, scenes)
    return generate_scene_images(
        scenes,
        images_out,
        character_lock,
        pace=not args.no_pace,
    )


def prepare_host(
    *,
    host_path: Path,
    character_lock: str,
    skip_generate: bool,
) -> Path:
    # Tiny placeholder hosts are fallback drawings; regenerate a real portrait when possible.
    if host_path.exists() and host_path.stat().st_size > 20_000:
        return host_path
    if skip_generate:
        return ensure_host_image(host_path)
    try:
        print("[host] generating talking portrait")
        return generate_host_portrait(host_path, character_lock)
    except Exception as exc:  # noqa: BLE001
        print(f"[host] generate failed ({exc}); using fallback host")
        return ensure_host_image(host_path)


def render_language(
    *,
    args: argparse.Namespace,
    project: dict,
    lang: str,
    image_paths: list[Path],
    host_path: Path,
) -> Path:
    script_rel = script_for(project, lang, args.script if args.lang != "both" else None)
    script = load_script(args.project, script_rel)
    part_id = script.get("part_id", "part-01")
    scenes = script.get("scenes") or []
    if not scenes:
        raise SystemExit(f"Script has no scenes for {lang}")

    voice = voice_for(project, lang, args.voice)
    work = episode_work_dir(args.project, part_id, lang)
    audio_out = work / "audio"
    clips_out = work / "clips"
    lipsync_out = work / "lipsync"

    print(f"\n=== Language: {lang} | voice: {voice} ===")
    clip_paths: list[Path] = []
    for i, scene in enumerate(scenes):
        sid = scene.get("id", f"{i + 1:02d}")
        narration = (scene.get("narration") or "").strip()
        if not narration:
            raise SystemExit(f"Scene {sid} missing narration")
        audio_path = audio_out / f"scene_{sid}.mp3"
        print(f"[tts] {lang} scene {sid}")
        synthesize(narration, audio_path, voice=voice)
        clip_path = clips_out / f"scene_{sid}.mp4"

        if args.simple:
            print(f"[assemble-simple] scene {sid}")
            zoom_end = 1.12 if i % 2 == 0 else 1.08
            make_zoomed_clip(image_paths[i], audio_path, clip_path, zoom_end=zoom_end)
        else:
            print(f"[lipsync] scene {sid}")
            wav_path = lipsync_out / f"scene_{sid}.wav"
            mp3_to_wav(audio_path, wav_path)
            cues_path = lipsync_out / f"scene_{sid}.json"
            cues = run_rhubarb(
                wav_path,
                cues_path,
                lang=lang,
                dialog_text=narration,
            )
            print(f"[talking] scene {sid}")
            make_talking_clip(
                scene_image=image_paths[i],
                host_image=host_path,
                audio=audio_path,
                cues_json=cues,
                caption=narration,
                lang=lang,
                work_dir=work / "frames" / f"scene_{sid}",
                out_mp4=clip_path,
                interactive=(scene.get("interactive") or None),
            )
        clip_paths.append(clip_path)

    final_path = work / f"{args.project}_{part_id}_{lang}.mp4"
    print("[concat] final video")
    concat_clips(clip_paths, final_path)
    return final_path


def main() -> int:
    args = parse_args()
    project = load_project(args.project)
    langs = expand_langs(args.lang)
    character_lock = character_prompt_lock(project.get("_characters") or {})

    # Use English script scene count/prompts as the image source of truth.
    base_script_rel = script_for(project, "en", args.script if args.lang == "en" else None)
    base_script = load_script(args.project, base_script_rel)
    part_id = base_script.get("part_id", "part-01")
    base_scenes = base_script.get("scenes") or []
    if not base_scenes:
        raise SystemExit("Base script has no scenes")

    root = episode_root_dir(args.project, part_id)
    images_out = root / "images"
    host_path = root / "host" / "host.png"

    print(f"Project: {args.project}")
    print(f"Part:    {part_id}")
    print(f"Langs:   {', '.join(langs)}")
    print(f"Root:    {root}")

    if not args.simple:
        ensure_talking_tools()

    image_paths = prepare_images(
        args=args,
        scenes=base_scenes,
        images_out=images_out,
        character_lock=character_lock,
    )
    host = prepare_host(
        host_path=host_path,
        character_lock=character_lock,
        skip_generate=bool(args.simple),
    )

    finals: list[Path] = []
    for lang in langs:
        finals.append(
            render_language(
                args=args,
                project=project,
                lang=lang,
                image_paths=image_paths,
                host_path=host,
            )
        )

    for final_path in finals:
        note = f"Rendered `{final_path.relative_to(root.parents[1])}`"
        try:
            append_master_note(note)
        except OSError:
            pass
        print("\nDONE")
        print(final_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
