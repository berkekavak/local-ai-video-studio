# CLAUDE.md: how to drive this repo as an agent

Local AI Video Studio is a set of Python recipes that make video with sound on
the user's own GPU through a local ComfyUI server. The user describes what
they want; you pick the recipes, write the prompts, run the renders and check
the results. Read `docs/LESSONS.md` before writing prompts: it holds the rules
that decide whether a render works.

## Before the first render

```
python tools/check_setup.py
```

It prints which recipes are ready and what is missing (node packs, model
files). If ComfyUI is not running, start it as an independent process (see
README, "Quick start") or set `auto_launch` in `config/settings.json`. Do not
continue with a recipe that is listed as MISSING.

## Recipes

| The user wants | Run | Typical time (16 GB GPU) |
|---|---|---|
| a still image from text | `recipes/text_to_keyframe.py --prompt ... --out x.png` | seconds |
| a talking / moving clip from an image | `recipes/image_to_video.py --image x.png --prompt ... --out x.mp4` | 30-40 min for 5 s |
| the same character in a new picture | `recipes/character_reference.py --ref x.png --prompt ... --out y.png` | seconds |
| a video with several shots | `recipes/multi_shot.py --shots shots.json --out film.mp4` | 30-40 min per shot |
| a character speaking with a given voice | `recipes/voice_reference.py --image x.png --voice v.wav --prompt-file p.txt --out x.mp4` | about 10 min for 5 s |
| a rough previz clip turned into a scene | `recipes/blockout_to_scene.py --video b.mp4 --ref x.png --prompt-file p.txt --out x.mp4` | about 10 min for 3 s |
| a person or head replaced in a clip | `recipes/character_swap.py --video v.mp4 --ref x.png --out x.mp4 [--subject head]` | 20-50 min for 5-8 s |
| a new line spoken in a given voice (audio) | `recipes/voice_clone.py --voice v.wav --text "..." --out line.wav` | under a minute |
| a character lip-syncing to that line | `recipes/voice_reference.py --image x.png --line-audio line.wav --prompt-file p.txt --out x.mp4` | about 10 min for 5 s |
| a voice sample cut from a recording | `tools/prepare_voice.py --in rec.m4a --start 2 --end 14 --out voices/me.wav` | seconds |
| a 1080p 60 fps master | `tools/finish.py --video x.mp4 --out x_1080p60.mp4` | 1-2 min |

Every recipe prints `DONE -> <file>` at the end and appends wall time, peak
VRAM and peak RAM to `output/measurements.jsonl`. `--help` on any recipe shows
all options. The working examples in `examples/` are the best templates:
each folder has the exact command, prompt and inputs.

## How to work

1. **Agree on the script first.** For anything with dialogue, propose the
   shots and the spoken lines and let the user choose before you render.
   A render costs half an hour; a wrong line costs the same again.
2. **Make the keyframe, look at it, then render video.** Images take seconds.
   Check the keyframe against the script: who is where, whose mouth is open,
   how many objects, nothing extra. Fix the image, not the video.
3. **Long renders run in the background.** A video recipe blocks for 10 to 40
   minutes or more. Start it as a background process with its output
   redirected to a log file, then poll the log for `DONE` or a traceback.
   Progress is also visible at `GET <comfyui>/internal/logs` (sampler steps).
4. **One GPU job at a time.** Never start a second render, an upscale or
   another GPU program while one is running: both slow down about 3x.
5. **Look at the result.** Extract a few frames (`ffmpeg -i x.mp4 -vf
   "fps=2,scale=240:-1,tile=10x1" strip.png`) and check them before you call a
   shot done. For speech, transcribe the audio if a speech-to-text tool is
   available, or tell the user that the line was not verified.
6. **Report what was really measured.** Quote times from
   `output/measurements.jsonl`, not from this table.

## Voice clone

`voice_clone.py` is the one recipe that does not use ComfyUI. It needs the
voice environment (README, "Voice clone setup"); `check_setup.py` prints
`voice  : ready` when it is there.

- The sample needs its exact words. `prepare_voice.py` writes a draft next to
  the sample (`me.wav` -> `me.txt`); show the draft to the user and have them
  correct it before you clone.
- Make several takes (`--takes`, default 4). The recipe checks the words of
  each take; the melody it cannot check, so tell the user which takes exist
  and let them listen.
- The voice model and a render do not fit on the GPU together. Run it before
  ComfyUI loads a video model, or free ComfyUI first (`POST <comfyui>/free`).
- For the video, pass the chosen wav as `--line-audio`, write the same line in
  the prompt, and set `--frames` to the length of the line plus about a
  quarter second.
- If the user can record the line themselves, use that recording as
  `--line-audio` instead of a clone.

## Prompt rules that matter most (details in docs/LESSONS.md)

- One spoken line per shot, one speaker per shot. Write the line in quotes.
  After the line: "then stays silent, mouth closed".
- No pauses ("...") inside a line. The model fills gaps with invented words.
- Say "static locked camera, no cuts, no pan, no zoom" unless you want motion.
- Describe only what is in this shot. Things you mention tend to appear.
- State the spoken language explicitly ("says in English: ...").
- In reference mode, refer to inputs as `<Picture 1>`, `<Audio 1>`, `<Video 1>`.
- All keyframes of one chained video share the same framing.

## Things you must not do

- Do not use `character_swap`, `voice_reference` or `voice_clone` with the face or voice of a
  real person unless the user says it is their own or that they have the
  person's permission. Do not use them on film, series or other footage the
  user has no rights to. If the request is unclear, ask.
- Do not edit files in `workflows/` to change a model file name; change
  `models` in `config/settings.json`.
- Do not commit anything from `output/` or `config/settings.json`.

## Layout

```
recipes/    one file per job, all take --prompt / --image / --out style arguments
tools/      check_setup, download_models, make_blockout, prepare_voice, finish
src/        comfy_client, image_gen, video_gen, assemble, upscale, metrics, media, config, voice_env
workflows/  ComfyUI API graphs (node ids are words; loaders are named after settings keys)
config/     settings.example.json (copy to settings.json)
examples/   one folder per recipe: command, prompt, inputs, output
docs/       LESSONS.md (what months of trial and error taught), MEASUREMENTS.md
output/     everything the recipes write (git-ignored)
```
