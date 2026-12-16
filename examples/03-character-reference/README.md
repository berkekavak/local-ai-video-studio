# Example 3: the same character in new pictures

One approved character image is the reference; the prompt describes the new
scene. FLUX.2 Klein keeps fur, face, colours and style.

```
python recipes/character_reference.py --ref examples/01-text-to-keyframe/keyframe.png --out output/beach.png --prompt "The same fox cub from the reference image, same fur, same face, same green gardening apron, in the same 3D animated feature-film style. New scene: the fox stands on a sunny sandy beach and builds a sandcastle with a small red bucket, the sea and a blue sky behind it. Vertical medium shot, the fox fully visible. No text."
```

![The same AI-generated fox character kept consistent across four scenes: greenhouse, beach, snowy forest, kitchen](local-ai-character-consistency-example.jpg)

From left to right: the reference (example 1), then `beach.png`, `snow.png`
and `kitchen.png`. Seed 1, 736x1312, about 8 seconds each. All prompts are in
[`prompts.md`](prompts.md).

## Edit instead of a new scene

The same recipe edits a picture: ask to keep everything and change one thing.
This is how the target frame of example 4 was made
(`examples/04-multi-shot/target_shot2.png`):

```
python recipes/character_reference.py --ref examples/01-text-to-keyframe/keyframe.png --out output/target.png --prompt "Keep the image identical: same camera, same framing, same background, same lighting, same fox in the same position. Change only this: the tiny sprout in the terracotta pot has grown into a tall sunflower with a big yellow bloom that reaches the height of the fox's head, and the fox looks up at it with its mouth open in amazement."
```
