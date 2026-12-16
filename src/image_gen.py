"""Still images with FLUX.2 Klein 4B (distilled: 4 steps, CFG 1, no negative).

Two entry points:
  * ``text_to_image``    prompt -> image (keyframes, empty locations, characters)
  * ``reference_image``  prompt + reference image(s) -> a new image that keeps
                         the character of the reference (ReferenceLatent)
"""

from __future__ import annotations

import shutil
from pathlib import Path

import workflows
from comfy_client import ComfyClient
from config import WORK_DIR
from media import limit_image

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def _collect(outputs: list[Path], out: Path) -> Path:
    images = [p for p in outputs if p.suffix.lower() in IMAGE_EXTS]
    if not images:
        raise RuntimeError(f"the workflow returned no image: {outputs}")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(images[0]), out)
    return out


def text_to_image(client: ComfyClient, settings: dict, prompt: str, out: Path, *,
                  width: int = 736, height: int = 1312, seed: int = 1,
                  steps: int = 4) -> Path:
    wf = workflows.load("flux2_klein_text_to_image", settings)
    wf["prompt"]["inputs"]["text"] = prompt
    for node in ("latent", "sigmas"):
        wf[node]["inputs"]["width"] = width
        wf[node]["inputs"]["height"] = height
    wf["sigmas"]["inputs"]["steps"] = steps
    wf["noise"]["inputs"]["noise_seed"] = seed
    wf["save"]["inputs"]["filename_prefix"] = f"lavs/{Path(out).stem}"
    client.use_family("klein")
    print(f"  [image] FLUX.2 Klein {width}x{height} seed={seed}")
    return _collect(client.run(wf, WORK_DIR / "downloads"), out)


def reference_image(client: ComfyClient, settings: dict, prompt: str,
                    references: list[Path], out: Path, *, width: int = 736,
                    height: int = 1312, seed: int = 1, steps: int = 4) -> Path:
    """New image that keeps the look of the reference image(s).

    The first reference is the main one. More references are chained
    behind it (for example a character plus a costume or a location).
    """
    if not references:
        raise ValueError("at least one reference image is needed")
    wf = workflows.load("flux2_klein_reference_image", settings)
    wf["prompt"]["inputs"]["text"] = prompt
    for node in ("latent", "sigmas"):
        wf[node]["inputs"]["width"] = width
        wf[node]["inputs"]["height"] = height
    wf["sigmas"]["inputs"]["steps"] = steps
    wf["noise"]["inputs"]["noise_seed"] = seed
    wf["save"]["inputs"]["filename_prefix"] = f"lavs/{Path(out).stem}"

    def upload(i: int, ref: Path) -> str:
        small = limit_image(ref, WORK_DIR / f"ref_{Path(out).stem}_{i}.png")
        return client.upload(small)

    wf["reference"]["inputs"]["image"] = upload(0, references[0])
    last = "reference_conditioning"
    for i, ref in enumerate(references[1:], start=2):
        wf[f"reference{i}"] = {"class_type": "LoadImage",
                               "inputs": {"image": upload(i, ref)}}
        wf[f"reference{i}_encode"] = {"class_type": "VAEEncode", "inputs": {
            "pixels": [f"reference{i}", 0], "vae": ["klein_vae", 0]}}
        wf[f"reference{i}_conditioning"] = {"class_type": "ReferenceLatent", "inputs": {
            "conditioning": [last, 0], "latent": [f"reference{i}_encode", 0]}}
        last = f"reference{i}_conditioning"
    wf["guider"]["inputs"]["positive"] = [last, 0]

    client.use_family("klein")
    print(f"  [image] FLUX.2 Klein + {len(references)} reference(s) "
          f"{width}x{height} seed={seed}")
    return _collect(client.run(wf, WORK_DIR / "downloads"), out)
