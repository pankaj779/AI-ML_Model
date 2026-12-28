# Agent instructions for Youtube Growth Pipeline

## Always do this first
1. Read `projects/_MASTER.md`
2. Read the active project under `projects/<slug>/` (`project.yaml`, `characters.yaml`, `story.md`)
3. Keep character + story continuity across parts

## Folder rules
- Code only in `pipeline/`
- Outputs only in `videos/`
- Long-term memory only in `projects/`
- Windows sync path: `C:\Users\user\Documents\Youtube_Growth_Pipeline`

## After each meaningful change
Update `_MASTER.md` and the active project files with short bullets:
- what changed
- what is next
- any new characters / plot facts

## Languages
- Support `en` and `hi` for now
- Hindi scripts live next to English scripts (`*_script.hi.yaml`)

## Voices and emotion
- Character voices live in `characters.yaml`
- Scene `emotion` changes tone
- Multi-speaker scenes use `lines` with `speaker` + `emotion` + `text`
- Use `on_screen` when more than one character should stay visible
- `voice_tune` in `characters.yaml` separates two characters who share a voice (Hindi has only one male and one female voice)

## Backgrounds
- `image_prompt` describes scenery only, never people
- Reuse a background with `background_from` to save image waiting time

- The free image model cannot draw specific objects or diagrams reliably; look at every picture, and use `image:` with `shot: diagram` when viewers must see something exact
- Explain science in everyday words with one simple comparison, and keep every claim correct

## Music
- `music:` on a scene picks a track from `pipeline/music/`; only add tracks whose licence allows monetized videos, and list them in `CREDITS.md`

## Before a long render
- Run `--audio-only` to check the length, then `--scenes` for a sample the owner approves

## YouTube upload
- Prepare title, description, tags, and thumbnail first
- `upload_youtube.py` is a dry run unless `--confirm-upload` is passed
- Never upload a video or Short until the owner gives a clear go-ahead
- Default privacy is private

## Do not
- Suggest CapCut cloud animations as the main path
- Invent a new main character without writing them into `characters.yaml`
- Mix outfits/hair for the locked main character
- Promise full AI character acting on the current no-GPU laptop
