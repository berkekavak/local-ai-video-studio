"""Settings and path resolution.

Nothing machine-specific is hardcoded. Settings come from
``config/settings.json`` when it exists and from
``config/settings.example.json`` otherwise. Copy the example, then edit the
copy; ``settings.json`` is git-ignored.

Environment overrides (handy for agents and CI):
    LAVS_COMFYUI_URL   base URL of the ComfyUI server
    LAVS_FFMPEG_DIR    folder that contains ffmpeg (and ffprobe)
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
WORKFLOW_DIR = ROOT / "workflows"
OUTPUT_DIR = ROOT / "output"
WORK_DIR = OUTPUT_DIR / "work"


def load_settings() -> dict:
    path = CONFIG_DIR / "settings.json"
    if not path.exists():
        path = CONFIG_DIR / "settings.example.json"
    with open(path, "r", encoding="utf-8") as f:
        settings = json.load(f)
    if os.environ.get("LAVS_COMFYUI_URL"):
        settings["comfyui"]["base_url"] = os.environ["LAVS_COMFYUI_URL"]
    if os.environ.get("LAVS_FFMPEG_DIR"):
        settings["ffmpeg_dir"] = os.environ["LAVS_FFMPEG_DIR"]
    return settings


def ffmpeg_exe(settings: dict | None = None) -> str:
    """Path of the ffmpeg binary.

    Order: ``ffmpeg_dir`` from the settings, then PATH, then the copy that
    ships with the ``imageio-ffmpeg`` package.
    """
    settings = settings if settings is not None else load_settings()
    folder = settings.get("ffmpeg_dir") or ""
    if folder:
        for name in ("ffmpeg.exe", "ffmpeg"):
            candidate = Path(folder) / name
            if candidate.exists():
                return str(candidate)
    found = shutil.which("ffmpeg")
    if found:
        return found
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def parse_size(text: str) -> tuple[int, int]:
    """'704x1280' -> (704, 1280). Both sides must be multiples of 32."""
    w, h = (int(x) for x in text.lower().split("x"))
    if w % 32 or h % 32:
        raise ValueError(f"size {text}: width and height must be multiples of 32")
    return w, h


def read_prompt(prompt: str | None, prompt_file: str | None) -> str:
    """Recipes accept --prompt or --prompt-file (no shell quoting trouble)."""
    if prompt_file:
        return Path(prompt_file).read_text(encoding="utf-8").strip()
    if prompt:
        return prompt.strip()
    raise SystemExit("give --prompt or --prompt-file")
