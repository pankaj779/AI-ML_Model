#!/usr/bin/env python3
"""Run one episode: script → voices → backgrounds → 2D characters → MP4."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.assemble import (  # noqa: E402
    RATE,
    concat_clips,
    load_speech,
    make_zoomed_clip,
    music_segments,
    silence,
    write_wav,
)
from src.captions import NAME_COLORS, write_captions  # noqa: E402
from src.cast import (  # noqa: E402
    character_prompt,
    display_name,
    get_character,
    normalize_cast,
    on_screen,
    scene_lines,
    voice_for,
)
from src.emotions import tone_for  # noqa: E402
from src.images import BACKGROUND_STYLE, background_prompt, generate_backgrounds  # noqa: E402
from src.logo_strip import LOGO_STRIP_VERSION  # noqa: E402
from src.languages import expand_langs, script_for  # noqa: E402
from src.lipsync import run_rhubarb  # noqa: E402
from src.memory import load_project, load_script  # noqa: E402
from src.paths import episode_root_dir, episode_work_dir, project_dir, videos_dir  # noqa: E402
from src.setup_talking import ensure_talking_tools, fonts_dir  # noqa: E402
from src.talking import FPS, render_scene  # noqa: E402
from src.tts import synthesize  # noqa: E402

LINE_GAP = 0.22
SCENE_TAIL = 0.45
# Only these files change how a scene looks, so editing anything else keeps finished scenes.
CLIP_SOURCES = ("captions.py", "lipsync.py", "puppet.py", "talking.py")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Youtube Growth Pipeline")
    p.add_argument("--project", required=True, help="Project slug, e.g. suraj-24-ghante")
    p.add_argument("--lang", default="en", help="en, hi, or both")
    p.add_argument("--script", default=None, help="Script yaml relative to the project folder")
    p.add_argument("--scenes", default=None, help="Only these scenes, e.g. 01-04 or 01,05,09 (makes a sample)")
    p.add_argument("--images-dir", default=None, help="Use your own scene_<id>.png/.jpg/.webp images")
    p.add_argument("--voice", default=None, help="Use one Edge TTS voice for every character")
    p.add_argument("--audio-only", action="store_true", help="Make the voices and report the length, then stop")
    p.add_argument("--no-music", action="store_true", help="Leave out the background music")
    p.add_argument("--simple", action="store_true", help="Zoom-only scenes, no 2D characters")
    return p.parse_args()


def pick_scenes(scenes: list[dict], selection: str | None) -> list[dict]:
    if not selection:
        return scenes
    ids = [s["id"] for s in scenes]
    wanted: set[str] = set()
    for part in selection.split(","):
        first, _, last = part.strip().partition("-")
        for sid in filter(None, (first, last)):
            if sid not in ids:
                raise SystemExit(f"--scenes: no scene '{sid}'. Available: {ids[0]} to {ids[-1]}")
        wanted.update(ids[ids.index(first) : ids.index(last or first) + 1])
    return [s for s in scenes if s["id"] in wanted]


def load_scenes(project: dict, slug: str, lang: str, args: argparse.Namespace) -> tuple[str, list[dict]]:
    script = load_script(slug, script_for(project, lang, args.script))
    scenes = [{**s, "id": str(s.get("id") or f"{i:02d}")} for i, s in enumerate(script.get("scenes") or [], start=1)]
    if not scenes:
        raise SystemExit(f"Script has no scenes for {lang}")
    return script.get("part_id", "part-01"), pick_scenes(scenes, args.scenes)


def background_id(scene: dict) -> str:
    return str(scene.get("background_from") or scene["id"])


def prepare_backgrounds(
    args: argparse.Namespace, project: dict, cast: dict, script_scenes: list[dict], needed: list[str], out_dir: Path
) -> dict[str, Path]:
    if args.images_dir:
        source = Path(args.images_dir)
        paths = {}
        for sid in needed:
            found = [p for ext in ("png", "jpg", "jpeg", "webp") if (p := source / f"scene_{sid}.{ext}").exists()]
            if not found:
                raise SystemExit(f"Missing scene_{sid}.png (or .jpg/.webp) in {source}")
            paths[sid] = found[0]
        return paths

    by_id = {s["id"]: s for s in script_scenes}
    style = project.get("background_style") or BACKGROUND_STYLE
    prompts = {}
    own = {}
    for sid in needed:
        if sid in by_id and by_id[sid].get("image"):
            own[sid] = project_dir(args.project) / by_id[sid]["image"]
            if not own[sid].exists():
                raise SystemExit(f"Scene {sid}: image not found: {own[sid]}")
            continue
        if sid not in by_id or not by_id[sid].get("image_prompt"):
            raise SystemExit(f"Scene {sid} needs an image_prompt (or image)")
        prompt = by_id[sid]["image_prompt"]
        prompts[sid] = character_prompt(cast, prompt) if args.simple else background_prompt(prompt, style)
    return {**generate_backgrounds(prompts, out_dir), **own}


def build_audio(
    scene: dict, lines: list[dict], cast: dict, lang: str, cache_dir: Path, override: str | None
) -> tuple[Any, list[dict], float]:
    track = silence(0.15)
    timeline = []
    for i, line in enumerate(lines):
        speaker = line["speaker"]
        tone = tone_for(line["emotion"], get_character(cast, speaker).get("voice_tune"))
        speech = load_speech(synthesize(line["text"], cache_dir, voice_for(cast, speaker, lang, override), tone))
        start = len(track) / RATE
        track.extend(speech)
        timeline.append({**line, "start": start, "end": len(track) / RATE, "name": display_name(cast, speaker, lang)})
        track.extend(silence(line["pause"] + (LINE_GAP if i < len(lines) - 1 else SCENE_TAIL)))
    # Whole number of video frames, so picture and sound cannot drift over a long video.
    per_frame = RATE // FPS
    track.extend(silence(((-len(track)) % per_frame) / RATE))
    return track, timeline, len(track) / RATE


def signature(*parts: Any) -> str:
    digest = hashlib.sha1(json.dumps(parts, sort_keys=True, default=str).encode("utf-8"))
    for name in CLIP_SOURCES:
        digest.update((ROOT / "src" / name).read_bytes())
    return digest.hexdigest()


def render_language(args: argparse.Namespace, project: dict, cast: dict, lang: str) -> Path | None:
    part_id, scenes = load_scenes(project, args.project, lang, args)
    root = episode_root_dir(args.project, part_id)
    work = episode_work_dir(args.project, part_id, lang)
    print(f"\n=== {args.project} / {part_id} / {lang}: {len(scenes)} scenes ===")

    prepared = []
    for scene in scenes:
        lines = scene_lines(scene, cast)
        track, timeline, duration = build_audio(scene, lines, cast, lang, work / "voices", args.voice)
        audio = work / "audio" / f"scene_{scene['id']}.wav"
        write_wav(track, audio)
        prepared.append((scene, lines, timeline, duration, audio))
    total = sum(p[3] for p in prepared)
    print(f"[voices] ready, video length {int(total // 60)}m {int(total % 60)}s")
    if args.audio_only:
        return None

    full_scenes = load_scenes(project, args.project, lang, argparse.Namespace(script=args.script, scenes=None))[1]
    needed = list(dict.fromkeys(background_id(s) for s in scenes))
    images_dir = root / ("images_simple" if args.simple else "images")
    images_dir.mkdir(exist_ok=True)
    backgrounds = prepare_backgrounds(args, project, cast, full_scenes, needed, images_dir)

    name_colors = {cid: NAME_COLORS[i % len(NAME_COLORS)] for i, cid in enumerate(cast["characters"])}
    clips = []
    for n, (scene, lines, timeline, duration, audio) in enumerate(prepared, start=1):
        sid = scene["id"]
        background = backgrounds[background_id(scene)]
        clip = work / "clips" / f"scene_{sid}{'_simple' if args.simple else ''}.mp4"
        clips.append(clip)
        sig_file = clip.with_suffix(".sig")
        index = full_scenes.index(scene)
        sig = signature(
            {k: v for k, v in scene.items() if k != "music"}, timeline, index, cast["characters"],
            hashlib.sha1(background.read_bytes()).hexdigest(), hashlib.sha1(audio.read_bytes()).hexdigest(),
            LOGO_STRIP_VERSION,
        )
        if clip.exists() and sig_file.exists() and sig_file.read_text() == sig:
            print(f"[scene {n}/{len(prepared)}] {sid} already done")
            continue
        print(f"[scene {n}/{len(prepared)}] {sid} ({duration:.0f}s)")
        if args.simple:
            make_zoomed_clip(background, audio, clip, duration=duration)
        else:
            visible = on_screen(scene, lines, cast)
            cues = run_rhubarb(
                audio, work / "lipsync" / f"scene_{sid}.json", lang=lang,
                dialog_text=" ".join(line["text"] for line in lines),
            )
            # Beside the fonts folder, so FFmpeg can be given relative names.
            captions = fonts_dir().parent / f"captions_{args.project}_{lang}.ass"
            write_captions(
                captions, lang=lang, timeline=timeline, duration=duration,
                name_colors=name_colors if len(visible) > 1 else {},
                badge=scene.get("badge"), banner=scene.get("interactive"),
            )
            render_scene(
                background=background, audio=audio, captions=captions, fonts_dir=fonts_dir(), out_mp4=clip,
                duration=duration, cues=cues.get("mouthCues") or [], timeline=timeline, visible=visible,
                characters=cast["characters"], scene=scene, index=index,
            )
            captions.unlink()
        sig_file.write_text(sig)

    suffix = "_sample" if args.scenes else ""
    final = work / f"{args.project}_{part_id}_{lang}{suffix}.mp4"
    print("[final] joining scenes and mixing sound")
    moods = {}
    current = None
    for scene in full_scenes:
        current = scene.get("music") or current
        moods[scene["id"]] = None if args.no_music or current == "none" else current
    segments = music_segments([(moods[scene["id"]], duration) for scene, _, _, duration, _ in prepared], ROOT / "music")
    concat_clips(clips, final, segments)
    return final


def main() -> int:
    args = parse_args()
    project = load_project(args.project)
    cast = normalize_cast(project.get("_characters") or {})
    if not (args.simple or args.audio_only):
        ensure_talking_tools()

    for lang in expand_langs(args.lang):
        final = render_language(args, project, cast, lang)
        if final:
            # Kept with the outputs: writing it to _MASTER.md made every render block the next git pull.
            with (videos_dir() / "render_log.txt").open("a", encoding="utf-8") as log:
                log.write(f"{datetime.now():%Y-%m-%d %H:%M}  {final.relative_to(videos_dir())}\n")
            print(f"\nDONE\n{final}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
