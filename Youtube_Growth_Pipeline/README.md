# Youtube Growth Pipeline

Automated **anime explainer** videos for YouTube:

`script → Edge TTS → anime images → talking host + captions → MP4`

Supports **English and Hindi**, per-character voices, and emotion-based tone. No paid GPU required.

## Put this on your PC

```text
C:\Users\user\Documents\Youtube_Growth_Pipeline
```

| Folder | Purpose |
|--------|---------|
| `pipeline/` | Code + setup |
| `videos/` | Generated videos |
| `projects/` | Memory: characters, story, plans |

## One-time setup (Windows)

1. Install **Python 3.10+** and **FFmpeg** (on PATH).
2. In PowerShell:

```powershell
cd C:\Users\user\Documents\Youtube_Growth_Pipeline\pipeline
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

First talking-video run auto-downloads free **Rhubarb Lip Sync** and caption fonts.

## Generate videos

English:

```powershell
python run_pipeline.py --project sky-blue-why --lang en
```

Hindi:

```powershell
python run_pipeline.py --project sky-blue-why --lang hi
```

Both:

```powershell
python run_pipeline.py --project sky-blue-why --lang both
```

Outputs:

```text
videos\sky-blue-why\part-01\en\sky-blue-why_part-01_en.mp4
videos\sky-blue-why\part-01\hi\sky-blue-why_part-01_hi.mp4
```

### Use your own images

```powershell
python run_pipeline.py --project sky-blue-why --lang both --images-dir "D:\my_images"
```

### Old zoom-only mode

```powershell
python run_pipeline.py --project sky-blue-why --lang en --simple
```

## What “talking” means on this laptop

- 2D puppets with eyes, mouth, hands, and legs
- Speaker talks, gestures, and looks at the viewer
- Other on-screen characters stay visible, blink, and look toward the speaker
- Captions + speaker name
- Short interactive question banners
- Scene `emotion` changes speed/pitch/volume
- Scene `speaker` or `lines` can switch characters and voices
- Optional `on_screen: [sky_boy, sky_guide]` to keep both characters in frame

Example dialogue scene:

```yaml
- id: "04"
  lines:
    - speaker: sky_boy
      emotion: amazed
      text: Blue light scatters more.
    - speaker: sky_guide
      emotion: calm
      text: Yes. That is why the sky looks blue.
```

Supported emotions: `neutral`, `curious`, `excited`, `happy`, `amazed`, `calm`, `serious`, `sad`, `whisper`, `angry`.

This is free 2D talking animation. It is not full AI character walking/acting.
Free Edge TTS cannot do true dramatic acting styles, so emotion is done with tone controls.

## Free tools used

- **Voice:** Microsoft Edge TTS (`edge-tts`)
- **Images:** Pollinations Classic API
- **Lip sync:** Rhubarb Lip Sync
- **Edit:** FFmpeg + Pillow

## Project memory

Before any new part, read:

1. `projects/_MASTER.md`
2. `projects/<slug>/characters.yaml`
3. `projects/<slug>/story.md`
