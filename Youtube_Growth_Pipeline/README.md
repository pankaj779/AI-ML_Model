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

Name them `scene_01.png`, `scene_02.png` and so on (`.jpg` and `.webp` also work).

### Long videos

```powershell
python run_pipeline.py --project suraj-24-ghante --lang hi --audio-only      # check the length
python run_pipeline.py --project suraj-24-ghante --lang hi --scenes 01-03    # quick sample
python run_pipeline.py --project suraj-24-ghante --lang hi                   # full video
```

If anything stops midway, run the same command again. Finished voices, images and scenes are reused.

### Zoom-only mode

```powershell
python run_pipeline.py --project sky-blue-why --lang en --simple
```

## Writing a scene

```yaml
- id: "24"
  image_prompt: cozy village house interior lit by clay lamps   # scenery only, no people
  light: warm          # day, warm, night
  shot: wide           # wide, close, diagram (small characters at the edges)
  action: stand        # stand, walk, run
  mood: sad            # face of whoever is listening
  music: warm          # mystery, tense, warm, none; plays until another scene changes it
  badge: घंटा 8         # label in the top-left corner
  interactive: कमेंट करो!  # banner in the last seconds
  on_screen: [sky_boy, dadi]
  lines:               # [speaker, emotion, text] or [speaker, emotion, text, pause seconds]
    - [dadi, happy, "अरे मेरे बच्चे!"]
    - [sky_boy, sad, "दादी, आपको डर नहीं लगा?", 0.4]
```

Instead of `image_prompt` you can use `background_from: "24"` to reuse another scene's picture,
or `image: backgrounds/my_photo.jpg` for your own picture inside the project folder.

Emotions: `neutral`, `curious`, `excited`, `happy`, `amazed`, `calm`, `serious`, `sad`, `whisper`, `scared`, `angry`.
They change the face, the hands, and the voice's speed, pitch and volume.

Characters are defined in `characters.yaml`: `look` sets the drawing, `voices` and `voice_tune` set the voice.

## Free tools used

- **Voice:** Microsoft Edge TTS (`edge-tts`)
- **Images:** Pollinations Classic API
- **Lip sync:** Rhubarb Lip Sync
- **Music:** CC0 (public domain) tracks, listed in `pipeline/music/CREDITS.md`
- **Edit:** FFmpeg + Pillow

## YouTube upload

Upload stays locked. A normal run only prints the plan. Nothing goes to YouTube until you pass `--confirm-upload`, and only after you say go.

One-time Google setup, signed in as the account that owns `@EkSawalTV`:

1. Open [Google Cloud Console](https://console.cloud.google.com/).
2. Create a project, for example `Ek Sawal Upload`.
3. Enable **YouTube Data API v3**.
4. Open **OAuth consent screen**. Choose External. Add your Gmail as a test user.
5. Open **Credentials** → **Create credentials** → **OAuth client ID** → **Desktop app**.
6. Download the JSON and save it as:

```text
C:\Users\user\Documents\Youtube_Growth_Pipeline\pipeline\secrets\client_secret.json
```

Then, in the pipeline folder:

```powershell
pip install -r requirements.txt
python run_pipeline.py --project suraj-24-ghante --lang hi
python make_shorts.py --project suraj-24-ghante --lang hi
python upload_youtube.py --auth
python upload_youtube.py --project suraj-24-ghante --lang hi
python upload_youtube.py --project suraj-24-ghante --lang hi --shorts
```

The first upload command only shows the title, file, and privacy. The default privacy is **private**.

## Project memory

Before any new part, read:

1. `projects/_MASTER.md`
2. `projects/<slug>/characters.yaml`
3. `projects/<slug>/story.md`
