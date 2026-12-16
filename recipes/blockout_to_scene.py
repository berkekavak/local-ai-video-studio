"""Recipe 6: blockout (previz) video -> finished scene.

A blockout is a rough animation with mannequins: it fixes camera, staging,
gestures and timing, nothing else. H3 uses it as the layout and motion guide
and renders a real-looking scene on top: your character from a reference
picture, a location from the prompt, lip-sync to the blockout's audio.

    # 1. make a demo blockout (or export one from Blender, Maya, a game engine ...)
    python tools/make_blockout.py --out output/blockout.mp4

    # 2. turn it into a scene
    python recipes/blockout_to_scene.py --video output/blockout.mp4 --ref character.png \
        --prompt-file prompt.txt --out output/scene.mp4

prompt.txt, for example:
    A photorealistic live-action film shot. Use <Video 1> only as the layout
    and motion guide: keep exactly the same camera, framing, body position,
    head turns and hand gestures as <Video 1>, frame by frame. The plain
    mannequin of <Video 1> is replaced by the woman from <Picture 1>. The flat
    background becomes a real office corridor with soft daylight. Nothing
    looks like 3D, CGI or a mannequin.

Modes:
    default            the whole frame is regenerated (mannequin AND background)
    --keep-background  only the mannequin is replaced, the background of the
                       blockout stays (use a real background plate in the blockout)

Options: --res 480|768, --window 124 (default; frames per window), --seed,
--lora 0..1 (Character Swap LoRA strength; 0 is the plain reference model and
follows the blockout most literally).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import video_gen                                         # noqa: E402
from comfy_client import connect                         # noqa: E402
from config import load_settings, read_prompt            # noqa: E402
from media import probe                                  # noqa: E402
from metrics import Measure                              # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--video", required=True, help="blockout clip (<Video 1>)")
    p.add_argument("--ref", required=True, help="character picture (<Picture 1>)")
    p.add_argument("--prompt")
    p.add_argument("--prompt-file")
    p.add_argument("--out", required=True, help="output video (.mp4)")
    p.add_argument("--keep-background", action="store_true")
    p.add_argument("--subject", default="person",
                   help="with --keep-background: what SAM selects in the blockout")
    p.add_argument("--res", default="480", choices=["480", "768"])
    p.add_argument("--window", type=int, default=124,
                   help="frames per sampling window; a clip up to this length is one window")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--steps", type=int, default=8)
    p.add_argument("--lora", type=float, default=0.0,
                   help="Character Swap LoRA strength (default 0 = off)")
    p.add_argument("--extra-ref", action="append", default=[])
    p.add_argument("--memory-gib", type=float, default=10.0)
    a = p.parse_args()

    prompt = read_prompt(a.prompt, a.prompt_file)
    settings = load_settings()
    client = connect(settings)
    out = Path(a.out)
    lora = a.lora if not a.keep_background or a.lora else 1.0
    seconds = round(probe(a.video).get("duration", 0.0), 1)
    with Measure("blockout_to_scene", resolution=a.res, source_seconds=seconds,
                 window=a.window, steps=a.steps, keep_background=a.keep_background):
        video_gen.character_swap(
            client, settings, Path(a.video), Path(a.ref), out, subject=a.subject,
            prompt=prompt, extra_references=[Path(x) for x in a.extra_ref],
            resolution=a.res, window=a.window, seed=a.seed, steps=a.steps,
            swap_strength=lora, full_frame=not a.keep_background,
            activation_memory_gib=a.memory_gib)
    print(f"DONE -> {out}")


if __name__ == "__main__":
    main()
