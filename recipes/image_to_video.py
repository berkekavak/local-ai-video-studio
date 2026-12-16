"""Recipe 2: image + prompt -> video with sound (MiniMax H3).

The clip starts exactly on your image. The prompt is the script: describe
the action, write the spoken line in quotes, describe the sound. H3 generates
voice, lip-sync and ambience together with the picture.

    python recipes/image_to_video.py --image output/robot.png --out output/robot.mp4 \
        --prompt "The robot looks up and says in a warm voice: \"Good morning!\" Static camera."

Options worth knowing:
    --frames 124      length at 24 fps; snaps up to 17k+5 (107, 124, 141 ... 362)
    --size 704x1280   render size, multiples of 32
    --last-image X    frame the clip must end on
    --finish          also write a 1080x1920 60 fps master next to the clip
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import assemble                                                  # noqa: E402
import video_gen                                                 # noqa: E402
from comfy_client import connect                                 # noqa: E402
from config import load_settings, parse_size, read_prompt        # noqa: E402
from metrics import Measure                                      # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--image", required=True, help="first frame")
    p.add_argument("--prompt")
    p.add_argument("--prompt-file")
    p.add_argument("--out", required=True, help="output video (.mp4)")
    p.add_argument("--last-image", help="optional frame to end on")
    p.add_argument("--size", default="704x1280")
    p.add_argument("--frames", type=int, default=124)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--steps", type=int, default=25)
    p.add_argument("--finish", action="store_true",
                   help="also write <out>_1080p60.mp4 (interpolated, loudness-normalised)")
    a = p.parse_args()

    prompt = read_prompt(a.prompt, a.prompt_file)
    width, height = parse_size(a.size)
    settings = load_settings()
    client = connect(settings)
    out = Path(a.out)
    frames = video_gen.snap_frames(a.frames)
    with Measure("image_to_video", width=width, height=height, frames=frames,
                 steps=a.steps):
        video_gen.image_to_video(
            client, settings, Path(a.image), prompt, out,
            last_image=Path(a.last_image) if a.last_image else None,
            width=width, height=height, frames=a.frames, seed=a.seed, steps=a.steps)
    print(f"DONE -> {out}")
    if a.finish:
        master = out.with_name(out.stem + "_1080p60.mp4")
        portrait = height >= width
        assemble.finish(out, master, width=1080 if portrait else 1920,
                        height=1920 if portrait else 1080)
        print(f"DONE -> {master}")


if __name__ == "__main__":
    main()
