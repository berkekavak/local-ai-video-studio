# Local AI Video Studio. Free, offline, no subscription

*A film studio that lives rent-free on your GPU.*

Local AI Video Studio is a free, fully local AI video generator: it makes video with sound on your own GPU, with no subscription, no cloud and no API keys.

- **A film studio, not a single-clip tool.** Keyframes, video with sound, multi-shot scenes, voices, previz and character replacement in one place.
- **No subscription.** No API key, no credits, no monthly fee.
- **Fully local.** Everything runs on your own machine, on one 16 GB GPU.

<table>
<tr>
<td width="25%"><a href="examples/02-image-to-video"><img src="examples/02-image-to-video/local-ai-video-image-to-video-example.gif" alt="Local AI video example: an animated fox gardener waves and speaks a line, generated offline from one image with MiniMax H3"></a></td>
<td width="25%"><a href="examples/05-voice-reference"><img src="examples/05-voice-reference/local-ai-video-voice-reference-example.gif" alt="Local AI video example: an AI-generated potter speaks at a market stall with a voice taken from a reference audio sample"></a></td>
<td width="25%"><a href="examples/06-blockout-to-scene"><img src="examples/06-blockout-to-scene/local-ai-video-blockout-to-scene-example.gif" alt="Local AI video example: a capsule mannequin previz clip next to the photorealistic scene generated from it"></a></td>
<td width="25%"><a href="examples/07-character-swap"><img src="examples/07-character-swap/local-ai-video-character-swap-example.gif" alt="Local AI video example: head replacement in a video, source clip next to the result, both characters AI-generated"></a></td>
</tr>
<tr>
<td align="center"><sub>Image to video with speech</sub></td>
<td align="center"><sub>Voice from a reference</sub></td>
<td align="center"><sub>Blockout to scene</sub></td>
<td align="center"><sub>Head swap</sub></td>
</tr>
</table>

<sub>Everything above is AI-generated with the recipes in this repo on one RTX 5060 Ti 16 GB. All characters are fictional. GIFs are silent: click one for the MP4 with sound, the prompt and the exact command.</sub>

## Why another local AI video tool?

