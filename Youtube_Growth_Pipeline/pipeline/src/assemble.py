from __future__ import annotations

import subprocess
import wave
from array import array
from pathlib import Path

RATE = 24000


def run_ffmpeg(args: list[str], *, cwd: Path | None = None) -> None:
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], check=True, cwd=cwd)


def load_speech(mp3: Path, *, threshold: int = 260, keep_sec: float = 0.06) -> array:
    """Decode to mono samples and trim the silence Edge TTS adds around every line."""
    raw = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", str(mp3), "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"],
        check=True,
        stdout=subprocess.PIPE,
    ).stdout
    samples = array("h")
    samples.frombytes(raw)
    start, end = 0, len(samples)
    while start < end and abs(samples[start]) < threshold:
        start += 1
    while end > start and abs(samples[end - 1]) < threshold:
        end -= 1
    keep = int(keep_sec * RATE)
    return samples[max(0, start - keep) : end + keep]


def silence(seconds: float) -> array:
    return array("h", bytes(2 * int(seconds * RATE)))


def write_wav(samples: array, out_path: Path) -> None:
    with wave.open(str(out_path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes(samples.tobytes())


def make_zoomed_clip(image: Path, audio: Path, out_mp4: Path, *, duration: float, fps: int = 30) -> None:
    """Slow zoom over a still image, used by --simple mode."""
    frames = max(int(duration * fps), 1)
    vf = (
        "scale=2560:1440:force_original_aspect_ratio=increase,crop=2560:1440,"
        f"zoompan=z='1+0.1*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        f":d={frames}:s=1280x720:fps={fps},format=yuv420p"
    )
    run_ffmpeg([
        "-i", str(image), "-i", str(audio), "-vf", vf, "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-c:a", "aac", "-b:a", "128k", "-shortest", str(out_mp4),
    ])


def concat_clips(clips: list[Path], out_mp4: Path) -> None:
    list_file = out_mp4.with_suffix(".txt")
    list_file.write_text("".join(f"file '{c.resolve().as_posix()}'\n" for c in clips), encoding="utf-8")
    # Every clip has identical video settings, so only the audio is re-encoded (to YouTube loudness).
    run_ffmpeg([
        "-f", "concat", "-safe", "0", "-i", str(list_file), "-c:v", "copy",
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart", str(out_mp4),
    ])
    list_file.unlink()
