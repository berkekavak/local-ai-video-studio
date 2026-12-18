"""The separate Python environment of the voice clone recipe.

VoxCPM2 needs its own torch and a handful of audio packages, so it does not
share the small environment of the other recipes. ``voice.python_exe`` in
``config/settings.json`` (or the ``LAVS_VOICE_PYTHON`` environment variable)
names that Python; a script that needs it starts itself again there.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

from config import ROOT

SETUP_HINT = (
    "This Python has no '{package}' package. The voice clone recipe needs its own "
    "environment:\n"
    "    python -m venv .venv-voice\n"
    "    .venv-voice\\Scripts\\pip install torch torchaudio "
    "--index-url https://download.pytorch.org/whl/cu128\n"
    "    .venv-voice\\Scripts\\pip install voxcpm faster-whisper psutil imageio-ffmpeg\n"
    "then set voice.python_exe in config/settings.json to that Python\n"
    "(or the LAVS_VOICE_PYTHON environment variable), or run this file with it.")


def audio_16k(path: Path | str, ffmpeg: str):
    """A recording as mono 16 kHz float32 samples, the input speech recognition takes.

    Decoded with ffmpeg, so it does not depend on the audio reader of the
    speech recognition package.
    """
    import numpy as np
    raw = subprocess.run([ffmpeg, "-loglevel", "error", "-i", str(path), "-vn", "-ac", "1",
                          "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True)
    return np.frombuffer(raw.stdout, dtype=np.int16).astype(np.float32) / 32768


def has(package: str) -> bool:
    return importlib.util.find_spec(package) is not None


def voice_python(settings: dict) -> str | None:
    """The configured voice Python, or None when it is not set or is this one.

    A relative path is taken from the root of the repo.
    """
    if os.environ.get("LAVS_VOICE_CHILD"):
        return None
    python_exe = os.environ.get("LAVS_VOICE_PYTHON") or settings.get("voice", {}).get("python_exe")
    if not python_exe:
        return None
    path = Path(python_exe)
    return str(path if path.is_absolute() else ROOT / path)


def relaunch(script: str, settings: dict, package: str) -> None:
    """Run ``script`` again with the voice Python and exit with its result."""
    python_exe = voice_python(settings)
    if not python_exe:
        raise SystemExit(SETUP_HINT.format(package=package))
    if not Path(python_exe).exists():
        raise SystemExit(f"voice.python_exe does not exist: {python_exe}")
    env = dict(os.environ, LAVS_VOICE_CHILD="1")
    done = subprocess.run([python_exe, "-u", str(Path(script).resolve()), *sys.argv[1:]], env=env)
    raise SystemExit(done.returncode)
