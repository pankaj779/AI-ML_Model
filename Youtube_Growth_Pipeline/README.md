# Youtube Growth Pipeline

Automated **anime explainer** videos for YouTube:

`topic/script → Edge TTS (free) → anime images (free) → zoom motion (FFmpeg) → MP4`

No CapCut. No paid GPU required for this style.

## Put this on your PC

Target path:

```text
C:\Users\user\Documents\Youtube_Growth_Pipeline
```

Copy/sync this entire folder there. Keep these 3 areas forever:

| Folder | Purpose |
|--------|---------|
| `pipeline/` | Code + setup |
| `videos/` | Generated videos |
| `projects/` | Memory: characters, story, plans (so we never forget continuity) |

## One-time setup (Windows)

1. Install **Python 3.10+** and **FFmpeg** (must be on PATH).
2. Open PowerShell in `Youtube_Growth_Pipeline\pipeline`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Generate a video

```powershell
cd C:\Users\user\Documents\Youtube_Growth_Pipeline\pipeline
.\.venv\Scripts\Activate.ps1
python run_pipeline.py --project sky-blue-why
```

Output lands in:

```text
videos\sky-blue-why\part-01\sky-blue-why_part-01.mp4
```

### Use your own images (skip free image API)

```powershell
python run_pipeline.py --project sky-blue-why --images-dir "D:\my_images"
```

Name files `scene_01.png` … or just keep them in order.

## Free tools used

- **Voice:** Microsoft Edge TTS (`edge-tts`) — free, no key
- **Images:** Pollinations Classic API — free, no key, ~45s between images
- **Edit/motion:** FFmpeg zoompan — free, offline

## Project memory (important)

Before any new part, read:

1. `projects/_MASTER.md`
2. `projects/<slug>/characters.yaml`
3. `projects/<slug>/story.md`

When characters/story change, update those files immediately so multi-part topics stay consistent.
