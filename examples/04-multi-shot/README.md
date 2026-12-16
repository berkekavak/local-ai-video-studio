# Example 4: three shots, one take

A plan for three renders that play as one continuous scene. Each shot starts
on the last frame of the shot before it, so the picture at the join is
identical; a three-frame crossfade hides the rest. Each shot carries exactly
one spoken line.

```
python recipes/multi_shot.py --shots examples/04-multi-shot/shots.json --out output/fox-sunflower.mp4
```

**This folder holds the plan and the inputs, not a rendered result.** Three
shots at 704x1280 are three image-to-video renders (about half an hour each
on a 16 GB card, see [`docs/MEASUREMENTS.md`](../../docs/MEASUREMENTS.md)).
The first shot of the chain is the same kind of render as
[example 2](../02-image-to-video).

| Shot | Starts on | Ends on | Line |
|---|---|---|---|
| 1 | `../01-text-to-keyframe/keyframe.png` | free | "Good morning, little sprout! Time to grow." |
| 2 | last frame of shot 1 | [`target_shot2.png`](target_shot2.png) | "Whoa! That was fast!" |
| 3 | last frame of shot 2 | free | "Okay, okay! You're welcome!" |

<img src="../01-text-to-keyframe/keyframe.png" width="200" alt="First frame of the multi-shot example: AI-generated fox gardener with a small sprout"> <img src="target_shot2.png" width="200" alt="Target frame of shot 2: the same framing with a tall sunflower, made as an edit of the keyframe">

Left: the first frame. Right: `target_shot2.png`, the frame shot 2 must end
on.

The plan is in [`shots.json`](shots.json): a shared `style` text, then one
prompt, frame count and seed per shot. The target frame of shot 2 was made
with recipe 3 as an edit of the keyframe (same camera, same framing, only the
sunflower changed). That is how you make something specific happen at a
specific moment.

Rendering is resumable: finished shots are kept in `output/work/` and
skipped on the next run. If shot 3 is not good, change its seed in
`shots.json` and run:

```
python recipes/multi_shot.py --shots examples/04-multi-shot/shots.json --out output/fox-sunflower.mp4 --redo 3
```

Shots 1 and 2 are kept. `--join-only` joins the shots that exist without
rendering.
