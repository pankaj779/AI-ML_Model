# Youtube Growth Pipeline — Master Memory

> Agents and humans: **read this before every task.** Update it after every meaningful change.

## What we are doing
Build an **automated anime-style educational YouTube channel**.
Owner is strong at **stories**, weak on manual CapCut editing, and wants **automation**.

## Hardware reality
- Current PC: HP EliteBook 840 G3 (i5-6300U, 8GB RAM, Intel HD 520) — **no CUDA GPU**
- Cannot run AniSora / local AI video models
- Pipeline style: **script → free TTS → anime stills → zoom motion → MP4** (FFmpeg)
- Expensive RTX laptop deferred for later

## Chosen approach
**Automated pipeline (not CapCut, not full app yet).**
User gives topic/story → pipeline outputs publishable MP4.
Full app can come later once this works.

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
- **title:** Why is the sky blue?
- **status:** first test topic / pipeline bootstrap
- **details:** `projects/sky-blue-why/`

## Channel rules
1. One idea per short video first (45–90s), then longer multi-part topics.
2. Keep **character sheets** in project memory so parts don’t mix faces/outfits.
3. Prefer free tools: Edge TTS + Pollinations images + FFmpeg.
4. Never rely on CapCut cloud animations.

## Done so far
- Manual CapCut path tried → too slow / network issues on Animation tab
- Agreed to automate instead of manual editing
- Pipeline scaffold created: `pipeline/run_pipeline.py`
- Project memory system created under `projects/`
- First topic seeded: `sky-blue-why` (Sky Boy character locked)
- Offline smoke test path verified (TTS + FFmpeg zoom + concat)

## Next plan
1. Sync folder to `C:\Users\user\Documents\Youtube_Growth_Pipeline`
2. Generate real anime images via pipeline (or `--images-dir`)
3. Publish first test video
4. Later: optional app UI / stronger character consistency

## How agents must remember
Before starting work:
1. Read `projects/_MASTER.md`
2. Read active project folder (`project.yaml`, `characters.yaml`, `story.md`)
3. After changes: update those files in short bullets

- Rendered `sky-blue-why/part-01` → `sky-blue-why/part-01/sky-blue-why_part-01.mp4`

- Rendered `sky-blue-why/part-01` → `sky-blue-why/part-01/sky-blue-why_part-01.mp4`
