"""Recipe 3: reference image -> the same character in a new picture.

FLUX.2 Klein reads the reference image next to the prompt, so the character
keeps its face, colours and style in a new scene, pose or framing. Use it to
make the keyframes of a multi-shot video from one approved character sheet.

    python recipes/character_reference.py --ref output/robot.png --out output/robot_beach.png \
        --prompt "The same robot from the reference image stands on a sunny beach, waving."

    # edit instead of a new scene: keep the picture, change one thing
    python recipes/character_reference.py --ref kf1.png --out kf2.png \
        --prompt "Keep the image identical: same camera, framing, background and light. Change only this: the robot now holds a red balloon."

Give --ref more than once to combine references (character + costume,
character + location). Describe which reference is which in the prompt.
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
    p.add_argument("--ref", action="append", required=True,
                   help="reference image; repeat for more than one")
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
        with Measure("character_reference", width=width, height=height, steps=a.steps,
                     references=len(a.ref)):
            image_gen.reference_image(client, settings, prompt, [Path(r) for r in a.ref],
                                      dest, width=width, height=height,
                                      seed=a.seed + i, steps=a.steps)
        print(f"DONE -> {dest}")


if __name__ == "__main__":
    main()
