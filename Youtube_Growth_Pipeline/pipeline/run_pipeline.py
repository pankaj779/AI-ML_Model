#!/usr/bin/env python3
"""Run one episode: script → voiced dialogue → talking hosts → MP4."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.assemble import concat_audio, concat_clips, make_silence, make_zoomed_clip, media_duration  # noqa: E402
from src.cast import (  # noqa: E402
    display_name,
    normalize_cast,
    prompt_lock_for,
    scene_lines,
    scene_on_screen,
    spoken_text,
    voice_for_character,
)
from src.images import generate_host_portrait, generate_scene_images  # noqa: E402
from src.languages import expand_langs, script_for  # noqa: E402
from src.lipsync import mp3_to_wav, run_rhubarb  # noqa: E402
from src.memory import append_master_note, load_project, load_script  # noqa: E402
from src.paths import episode_root_dir, episode_work_dir  # noqa: E402
from src.setup_talking import ensure_talking_tools  # noqa: E402
from src.talking import ensure_host_image, make_talking_clip  # noqa: E402
from src.tts import synthesize  # noqa: E402


HOST_ACCENTS = {
    "sky_boy": (55, 110, 180),
    "sky_guide": (180, 80, 130),
}


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Youtube Growth Pipeline")
    p.add_argument("--project", required=True, help="Project slug, e.g. sky-blue-why")
    p.add_argument("--lang", default="en", help="en, hi, or both")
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
    p.add_argument("--voice", default=None, help="Override Edge TTS voice for all speakers")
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
        raise SystemExit(f"Need {len(scenes)} images in {images_dir}, found {len(files)}")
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


def prepare_hosts(
    *,
    cast_doc: dict,
    host_dir: Path,
    skip_generate: bool,
) -> dict[str, Path]:
    host_dir.mkdir(parents=True, exist_ok=True)
    hosts: dict[str, Path] = {}
    for cid in (cast_doc.get("characters") or {}):
        host_path = host_dir / f"{cid}.png"
        if host_path.exists() and host_path.stat().st_size > 20_000:
            hosts[cid] = host_path
            continue
        if skip_generate:
            hosts[cid] = ensure_host_image(
                host_path,
                accent=HOST_ACCENTS.get(cid, (55, 110, 180)),
            )
            continue
        try:
            print(f"[host] generating portrait for {cid}")
            hosts[cid] = generate_host_portrait(host_path, prompt_lock_for(cast_doc, cid))
        except Exception as exc:  # noqa: BLE001
            print(f"[host] generate failed for {cid} ({exc}); using fallback host")
            hosts[cid] = ensure_host_image(
                host_path,
                accent=HOST_ACCENTS.get(cid, (55, 110, 180)),
            )
    return hosts


def synthesize_scene_audio(
    *,
    lines: list[dict[str, str]],
    cast_doc: dict,
    lang: str,
    audio_dir: Path,
    scene_id: str,
    voice_override: str | None,
) -> tuple[Path, list[dict]]:
    audio_dir.mkdir(parents=True, exist_ok=True)
    silence = audio_dir / "_gap.mp3"
    if len(lines) > 1 and not silence.exists():
        make_silence(silence, 180)

    parts: list[Path] = []
    timeline: list[dict] = []
    cursor = 0.0
    for idx, line in enumerate(lines, start=1):
        speaker = line["speaker"]
        emotion = line["emotion"]
        voice = voice_for_character(cast_doc, speaker, lang, voice_override)
        part_path = audio_dir / f"scene_{scene_id}_line_{idx:02d}.mp3"
        print(f"  [tts] {speaker} / {emotion} / {voice}")
        synthesize(line["text"], part_path, voice=voice, emotion=emotion)
        dur = media_duration(part_path)
        timeline.append(
            {
                "start": cursor,
                "end": cursor + dur,
                "speaker": speaker,
                "emotion": emotion,
                "caption": line["text"],
                "name": display_name(cast_doc, speaker, lang),
            }
        )
        parts.append(part_path)
        cursor += dur
        if idx < len(lines):
            parts.append(silence)
            cursor += media_duration(silence)

    out_path = audio_dir / f"scene_{scene_id}.mp3"
    concat_audio(parts, out_path)
    return out_path, timeline


def render_language(
    *,
    args: argparse.Namespace,
    project: dict,
    cast_doc: dict,
    lang: str,
    image_paths: list[Path],
    hosts: dict[str, Path],
) -> Path:
    script_rel = script_for(project, lang, args.script if args.lang != "both" else None)
    script = load_script(args.project, script_rel)
    part_id = script.get("part_id", "part-01")
    scenes = script.get("scenes") or []
    if not scenes:
        raise SystemExit(f"Script has no scenes for {lang}")

    work = episode_work_dir(args.project, part_id, lang)
    audio_out = work / "audio"
    clips_out = work / "clips"
    lipsync_out = work / "lipsync"
    main_id = cast_doc["main_character_id"]
    default_host = hosts.get(main_id) or next(iter(hosts.values()))

    print(f"\n=== Language: {lang} ===")
    clip_paths: list[Path] = []
    for i, scene in enumerate(scenes):
        sid = str(scene.get("id", f"{i + 1:02d}"))
        lines = scene_lines(scene, cast_doc)
        if not lines:
            raise SystemExit(f"Scene {sid} missing narration/lines")
        narration = spoken_text(lines)
        print(f"[scene {sid}] {len(lines)} line(s)")
        audio_path, timeline = synthesize_scene_audio(
            lines=lines,
            cast_doc=cast_doc,
            lang=lang,
            audio_dir=audio_out,
            scene_id=sid,
            voice_override=args.voice,
        )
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
            visible = scene_on_screen(scene, lines, cast_doc)
            names = {
                cid: display_name(cast_doc, cid, lang)
                for cid in (cast_doc.get("characters") or {})
            }
            make_talking_clip(
                scene_image=image_paths[i],
                host_image=default_host,
                audio=audio_path,
                cues_json=cues,
                caption=narration,
                lang=lang,
                work_dir=work / "frames" / f"scene_{sid}",
                out_mp4=clip_path,
                interactive=(scene.get("interactive") or None),
                host_images=hosts,
                timeline=timeline,
                on_screen=visible,
                cast_characters=cast_doc.get("characters") or {},
                speaker_names=names,
            )
        clip_paths.append(clip_path)

    final_path = work / f"{args.project}_{part_id}_{lang}.mp4"
    print("[concat] final video")
    concat_clips(clip_paths, final_path)
    return final_path


def main() -> int:
    args = parse_args()
    project = load_project(args.project)
    cast_doc = normalize_cast(project.get("_characters") or {})
    langs = expand_langs(args.lang)
    character_lock = prompt_lock_for(cast_doc)

    base_script_rel = script_for(project, "en", args.script if args.lang == "en" else None)
    base_script = load_script(args.project, base_script_rel)
    part_id = base_script.get("part_id", "part-01")
    base_scenes = base_script.get("scenes") or []
    if not base_scenes:
        raise SystemExit("Base script has no scenes")

    root = episode_root_dir(args.project, part_id)
    images_out = root / "images"
    host_dir = root / "host"

    print(f"Project: {args.project}")
    print(f"Part:    {part_id}")
    print(f"Langs:   {', '.join(langs)}")
    print(f"Cast:    {', '.join((cast_doc.get('characters') or {}).keys())}")
    print(f"Root:    {root}")

    if not args.simple:
        ensure_talking_tools()

    image_paths = prepare_images(
        args=args,
        scenes=base_scenes,
        images_out=images_out,
        character_lock=character_lock,
    )
    hosts = prepare_hosts(
        cast_doc=cast_doc,
        host_dir=host_dir,
        skip_generate=bool(args.simple or args.images_dir or args.skip_images),
    )

    finals: list[Path] = []
    for lang in langs:
        finals.append(
            render_language(
                args=args,
                project=project,
                cast_doc=cast_doc,
                lang=lang,
                image_paths=image_paths,
                hosts=hosts,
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
