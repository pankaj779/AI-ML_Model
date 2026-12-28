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
- **slug:** `suraj-24-ghante`
- **title:** अगर सूरज 24 घंटे के लिए गायब हो जाए? (Hindi, about 12 min, 44 scenes)
- **status:** owner watched it, liked it, and approved it for upload (11 min 51 s). Speech speed can be tuned later.
- **details:** `projects/suraj-24-ghante/`
- Earlier project: `sky-blue-why` (English + Hindi)

## Channel rules
1. One idea per short video first, then longer multi-part topics.
2. Keep **character sheets** in project memory so parts don’t mix faces/outfits.
3. Prefer free tools: Edge TTS + Pollinations + Rhubarb + FFmpeg.
4. Never rely on CapCut cloud animations.
5. Current languages: **English + Hindi**.
6. Every new character needs locked look + EN/HI voices in `characters.yaml`.
7. Backgrounds must have **no people** in them; the pipeline draws the characters on top.
8. Each video needs its own story. YouTube does not pay for videos that look mass-produced from a template.
9. Scenes should set `emotion`, and multi-speaker scenes should use `lines`.

## Done so far
- Manual CapCut path tried → too slow
- Pipeline merged to `main`
- User generated first English sky video successfully
- Talking host + captions + interactive banners added
- Hindi script and `--lang en|hi|both` added
- Per-character voices + emotion tone + multi-speaker dialogue added
- Sky cast now includes Sky Boy and Mira
- 2D puppet staging added for eyes/hands/legs and multi-character scenes
- Characters redrawn; Dadi / दादी added; empty backgrounds; run/walk, close shots, day/warm/night light
- Background music (CC0) that follows the mood; labelled diagrams for the science
- Long-video support: resumes after failures, splits long captions, no temporary frame files

## Channel
- Name: एक सवाल
- Handle: @EkSawalTV
- Channel ID: UCDCgPkbIPyxTcHlxvmshlzg
- Contact email: eksawaltv@gmail.com
- Created: 2026-12-28. Profile picture is set. Description, banner, and watermark still need Publish in YouTube Studio.
- Assets: `projects/channel/banner_2560x1440.jpg`, `projects/channel/profile.jpg`, `projects/channel/watermark_150.png`

## Next plan
1. Owner finishes channel description and banner in YouTube Studio.
2. Prepare and connect the upload step. Upload only after the owner says go. Never upload before that.
3. First upload: Hindi Sun video, with title, description, hashtags, and cover picture
4. Later: 20-30s Shorts/Reels from this video, then Instagram
5. Later: speech speed can be tuned if the owner wants it slower

## How agents must remember
Before starting work:
1. Read `projects/_MASTER.md`
2. Read active project folder (`project.yaml`, `characters.yaml`, `story.md`)
3. After changes: update those files in short bullets
