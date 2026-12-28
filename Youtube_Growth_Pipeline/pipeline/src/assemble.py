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


def media_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], text=True
    )
    return float(out)


def music_segments(moods: list[tuple[str | None, float]], music_dir: Path) -> list[dict]:
    """Turn (mood, seconds) per scene into music segments.

    A track that returns later continues where it stopped, so it does not replay its opening.
    """
    segments: list[dict] = []
    clock = 0.0
    for mood, seconds in moods:
        if segments and segments[-1]["mood"] == mood:
            segments[-1]["length"] += seconds
        else:
            segments.append({"mood": mood, "start": clock, "length": seconds})
        clock += seconds

    played: dict[str, float] = {}
    result = []
    for seg in segments:
        mood = seg["mood"]
        if not mood:
            continue
        path = music_dir / f"{mood}.mp3"
        if not path.exists():
            known = ", ".join(sorted(p.stem for p in music_dir.glob("*.mp3")))
            raise SystemExit(f"No music named '{mood}'. Available: {known}, or 'none'")
        offset = played.get(mood, 0.0) % media_duration(path)
        played[mood] = played.get(mood, 0.0) + seg["length"]
        result.append({**seg, "path": path, "offset": offset})
    return result


def _mix_filter(segments: list[dict]) -> str:
    """Voice at YouTube loudness, with music underneath that drops while anyone speaks."""
    voice = "[0:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo"
    if not segments:
        return f"{voice}[out]"
    parts = [f"{voice},asplit[voice][key]"]
    for i, seg in enumerate(segments, start=1):
        length = seg["length"] + 1.5  # overlaps the next mood for a crossfade
        parts.append(
            f"[{i}:a]atrim=start={seg['offset']:.3f}:duration={length:.3f},asetpts=PTS-STARTPTS,aresample=48000,"
            f"aformat=channel_layouts=stereo,afade=t=in:d=1.5,afade=t=out:st={max(0, length - 2):.3f}:d=2,"
            f"adelay={int(seg['start'] * 1000)}:all=1[m{i}]"
        )
    labels = "".join(f"[m{i}]" for i in range(1, len(segments) + 1))
    parts.append(f"{labels}amix=inputs={len(segments)}:normalize=0,volume=-9dB[bed]")
    parts.append("[bed][key]sidechaincompress=threshold=0.02:ratio=2.5:attack=80:release=1400[ducked]")
    parts.append("[voice][ducked]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.84:level=0[out]")
    return ";".join(parts)


def concat_clips(clips: list[Path], out_mp4: Path, segments: list[dict]) -> None:
    list_file = out_mp4.with_suffix(".txt")
    list_file.write_text("".join(f"file '{c.resolve().as_posix()}'\n" for c in clips), encoding="utf-8")
    music = [arg for seg in segments for arg in ("-stream_loop", "-1", "-i", str(seg["path"]))]
    # Every clip has identical video settings, so the picture is copied and only the sound is mixed.
    run_ffmpeg([
        "-f", "concat", "-safe", "0", "-i", str(list_file), *music,
        "-filter_complex", _mix_filter(segments), "-map", "0:v", "-map", "[out]",
        "-c:v", "copy", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out_mp4),
    ])
    list_file.unlink()
