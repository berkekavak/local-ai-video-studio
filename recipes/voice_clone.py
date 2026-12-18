"""Recipe 8: say a new line in the voice of a sample (VoxCPM2, audio only).

No training. VoxCPM2 copies the voice of a short sample zero-shot and speaks
the text you give it. The result is a wav file; hand it to recipe 5 with
--line-audio and a character lip-syncs to it.

    python recipes/voice_clone.py --voice my_voice.wav \
        --voice-text "The exact words spoken in my_voice.wav." \
        --text "The new line I want to hear." --out output/line.wav

This recipe does not use ComfyUI. It needs its own Python environment with
torch and the voxcpm package (README, "Voice clone setup"). Point
voice.python_exe in config/settings.json at that Python and the recipe starts
itself there; or run it with that Python directly.

Options:
    --voice X        5-15 s of clean speech, one speaker, no music.
    --voice-text X   the words of the sample, exactly as spoken. With it the
                     model continues the sample, which follows the voice more
                     closely. A file my_voice.txt next to the sample is read
                     by itself (tools/prepare_voice.py writes one). Without
                     the words only the timbre is copied.
    --text X         the line to speak. Write numbers as words.
    --takes N        the same line N times with seeds 1..N (default 4). Takes
                     differ in rhythm and intonation, and some get a word
                     wrong.
    --language X     language of the line for the check (en, de, tr ...).
    --mode X         continuation | reference | both. Default: both when
                     --voice-text is given, reference otherwise.
    --cfg, --steps   guidance (2.0) and sampling steps (16)

Every take is saved as <out>_take<N>.wav. If faster-whisper is installed,
each take is transcribed and the best one that matches the text word for word
is copied to --out; without it take 1 is copied. Similarity to the voice is
not scored: listen to the takes.

Only clone a voice that is yours or that you have permission to use.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import voice_env                                                 # noqa: E402
from config import WORK_DIR, ffmpeg_exe, load_settings           # noqa: E402
from metrics import Measure                                      # noqa: E402

MODEL = "openbmb/VoxCPM2"


def words(text: str) -> list[str]:
    """Lower-case words without punctuation, for comparing text and transcript."""
    return re.sub(r"[^\w\s]", " ", text.casefold()).split()


def as_wav(sample: Path, settings: dict) -> Path:
    """VoxCPM reads wav; anything else (mp3, m4a, a video) is converted first."""
    if sample.suffix.lower() == ".wav":
        return sample
    dst = WORK_DIR / "voice_clone" / f"{sample.stem}.wav"
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([ffmpeg_exe(settings), "-y", "-loglevel", "error", "-i", str(sample),
                    "-vn", "-ac", "1", "-ar", "48000", str(dst)], check=True)
    return dst


def check_takes(takes: list[Path], text: str, language: str | None,
                ffmpeg: str) -> list[dict] | None:
    """Transcribe every take. None when faster-whisper is not installed."""
    if not voice_env.has("faster_whisper"):
        return None
    from faster_whisper import WhisperModel
    model = WhisperModel("small", device="cpu", compute_type="int8")
    wanted = words(text)
    rows = []
    for take in takes:
        segments, _ = model.transcribe(voice_env.audio_16k(take, ffmpeg), language=language,
                                       word_timestamps=True, beam_size=5)
        heard = [(w.word, w.probability) for s in segments for w in s.words]
        transcript = "".join(w for w, _ in heard).strip()
        rows.append({"take": take, "match": words(transcript) == wanted,
                     "weakest": min((p for _, p in heard), default=0.0),
                     "transcript": transcript})
    return rows


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--voice", required=True, help="voice sample (wav, mp3, m4a)")
    p.add_argument("--voice-text", help="the words spoken in the sample")
    p.add_argument("--voice-text-file", help="the same, read from a text file")
    p.add_argument("--text", help="the line to speak")
    p.add_argument("--text-file", help="the same, read from a text file")
    p.add_argument("--out", required=True, help="output audio (.wav)")
    p.add_argument("--takes", type=int, default=4)
    p.add_argument("--language", help="language code of the line, for the check")
    p.add_argument("--mode", choices=["continuation", "reference", "both"])
    p.add_argument("--cfg", type=float, default=2.0)
    p.add_argument("--steps", type=int, default=16)
    p.add_argument("--device", help="cuda or cpu (default: cuda when available)")
    a = p.parse_args()

    settings = load_settings()
    if not voice_env.has("voxcpm"):
        voice_env.relaunch(__file__, settings, "voxcpm")

    text = Path(a.text_file).read_text(encoding="utf-8").strip() if a.text_file else a.text
    if not text:
        raise SystemExit("give --text or --text-file")
    sample = Path(a.voice)
    if not sample.exists():
        raise SystemExit(f"voice sample not found: {sample}")
    sidecar = sample.with_suffix(".txt")
    if a.voice_text_file:
        voice_text = Path(a.voice_text_file).read_text(encoding="utf-8").strip()
    elif a.voice_text:
        voice_text = a.voice_text.strip()
    elif sidecar.exists():
        voice_text = sidecar.read_text(encoding="utf-8").strip()
        print(f"  words of the sample from {sidecar}")
    else:
        voice_text = ""
    mode = a.mode or ("both" if voice_text else "reference")
    if mode != "reference" and not voice_text:
        raise SystemExit(f"--mode {mode} needs --voice-text: the words spoken in the sample")
    out = Path(a.out)
    if out.suffix.lower() != ".wav":
        raise SystemExit("--out must end in .wav")
    out.parent.mkdir(parents=True, exist_ok=True)

    os.environ.setdefault("TQDM_DISABLE", "1")     # no progress bar per take in the log
    import soundfile
    import torch
    from voxcpm import VoxCPM

    ref = str(as_wav(sample, settings))
    conditioning = {
        "continuation": {"prompt_wav_path": ref, "prompt_text": voice_text},
        "reference": {"reference_wav_path": ref},
        "both": {"reference_wav_path": ref, "prompt_wav_path": ref, "prompt_text": voice_text},
    }[mode]
    device = a.device or ("cuda" if torch.cuda.is_available() else "cpu")

    takes: list[Path] = []
    with Measure("voice_clone", takes=a.takes, mode=mode, steps=a.steps, device=device):
        model = VoxCPM.from_pretrained(MODEL, load_denoiser=False, optimize=False, device=device)
        rate = model.tts_model.sample_rate
        for seed in range(1, a.takes + 1):
            torch.manual_seed(seed)
            audio = model.generate(text=text, cfg_value=a.cfg, inference_timesteps=a.steps,
                                   **conditioning)
            take = out.with_name(f"{out.stem}_take{seed}.wav")
            soundfile.write(str(take), audio, rate)
            takes.append(take)
            print(f"  take {seed}: {len(audio) / rate:.2f} s -> {take}", flush=True)
        del model
        if device == "cuda":
            torch.cuda.empty_cache()
        rows = check_takes(takes, text, a.language, ffmpeg_exe(settings))

    if rows is None:
        best = takes[0]
        print("  takes not checked (pip install faster-whisper to have them transcribed); "
              "listen to them and pick one.")
    else:
        rows.sort(key=lambda r: (not r["match"], -r["weakest"]))
        for r in rows:
            verdict = "ok   " if r["match"] else "WRONG"
            print(f"  {verdict} {r['take'].name}  weakest word {r['weakest']:.2f}  "
                  f"| {r['transcript']}")
        best = rows[0]["take"]
        if not rows[0]["match"]:
            print("  No take matches the text word for word. Raise --takes, or reword the "
                  "line; listen before you use this one.")
    shutil.copyfile(best, out)
    print(f"DONE -> {out}  (copy of {best.name})")


if __name__ == "__main__":
    main()
