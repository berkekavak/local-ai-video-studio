"""Recipe 4: several shots, rendered as a chain -> one video.

Every shot starts on the last frame of the shot before it, so there is no
visible cut: the picture at the join is identical. Each shot has its own
prompt (one spoken line per shot works best). The result is joined with a
three-frame crossfade and plays as one take.

    python recipes/multi_shot.py --shots examples/04-multi-shot/shots.json --out output/film.mp4

shots.json:
    {
      "first_image": "keyframe.png",            first frame of shot 1
      "size": "704x1280",                       optional
      "style": "text put in front of every shot prompt",   optional
      "shots": [
        {"prompt": "...", "frames": 107, "seed": 11},
        {"prompt": "...", "frames": 107, "seed": 12, "last_image": "target.png"},
        {"prompt": "...", "frames": 124, "seed": 13}
      ]
    }
Paths inside the file are relative to the file. "last_image" is optional: the
frame that shot should end on (all targets should share the framing of the
first image).

Rendering is resumable: finished shots are kept in the work folder and
skipped. Use --redo N to render shot N (and everything after it) again,
--join-only to rebuild the final video from the existing shots.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import assemble                                          # noqa: E402
import video_gen                                         # noqa: E402
from comfy_client import connect                         # noqa: E402
from config import WORK_DIR, load_settings, parse_size   # noqa: E402
from media import last_frame                             # noqa: E402
from metrics import Measure                              # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--shots", required=True, help="shot list (JSON)")
    p.add_argument("--out", required=True, help="output video (.mp4)")
    p.add_argument("--redo", type=int, default=0,
                   help="render again from this shot number on")
    p.add_argument("--join-only", action="store_true")
    p.add_argument("--finish", action="store_true",
                   help="also write <out>_1080p60.mp4 (interpolated, loudness-normalised)")
    a = p.parse_args()

    plan_path = Path(a.shots).resolve()
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    base = plan_path.parent
    width, height = parse_size(plan.get("size", "704x1280"))
    style = plan.get("style", "")
    shots = plan["shots"]
    out = Path(a.out)
    work = WORK_DIR / out.stem
    work.mkdir(parents=True, exist_ok=True)
    clips = [work / f"shot_{i + 1:02d}.mp4" for i in range(len(shots))]

    if not a.join_only:
        settings = load_settings()
        client = connect(settings)
        for i, shot in enumerate(shots):
            n = i + 1
            if clips[i].exists() and not (a.redo and n >= a.redo):
                print(f"shot {n}: exists, skipped ({clips[i].name})")
                continue
            first = (base / plan["first_image"]) if i == 0 else \
                last_frame(clips[i - 1], work / f"chain_{n:02d}.png")
            target = (base / shot["last_image"]) if shot.get("last_image") else None
            frames = video_gen.snap_frames(shot.get("frames", 107))
            steps = shot.get("steps", 25)
            print(f"shot {n}/{len(shots)}: first={first.name} "
                  f"last={target.name if target else '-'}")
            with Measure("multi_shot.shot", shot=n, width=width, height=height,
                         frames=frames, steps=steps):
                video_gen.image_to_video(
                    client, settings, first, (style + " " + shot["prompt"]).strip(),
                    clips[i], last_image=target, width=width, height=height,
                    frames=frames, seed=shot.get("seed", n), steps=steps)

    missing = [c.name for c in clips if not c.exists()]
    if missing:
        raise SystemExit(f"missing shots: {missing}")
    assemble.join_chain(clips, out,
                        trim_static_tail=[bool(s.get("last_image")) for s in shots])
    print(f"DONE -> {out}")
    if a.finish:
        master = out.with_name(out.stem + "_1080p60.mp4")
        portrait = height >= width
        assemble.finish(out, master, width=1080 if portrait else 1920,
                        height=1920 if portrait else 1080)
        print(f"DONE -> {master}")


if __name__ == "__main__":
    main()
