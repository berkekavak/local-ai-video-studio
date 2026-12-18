"""Check that everything a recipe needs is in place.

    python tools/check_setup.py

Asks the running ComfyUI server which node types and model files it has and
prints, per recipe, what is ready and what is missing. The voice clone recipe
(8) is checked on its own line: it uses a separate Python, not ComfyUI. Run it after the
install and whenever a recipe fails with an "unknown node" or "value not in
list" error.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import voice_env                                # noqa: E402
import workflows                                # noqa: E402
from comfy_client import ComfyClient            # noqa: E402
from config import ffmpeg_exe, load_settings    # noqa: E402

RECIPES = {
    "1 text_to_keyframe": ("flux2_klein_text_to_image",
                           ["klein_unet", "klein_text_encoder", "klein_vae"]),
    "2 image_to_video": ("h3_image_to_video",
                         ["h3_i2v_unet", "h3_text_encoder", "h3_video_vae", "h3_audio_vae"]),
    "3 character_reference": ("flux2_klein_reference_image",
                              ["klein_unet", "klein_text_encoder", "klein_vae"]),
    "4 multi_shot": ("h3_image_to_video",
                     ["h3_i2v_unet", "h3_text_encoder", "h3_video_vae", "h3_audio_vae"]),
    "5 voice_reference": ("h3_reference_to_video",
                          ["h3_ref_unet", "h3_text_encoder", "h3_video_vae", "h3_audio_vae",
                           "h3_turbo_lora"]),
    "6 blockout_to_scene": ("h3_character_swap",
                            ["h3_ref_unet", "h3_text_encoder", "h3_video_vae", "h3_audio_vae",
                             "h3_turbo_lora", "h3_swap_lora", "sam"]),
    "7 character_swap": ("h3_character_swap",
                         ["h3_ref_unet", "h3_text_encoder", "h3_video_vae", "h3_audio_vae",
                          "h3_turbo_lora", "h3_swap_lora", "sam"]),
}
NODE_HINTS = {
    "UnetLoaderGGUF": "install custom node ComfyUI-GGUF",
    "H3Relay": "install custom node h3-relay",
    "SAM3": "update ComfyUI (SAM 3 nodes are built in since 0.37)",
    "MiniMaxH3": "update ComfyUI (MiniMax H3 nodes are built in)",
    "Flux2": "update ComfyUI (FLUX.2 nodes are built in)",
}


def known_files(info: dict) -> set[str]:
    """Every file name the server offers in a loader dropdown."""
    names: set[str] = set()
    for node in info.values():
        for section in node.get("input", {}).values():
            for spec in section.values():
                if not (isinstance(spec, list) and spec):
                    continue
                options = spec[0] if isinstance(spec[0], list) else None
                if options is None and len(spec) > 1 and isinstance(spec[1], dict):
                    options = spec[1].get("options")
                for option in options or []:
                    if isinstance(option, str):
                        names.add(option.replace("\\", "/").split("/")[-1])
    return names


def voice_status(settings: dict) -> str:
    """Recipe 8 does not use ComfyUI; it needs a Python that has voxcpm."""
    python_exe = voice_env.voice_python(settings)
    if not python_exe:
        if voice_env.has("voxcpm"):
            return "ready (8 voice_clone, this Python)"
        return "not set up (optional, 8 voice_clone: README, 'Voice clone setup')"
    try:
        found = subprocess.run([python_exe, "-c", "import voxcpm"], capture_output=True,
                               timeout=120).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return f"voice.python_exe cannot be run: {python_exe}"
    return (f"ready (8 voice_clone, {python_exe})" if found
            else f"voxcpm is NOT installed in {python_exe}")


def main() -> None:
    argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    settings = load_settings()
    url = settings["comfyui"]["base_url"]
    client = ComfyClient(url)
    print(f"ffmpeg : {ffmpeg_exe(settings)}")
    print(f"ffprobe: {shutil.which('ffprobe') or 'NOT on PATH (recipes 6 and 7 need it)'}")
    print(f"voice  : {voice_status(settings)}")
    if not client.is_up():
        raise SystemExit(f"ComfyUI: NOT reachable at {url}. Start it, then run this again.")
    stats = client.vram_stats()
    print(f"ComfyUI: {url}  (VRAM {stats['total_mb']} MiB)")
    info = client.object_info()
    files = known_files(info)
    models = settings["models"]
    all_ok = True
    for recipe, (workflow, slots) in RECIPES.items():
        missing_nodes = sorted(workflows.required_nodes(workflow) - set(info))
        missing_files = [models[s] for s in slots if models[s] not in files]
        if not missing_nodes and not missing_files:
            print(f"  ready    {recipe}")
            continue
        all_ok = False
        print(f"  MISSING  {recipe}")
        for node in missing_nodes:
            hint = next((h for k, h in NODE_HINTS.items() if node.startswith(k)), "")
            print(f"             node  {node}{'  -> ' + hint if hint else ''}")
        for name in missing_files:
            print(f"             file  {name}")
    if all_ok:
        print("Everything is in place.")
    else:
        print("\nFiles: python tools/download_models.py --list")


if __name__ == "__main__":
    main()
