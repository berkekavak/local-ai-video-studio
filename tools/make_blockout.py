"""Make a demo blockout (previz) clip: one capsule mannequin, waist-up shot.

No Blender or Maya needed: the mannequin is ray-traced with numpy. The clip
feeds recipes/blockout_to_scene.py. The staging is defined by hand in
``figure(t)``: the mannequin stands, turns its head to its left and back, and
makes a talking gesture with its right hand. Copy and edit ``figure`` for
another performance; add primitives for more mannequins or props.

    python tools/make_blockout.py --out output/blockout.mp4
    python tools/make_blockout.py --out output/blockout.mp4 --audio line.wav --frames 107

--audio puts a recording under the clip (it starts 0.5 s in). The scene
recipe keeps that audio and lip-syncs the character to it. Without --audio
the clip is silent. --frames sets the length (73 = 3 s, 90, 107, 124 ...);
the gesture runs from 0.5 s to 0.5 s before the end, so pick a length that
fits your line.

Output: 720x1280, 24 fps.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from config import ffmpeg_exe  # noqa: E402

W, H, FPS = 720, 1280, 24
RW, RH = 1080, 1920                      # supersampled, ffmpeg scales down

EYE, TARGET, FOV = np.array([0.0, 1.38, 1.9]), np.array([0.0, 1.32, 0.0]), np.radians(40)
LIGHT = np.array([0.45, 0.7, 0.55])
LIGHT /= np.linalg.norm(LIGHT)
SKIN, SHIRT, HAIR = (0.74, 0.54, 0.42), (0.13, 0.19, 0.30), (0.07, 0.06, 0.06)


def _n(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


FWD = _n(TARGET - EYE)
RIGHT = _n(np.cross(FWD, [0, 1, 0]))
UP = np.cross(RIGHT, FWD)
TH = np.tan(FOV / 2)
_j, _i = np.mgrid[0:RH, 0:RW]
RD = (FWD + ((2 * (_i + .5) / RW - 1) * TH * RW / RH)[..., None] * RIGHT
      + ((1 - 2 * (_j + .5) / RH) * TH)[..., None] * UP)
RD /= np.linalg.norm(RD, axis=-1, keepdims=True)


def project(p):
    d = p - EYE
    z = d @ FWD
    return (((d @ RIGHT) / (z * TH * RW / RH) + 1) / 2 * RW,
            (1 - (d @ UP) / (z * TH)) / 2 * RH,
            RH / (2 * TH * z))


def background():
    """Flat wall with a door on the right."""
    y = np.linspace(0, 1, RH)[:, None, None]
    x = np.linspace(0, 1, RW)[None, :, None]
    bg = (np.array([0.20, 0.44, 0.52]) * (1.05 - 0.25 * y)
          * (1 - 0.15 * (x - 0.4) ** 2) * np.ones((RH, RW, 3)))
    x0, x1, y0 = int(.70 * RW), int(.97 * RW), int(.10 * RH)
    bg[y0:, x0:x1] = np.array([0.60, 0.62, 0.64]) * (1.0 - 0.2 * y[y0:])
    bg[y0:, x0:x0 + 8] = bg[y0:, x1 - 8:x1] = 0.42
    bg[y0:y0 + 8, x0:x1] = 0.42
    return bg


def draw(col, zbuf, a, b, r, base):
    """Draw a capsule (a to b) or a sphere (b is None) by ray intersection
    inside its screen-space bounding box."""
    pts = [a] if b is None else [a, b]
    pr = [project(p) for p in pts]
    pad = max(s for _, _, s in pr) * r * 1.25 + 3
    x0 = int(max(0, min(p[0] for p in pr) - pad))
    x1 = int(min(RW, max(p[0] for p in pr) + pad))
    y0 = int(max(0, min(p[1] for p in pr) - pad))
    y1 = int(min(RH, max(p[1] for p in pr) + pad))
    if x1 <= x0 or y1 <= y0:
        return
    rd = RD[y0:y1, x0:x1]
    inf = np.inf

    def sphere(c):
        oc = EYE - c
        bb = rd @ oc
        hh = bb * bb - (oc @ oc - r * r)
        return np.where(hh > 0, -bb - np.sqrt(np.maximum(hh, 0)), inf)

    if b is None:
        t = sphere(a)
    else:
        ba = b - a
        oa = EYE - a
        baba = ba @ ba
        bard = rd @ ba
        baoa = ba @ oa
        rdoa = rd @ oa
        aa = baba - bard ** 2 + 1e-12
        bb = baba * rdoa - baoa * bard
        cc = baba * (oa @ oa) - baoa ** 2 - r * r * baba
        h = bb * bb - aa * cc
        ok = h >= 0
        t1 = (-bb - np.sqrt(np.maximum(h, 0))) / aa
        y = baoa + t1 * bard
        t = np.where(ok & (y > 0) & (y < baba), t1, inf)
        t = np.where(ok & (y <= 0), sphere(a), t)
        t = np.where(ok & (y >= baba), sphere(b), t)
    z = zbuf[y0:y1, x0:x1]
    m = t < z
    if not m.any():
        return
    pos = EYE + np.where(m, t, 0)[..., None] * rd
    if b is None:
        nrm = (pos - a) / r
    else:
        pa = pos - a
        hh = np.clip((pa @ ba) / baba, 0, 1)
        nrm = (pa - hh[..., None] * ba) / r
    lam = np.clip(nrm @ LIGHT, 0, 1)
    rim = np.clip(-(nrm * rd).sum(-1), 0, 1)
    shade = (0.38 + 0.62 * lam) * (0.75 + 0.25 * rim)
    c = col[y0:y1, x0:x1]
    c[m] = (np.array(base) * shade[..., None])[m]
    z[m] = t[m]


def sm(e0, e1, t):
    """Smoothstep from e0 to e1."""
    x = np.clip((t - e0) / (e1 - e0), 0, 1)
    return x * x * (3 - 2 * x)


def figure(t, dur=3.04, x=0.0):
    """Primitives of the mannequin at time t of a dur-second clip:
    (a, b or None, radius, colour)."""
    end = dur - 0.14                                          # the gesture ends here
    talk = sm(0.5, 0.9, t) * (1 - sm(end - 0.4, end, t))      # talking / gesture envelope
    sway = np.array([0.012 * np.sin(2 * np.pi * t / 2.6), 0, 0])
    base = np.array([x, 0, 0]) + sway
    yaw = (np.radians(24) * sm(0.8, 1.3, t) * (1 - sm(end - 0.7, end - 0.1, t))
           + np.radians(3) * np.sin(2 * np.pi * t * 1.3) * talk)
    nod = 0.012 * np.sin(2 * np.pi * t * 2.2) * talk
    rot = np.array([[np.cos(yaw), 0, np.sin(yaw)], [0, 1, 0], [-np.sin(yaw), 0, np.cos(yaw)]])

    def P(*v):
        return base + np.array(v, float)

    prims = [(P(0, 0.70, 0), P(0, 1.02, 0), 0.165, SHIRT),                 # belly and hips
             (P(0, 1.02, 0), P(0, 1.34, 0), 0.175, SHIRT),                 # chest
             (P(-0.17, 1.40, 0), P(0.17, 1.40, 0), 0.075, SHIRT),          # shoulders
             (P(0, 1.46, 0), P(0, 1.56, 0), 0.052, SKIN)]                  # neck
    hc = P(0, 1.60 + nod, 0.01)
    prims += [(hc, hc + np.array([0, 0.10, 0]), 0.105, SKIN),              # head
              (hc + rot @ np.array([0, 0.12, -0.02]), None, 0.112, HAIR),
              (hc + rot @ np.array([0, 0.045, 0.100]),
               hc + rot @ np.array([0, 0.015, 0.128]), 0.018, SKIN)]       # nose
    for side in (-1, 1):                                                   # -1 = the mannequin's right
        g = talk if side == -1 else 0.0
        beat = 0.10 * np.sin(2 * np.pi * t * 1.8) * g
        up = _n((1 - g) * np.array([0.10 * side, -1, 0.04])
                + g * np.array([0.30 * side, -0.80, 0.50]))
        fo = _n((1 - g) * np.array([0.04 * side, -1, 0.16])
                + g * np.array([-0.25 * side, 0.55 + beat * 4, 0.80]))
        s = P(0.235 * side, 1.40, 0)
        e = s + 0.29 * up
        w = e + 0.27 * fo
        prims += [(s, e, 0.052, SHIRT), (e, w, 0.045, SKIN), (w + 0.03 * fo, None, 0.052, SKIN)]
    return prims


def render(out: Path, audio: Path | None = None, frames: int = 73) -> None:
    N = frames
    out.parent.mkdir(parents=True, exist_ok=True)
    ff = ffmpeg_exe()
    bg = background()
    silent = out.with_name(out.stem + "_silent.mp4")
    enc = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{RW}x{RH}", "-r", str(FPS), "-i", "-",
                            "-vf", f"scale={W}:{H}:flags=lanczos", "-c:v", "libx264",
                            "-crf", "14", "-pix_fmt", "yuv420p", str(silent)],
                           stdin=subprocess.PIPE)
    for f in range(N):
        col = bg.copy()
        zbuf = np.full((RH, RW), np.inf)
        for a, b, r, c in figure(f / FPS, N / FPS):
            draw(col, zbuf, a, b, r, c)
        enc.stdin.write((np.clip(col, 0, 1) * 255).astype(np.uint8).tobytes())
        if f % 12 == 0:
            print(f"frame {f}/{N}", flush=True)
    enc.stdin.close()
    enc.wait()
    if audio:
        track = ["-i", str(audio), "-af", "adelay=500:all=1,apad"]
    else:
        track = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(silent), *track,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-ar", "48000", "-t", f"{N / FPS:.4f}", str(out)],
                   check=True)
    silent.unlink()
    print(f"DONE -> {out}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--audio", help="optional recording to put under the clip")
    p.add_argument("--frames", type=int, default=73, help="clip length in frames at 24 fps")
    a = p.parse_args()
    render(Path(a.out), Path(a.audio) if a.audio else None, a.frames)
