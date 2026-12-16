# Example 5: speak with a reference voice

The character says a new line with the voice of an audio sample. No training:
the sample is passed to the model as `<Audio 1>` and the prompt says "speaking
with exactly the voice of <Audio 1>".

```
python recipes/voice_reference.py --image examples/05-voice-reference/first_frame.png --voice examples/05-voice-reference/voice_sample.wav --prompt-file examples/05-voice-reference/prompt.txt --out output/potter-market.mp4 --seed 7 --frames 107
```

| Inputs | Output |
|---|---|
| <img src="first_frame.png" width="200" alt="First frame: AI-generated potter at a market stall"> [`voice_sample.wav`](voice_sample.wav), [`prompt.txt`](prompt.txt) | <img src="local-ai-video-voice-reference-example.gif" width="200" alt="Local AI video voice reference example: the potter speaks at her market stall with the sampled voice"> [`potter-market.mp4`](potter-market.mp4) (with sound) |

Where the inputs come from (everything is AI-generated, no real person):
- `first_frame.png`: recipe 3, with `examples/assets/potter.png` as reference
  and a new scene in the prompt.
- `voice_sample.wav`: the audio track of `examples/07-character-swap/source.mp4`,
  a clip in which H3 invented this voice. The sample makes the same character
  keep her voice in a new shot.

Model: MiniMax H3 reference model (Q5_K_M GGUF) with the 8-step turbo LoRA,
704x1280, 107 frames (4.5 s).

Notes:
- For your own voice, record 10 to 15 seconds of clean speech. The 5 second
  sample here is on the short side.
- **Fit the clip length to the line.** The first render of this example was
  124 frames long, the line ended early, and the model filled the remaining
  second with words taken from the voice sample. See `docs/LESSONS.md`,
  section 8.
- `--line-audio my_line.wav` makes the character lip-sync to a recording of
  the line itself instead of generating the speech.
