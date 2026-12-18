# Examples

One folder per recipe. Each holds the inputs (prompt, images, audio), the
exact command and (except for example 4) the output, so you can reproduce it on your own machine.
With the same seed, size and model files the result should be close to the
one shown; small differences between GPUs and versions are normal.

| # | Folder | Recipe | Shows |
|---|---|---|---|
| 1 | [`01-text-to-keyframe`](01-text-to-keyframe) | `text_to_keyframe.py` | A text prompt becomes the first frame of a shot |
| 2 | [`02-image-to-video`](02-image-to-video) | `image_to_video.py` | That frame becomes a 5 second clip with speech |
| 3 | [`03-character-reference`](03-character-reference) | `character_reference.py` | The same character in three new scenes |
| 4 | [`04-multi-shot`](04-multi-shot) | `multi_shot.py` | A three-shot plan to render yourself (inputs only) |
| 5 | [`05-voice-reference`](05-voice-reference) | `voice_reference.py` | A character keeps her voice in a new shot |
| 6 | [`06-blockout-to-scene`](06-blockout-to-scene) | `blockout_to_scene.py` | A mannequin previz clip becomes a realistic scene |
| 7 | [`07-character-swap`](07-character-swap) | `character_swap.py` | The head of a person in a clip is replaced |
| 8 | [`08-voice-clone`](08-voice-clone) | `voice_clone.py` | A new line in the voice of a sample, and how to clone your own voice |

[`assets`](assets) holds the two characters shared by examples 5 to 7.

Everything in these folders was generated with the recipes of this repo.
The characters are original and fictional; no real person, brand or existing
footage was used. The GIFs are silent previews; the MP4 next to each one has
the sound.

Run the commands from the root of the repo. Render times and memory use of
each example are in [`docs/MEASUREMENTS.md`](../docs/MEASUREMENTS.md).
