# Measurements

Real runs on one machine. No estimates.

- GPU: NVIDIA RTX 5060 Ti, 16 GB VRAM
- RAM: 32 GB
- OS: Windows 11, Python 3.12
- ComfyUI 0.44 with ComfyUI-GGUF and h3-relay
- Models: MiniMax H3 image-to-video Q6_K (28 GB), MiniMax H3 reference
  Q5_K_M (24 GB) with the 8-step turbo LoRA, FLUX.2 Klein 4B fp8
- Date: December 8, 2026

## One row per recipe

The render of each example in `examples/`.

| # | Recipe | Size | Clip length | Steps | Render time | Peak VRAM | Peak RAM |
|---|---|---|---|---|---|---|---|
| 1 | `text_to_keyframe` | 736x1312 | still image | 4 | 10 s first run, 4 s after | 15.1 GB | 16.0 GB |
| 2 | `image_to_video` | 704x1280 | 5.2 s (124 frames) | 25 | 33.1 min | 14.7 GB | 31.0 GB |
| 3 | `character_reference` | 736x1312 | still image | 4 | 8 s | 15.2 GB | 15.3 GB |
| 4 | `multi_shot` | 704x1280 | per shot | 25 | not measured as a whole: each shot is one `image_to_video` render, the join takes seconds | | |
| 5 | `voice_reference` | 704x1280 | 4.5 s (107 frames) | 8 | 8.6 min | 13.9 GB | 31.1 GB |
| 6 | `blockout_to_scene` | 512x928 (480p) | 3.0 s | 8 | 7.1 min | 13.7 GB | 31.1 GB |
| 7 | `character_swap`, head | 512x960 (480p) | 5.2 s | 8 | 12.9 min (mask preview: 32 s) | 13.8 GB | 31.1 GB |

## How to read the numbers

- **Render time** is wall time of the whole recipe: upload, model loading,
  sampling, decoding, download.
- **Peak VRAM** is the total memory in use on the GPU while the job ran,
  other programs included. ComfyUI fills the card and keeps the rest of the
  model in system RAM, so this is what the job used on a 16 GB card, not the
  minimum it needs.
- **Peak RAM** is system-wide, other programs included. The video recipes use
  all 32 GB.
- The runs were made with a normal desktop session open (browser, editor,
  chat apps). A freshly booted machine has more free memory.
- Image-to-video sampling ran at about 73 seconds per step for 124 frames at
  704x1280 (25 steps).
- The multi-shot recipe was not rendered end to end for this table. It runs
  `image_to_video` once per shot and joins the results with ffmpeg; the join
  of three shots takes a few seconds.
- 12 GB and 8 GB cards, other quantizations and Linux were not measured.

## Full log

Every job of the day the examples were made, including first attempts that
were rendered again (see the notes in each example folder) and a small
512x896 test. Produced with `python tools/measurements_table.py`.

