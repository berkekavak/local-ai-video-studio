"""Turn a raw clip into a publish-ready master.

H3 renders 24 fps at 704x1280. This step interpolates to 60 fps, scales to
1080x1920 (cover-crop, no stretching), normalises loudness to -14 LUFS and
writes a high-bitrate H.264 file that survives a platform re-encode.

    python tools/finish.py --video output/film.mp4 --out output/film_1080p60.mp4
    python tools/finish.py --video clip.mp4 --out master.mp4 --fps 24 --upscale esrgan --blend 0.75
    python tools/finish.py --video wide.mp4 --out master.mp4 --size 1920x1080

Options:
    --fps 60|24      60 = motion interpolation (smooth; good for animation and
                     talking heads), 24 = film look, no interpolation
    --upscale NAME   span or esrgan: AI 2x upscale before scaling. Needs the
                     upscale models and comfyui.python_exe in the settings.
    --blend 0..1     mix of AI upscale and plain upscale (1 = AI only). 0.75
                     keeps skin texture on photoreal footage.
    --loudness -14   target in LUFS; "off" leaves the audio untouched
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import assemble  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--video", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--size", default="1080x1920")
    p.add_argument("--fps", type=int, default=60)
    p.add_argument("--upscale", choices=["span", "esrgan"])
    p.add_argument("--blend", type=float, default=1.0)
    p.add_argument("--loudness", default="-14")
    a = p.parse_args()

    width, height = (int(x) for x in a.size.lower().split("x"))
    loudness = None if a.loudness == "off" else float(a.loudness)
    assemble.finish(Path(a.video), Path(a.out), width=width, height=height, fps=a.fps,
                    loudness=loudness, upscale=a.upscale, upscale_blend=a.blend)
    print(f"DONE -> {a.out}")


if __name__ == "__main__":
    main()
