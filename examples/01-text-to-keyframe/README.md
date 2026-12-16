# Example 1: text to keyframe

A keyframe is the first frame of a shot. It fixes the character, the framing
and the light before any video is rendered.

```
python recipes/text_to_keyframe.py --prompt-file examples/01-text-to-keyframe/prompt.txt --out output/keyframe.png --seed 3
```

| Input | Output |
|---|---|
| [`prompt.txt`](prompt.txt) | ![AI-generated keyframe of a fox gardener in a greenhouse, made locally with FLUX.2 Klein](keyframe.png) |

Model: FLUX.2 Klein 4B, 736x1312, 4 steps, seed 3. About 4 seconds per image
once the model is loaded.

Tips:
- `--count 4` renders four seeds; pick the best one.
- The fox's mouth is open on purpose: in the video the character with the
  open mouth is the one who speaks first.
- This image is the first frame of examples 2 and 4 and the reference of
  example 3.
