from __future__ import annotations

import platform
import shutil
import zipfile
from pathlib import Path
from urllib.request import urlretrieve

from .paths import pipeline_dir

RHUBARB_VERSION = "1.14.0"
RHUBARB_BASE = (
    "https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/"
    f"v{RHUBARB_VERSION}"
)

FONT_URLS = {
    "NotoSans-Regular.ttf": (
        "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/"
        "NotoSans/NotoSans-Regular.ttf"
    ),
    "NotoSansDevanagari-Regular.ttf": (
        "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/"
        "NotoSansDevanagari/NotoSansDevanagari-Regular.ttf"
    ),
}


def vendor_dir() -> Path:
    path = pipeline_dir() / "vendor"
    path.mkdir(parents=True, exist_ok=True)
    return path


def fonts_dir() -> Path:
    path = pipeline_dir() / "assets" / "fonts"
    path.mkdir(parents=True, exist_ok=True)
    return path


def rhubarb_binary() -> Path:
    system = platform.system().lower()
    root = vendor_dir() / f"Rhubarb-Lip-Sync-{RHUBARB_VERSION}"
    if system.startswith("win"):
        return root / "rhubarb.exe"
    return root / "rhubarb"


def _rhubarb_zip_name() -> str:
    system = platform.system().lower()
    if system.startswith("win"):
        return f"Rhubarb-Lip-Sync-{RHUBARB_VERSION}-Windows.zip"
    if system == "darwin":
        return f"Rhubarb-Lip-Sync-{RHUBARB_VERSION}-macOS.zip"
    return f"Rhubarb-Lip-Sync-{RHUBARB_VERSION}-Linux.zip"


def ensure_rhubarb() -> Path:
    binary = rhubarb_binary()
    if binary.exists():
        return binary

    zip_name = _rhubarb_zip_name()
    zip_path = vendor_dir() / zip_name
    url = f"{RHUBARB_BASE}/{zip_name}"
    print(f"[setup] downloading Rhubarb Lip Sync ({zip_name})")
    urlretrieve(url, zip_path)

    extract_to = vendor_dir()
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(extract_to)

    # Official zips unpack into Rhubarb-Lip-Sync-1.14.0-<OS>/
    unpacked = None
    for child in extract_to.iterdir():
        if child.is_dir() and child.name.startswith(f"Rhubarb-Lip-Sync-{RHUBARB_VERSION}"):
            unpacked = child
            break
    if unpacked is None:
        raise RuntimeError("Rhubarb zip extracted, but folder was not found")

    target = vendor_dir() / f"Rhubarb-Lip-Sync-{RHUBARB_VERSION}"
    if target.exists():
        shutil.rmtree(target)
    unpacked.rename(target)

    binary = rhubarb_binary()
    if not binary.exists():
        raise RuntimeError(f"Rhubarb binary missing after setup: {binary}")
    if not platform.system().lower().startswith("win"):
        binary.chmod(binary.stat().st_mode | 0o111)
    zip_path.unlink(missing_ok=True)
    return binary


def _windows_font_candidates(lang: str) -> list[Path]:
    windir = Path(r"C:\Windows\Fonts")
    if lang == "hi":
        return [
            windir / "Nirmala.ttf",
            windir / "NirmalaB.ttf",
            windir / "mangal.ttf",
        ]
    return [windir / "arial.ttf", windir / "segoeui.ttf"]


def _linux_font_candidates(lang: str) -> list[Path]:
    if lang == "hi":
        return [
            Path("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"),
            Path("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"),
        ]
    return [
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"),
    ]


def ensure_fonts() -> None:
    for name, url in FONT_URLS.items():
        dest = fonts_dir() / name
        if dest.exists():
            continue
        print(f"[setup] downloading font {name}")
        try:
            urlretrieve(url, dest)
        except Exception as exc:  # noqa: BLE001
            print(f"  font download skipped: {exc}")


def font_for(lang: str) -> Path:
    ensure_fonts()
    preferred = (
        fonts_dir() / "NotoSansDevanagari-Regular.ttf"
        if lang == "hi"
        else fonts_dir() / "NotoSans-Regular.ttf"
    )
    if preferred.exists():
        return preferred

    candidates = []
    system = platform.system().lower()
    if system.startswith("win"):
        candidates.extend(_windows_font_candidates(lang))
    else:
        candidates.extend(_linux_font_candidates(lang))
    for path in candidates:
        if path.exists():
            return path
    raise SystemExit(
        "No usable font found for captions. Re-run setup or install Noto fonts."
    )


def ensure_talking_tools() -> Path:
    ensure_fonts()
    return ensure_rhubarb()
