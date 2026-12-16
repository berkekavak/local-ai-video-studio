# Example 6: blockout to scene

A capsule mannequin on a flat background fixes camera, pose, gesture and
timing. H3 renders a realistic scene on top of it and lip-syncs the character
to the audio of the blockout.

```
# 1. the blockout (ray-traced with numpy, no 3D software)
python tools/make_blockout.py --out output/blockout.mp4 --audio examples/06-blockout-to-scene/line.wav

# 2. the scene
python recipes/blockout_to_scene.py --video examples/06-blockout-to-scene/blockout.mp4 --ref examples/assets/potter_plain.png --prompt-file examples/06-blockout-to-scene/prompt.txt --out output/scene.mp4 --seed 7
```

<img src="local-ai-video-blockout-to-scene-example.gif" width="420" alt="Previz to video example: capsule mannequin blockout on the left, the photorealistic scene generated from it locally on the right">

Left: [`blockout.mp4`](blockout.mp4). Right: [`scene.mp4`](scene.mp4) (with sound).

Inputs:
- `blockout.mp4`: made by step 1. Edit `figure()` in `tools/make_blockout.py`
  for another performance, or export a blockout from any 3D tool.
- `line.wav`: the spoken line under the blockout (here cut from another
  example clip; a scratch recording of your own voice works the same way).
- `examples/assets/potter_plain.png`: the character on a plain grey
  background.
- [`prompt.txt`](prompt.txt): says that the video is only a layout and motion
  guide and describes the real location.

Model: MiniMax H3 reference model with the 8-step turbo LoRA, 480p
(512x928), 73 frames (3 s).

**Use a reference picture with a plain background.** The first render of this
example used the potter in her studio as reference, in 39-frame windows. In
the last second the background jumped from the hallway to that studio: the
model took it from the reference picture at a window boundary. The render
shown here changed two things: a reference on plain grey, and one window for
the whole clip (the default, 124 frames).
