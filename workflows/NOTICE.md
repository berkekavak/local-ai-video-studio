# Workflows: origin and license

These are ComfyUI workflows in API format. The recipes load them, fill in
prompt, size, seed and file names, and send them to the ComfyUI server. You
can also queue them yourself with `POST /prompt`.

| File | Used by | Needs | License |
|---|---|---|---|
| `flux2_klein_text_to_image.json` | recipe 1 | ComfyUI core | MIT (this repo) |
| `flux2_klein_reference_image.json` | recipe 3 | ComfyUI core | MIT (this repo) |
| `h3_image_to_video.json` | recipes 2, 4 | ComfyUI core, ComfyUI-GGUF | MIT (this repo) |
| `h3_reference_to_video.json` | recipe 5 | ComfyUI core, ComfyUI-GGUF, h3-relay | MIT (this repo) |
| `h3_character_swap.json` | recipes 6, 7 | ComfyUI core, ComfyUI-GGUF, h3-relay | **GPL-3.0** (see below) |

## h3_character_swap.json

This file is adapted from
`example_workflows/toolkit/H3-Character-Swap.api.json` of
[H3 Relay](https://github.com/akatz-ai/h3-relay), copyright (C) 2026 Sendy
Software LLC and contributors, licensed under the GNU General Public License
version 3. Changes: the model loader was replaced with a GGUF loader, the
8-step reference turbo LoRA is used, node ids were renamed, and default
values were changed. As a derived work this one file is distributed under
GPL-3.0: <https://www.gnu.org/licenses/gpl-3.0.txt>.

The Python code in this repo does not contain or link GPL code. It talks to
ComfyUI over HTTP.

## Conventions

- Node ids are words (`prompt`, `noise`, `save`) so the code that fills them
  in is readable.
- Model loader nodes are named after a key in `config/settings.json` >
  `models` (`h3_i2v_unet`, `klein_vae` ...). `src/workflows.py` copies the
  file name from the settings into the node. To use another quantization,
  change the settings, not the workflow.
