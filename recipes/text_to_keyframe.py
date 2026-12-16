"""Recipe 1: text -> keyframe image (FLUX.2 Klein 4B).

A keyframe is the first frame of a shot. It carries the look: character,
framing, light. The video model only has to add motion and sound.

    python recipes/text_to_keyframe.py --prompt "a small robot waters a plant" --out output/robot.png
    python recipes/text_to_keyframe.py --prompt-file prompt.txt --out output/kf.png --size 1312x736 --count 4

Defaults: 736x1312 (vertical 9:16), 4 steps, seed 1. With --count N the
seeds seed, seed+1 ... are used and files get _2, _3 ... suffixes.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import image_gen                                         # noqa: E402
from comfy_client import connect                         # noqa: E402
from config import load_settings, read_prompt            # noqa: E402
from metrics import Measure                              # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--prompt")
    p.add_argument("--prompt-file")
    p.add_argument("--out", required=True, help="output image (.png)")
    p.add_argument("--size", default="736x1312", help="WIDTHxHEIGHT, multiples of 16")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--steps", type=int, default=4)
    p.add_argument("--count", type=int, default=1, help="number of variations")
    a = p.parse_args()

    prompt = read_prompt(a.prompt, a.prompt_file)
    width, height = (int(x) for x in a.size.lower().split("x"))
    settings = load_settings()
    client = connect(settings)
    out = Path(a.out)
    for i in range(a.count):
        dest = out if i == 0 else out.with_name(f"{out.stem}_{i + 1}{out.suffix}")
        with Measure("text_to_keyframe", width=width, height=height, steps=a.steps):
            image_gen.text_to_image(client, settings, prompt, dest, width=width,
                                    height=height, seed=a.seed + i, steps=a.steps)
        print(f"DONE -> {dest}")


if __name__ == "__main__":
    main()
