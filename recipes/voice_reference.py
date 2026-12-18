"""Recipe 5: make a character speak with a reference voice (MiniMax H3 reference mode).

No training. H3 copies the timbre of a short voice sample zero-shot. In the
prompt the sample is <Audio 1> and the pictures are <Picture 1>, <Picture 2> ...

    python recipes/voice_reference.py --image first_frame.png --voice my_voice.wav \
        --prompt-file prompt.txt --out output/talk.mp4

prompt.txt, for example:
    Continuing exactly from <Picture 1>, which is the first frame: the woman
    looks into the camera and says, speaking with exactly the voice of
    <Audio 1>: "Welcome back to the workshop." Natural lip-sync. After the
    line she stays silent, mouth closed. Static camera, no cuts.

Options:
    --voice X        10-15 s of clean speech (wav, mp3, m4a); only the first
                     15 s are used. Leave it out and H3 invents a voice.
    --line-audio X   a recording of the line itself. The clip then carries
                     exactly this audio and the model lip-syncs to it.
                     recipes/voice_clone.py makes such a line in a cloned
                     voice.
    --extra-ref X    more pictures (<Picture 2> ...): other angles of the
                     face, a costume, a location. Repeatable, up to 8.
    --ref-only       do not use <Picture 1> as the first frame; every picture
                     is only a reference and the model composes the shot.
    --size, --frames, --seed, --steps (8 with the turbo LoRA)

Only use voices and faces that are yours or that you have permission to use.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import video_gen                                                 # noqa: E402
from comfy_client import connect                                 # noqa: E402
from config import load_settings, parse_size, read_prompt        # noqa: E402
from metrics import Measure                                      # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--image", required=True, help="<Picture 1>, the first frame")
    p.add_argument("--voice", help="voice sample, becomes <Audio 1>")
    p.add_argument("--prompt")
    p.add_argument("--prompt-file")
    p.add_argument("--out", required=True, help="output video (.mp4)")
    p.add_argument("--line-audio", help="recording of the spoken line")
    p.add_argument("--extra-ref", action="append", default=[])
    p.add_argument("--ref-only", action="store_true")
    p.add_argument("--size", default="704x1280")
    p.add_argument("--frames", type=int, default=124)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--steps", type=int, default=8)
    p.add_argument("--memory-gib", type=float, default=10.0,
                   help="activation memory budget for sampling")
    a = p.parse_args()

    prompt = read_prompt(a.prompt, a.prompt_file)
    width, height = parse_size(a.size)
    settings = load_settings()
    client = connect(settings)
    out = Path(a.out)
    frames = video_gen.snap_frames(a.frames)
    with Measure("voice_reference", width=width, height=height, frames=frames,
                 steps=a.steps, pictures=1 + len(a.extra_ref), voice=bool(a.voice),
                 line_audio=bool(a.line_audio)):
        video_gen.reference_to_video(
            client, settings, prompt, out,
            pictures=[Path(a.image), *[Path(x) for x in a.extra_ref]],
            voice=Path(a.voice) if a.voice else None,
            line_audio=Path(a.line_audio) if a.line_audio else None,
            anchor_first=not a.ref_only, width=width, height=height,
            frames=a.frames, seed=a.seed, steps=a.steps,
            activation_memory_gib=a.memory_gib)
    print(f"DONE -> {out}")


if __name__ == "__main__":
    main()
