# Example 2: image to video with sound

The keyframe of example 1 becomes a 5 second clip. Voice, lip-sync and
greenhouse ambience are generated together with the picture; nothing is added
afterwards.

```
python recipes/image_to_video.py --image examples/01-text-to-keyframe/keyframe.png --prompt-file examples/02-image-to-video/prompt.txt --out output/fox-greeting.mp4 --seed 21
```

| Input | Output |
|---|---|
| <img src="../01-text-to-keyframe/keyframe.png" width="220" alt="First frame: AI-generated fox gardener keyframe"> [`prompt.txt`](prompt.txt) | <img src="local-ai-video-image-to-video-example.gif" width="220" alt="Local AI image-to-video example: the fox waves and says a line, generated offline with MiniMax H3"> [`fox-greeting.mp4`](fox-greeting.mp4) (with sound) |

Model: MiniMax H3 image-to-video (Q6_K GGUF), 704x1280, 124 frames (5.2 s),
25 steps. Render time and memory are in
[`docs/MEASUREMENTS.md`](../../docs/MEASUREMENTS.md).

What the prompt does:
- one spoken line in quotes, then "stays silent with its mouth closed"
- the voice is described ("bright, friendly, young voice")
- the language is stated twice, once at the line and once as a rule
- the camera is locked in words
- the sound is described, including "no music"
