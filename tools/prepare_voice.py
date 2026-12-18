"""Turn a recording of a voice into a sample for the voice recipes.

Cuts the part you name, converts it to mono 48 kHz wav, reports how clean it
is and writes a draft of the words next to it:

    python tools/prepare_voice.py --in recording.m4a --start 12.5 --end 24 --out voices/me.wav

    voices/me.wav   the sample: --voice of recipes 5 and 8
    voices/me.txt   the words spoken in it (recipe 8 reads this file itself)

READ me.txt AND CORRECT IT. The voice clone continues the sample from its
transcript, so the file has to hold exactly the words that are spoken, in the
language they are spoken in. The draft comes from speech recognition and can
drop or change a word.

Options:
    --start, --end   seconds in the recording; leave out to use all of it.
                     Aim for 8 to 15 seconds of one person talking.
    --language X     language of the recording (en, de, tr ...) for the draft
    --text X         the words, if you already know them: no draft is made

The transcript draft needs faster-whisper, which lives in the voice
environment (README, "Voice clone setup"). Without it the sample is still
written and you type the words yourself.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np                              # noqa: E402

import voice_env                                # noqa: E402
from config import ffmpeg_exe, load_settings    # noqa: E402


def levels(path: Path) -> tuple[float, float, float]:
    """(seconds, speech level dB, noise floor dB) from 50 ms RMS windows."""
    with wave.open(str(path), "rb") as w:
        rate, count = w.getframerate(), w.getnframes()
        samples = np.frombuffer(w.readframes(count), dtype=np.int16).astype(np.float64) / 32768
    window = rate // 20
    usable = len(samples) // window * window
    if not usable:
        raise SystemExit("the cut is shorter than 50 ms; check --start and --end")
    rms = np.sqrt((samples[:usable].reshape(-1, window) ** 2).mean(axis=1))
    db = 20 * np.log10(np.maximum(rms, 1e-6))
    return len(samples) / rate, float(np.percentile(db, 95)), float(np.percentile(db, 5))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--in", dest="src", required=True, help="recording (wav, m4a, mp3, a video)")
    p.add_argument("--out", required=True, help="sample to write (.wav)")
    p.add_argument("--start", type=float)
    p.add_argument("--end", type=float)
    p.add_argument("--language", help="language code of the recording")
    p.add_argument("--text", help="the words spoken in the cut, if you know them")
    a = p.parse_args()

    settings = load_settings()
    if not a.text and not voice_env.has("faster_whisper") and voice_env.voice_python(settings):
        voice_env.relaunch(__file__, settings, "faster_whisper")

    src, out = Path(a.src), Path(a.out)
    if not src.exists():
        raise SystemExit(f"recording not found: {src}")
    if out.suffix.lower() != ".wav":
        raise SystemExit("--out must end in .wav")
    out.parent.mkdir(parents=True, exist_ok=True)
    cut = []
    if a.start is not None:
        cut += ["-ss", f"{a.start}"]
    if a.end is not None:
        cut += ["-to", f"{a.end}"]
    subprocess.run([ffmpeg_exe(settings), "-y", "-loglevel", "error", "-i", str(src), *cut,
                    "-vn", "-map_metadata", "-1", "-ac", "1", "-ar", "48000",
                    "-c:a", "pcm_s16le", str(out)], check=True)

    seconds, speech, floor = levels(out)
    print(f"sample : {out}  ({seconds:.1f} s, mono 48 kHz)")
    print(f"levels : speech {speech:.0f} dB, quietest moments {floor:.0f} dB "
          f"({speech - floor:.0f} dB apart)")
    if seconds < 5:
        print("  note : shorter than 5 s. A longer sample gives the model more to copy.")
    if seconds > 20:
        print("  note : longer than 20 s. Recipe 5 uses only the first 15 s; cut a shorter part.")
    if speech - floor < 30:
        print("  note : the pauses are less than 30 dB quieter than the speech. Room noise, "
              "music or a second voice end up in the clone; record somewhere quieter.")

    text_file = out.with_suffix(".txt")
    if a.text:
        text_file.write_text(a.text.strip() + "\n", encoding="utf-8")
        print(f"words  : {text_file}")
    elif voice_env.has("faster_whisper"):
        from faster_whisper import WhisperModel
        model = WhisperModel("small", device="cpu", compute_type="int8")
        segments, info = model.transcribe(voice_env.audio_16k(out, ffmpeg_exe(settings)),
                                          language=a.language, beam_size=5)
        draft = " ".join(s.text.strip() for s in segments).strip()
        text_file.write_text(draft + "\n", encoding="utf-8")
        print(f"words  : {text_file}  (DRAFT, language {info.language}: read it and correct it)")
        print(f"         {draft}")
    else:
        print(f"words  : not written. Type the exact words of the sample into {text_file}")


if __name__ == "__main__":
    main()
