from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .paths import project_dir, projects_dir


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected mapping in {path}")
    return data


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_project(slug: str) -> dict[str, Any]:
    base = project_dir(slug)
    project = load_yaml(base / "project.yaml")
    characters = load_yaml(base / "characters.yaml")
    story_path = base / "story.md"
    project["_slug"] = slug
    project["_base"] = str(base)
    project["_characters"] = characters
    project["_story"] = read_text(story_path) if story_path.exists() else ""
    return project


def load_script(slug: str, script_rel: str) -> dict[str, Any]:
    path = project_dir(slug) / script_rel
    return load_yaml(path)


def character_prompt_lock(characters: dict[str, Any]) -> str:
    main = characters.get("main_character", {})
    style = characters.get("style_lock", "").strip()
    bits = [
        style,
        f"{main.get('age_look', 'boy')}",
        f"hair: {main.get('hair', '')}",
        f"outfit: {main.get('outfit', '')}",
        "consistent character",
    ]
    return ", ".join(b for b in bits if b)


def master_memory_path() -> Path:
    return projects_dir() / "_MASTER.md"


def append_master_note(note: str) -> None:
    path = master_memory_path()
    with path.open("a", encoding="utf-8") as f:
        f.write(f"\n- {note.strip()}\n")
