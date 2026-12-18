# Example 8: clone a voice and say a new line

A 5 second voice sample and one sentence of text become a new recording in
that voice. No training, no ComfyUI: the recipe runs VoxCPM2 in its own
Python environment (see "Voice clone setup" in the main README).

```
python recipes/voice_clone.py --voice examples/05-voice-reference/voice_sample.wav --voice-text "Welcome to my studio. Everything here is made by hand." --text "The kiln opens at noon. Bring your own apron." --language en --out output/line.wav
```

| Input | Output |
|---|---|
| [`voice_sample.wav`](../05-voice-reference/voice_sample.wav) (5.2 s) and the words spoken in it | [`line.wav`](line.wav) (3.5 s, mono 48 kHz) |

The sample is the voice of the fictional potter from examples 5 to 7, a voice
the video model invented. No real person's voice is in this repo.

What the recipe printed:

```
  take 1: 3.36 s -> output\line_take1.wav
  take 2: 3.52 s -> output\line_take2.wav
  take 3: 3.68 s -> output\line_take3.wav
  take 4: 3.84 s -> output\line_take4.wav
  [measure] voice_clone: 43 s, peak VRAM 8606 MiB, peak RAM 15.8 GB
  ok    line_take2.wav  weakest word 0.80  | The kiln opens at noon. Bring your own apron.
  ok    line_take1.wav  weakest word 0.78  | The kiln opens at noon. Bring your own apron.
  ok    line_take3.wav  weakest word 0.74  | The kiln opens at noon. Bring your own apron.
  ok    line_take4.wav  weakest word 0.71  | The kiln opens at noon. Bring your own apron.
DONE -> output\line.wav  (copy of line_take2.wav)
```

It makes four takes with seeds 1 to 4, transcribes each one and copies the
best take that matches the text word for word to `--out`. The same command
gave the same file on a second run.

## Put the line into a video

Recipe 5 takes the wav as `--line-audio`: the clip carries exactly this audio
and the character lip-syncs to it.

```
python recipes/voice_reference.py --image examples/05-voice-reference/first_frame.png --line-audio output/line.wav --prompt-file my_prompt.txt --out output/potter-kiln.mp4 --frames 90 --seed 7
```

with the line written out in the prompt, for example: *Continuing exactly
from <Picture 1>, which is the first frame: the potter looks into the camera
and says in English: "The kiln opens at noon. Bring your own apron." Natural
lip-sync. After the line she stays silent, mouth closed, and smiles. Static
locked camera, no cuts.*

We ran this as a test at 512x928 (5.4 minutes). The audio track of the clip
was transcribed as the same sentence, its loudness curve matched the wav with
no offset, and the mouth closed when the line ended. The test clip is not in
the repo. `--frames 90` is the line (3.5 s) plus a quarter second: keep the
clip about as long as the line.

## Clone your own voice

1. **Record 10 to 15 seconds** with the microphone of your phone in a quiet
   room, as a normal recording. Read a few different kinds of sentences: a
   plain statement, a question and an exclamation. For example: *"It is a
   quiet morning and I am making coffee. Did you really build this
   yourself? I can't believe it! Later I will walk along the shore for a
   while."*
2. **Cut the sample and write down its words:**
   ```
   python tools/prepare_voice.py --in recording.m4a --start 2 --end 14 --language en --out voices/me.wav
   ```
   This writes `voices/me.wav` and a draft of the words in `voices/me.txt`.
   **Open the text file and correct it** until it holds exactly what you
   said. In our test with a 12 second Turkish recording the draft had two of
   22 words wrong.
3. **Say something new:**
   ```
   python recipes/voice_clone.py --voice voices/me.wav --text "We leave early tomorrow morning, don't forget the thermos." --language en --takes 6 --out output/my_line.wav
   ```
   The recipe finds `voices/me.txt` by itself. Listen to the takes
   (`my_line_take1.wav` ...): they differ in rhythm and melody.
4. **Use it in a video** with `voice_reference.py --line-audio`, as above.

Tested with a real voice (the author's own, with a phone recording made for
this purpose): 12 takes of two new Turkish sentences all matched the text.
A speaker-similarity model (Resemblyzer) scored the takes of a 4 second
sentence 0.86 to 0.92 against the real recording and the takes of a 2 second
question 0.77 to 0.81; two parts of the real recording score 0.94 against
each other and a different voice 0.57. That recording is not in the repo.

If you can read the line yourself, record it and pass the recording straight
to `--line-audio`. Your own reading has your real intonation; the clone is
for lines you cannot record.

Notes:
- Only clone a voice that is yours or that you have permission to use. The
  VoxCPM2 model card forbids impersonation, fraud and disinformation.
- More in `docs/LESSONS.md`, section 9.
