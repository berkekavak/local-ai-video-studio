"""Download the model files into your ComfyUI folder.

    python tools/download_models.py --list
    python tools/download_models.py --comfyui <path to ComfyUI> --group image
    python tools/download_models.py --comfyui <path to ComfyUI> --group image video
    python tools/download_models.py --comfyui <path to ComfyUI> --group all

Groups (sizes with --list):
    image      FLUX.2 Klein 4B                      recipes 1, 3
    video      MiniMax H3 image-to-video            recipes 2, 4
    reference  H3 reference model, LoRAs, SAM 3.1   recipes 5, 6, 7
    upscale    optional 2x upscalers

Downloads resume: run the command again after an interruption. Files that are
already complete are skipped. Every model has its own license; read the
"Models and licenses" section of the README before you download. The MiniMax
H3 license does not cover use in the EU, the UK, South Korea or the USA.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from config import load_settings  # noqa: E402

MANIFEST = Path(__file__).with_name("models.json")


def download(url: str, dest: Path, size: int) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size == size:
        print(f"  ok       {dest.name}")
        return
    part = dest.with_name(dest.name + ".part")
    done = part.stat().st_size if part.exists() else 0
    headers = {"Range": f"bytes={done}-"} if done else {}
    with requests.get(url, headers=headers, stream=True, timeout=60) as r:
        if r.status_code == 416:            # the .part file is already complete
            part.replace(dest)
            return
        if r.status_code in (401, 403):
            raise SystemExit(f"{dest.name}: access denied ({r.status_code}). Open the model "
                             f"page in a browser, accept its terms if asked, then retry:\n{url}")
        r.raise_for_status()
        if done and r.status_code != 206:   # the server ignored the range: start over
            done = 0
        with open(part, "ab" if done else "wb") as f:
            for chunk in r.iter_content(chunk_size=8 * 1024 * 1024):
                f.write(chunk)
                done += len(chunk)
                print(f"\r  {done / 1e9:6.2f} / {size / 1e9:.2f} GB  {dest.name}",
                      end="", flush=True)
    print()
    if part.stat().st_size != size:
        raise SystemExit(f"{dest.name}: got {part.stat().st_size} bytes, expected {size}. "
                         "Run the command again to resume.")
    part.replace(dest)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--comfyui", help="ComfyUI folder (default: comfyui_dir from the settings)")
    p.add_argument("--group", nargs="+", default=[],
                   help="image, video, reference, upscale or all")
    p.add_argument("--list", action="store_true", help="show the files and exit")
    a = p.parse_args()

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    files = manifest["files"]
    if a.list or not a.group:
        for group, text in manifest["groups"].items():
            total = sum(f["bytes"] for f in files if f["group"] == group) / 1e9
            print(f"\n{group}  ({total:.1f} GB)  {text}")
            for f in (f for f in files if f["group"] == group):
                print(f"  {f['size_gb']:>6} GB  {f['folder']}/{f['file']}  [{f['license']}]")
        if not a.list:
            print("\nchoose with --group")
        return

    comfy = a.comfyui or load_settings()["comfyui"].get("comfyui_dir")
    if not comfy or not Path(comfy).is_dir():
        raise SystemExit("give --comfyui <path to your ComfyUI folder>")
    groups = set(manifest["groups"]) if "all" in a.group else set(a.group)
    unknown = groups - set(manifest["groups"])
    if unknown:
        raise SystemExit(f"unknown group: {sorted(unknown)}")
    for f in files:
        if f["group"] in groups:
            download(f["url"], Path(comfy) / f["folder"] / f["file"], f["bytes"])
    print("DONE")


if __name__ == "__main__":
    main()
