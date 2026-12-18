# Changelog

## Unreleased

**New recipe: voice clone**

8. `voice_clone.py`: a new line spoken in the voice of a short sample, for
   example your own (VoxCPM2, audio only, outside ComfyUI). It makes several
   takes, transcribes each and keeps the best one that matches the text.
   `voice_reference.py --line-audio` makes a character lip-sync to the result.

- `tools/prepare_voice.py` cuts a sample out of a recording, reports how clean
  it is and writes a transcript draft next to it
- `tools/check_setup.py` shows whether the voice environment is ready
- `voice.python_exe` in the settings (or `LAVS_VOICE_PYTHON`) names the
  separate Python of the voice recipe
- Example 8 with a walkthrough for cloning your own voice; `docs/LESSONS.md`
  section 9; measurement row 8

## v0.1.0 (2026-12-08)

First public release of Local AI Video Studio: a free, fully local AI video
generator that makes video with sound on your own GPU, with no subscription,
no cloud and no API keys.

**Seven recipes, one command each**

1. `text_to_keyframe.py`: text to a still image (FLUX.2 Klein 4B)
2. `image_to_video.py`: image + prompt to video with speech, lip-sync and ambience (MiniMax H3)
3. `character_reference.py`: the same character in new scenes from one reference image
4. `multi_shot.py`: several shots rendered as a chain and joined into one take
5. `voice_reference.py`: a character speaks with the voice of an audio sample
6. `blockout_to_scene.py`: a rough previz clip becomes a realistic scene
7. `character_swap.py`: replace a person or only the head in an existing clip

**Also in this release**

- `tools/check_setup.py` tells you which recipes are ready and what is missing
- `tools/download_models.py` downloads the model files with resume
- `tools/finish.py` makes a 1080p 60 fps master with loudness normalisation and optional AI upscale
- `tools/make_blockout.py` renders a demo previz clip without any 3D software
- Every recipe measures wall time, peak VRAM and peak RAM into `output/measurements.jsonl`
- `docs/LESSONS.md`: prompt rules, memory management and failure modes from months of rendering on a 16 GB card
- `CLAUDE.md`: a guide that lets Claude Code drive the recipes from plain requests
- One example per recipe in `examples/`, with inputs, prompt, command and output (the multi-shot example ships the shot plan and inputs, not a render)

**Measured on** an RTX 5060 Ti 16 GB with 32 GB RAM, Windows 11, ComfyUI 0.44.
See the README for the numbers.

**Known limits**

- Only tested on Windows 11 with one NVIDIA 16 GB card. Linux and smaller cards are untested.
- 32 GB of system RAM is required for the video recipes.
- The MiniMax H3 model license does not cover use in the EU, the UK, South Korea or the USA. Read "Models and licenses" in the README before downloading.
