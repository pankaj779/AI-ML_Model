# Youtube Growth Pipeline — Master Memory

> Agents and humans: **read this before every task.** Update it after every meaningful change.

## What we are doing
Build an **automated anime-style educational YouTube channel**.
Owner is strong at **stories**, weak on manual CapCut editing, and wants **automation**.

## Hardware reality
- Current PC: HP EliteBook 840 G3 (i5-6300U, 8GB RAM, Intel HD 520) — **no CUDA GPU**
- Cannot run AniSora / local AI video models
- Pipeline style: **script → free TTS → anime stills → 2D puppets + captions → MP4**
- Expensive RTX laptop deferred for later

## Chosen approach
**Automated pipeline (not CapCut, not full app yet).**
User gives topic/story → pipeline outputs publishable MP4 in **English and/or Hindi**.
Talking host = free 2D puppets with lip sync, eye look/blink, hand gestures, and simple leg motion.
Multi-character scenes keep everyone on screen; only the current speaker talks.
Voices: per-character + emotion tone via Edge TTS rate/pitch/volume.
Full AI character acting is not possible on current hardware.

## Folder contract (never break)
```
Youtube_Growth_Pipeline/
  pipeline/   # code + setup
  videos/     # generated videos only
  projects/   # long-term memory (characters, story, plans)
```
Windows home path target:
`C:\Users\user\Documents\Youtube_Growth_Pipeline`

## Active project
- **slug:** `sky-blue-why`
- **title:** Why is the sky blue? / आसमान नीला क्यों है?
- **status:** talking + bilingual upgrade
- **details:** `projects/sky-blue-why/`

## Channel rules
1. One idea per short video first, then longer multi-part topics.
2. Keep **character sheets** in project memory so parts don’t mix faces/outfits.
3. Prefer free tools: Edge TTS + Pollinations + Rhubarb + FFmpeg.
4. Never rely on CapCut cloud animations.
5. Current languages: **English + Hindi**.
6. Every new character needs locked look + EN/HI voices in `characters.yaml`.
7. Scenes should set `emotion`, and multi-speaker scenes should use `lines`.

## Done so far
- Manual CapCut path tried → too slow
- Pipeline merged to `main`
- User generated first English sky video successfully
- Talking host + captions + interactive banners added
- Hindi script and `--lang en|hi|both` added
- Per-character voices + emotion tone + multi-speaker dialogue added
- Sky cast now includes Sky Boy and Mira
- 2D puppet staging added for eyes/hands/legs and multi-character scenes

## Next plan
1. User pulls `main` and renders a new topic
2. Keep Sky Boy continuity across parts
3. Later: YouTube/Instagram upload automation

## How agents must remember
Before starting work:
1. Read `projects/_MASTER.md`
2. Read active project folder (`project.yaml`, `characters.yaml`, `story.md`)
3. After changes: update those files in short bullets

- Rendered `sky-blue-why/part-01/en/sky-blue-why_part-01_en.mp4`

- Rendered `sky-blue-why/part-01/hi/sky-blue-why_part-01_hi.mp4`

- Rendered `sky-blue-why/part-01/en/sky-blue-why_part-01_en.mp4`

- Rendered `sky-blue-why/part-01/hi/sky-blue-why_part-01_hi.mp4`

- Rendered `sky-blue-why/part-01/en/sky-blue-why_part-01_en.mp4`

- Rendered `sky-blue-why/part-01/hi/sky-blue-why_part-01_hi.mp4`
