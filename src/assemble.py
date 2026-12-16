"""Join shots into one video and finish it for publishing (ffmpeg only).

  * ``join_chain``  chained shots -> one continuous take, hidden cuts
  * ``concat``      plain hard cuts
  * ``finish``      60 fps motion interpolation, 1080x1920 (or any size),
                    loudness normalisation, optional AI upscale first
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import numpy as np

from config import WORK_DIR, ffmpeg_exe
from media import probe, run_ffmpeg

XFADE = 0.125  # three frames at 24 fps: hides the one-frame VAE jump at a cut


def speech_segments(clip: Path, duration: float, noise: str = "-22dB",
                    min_silence: float = 0.30) -> list[tuple[float, float]]:
    """Intervals with speech, from ffmpeg silencedetect on a voice band.

    H3 mixes ambience under the voices; speech sits well above -22 dB.
    """
    cmd = [ffmpeg_exe(), "-i", str(clip), "-af",
           f"highpass=f=200,lowpass=f=3500,silencedetect=noise={noise}:d={min_silence}",
           "-f", "null", "-"]
    out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                         errors="replace").stderr
    starts = [float(m) for m in re.findall(r"silence_start:\s*([\d.]+)", out)]
    ends = [float(m) for m in re.findall(r"silence_end:\s*([\d.]+)", out)]
    segs, cursor = [], 0.0
    for s, e in zip(starts, ends + [duration]):
        if s - cursor >= 0.30:
            segs.append((cursor, s))
        cursor = e
    if duration - cursor >= 0.30:
        segs.append((cursor, duration))
    merged: list[list[float]] = []
    for seg in segs:
        if merged and seg[0] - merged[-1][1] < 0.25:
            merged[-1][1] = seg[1]
        else:
            merged.append(list(seg))
    return [(a, b) for a, b in merged]


def static_tail_frames(clip: Path, threshold: float = 0.5) -> int:
    """Number of motionless frames at the end of a clip.

    A shot that is steered to a last frame often arrives early and then
    freezes. Those frames are dead time at the cut.
    """
    info = probe(clip)
    w, h = max(2, info["width"] // 8), max(2, info["height"] // 8)
    raw = subprocess.run([ffmpeg_exe(), "-loglevel", "error", "-i", str(clip),
                          "-vf", f"scale={w}:{h},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    frames = np.frombuffer(raw, np.uint8).astype(np.float32)
    frames = frames[: len(frames) // (w * h) * (w * h)].reshape(-1, h, w)
    diffs = np.abs(frames[1:] - frames[:-1]).mean(axis=(1, 2))
    k = len(diffs)
    while k > 0 and diffs[k - 1] < threshold:
        k -= 1
    return len(diffs) - k


def join_chain(clips: list[Path], out: Path, *, trim_static_tail: list[bool] | None = None,
               crossfade: float = XFADE) -> Path:
    """Join chained shots (shot N+1 starts on the last frame of shot N).

    The duplicated first frame of every following shot is dropped, frozen
    tails are trimmed (never into speech) and each cut gets a three-frame
    crossfade, so the result plays as one take.
    """
    n = len(clips)
    if n == 1:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        run_ffmpeg(["-i", str(clips[0]), "-map_metadata", "-1", "-c", "copy", str(out)], "join")
        return Path(out)
    trim_static_tail = trim_static_tail or [False] * n
    starts, ends = [], []
    for i, clip in enumerate(clips):
        full = probe(clip)["duration"]
        end = full
        if i < n - 1 and trim_static_tail[i]:
            tail = static_tail_frames(clip)
            if tail > 1:
                segs = speech_segments(clip, full)
                keep_until = (segs[-1][1] + 0.3) if segs else 0.0
                end = max(full - (tail - 1) / 24, min(full, keep_until))
                print(f"  [join] shot {i + 1}: {tail} frozen frames, "
                      f"trimmed {full - end:.2f} s")
        starts.append(0.0 if i == 0 else 1 / 24)
        ends.append(end)
    fc = "".join(
        f"[{i}:v]trim={starts[i]:.4f}:{ends[i]:.4f},setpts=PTS-STARTPTS,"
        f"fps=24,format=yuv420p,settb=AVTB[v{i}];"
        f"[{i}:a]atrim={starts[i]:.4f}:{ends[i]:.4f},asetpts=PTS-STARTPTS,"
        f"aformat=sample_rates=48000:channel_layouts=stereo[a{i}];"
        for i in range(n))
    vprev, aprev, acc = "[v0]", "[a0]", ends[0] - starts[0]
    for i in range(1, n):
        vo, ao = ("[v]", "[a]") if i == n - 1 else (f"[vx{i}]", f"[ax{i}]")
        fc += (f"{vprev}[v{i}]xfade=transition=fade:duration={crossfade}:"
               f"offset={acc - crossfade:.4f}{vo};"
               f"{aprev}[a{i}]acrossfade=d={crossfade}{ao};")
        acc += ends[i] - starts[i] - crossfade
        vprev, aprev = vo, ao
    args: list[str] = []
    for clip in clips:
        args += ["-i", str(clip)]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg([*args, "-filter_complex", fc.rstrip(";"), "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-map_metadata", "-1", str(out)], "join")
    print(f"  [join] {n} shots -> {out} ({acc:.2f} s)")
    return Path(out)


def concat(clips: list[Path], out: Path) -> Path:
    """Hard cuts, re-encoded so clips from different recipes fit together."""
    info = probe(clips[0])
    w, h = info["width"], info["height"]
    n = len(clips)
    fc = "".join(
        f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},"
        f"fps=24,format=yuv420p,setsar=1[v{i}];"
        f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo[a{i}];"
        for i in range(n))
    fc += "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"
    args: list[str] = []
    for clip in clips:
        args += ["-i", str(clip)]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg([*args, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-map_metadata", "-1", str(out)], "concat")
    return Path(out)


def finish(src: Path, out: Path, *, width: int = 1080, height: int = 1920,
           fps: int = 60, loudness: float | None = -14.0, upscale: str | None = None,
           upscale_blend: float = 1.0, max_bitrate: str = "14M") -> Path:
    """Publish-ready master.

    fps       24 keeps the film look; 60 runs motion interpolation
              (ffmpeg minterpolate), which suits animation and talking heads.
    upscale   None, "span" or "esrgan": AI 2x upscale on the 24 fps frames
              before any scaling (see src/upscale.py).
    loudness  integrated loudness target in LUFS (None leaves audio alone).
    """
    src = Path(src)
    if upscale:
        from upscale import ensure_upscaled
        src = ensure_upscaled(src, WORK_DIR / "upscaled", upscale, upscale_blend)
    filters = []
    if fps and fps > 30:
        filters.append(f"minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1")
    # cover-crop to the target aspect: scale, then crop the overflow
    filters.append(f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos")
    filters.append(f"crop={width}:{height}")
    if not upscale:
        filters.append("unsharp=5:5:0.6:3:3:0.3")
    filters.append("format=yuv420p")
    args = ["-i", str(src), "-vf", ",".join(filters)]
    has_audio = probe(src).get("has_audio")
    if has_audio and loudness is not None:
        args += ["-af", f"loudnorm=I={loudness}:TP=-1.5:LRA=11", "-ar", "48000"]
    args += ["-r", str(fps or 24), "-c:v", "libx264", "-preset", "slow", "-crf", "17",
             "-maxrate", max_bitrate, "-bufsize", "28M", "-profile:v", "high"]
    if has_audio:
        args += ["-c:a", "aac", "-b:a", "192k"]
    args += ["-map_metadata", "-1", "-movflags", "+faststart", str(out)]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(args, "finish")
    print(f"  [finish] {src.name} -> {out} ({width}x{height} @ {fps or 24} fps)")
    return Path(out)