| Recipe | Size | Clip length | Steps | Render time | Peak VRAM | Peak RAM | When |
|---|---|---|---|---|---|---|---|
| text_to_keyframe | 736x1312 | still image | 4 | 12 s | 14.1 GB | 18.8 GB | 2026-12-08 14:22:01 |
| image_to_video | 512x896 | 2.3 s (56 frames) | 25 | 15.5 min | 15.5 GB | 31.1 GB | 2026-12-08 14:37:57 |
| text_to_keyframe | 736x1312 | still image | 4 | 10 s | 13.6 GB | 12.9 GB | 2026-12-08 14:38:52 |
| text_to_keyframe | 736x1312 | still image | 4 | 4 s | 12.8 GB | 12.5 GB | 2026-12-08 14:38:56 |
| text_to_keyframe | 736x1312 | still image | 4 | 4 s | 12.8 GB | 12.5 GB | 2026-12-08 14:39:00 |
| text_to_keyframe | 736x1312 | still image | 4 | 4 s | 12.8 GB | 12.5 GB | 2026-12-08 14:39:04 |
| text_to_keyframe | 736x1312 | still image | 4 | 4 s | 13.8 GB | 12.6 GB | 2026-12-08 14:39:09 |
| text_to_keyframe | 736x1312 | still image | 4 | 4 s | 13.3 GB | 12.6 GB | 2026-12-08 14:39:13 |
| text_to_keyframe | 736x1312 | still image | 4 | 4 s | 13.0 GB | 12.8 GB | 2026-12-08 14:39:17 |
| text_to_keyframe | 1024x1024 | still image | 4 | 6 s | 14.6 GB | 12.8 GB | 2026-12-08 14:39:23 |
| text_to_keyframe | 1024x1024 | still image | 4 | 4 s | 13.2 GB | 12.8 GB | 2026-12-08 14:39:27 |
| character_reference | 736x1312 | still image | 4 | 8 s | 14.2 GB | 15.0 GB | 2026-12-08 14:39:57 |
| character_reference | 736x1312 | still image | 4 | 8 s | 15.2 GB | 15.2 GB | 2026-12-08 14:40:06 |
| character_reference | 736x1312 | still image | 4 | 8 s | 15.2 GB | 15.3 GB | 2026-12-08 14:40:14 |
| character_reference | 736x1312 | still image | 4 | 8 s | 15.2 GB | 15.3 GB | 2026-12-08 14:40:23 |
| character_reference | 736x1312 | still image | 4 | 8 s | 14.0 GB | 15.4 GB | 2026-12-08 14:40:31 |
| character_reference | 736x1312 | still image | 4 | 8 s | 13.3 GB | 15.3 GB | 2026-12-08 14:40:39 |
| voice_reference | 704x1280 | 5.2 s (124 frames) | 8 | 9.5 min | 13.9 GB | 31.1 GB | 2026-12-08 14:50:39 |
| voice_reference | 704x1280 | 5.2 s (124 frames) | 8 | 9.9 min | 14.0 GB | 31.0 GB | 2026-12-08 15:01:18 |
| blockout_to_scene | 480p | 3.0 s | 8 | 10.7 min | 14.5 GB | 31.0 GB | 2026-12-08 15:12:22 |
| character_swap.mask | 480p | 5.2 s | - | 38 s | 9.3 GB | 10.3 GB | 2026-12-08 15:13:01 |
| character_swap | 480p | 5.2 s | 8 | 12.9 min | 14.5 GB | 31.0 GB | 2026-12-08 15:25:54 |
| voice_reference | 704x1280 | 4.5 s (107 frames) | 8 | 8.6 min | 13.9 GB | 31.1 GB | 2026-12-08 15:34:34 |
| character_reference | 736x1312 | still image | 4 | 14 s | 14.3 GB | 10.1 GB | 2026-12-08 15:34:49 |
| character_reference | 736x1312 | still image | 4 | 6 s | 14.0 GB | 7.8 GB | 2026-12-08 15:34:55 |
| blockout_to_scene | 480p | 3.0 s | 8 | 7.1 min | 13.7 GB | 31.1 GB | 2026-12-08 15:41:59 |
| character_swap.mask | 480p | 5.2 s | - | 32 s | 9.3 GB | 9.0 GB | 2026-12-08 15:42:49 |
| character_swap | 480p | 5.2 s | 8 | 12.9 min | 13.8 GB | 31.1 GB | 2026-12-08 15:55:41 |
| text_to_keyframe | 736x1312 | still image | 4 | 10 s | 15.1 GB | 16.0 GB | 2026-12-08 18:32:51 |
| image_to_video | 704x1280 | 5.2 s (124 frames) | 25 | 33.1 min | 14.7 GB | 31.0 GB | 2026-12-08 19:06:00 |

## Measure your own machine

Every recipe appends one line per job to `output/measurements.jsonl`.

```
python tools/measurements_table.py
```
