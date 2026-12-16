"""Small ffmpeg helpers shared by the recipes (probe, still frames, fitting)."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from config import ffmpeg_exe


def run_ffmpeg(args: list[str], what: str = "ffmpeg") -> None:
    r = subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", *args],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(f"{what} failed:\n{r.stderr[-2000:]}")


def probe(path: Path | str) -> dict:
    """width, height, fps, duration (seconds) and has_audio of a media file.

    Parsed from ``ffmpeg -i`` so ffprobe is not required.
    """
    out = subprocess.run([ffmpeg_exe(), "-hide_banner", "-i", str(path)],
                         capture_output=True, text=True, encoding="utf-8",
                         errors="replace").stderr
    info: dict = {"has_audio": bool(re.search(r"Stream #\S+: Audio", out))}
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", out)
    if m:
        h, mi, s = m.groups()
        info["duration"] = int(h) * 3600 + int(mi) * 60 + float(s)
    v = re.search(r"Stream #\S+: Video:.*?(\d{2,5})x(\d{2,5})", out)
    if v:
        info["width"], info["height"] = int(v.group(1)), int(v.group(2))
    f = re.search(r"([\d.]+) fps", out)
    if f:
        info["fps"] = float(f.group(1))
    if "duration" not in info and "width" not in info:
        raise RuntimeError(f"cannot read {path}")
    return info


def fit_image(src: Path | str, dest: Path | str, width: int, height: int) -> Path:
    """Cover-crop an image to exactly width x height (no stretching).

    H3 stretches a first frame to the canvas, so an image with another
    aspect ratio must be cropped first or faces come out narrow.
    """
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(["-i", str(src), "-vf",
                f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,"
                f"crop={width}:{height}", "-frames:v", "1", "-update", "1", str(dest)],
               "fit_image")
    return dest


def limit_image(src: Path | str, dest: Path | str, max_pixels: int = 1_500_000) -> Path:
    """Downscale an image that is larger than max_pixels (keeps the aspect)."""
    info = probe(src)
    if info["width"] * info["height"] <= max_pixels:
        return Path(src)
    scale = (max_pixels / (info["width"] * info["height"])) ** 0.5
    w = max(16, int(info["width"] * scale) // 16 * 16)
    h = max(16, int(info["height"] * scale) // 16 * 16)
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(["-i", str(src), "-vf", f"scale={w}:{h}:flags=lanczos",
                "-frames:v", "1", "-update", "1", str(dest)], "limit_image")
    return dest


def last_frame(clip: Path | str, dest: Path | str) -> Path:
    """Save the last frame of a clip as an image."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    # every frame of the last 0.2 s overwrites the file; the final one stays
    run_ffmpeg(["-sseof", "-0.2", "-i", str(clip), "-update", "1", str(dest)],
               "last_frame")
    return dest


def to_voice_wav(src: Path | str, dest: Path | str, max_sec: float = 15.0) -> Path:
    """Reference voice: mono, 48 kHz, at most max_sec seconds."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(["-i", str(src), "-t", str(max_sec), "-vn", "-ac", "1", "-ar", "48000",
                str(dest)], "to_voice_wav")
    return dest


def unique_path(path: Path | str) -> Path:
    """path if it is free, otherwise path with _2, _3 ... before the suffix."""
    path = Path(path)
    if not path.exists():
        return path
    n = 2
    while path.with_name(f"{path.stem}_{n}{path.suffix}").exists():
        n += 1
    return path.with_name(f"{path.stem}_{n}{path.suffix}")
