"""AI upscale, frame by frame (2x), for real detail before the final scale.

The project environment has no torch. The work runs in a separate process
with a Python that has torch and spandrel; the ComfyUI Python has both, and
ComfyUI does not need to be running. Frames stream through ffmpeg pipes, so
RAM stays flat and clip length does not matter.

From another script (project environment):
    from upscale import ensure_upscaled
    hi = ensure_upscaled(Path("clip.mp4"), Path("output/work/upscaled"))   # cached

By hand, with the ComfyUI Python:
    <comfyui python> src/upscale.py <src.mp4> <dst.mp4> --model-file <file> [--blend 0..1]

Models live in <ComfyUI>/models/upscale_models (see MODELS). Audio is copied
from the source; frame count and fps stay the same.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

MODELS = {   # short name -> file name
    "span": "2xNomosUni_span_multijpg.safetensors",   # fast, natural texture (film, photoreal)
    "esrgan": "RealESRGAN_x2plus.pth",                # smoother; clean on cartoon and 3D
}


def _paths(settings: dict) -> tuple[str, Path]:
    up, comfy = settings.get("upscale", {}), settings["comfyui"]
    python_exe = up.get("python_exe") or comfy.get("python_exe")
    model_dir = up.get("model_dir") or (
        str(Path(comfy["comfyui_dir"]) / "models" / "upscale_models")
        if comfy.get("comfyui_dir") else "")
    if not python_exe or not model_dir:
        raise SystemExit(
            "upscale needs a Python with torch and spandrel and a model folder: set "
            "comfyui.python_exe and comfyui.comfyui_dir (or the upscale section) in "
            "config/settings.json")
    return python_exe, Path(model_dir)


def ensure_upscaled(src: Path, cache_dir: Path, model: str = "span",
                    blend: float = 1.0) -> Path:
    """Path of the upscaled copy of ``src``; made if missing or out of date.

    blend < 1 mixes the AI result with a plain bicubic upscale. On real
    footage pure ESRGAN turns skin waxy; 0.75 keeps grain and texture.
    """
    from config import ffmpeg_exe, load_settings
    settings = load_settings()
    python_exe, model_dir = _paths(settings)
    src, cache_dir = Path(src), Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    suffix = "" if blend >= 1 else f"_b{int(blend * 100)}"
    dst = cache_dir / f"{src.stem}_{model}{suffix}.mp4"
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        return dst
    model_file = model_dir / MODELS.get(model, model)
    if not model_file.exists():
        raise SystemExit(f"upscale model not found: {model_file}")
    subprocess.run([python_exe, "-u", str(Path(__file__).resolve()), str(src), str(dst),
                    "--model-file", str(model_file), "--blend", str(blend),
                    "--ffmpeg", ffmpeg_exe(settings)], check=True)
    return dst


def _probe(ffmpeg: str, src: Path) -> tuple[int, int, str]:
    import re
    out = subprocess.run([ffmpeg, "-hide_banner", "-i", str(src)], capture_output=True,
                         text=True, encoding="utf-8", errors="replace").stderr
    size = re.search(r"Stream #\S+: Video:.*?(\d{2,5})x(\d{2,5})", out)
    fps = re.search(r"([\d.]+) fps", out)
    return int(size.group(1)), int(size.group(2)), fps.group(1)


def _worker(src: str, dst: str, model_file: str, blend: float, ffmpeg: str,
            batch: int = 4) -> None:
    import time

    import numpy as np
    import torch
    from spandrel import ImageModelDescriptor, ModelLoader

    src_p, dst_p = Path(src), Path(dst)
    w, h, fps = _probe(ffmpeg, src_p)
    dev = torch.device("cuda")
    desc = ModelLoader(dev).load_from_file(model_file)
    assert isinstance(desc, ImageModelDescriptor)
    desc.eval()
    half = desc.supports_half
    if half:
        desc.half()
    s = desc.scale
    out_w, out_h = w * s, h * s

    # bt709 stated explicitly in both directions; the swscale default (bt601)
    # shifts the colours
    dec = subprocess.Popen([ffmpeg, "-loglevel", "error", "-i", str(src_p), "-map", "0:v:0",
                            "-vf", "scale=in_color_matrix=bt709:in_range=tv,format=rgb24",
                            "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    tmp = dst_p.with_name(dst_p.stem + ".part.mp4")
    enc = subprocess.Popen([ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-s", f"{out_w}x{out_h}", "-r", fps,
                            "-i", "-", "-i", str(src_p), "-map", "0:v", "-map", "1:a?",
                            "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                            "-c:v", "libx264", "-crf", "10", "-preset", "fast",
                            "-colorspace", "bt709", "-color_primaries", "bt709",
                            "-color_trc", "bt709", "-c:a", "copy", str(tmp)],
                           stdin=subprocess.PIPE)
    frame_bytes, n, t0 = w * h * 3, 0, time.time()
    try:
        while True:
            frames = []
            while len(frames) < batch:
                buf = dec.stdout.read(frame_bytes)
                if len(buf) < frame_bytes:
                    break
                frames.append(np.frombuffer(buf, np.uint8).reshape(h, w, 3))
            if not frames:
                break
            x = torch.from_numpy(np.stack(frames)).to(dev).permute(0, 3, 1, 2).float().div_(255)
            with torch.inference_mode():
                y = desc(x.half() if half else x).float().clamp_(0, 1)
                if blend < 1:
                    base = torch.nn.functional.interpolate(
                        x, size=(out_h, out_w), mode="bicubic", align_corners=False)
                    y = torch.lerp(base.clamp_(0, 1), y, blend)
                out = y.mul_(255).round_().byte().permute(0, 2, 3, 1).contiguous().cpu().numpy()
            enc.stdin.write(out.tobytes())
            n += len(frames)
    finally:
        enc.stdin.close()
        enc.wait()
        dec.wait()
    if enc.returncode or dec.returncode or not n:
        tmp.unlink(missing_ok=True)
        raise SystemExit(f"upscale failed ({src_p.name}): decoder={dec.returncode} "
                         f"encoder={enc.returncode} frames={n}")
    tmp.replace(dst_p)
    dt = time.time() - t0
    print(f"  [upscale] {src_p.name} {w}x{h} -> {out_w}x{out_h}, {n} frames, "
          f"{dt:.0f} s ({n / dt:.1f} frames/s) -> {dst_p.name}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or "--model-file" not in a:
        raise SystemExit(__doc__)

    def opt(key: str, default: str) -> str:
        return a[a.index(key) + 1] if key in a else default

    _worker(a[0], a[1], opt("--model-file", ""), float(opt("--blend", "1.0")),
            opt("--ffmpeg", "ffmpeg"))
