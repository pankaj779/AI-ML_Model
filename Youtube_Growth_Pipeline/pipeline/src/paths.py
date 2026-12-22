from __future__ import annotations

from pathlib import Path


def root_dir() -> Path:
    """Youtube_Growth_Pipeline root (parent of pipeline/)."""
    return Path(__file__).resolve().parents[2]


def pipeline_dir() -> Path:
    return root_dir() / "pipeline"


def videos_dir() -> Path:
    return root_dir() / "videos"


def projects_dir() -> Path:
    return root_dir() / "projects"


def project_dir(slug: str) -> Path:
    return projects_dir() / slug


def episode_root_dir(slug: str, part_id: str) -> Path:
    path = videos_dir() / slug / part_id
    path.mkdir(parents=True, exist_ok=True)
    (path / "images").mkdir(exist_ok=True)
    (path / "host").mkdir(exist_ok=True)
    return path


def episode_work_dir(slug: str, part_id: str, lang: str = "en") -> Path:
    root = episode_root_dir(slug, part_id)
    path = root / lang
    path.mkdir(parents=True, exist_ok=True)
    (path / "audio").mkdir(exist_ok=True)
    (path / "clips").mkdir(exist_ok=True)
    (path / "lipsync").mkdir(exist_ok=True)
    (path / "frames").mkdir(exist_ok=True)
    return path
