"""Recipe 7: replace a person, or only the head, in an existing video.

SAM 3.1 finds and tracks the subject, MiniMax H3 redraws it as the character
of your reference picture. Camera, motion, background and the source audio
stay as they are.

    # whole person (the reference character's clothing comes along)
    python recipes/character_swap.py --video clip.mp4 --ref character.png --out output/swap.mp4

    # head only: clothing, hands and body stay from the source
    python recipes/character_swap.py --video clip.mp4 --ref character.png --out output/swap.mp4 --subject head

Options:
    --subject TEXT    what SAM selects: person (default), head, "woman on the left" ...
    --prompt/-file    your own instruction; it must use <Video 1> and <Picture 1>.
                      Name anything that must stay (glasses, a hat).
    --res 480|768     short edge of the render (768 is about 2.5x slower)
    --window N        frames per window (124). Use 39 when the look changes
                      a lot (real person -> cartoon), or the source person
                      comes back after about two seconds.
    --expand N        grow the mask by N pixels (64); 32 when two people are close
    --extra-ref X     more pictures of the same character, repeatable
    --mask-only       render just the mask (1-2 min) to check the selection

Source clip: 24 fps H.264, one continuous shot, the person large in frame.
Vertical 9:16 works best.

Use this only with your own likeness or with people who agreed to it, and
with footage you have the rights to. See "Responsible use" in the README.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import video_gen                                         # noqa: E402
from comfy_client import connect                         # noqa: E402
from config import load_settings                         # noqa: E402
from media import probe                                  # noqa: E402
from metrics import Measure                              # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--video", required=True, help="source clip")
    p.add_argument("--ref", required=True, help="picture of the new character")
    p.add_argument("--out", required=True, help="output video (.mp4)")
    p.add_argument("--subject", default="person")
    p.add_argument("--prompt")
    p.add_argument("--prompt-file")
    p.add_argument("--res", default="480", choices=["480", "768"])
    p.add_argument("--window", type=int, default=124)
    p.add_argument("--expand", type=int, default=64)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--steps", type=int, default=8)
    p.add_argument("--extra-ref", action="append", default=[])
    p.add_argument("--ref-size", default="match", choices=["match", "max"],
                   help="max: 2048 px references, better identity, slower")
    p.add_argument("--memory-gib", type=float, default=10.0)
    p.add_argument("--mask-only", action="store_true")
    a = p.parse_args()

    prompt = None
    if a.prompt_file:
        prompt = Path(a.prompt_file).read_text(encoding="utf-8").strip()
    elif a.prompt:
        prompt = a.prompt.strip()
    settings = load_settings()
    client = connect(settings)
    client.timeout_sec = max(client.timeout_sec, 8 * 3600)
    out = Path(a.out)
    seconds = round(probe(a.video).get("duration", 0.0), 1)
    if a.mask_only:
        with Measure("character_swap.mask", resolution=a.res, source_seconds=seconds):
            video_gen.mask_preview(client, settings, Path(a.video), out, subject=a.subject,
                                   resolution=a.res, expand_px=a.expand)
    else:
        with Measure("character_swap", resolution=a.res, source_seconds=seconds,
                     subject=a.subject, window=a.window, steps=a.steps):
            video_gen.character_swap(
                client, settings, Path(a.video), Path(a.ref), out, subject=a.subject,
                prompt=prompt, extra_references=[Path(x) for x in a.extra_ref],
                resolution=a.res, window=a.window, expand_px=a.expand, seed=a.seed,
                steps=a.steps, ref_size=a.ref_size, activation_memory_gib=a.memory_gib)
    print(f"DONE -> {out}")


if __name__ == "__main__":
    main()