1. **Fully local.** No API key and no price per second. Most popular script-to-video projects call cloud models; here the models run on your GPU and the only download is the model files.
2. **Scripts, not node graphs.** Most projects around MiniMax H3 are drag-and-drop ComfyUI workflows or node packs. These are Python recipes that run with one command and fit into automation. ComfyUI is the engine underneath; you never have to open its interface.
3. **Agent-drivable.** Open the repo in Claude Code and say "make a three-shot video from this image". [`CLAUDE.md`](CLAUDE.md) tells the agent which recipe to run, how to write the prompts and what to check.
4. **Measured on 16 GB.** The recipes come with real numbers from one consumer card: resolution, clip length, render time, peak VRAM. No estimates. See [Measured on 16 GB](#measured-on-16-gb).

> [!IMPORTANT]
> **Check the model license before you start.** The code here is MIT. The video model, MiniMax H3, has its own license, and that license **does not cover use in the European Union, the United Kingdom, South Korea or the United States**. If you are in one of those places you need a separate license from MiniMax. Details in [Models and licenses](#models-and-licenses).

## Hardware requirements

| | Tested | Notes |
|---|---|---|
| GPU | NVIDIA RTX 5060 Ti, 16 GB VRAM | The only card these recipes were measured on. |
| RAM | 32 GB | Required for video. The 28 GB video model lives mostly in RAM and is streamed to the GPU. |
| Disk | 62 GB for image + video, 90 GB for everything | SSD strongly recommended. |
| OS | Windows 11 | The code is plain Python and ffmpeg; Linux should work but is untested. |
| Software | Python 3.12, ComfyUI 0.44, ffmpeg | ComfyUI 0.37 or newer is needed for the swap recipes. |

Close games and other heavy programs while rendering: with less free RAM a render takes two to three times longer.

## Quick start

You need a working [ComfyUI](https://github.com/Comfy-Org/ComfyUI) install (follow its README), [ffmpeg](https://ffmpeg.org/download.html) with ffprobe on your PATH, and git.

**1. Add two node packs to ComfyUI**

```
cd <ComfyUI>/custom_nodes
git clone https://github.com/city96/ComfyUI-GGUF
git clone https://github.com/akatz-ai/h3-relay
```

`ComfyUI-GGUF` loads the quantized video model; install its requirements into the ComfyUI Python (`pip install -r ComfyUI-GGUF/requirements.txt`). `h3-relay` is only needed for recipes 5, 6 and 7.

**2. Get this repo**

```
git clone https://github.com/berkekavak/local-ai-video-studio
cd local-ai-video-studio
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

**3. Download the models** (image: 12.5 GB, video: 49.7 GB)

```
python tools/download_models.py --comfyui <ComfyUI> --group image video
```

Add `reference` (27.8 GB) for recipes 5 to 7 and `upscale` for the AI upscaler. `--list` shows every file. Downloads resume if interrupted.

**4. Start ComfyUI and check the setup**

```
cd <ComfyUI>
python main.py
```

In a second terminal, in this repo:

```
python tools/check_setup.py
```

It lists each recipe as `ready` or tells you which node pack or model file is missing.

**5. Your first image and your first video**

```
python recipes/text_to_keyframe.py --prompt "A small red fox cub in a green gardening apron stands in a sunlit greenhouse, 3D animated film look, vertical medium shot" --out output/fox.png

python recipes/image_to_video.py --image output/fox.png --out output/fox.mp4 --prompt "The fox waves at the camera and says in a bright, friendly voice, in English: \"Hi there! Welcome to my greenhouse.\" After the line the fox stays silent and smiles. Static locked camera. Sound: quiet greenhouse ambience, no music."
```

The image takes about 10 seconds the first time and 4 seconds after that. The video takes about 33 minutes for 5 seconds at 704x1280 with voice, lip-sync and ambience. Results and work files go to `output/`.

Optional: copy `config/settings.example.json` to `config/settings.json` to change the server address, let the recipes start ComfyUI themselves, or use other model files.

### Voice clone setup (optional, recipe 8)

The voice clone recipe does not use ComfyUI. It runs [VoxCPM2](https://huggingface.co/openbmb/VoxCPM2) in a Python environment of its own, so its packages stay apart from everything else:

```
python -m venv .venv-voice
.venv-voice\Scripts\pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu128
.venv-voice\Scripts\pip install voxcpm faster-whisper psutil imageio-ffmpeg
```

Then copy `config/settings.example.json` to `config/settings.json` and set `"voice": {"python_exe": ".venv-voice/Scripts/python.exe"}`. From then on `python recipes/voice_clone.py ...` starts itself in that environment, and `python tools/check_setup.py` shows `voice  : ready`.

`cu128` is the torch build for RTX 50 cards; pick the one for your GPU. VoxCPM asks for Python 3.10 to 3.12. Tested with Python 3.12, torch 2.11, voxcpm 2.0.3 and faster-whisper 1.2.1. The first run downloads the model (7.2 GB) into the Hugging Face cache; after that the recipe also runs with `HF_HUB_OFFLINE=1`. [Example 8](examples/08-voice-clone) walks through cloning your own voice.

## What can it make?

Eight recipes. Each is one file with one job and takes `--prompt`, `--image`, `--out` style arguments (`--help` shows all of them). Every example folder holds the inputs, the prompt and the exact command, and all but the multi-shot one the output.

| # | Recipe | What it does | Example |
|---|---|---|---|
| 1 | [`text_to_keyframe.py`](recipes/text_to_keyframe.py) | Text to a still image: the first frame of a shot | <a href="examples/01-text-to-keyframe"><img src="examples/01-text-to-keyframe/keyframe.png" width="90" alt="AI-generated keyframe of a fox gardener, made locally from a text prompt"></a> |
| 2 | [`image_to_video.py`](recipes/image_to_video.py) | Image + prompt to video with speech, lip-sync and ambience | <a href="examples/02-image-to-video"><img src="examples/02-image-to-video/local-ai-video-image-to-video-example.gif" width="90" alt="Local AI image-to-video example with generated speech: the fox waves and talks"></a> |
| 3 | [`character_reference.py`](recipes/character_reference.py) | The same character in new scenes, from one reference image | <a href="examples/03-character-reference"><img src="examples/03-character-reference/local-ai-character-consistency-example.jpg" width="240" alt="One AI-generated character kept consistent across four different scenes"></a> |
| 4 | [`multi_shot.py`](recipes/multi_shot.py) | Several shots rendered as a chain and joined into one take | <a href="examples/04-multi-shot">shot plan and inputs</a> |
| 5 | [`voice_reference.py`](recipes/voice_reference.py) | A character speaks with the voice of an audio sample | <a href="examples/05-voice-reference"><img src="examples/05-voice-reference/local-ai-video-voice-reference-example.gif" width="90" alt="Local AI video example of a voice reference: the character speaks with a sampled voice"></a> |
| 6 | [`blockout_to_scene.py`](recipes/blockout_to_scene.py) | A rough previz clip with a mannequin becomes a realistic scene | <a href="examples/06-blockout-to-scene"><img src="examples/06-blockout-to-scene/local-ai-video-blockout-to-scene-example.gif" width="180" alt="Previz mannequin clip and the realistic scene generated from it, side by side"></a> |
| 7 | [`character_swap.py`](recipes/character_swap.py) | Replace a person, or only the head, in an existing clip | <a href="examples/07-character-swap"><img src="examples/07-character-swap/local-ai-video-character-swap-example.gif" width="180" alt="Head swap in a video, before and after, with AI-generated characters"></a> |
| 8 | [`voice_clone.py`](recipes/voice_clone.py) | A new line spoken in the voice of a sample, for example your own. Audio only; recipe 5 lip-syncs a character to it | <a href="examples/08-voice-clone">sample and cloned line (wav)</a> |

Helpers in [`tools/`](tools): `finish.py` (60 fps, 1080x1920, loudness, optional AI upscale), `make_blockout.py` (demo previz clip without any 3D software), `prepare_voice.py` (cut a voice sample out of a recording), `check_setup.py`, `download_models.py`, `measurements_table.py`.

What months of trial and error taught about prompts, memory and failure modes is written down in [`docs/LESSONS.md`](docs/LESSONS.md). Read it before your first long render.

<details>
<summary>Repository layout</summary>

```
recipes/     one file per job; start here
src/         ComfyUI client, image and video generation, joining, finishing, upscaling, voice environment
workflows/   the ComfyUI API graphs the recipes send
tools/       setup check, model download, finishing, demo blockout, voice sample, measurement table
examples/    inputs, prompts, commands and outputs for each recipe
docs/        LESSONS.md and MEASUREMENTS.md
config/      settings.example.json (server address, model file names)
CLAUDE.md    guide for driving the recipes with an agent
```

</details>

## Measured on 16 GB

Real runs on one machine: RTX 5060 Ti 16 GB, 32 GB RAM, Windows 11, ComfyUI 0.44. Each row is the render of the example of that recipe. Times are wall time of the whole job, model loading included.

| # | Recipe | Size | Clip length | Steps | Render time | Peak VRAM | Peak RAM |
|---|---|---|---|---|---|---|---|
| 1 | `text_to_keyframe` | 736x1312 | still image | 4 | 10 s first run, 4 s after | 15.1 GB | 16.0 GB |
| 2 | `image_to_video` | 704x1280 | 5.2 s (124 frames) | 25 | 33.1 min | 14.7 GB | 31.0 GB |
| 3 | `character_reference` | 736x1312 | still image | 4 | 8 s | 15.2 GB | 15.3 GB |
| 4 | `multi_shot` | 704x1280 | per shot | 25 | not measured as a whole: each shot is one `image_to_video` render, the join takes seconds | | |
| 5 | `voice_reference` | 704x1280 | 4.5 s (107 frames) | 8 | 8.6 min | 13.9 GB | 31.1 GB |
| 6 | `blockout_to_scene` | 512x928 (480p) | 3.0 s | 8 | 7.1 min | 13.7 GB | 31.1 GB |
| 7 | `character_swap`, head | 512x960 (480p) | 5.2 s | 8 | 12.9 min (mask preview: 32 s) | 13.8 GB | 31.1 GB |
| 8 | `voice_clone` | audio only | 4 takes of a 3.5 s line | 16 | 43 s, transcript check included | 8.4 GB | 15.8 GB |

How to read this:
- **Peak VRAM** is the total in use on the GPU, other programs included. ComfyUI fills the card and keeps the rest of the model in RAM, so this is what the job used on a 16 GB card, not the minimum it needs.
- **Peak RAM** is system-wide. The video recipes use all 32 GB.
- Row 8 ran without ComfyUI. Before the job 2.5 GB of VRAM and 8.0 GB of RAM were already in use, so the voice model itself took about 6 GB of VRAM.
- These runs were made with a normal desktop session open (browser, editor, chat apps). A freshly booted machine has more free memory.
- Every recipe appends its own numbers to `output/measurements.jsonl`. `python tools/measurements_table.py` prints the table for your machine. The full log of this table is in [`docs/MEASUREMENTS.md`](docs/MEASUREMENTS.md).

## Models and licenses

The code in this repo is MIT. It ships no model weights. You download each model yourself and each has its own license. This is a summary, not legal advice; read the license files.

| Model | Files | Used for | License |
|---|---|---|---|
| [FLUX.2 Klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4b-fp8) (Black Forest Labs) | `flux-2-klein-4b-fp8.safetensors`, [`qwen_3_4b.safetensors`](https://huggingface.co/Comfy-Org/flux2-klein-4B), [`flux2-vae.safetensors`](https://huggingface.co/Comfy-Org/flux2-dev) | Images (recipes 1, 3) | Apache-2.0. Commercial use allowed. |
| [MiniMax H3](https://huggingface.co/MiniMaxAI/MiniMax-H3) (MiniMax), [ComfyUI files](https://huggingface.co/Comfy-Org/MiniMax-H3), [GGUF](https://huggingface.co/vantagewithai/MiniMax-H3-comfyUI-GGUF) | `minimax_h3_fl2va-Q6_K.gguf`, `minimax_h3_ref2va-Q5_K_M.gguf`, text encoder, video VAE, audio VAE | Video with sound (recipes 2, 4 to 7) | [MiniMax H3 Community License](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE). See below. |
| [H3 Turbo LoRA](https://huggingface.co/lightx2v/Minimax-h3-Turbo) (lightx2v) | `minimax_h3_ref2v_turbo_8step_v1.1_768p_comfyui_bf16.safetensors` | 8-step sampling (recipes 5 to 7) | Same MiniMax H3 license. |
| [H3 Character Swap LoRA](https://huggingface.co/akatz-ai/MiniMax-H3-Character-Swap-LoRA) (Akatz Labs) | `h3_character_swap_v1.5.safetensors` | Recipes 6, 7 | Same MiniMax H3 license. |
| [SAM 3.1](https://huggingface.co/Comfy-Org/sam3.1) (Meta) | `sam3.1_multiplex_fp16.safetensors` | Masks (recipe 7) | [SAM License](https://github.com/facebookresearch/sam3/blob/main/LICENSE). Commercial use allowed; no military or weapons use. |
| [VoxCPM2](https://huggingface.co/openbmb/VoxCPM2) (OpenBMB) | downloaded by the `voxcpm` package on first use, 7.2 GB | Voice clone (recipe 8) | Apache-2.0. Commercial use allowed. The model card forbids impersonation, fraud and disinformation and asks you to label generated audio. |
| [Real-ESRGAN x2plus](https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.1) | `RealESRGAN_x2plus.pth` | Optional upscale | BSD-3-Clause. |
| [2xNomosUni span multijpg](https://github.com/Phhofm/models/releases/tag/2xNomosUni_span_multijpg) | `2xNomosUni_span_multijpg.safetensors` | Optional upscale | CC BY 4.0. |

**MiniMax H3 Community License, the parts that matter** (license text dated August 2, 2026; checked December 8, 2026):

- **Territory.** The license applies worldwide *except* the European Union, the United Kingdom, South Korea and the United States. Using the weights or their outputs there is not licensed. MiniMax says organisations in those places can ask for a separate license.
- **Commercial use** is royalty-free. If your commercial products make more than 20 million US dollars a year you need written permission from MiniMax first. A commercial product that uses H3 must show "MiniMax H3" in its interface.
- **Outputs.** MiniMax claims no rights over what you generate.
- **Acceptable use.** Among other rules: content you publish must be clearly marked as machine-generated, you may not impersonate a person without their consent, and you may not use outputs to train other AI models.

Software this repo talks to but does not include: [ComfyUI](https://github.com/Comfy-Org/ComfyUI) (GPL-3.0), [ComfyUI-GGUF](https://github.com/city96/ComfyUI-GGUF) (Apache-2.0), [h3-relay](https://github.com/akatz-ai/h3-relay) (GPL-3.0), [VoxCPM](https://github.com/OpenBMB/VoxCPM) (Apache-2.0), [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (MIT). The file `workflows/h3_character_swap.json` is adapted from an example workflow of h3-relay and is therefore distributed under GPL-3.0; see [`workflows/NOTICE.md`](workflows/NOTICE.md).

## FAQ

### Does it need a subscription or API key?

No. There is no account, no API key, no credit system and no monthly fee. The recipes talk only to the ComfyUI server on your own machine. The one thing you download is the model files, once.

### Does it work offline?

Yes. After the models are downloaded nothing needs the internet: image generation, video, speech, lip-sync, joining and upscaling all run locally.

### What GPU do I need? Does it run on 12 GB / 8 GB?

Everything here was measured on one card: an RTX 5060 Ti with 16 GB VRAM, in a machine with 32 GB RAM. We have not tested 12 GB or 8 GB cards, so we make no claim for them. System RAM matters as much as VRAM: the video model file is 28 GB and most of it sits in RAM. Smaller quantizations of H3 exist and can be set in `config/settings.json`, but we have not measured them.

### Is it free for commercial use?

The code is MIT, so yes for the code. The models decide the rest. FLUX.2 Klein 4B (images) is Apache-2.0. MiniMax H3 (video) allows royalty-free commercial use below 20 million US dollars of yearly revenue, asks you to display "MiniMax H3" in a commercial product, and does not cover the EU, the UK, South Korea or the USA at all. Read [Models and licenses](#models-and-licenses) and the license files before you publish or sell anything.

### How long does a clip take to render?

On an RTX 5060 Ti 16 GB with 32 GB RAM, measured: a 5.2 second clip at 704x1280 with speech took 33 minutes with the image-to-video model (25 steps, about 73 seconds per step). The reference model with the 8-step turbo LoRA is faster: a 4.5 second clip at 704x1280 took 8.6 minutes, and a 5.2 second head swap at 480p took 12.9 minutes. A still image takes 4 to 10 seconds. All numbers are in [Measured on 16 GB](#measured-on-16-gb).

### Does it generate sound and speech?

Yes. MiniMax H3 generates the picture and the soundtrack together: spoken lines with lip-sync, ambience and effects, all from the prompt. We have used it in English, German and Turkish. You can also give it a voice sample to speak with (recipe 5) or a recording of the line to lip-sync to. Recipe 8 makes such a line in a cloned voice.

### Can it clone my voice?

Yes, locally and without training. Record 10 to 15 seconds with your phone, cut a sample with `tools/prepare_voice.py`, and `recipes/voice_clone.py` speaks any new line in that voice in under a minute (VoxCPM2, 30 languages according to its model card; we used English and Turkish). `voice_reference.py --line-audio` then makes a character lip-sync to the line. The steps are in [example 8](examples/08-voice-clone). Only clone your own voice or one you have permission to use.

### How is this different from ComfyUI workflows or cloud video tools?

ComfyUI workflows are node graphs you operate by hand in a browser. Here ComfyUI is only the engine: each job is one command with arguments, so it can be scripted, queued and driven by an agent, and the multi-step work around the model (chaining shots, trimming, joining, finishing) is already written. Cloud video tools charge per second and need an account; this runs on hardware you own, with no upload of your images, footage or voice.

## How it compares

Related projects, checked on December 8, 2026. They are good; pick the one that fits.

| Project | What it does | How this repo differs |
|---|---|---|
| [Shenrui-Ma/video-regen-recipes](https://github.com/Shenrui-Ma/video-regen-recipes) | Agent-guided recipes that rebuild ready-made anime video templates on local H3 (Chinese docs) | English, general-purpose building blocks instead of templates, measured on 16 GB |
| [jlucasmcrell/ComfyUI-H3-Multishot](https://github.com/jlucasmcrell/ComfyUI-H3-Multishot) | ComfyUI node pack that chains H3 shots into one continuous take | Scripts instead of nodes; multi-shot is one of eight recipes here |
| [Tomiigo/minimax-h3-16gb](https://github.com/Tomiigo/minimax-h3-16gb) | Measured notes on running H3 with little VRAM | Not one technique but an end-to-end recipe set |
| [modimorph/onegpu-longvideo](https://github.com/modimorph/onegpu-longvideo) | Long single-take video with native audio on one consumer GPU | Short multi-shot production and character work instead of one long take |
| [MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo), [OpenMontage](https://github.com/OpenMontageInc/OpenMontage) and similar | Orchestration from a topic to a finished video | They mostly call cloud models; this is the local generation layer underneath |

## Responsible use

The character swap, blockout, voice reference and voice clone recipes can put a face or a voice into a video. Use them only with your own image and voice, or with people who have given you clear permission. Do not use them on copyrighted film or series footage, and do not use them to impersonate anyone. Mark what you publish as AI-generated; the model license requires it. All example characters in this repo are fictional and AI-generated.

---

Made by [Berke Kavak](https://berkekavak.com) · MIT License
