# Lessons: what months of local AI video taught

Everything here was learned by rendering, failing and rendering again on one
machine: an RTX 5060 Ti with 16 GB VRAM, 32 GB RAM, Windows 11, ComfyUI 0.44,
MiniMax H3 (GGUF) and FLUX.2 Klein 4B. Each rule names the failure that
produced it. Numbers are measurements from that machine unless marked as an
estimate.

Contents: [Memory](#1-memory-is-the-real-limit) ·
[Model files](#2-which-model-files-and-why) ·
[Length and speed](#3-clip-length-and-render-time) ·
[Speech](#4-prompting-for-speech) ·
[Picture](#5-prompting-for-the-picture) ·
[Keyframes](#6-keyframes) ·
[Multi-shot](#7-chaining-shots) ·
[Voice and references](#8-reference-mode-voices-faces-locations) ·
[Voice clone](#9-voice-clone) ·
[Character swap](#10-character-swap) ·
[Blockout](#11-blockout-to-scene) ·
[Finishing](#12-finishing-and-upscaling) ·
[Operations](#13-running-long-renders) ·
[Checklist](#14-checklist-before-you-call-a-shot-done)

---

## 1. Memory is the real limit

**System RAM, not VRAM, decides whether H3 runs well on a 16 GB card.** The
image-to-video model file is 28 GB. It cannot sit in 16 GB of VRAM, so
ComfyUI keeps most of it in RAM and streams layers to the GPU on every
sampling step. With the model loaded the ComfyUI process holds about 21 GB of
RAM and free memory drops to almost zero on a 32 GB machine.

- **32 GB RAM is the floor.** The Q8 file (36 GB) does not fit; it spills to
  the page file and each step takes minutes.
- **Free the memory when you change model family.** The image model, the H3
  image-to-video model and the H3 reference model are three separate sets of
  weights. ComfyUI keeps the last one cached. Loading the next on top of it
  once left 60 MB of free RAM and the render crawled. The recipes call
  `POST /free` when the family changes (`ComfyClient.use_family`). If the
  server still feels slow after many jobs, restart it.
- **One GPU job at a time.** An AI upscale started during a render slowed
  both about 3x (a 12 minute render took 31). The same goes for a second
  render, a local speech model or a game.
- **Close heavy programs.** A game or another large application running next
  to a render makes it 2 to 3 times slower, and ComfyUI does not recover
  until it is restarted.
- **A small test render is not proportionally faster.** Step time follows the
  amount of video (73 s per step for 124 frames at 704x1280, 14 s per step
  for 56 frames at 512x896), but loading the model is a fixed cost and the
  first steps crawl while memory settles. That 2.3 second test at 512x896
  still took 15.5 minutes; the full 5.2 second shot at 704x1280 took 33.
  All numbers are in `docs/MEASUREMENTS.md`.
- The first run after a start is slower: 40+ GB of model files are read from
  disk. Keep them on an SSD.

## 2. Which model files, and why

| File | Why this one |
|---|---|
| `minimax_h3_fl2va-Q6_K.gguf` (28 GB) | Largest image-to-video quantization that stays inside 32 GB RAM. Q8 (36 GB) does not. Avoid files labelled "pruned": quality drops visibly. |
| `minimax_h3_ref2va-Q5_K_M.gguf` (24 GB) | Reference model for voice, blockout and swap. Leaves room for the LoRAs and SAM. |
| `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` (16 GB) | H3's text encoder. It is specific to H3; the encoder of another video model does not work. |
| turbo LoRA, 8 steps | Reference mode in 8 steps instead of 25: about 3x faster with no visible loss in our tests. |
| `flux-2-klein-4b-fp8.safetensors` (4 GB) | Distilled image model: 4 steps, CFG 1, no negative prompt. A keyframe takes seconds. |

File names live in `config/settings.json` under `models`. If you download a
different quantization, change the name there, not in the workflows.

## 3. Clip length and render time

- H3 works at 24 fps on a grid of **17k+5 frames**: 107 (4.5 s), 124 (5.2 s),
  141, 158, ... 362 (15.1 s). Other counts are rounded up. The trained range
  is about 124 to 362 frames.
- Image-to-video at 704x1280, 25 steps, takes roughly 70 to 75 seconds per
  step once the model is loaded: about half an hour for a 4 to 5 second shot
  and about 80 minutes for 9.4 seconds. Step time grew to 100 to 130 seconds
  for a 6 second shot when more of the model had to stay in RAM.
- Reference mode with the 8-step turbo LoRA: about 11 minutes for 124 frames
  at 736x1344, about 6 minutes at 512x928.
- **Short shots, joined, beat one long shot.** Three 4.5 second shots cost
  about the same as one 13 second shot, each one can be redone alone, and
  each carries exactly one line of dialogue (see below).

## 4. Prompting for speech

H3 writes the soundtrack from the prompt: voice, lip-sync, ambience. These
rules decide whether the line comes out clean.

- **One line per shot, one speaker per shot.** With two or more lines, or
  with silence left between sentences, the model fills the gap with
  convincing-sounding gibberish in an invented language. After the line, ask
  only for action or laughter: *"After the line she stays silent, mouth
  closed."*
- **No pauses inside the line.** An ellipsis (`...`) is a gap, and gaps get
  filled with invented words. Write one uninterrupted sentence.
- **Say who never speaks.** For every other character in frame: *"X NEVER
  speaks: mouth closed"*. Otherwise both mouths move.
- **The keyframe picks the first speaker.** The character whose mouth is open
  in the first frame starts talking, whatever the prompt says about order.
  Draw the speaker with an open mouth and everyone else with a closed one.
- **Describe the voice, and state the language.** *"in a calm, low, slightly
  husky voice"*, and a separate sentence such as *"LANGUAGE RULE: every spoken
  word is English."* Speech and lip-sync were good in German, Turkish and
  English.
- **Keep nationality words out of the picture description.** Country or
  nationality adjectives pull the look of the scene and the accent in
  directions you did not ask for. Put the language in its own rule sentence.
- **Do not describe the reaction of someone who is off screen.** In a
  single-character shot, writing what the listener does makes the model pan
  the camera and invent that person. Add *"camera LOCKED, no panning"*.
- **Describe the sound.** *"Sound: quiet room tone, a clock ticking, no
  music."* Without it you may get music you cannot remove.
- H3's audio comes out about 4 dB louder than typical film dialogue. Level it
  when you cut generated shots against other footage (`tools/finish.py`
  normalises to -14 LUFS).

## 5. Prompting for the picture

- **What you mention tends to appear.** A prompt that said nothing should be
  floating in the air produced dark blobs in the air. *"The cup is empty,
  only coffee grounds at the bottom"* produced a cup full of grounds. Describe
  the shot you want and leave out what is not in it; write a separate prompt
  for each shot instead of reusing one with small edits.
- **Continue the motion that is already in the first frame.** If the first
  frame shows something falling, let it finish falling. Asking for the
  opposite gives a glitch.
- **Avoid pointing gestures.** Characters point at the wrong thing. Put the
  object right in front of the character in the keyframe and write the
  direction in words: *"looks down at the bowl in front of her"*. Add *"never
  point at each other, never reach across"* for two characters.
- **Lock the camera in words.** *"Static locked camera, same framing the
  whole time, no cuts, no zoom, no pan."* Even so, some seeds cut to another
  framing in the middle of a shot. When that happens add an explicit ban on
  transitions and try two or three seeds; do not fight one seed with more
  words.
- **Keep the identity in words too.** *"Keep her face and hair identical to
  the first frame in every frame."*
- **Faces need pixels.** At 704x1280 a face about 220 px wide holds its
  identity for the whole shot. In a wide shot where the face is about 70 px
  it drifts. Frame closer, or use reference mode with real reference
  pictures (section 8).
- A scene that transforms around a fixed subject works well with only a first
  frame and no target: *"the room turns to dust and becomes a desert; she
  stays still"*.

## 6. Keyframes

The keyframe is where you get control cheaply: an image takes seconds, a
video half an hour.

- **All keyframes of a chained video must share one framing.** When a shot is
  steered to a last frame with a different camera position, the picture jumps
  hard in the middle of the shot.
- **Edit, do not regenerate.** To get the next keyframe, give the previous
  one as reference and ask for one change: *"Keep the image identical: same
  camera, framing, background, lighting, positions. Change only this: ..."*.
- **Check every keyframe before rendering:**
  - identity details (eye colour, markings, accessories) match the character
  - everyone is on the correct side of the frame
  - same background as the other keyframes
  - number of limbs; number of objects matches the spoken line
  - the first speaker's mouth is open, all others closed
- If one detail drifts, fix exactly that: *"Change only this: his eyes are
  dark brown."*
- **Ask for no text** (*"No text, no writing"*) unless you need it. Small
  writing on clothes or signs comes out garbled and shimmers in motion.
- **The image model draws generic faces from several references.** Asking it
  to place a specific person into a new scene from multiple reference photos
  gave a face that did not look like them, worse in profile. For a real
  identity in a new place, use reference mode in the video model (section 8).
- A character reference works best in the pose you need, on a flat grey
  background. Coloured or white backgrounds leave a halo around the character
  when it is later composited by the swap recipe.

## 7. Chaining shots

How `recipes/multi_shot.py` makes several renders play as one take:

1. Shot N+1 starts on the **last frame of shot N**. The picture at the cut is
   identical on both sides.
2. Optionally shot N is steered to a target keyframe (`last_image`), so the
   story lands where the next shot needs it.
3. At the join, the first frame of the following shot is dropped (it is a
   copy), and a **three-frame crossfade** (0.125 s) hides the one-frame jump
   the video VAE leaves at a boundary.
4. A shot steered to a last frame often arrives early and freezes. The
   **frozen tail is trimmed**, but never into speech (the end of the last
   speech segment plus 0.3 s is kept).

Notes:
- Each shot is rendered from a decoded frame, so quality drifts slowly over
  many shots. Four shots are fine. For longer pieces, start a new chain from
  a fresh keyframe at a real cut.
- For a hard cut (new angle, new location), render the shots separately and
  join them with `assemble.concat`.
- A new shot can also continue someone else's edit: take the last frame of
  any clip you own as the first frame and write what happens next. Drop that
  first frame at the join.

## 8. Reference mode: voices, faces, locations

`recipes/voice_reference.py` uses H3's reference model. Pictures become
`<Picture 1>`, `<Picture 2>` ...; a voice sample becomes `<Audio 1>`.

**Voice**
- A voice sample steers the voice without any training. Proof test: with a
  female reference voice (median pitch 207 Hz) the generated line came out at
  211 Hz; the same shot without a reference had 107 Hz. The words were
  transcribed correctly.
- It carries the **timbre roughly**. It is good for keeping one voice across
  shots or giving a character your voice. It is not a convincing imitation of
  a voice the audience knows well.
- Use 10 to 15 seconds of clean speech. The recipe takes the first 15 seconds
  and converts to mono 48 kHz.
- **A real recording of the line beats any clone.** Read the line yourself and
  pass it with `--line-audio`: the clip carries exactly that audio and the
  mouth follows it, within about two frames of the start of the sound.
- A line cut out of noisy material sounds pasted in. Use a clean recording,
  and when you edit, lay a quiet bed of room tone under generated shots so
  there is no digital silence between words.
- Write the prompt as *"says, speaking with exactly the voice of <Audio 1>:
  \"...\""* and keep the one-line rule from section 4.
- **Fit the clip length to the line.** A 5.2 second clip whose line ended at
  about 4 seconds finished with three extra words, *"made by hands"*: the
  last words spoken in the voice sample. In reference mode the gap after the
  line is filled from the sample. The same shot at 4.5 seconds (107 frames)
  carried exactly the line. Leave no more than about half a second after the
  last word.

**Faces**
- More pictures of the same person from other angles (`--extra-ref`) help
  when the head turns in the shot.
- Identity holds when the face is at least about 16% of the frame width.

**New location, real identity (`--ref-only`)**
- Shots that start from an existing frame stay close-ups. For a new framing
  in a new place: generate an **empty location plate** with the image model
  (*"no people"*), pass it as `<Picture 1>`, pass the person's pictures as
  `<Picture 2>` and up, and use `--ref-only` so the plate is a reference and
  not the first frame. Prompt: *"The location is exactly the empty room of
  <Picture 1>. Sitting behind the table is the man from <Picture 2>, exactly
  his face."*
- **The scene reference must not contain a face.** If it does, the model
  copies that face and ignores the identity pictures next to it.
- The plate sets the framing. For a closer shot, crop the plate and scale it
  back up.
- With no anchored first frame, **check the start of every clip**: one take
  began with black bars and a vignette, another showed a reference picture
  itself for the first 14 frames. *"The picture fills the whole frame edge to
  edge, no black bars, no vignette"* fixed the bars; trim the head of the
  clip for the rest.
- A render size that is not exactly 9:16 (736x1344 is not) needs a first
  frame cropped to that ratio. A stretched frame makes faces 2 to 3% narrower.

## 9. Voice clone

`recipes/voice_clone.py` speaks a new line in the voice of a sample. It uses
VoxCPM2, a text-to-speech model that runs in its own Python environment and
not in ComfyUI. The result is a wav file; `voice_reference.py --line-audio`
makes a character lip-sync to it.

**Three ways to give a character a voice, best first**
- **Record the line yourself** and pass it as `--line-audio` (section 8). The
  intonation is real.
- **Clone the voice** (this recipe) for lines the person cannot record. It
  follows a voice more closely than the video model's own voice reference.
  Measured with a real voice, a 12 second phone recording, and a
  speaker-similarity model (Resemblyzer): two parts of the real recording
  score 0.94 against each other, a different voice 0.57, the cloned takes of
  a 4 second sentence 0.86 to 0.92 and of a 2 second question 0.77 to 0.81.
  The score is a rough guide. Choose by ear.
- **`voice_reference.py --voice`** copies the timbre roughly while it
  generates picture and speech in one step. It is enough to keep one voice
  across shots.

**The sample**
- 8 to 15 seconds, one speaker. What worked: the phone's own microphone in a
  quiet room, saved as a normal recording. We did not use headset microphones
  or voice messages from chat apps, which compress the sound.
- Put different kinds of sentences into it: a statement, a question, an
  exclamation.
- No music or noise under the voice. `tools/prepare_voice.py` prints how far
  the pauses are below the speech; in our samples they were 55 and 57 dB
  apart.
- **The transcript has to be exact.** The model continues the sample from its
  words. The speech recognition draft of a 12 second Turkish sample had two
  of 22 words wrong, so `prepare_voice.py` marks it as a draft: read it and
  correct it.

**Takes**
- Make several takes and listen. The same sentence came out between 3.0 and
  4.3 seconds long across six seeds: rhythm and melody change with the seed.
- In our tests all 16 takes of three lines (English and Turkish) said the
  right words. Hard words fail more often: in an earlier project a line with
  an easily confused word was right in only about a third of the takes.
- Clones tend to flatten the melody of a question or the stress of a
  punchline. Listen to the end of questions; make more takes if it is flat.
- The built-in check transcribes each take and compares the words. It catches
  a wrong word. It does not hear a flat melody or a wrong stress, and it can
  mishear a name and mark a good take as wrong.
- Write numbers as words, so that the check compares like with like.

**From the line to the video**
- With `--line-audio` the clip carries the wav itself. In our test the audio
  track of the clip was transcribed as the same sentence and its loudness
  curve matched the wav with no offset.
- Make the clip about as long as the line: a 3.5 second line in a 90 frame
  clip (3.75 seconds). Write the line in the prompt as well, in quotes.
- The voice model used about 6 GB of VRAM (8.4 GB in use on the card, 2.5 GB
  of it by the desktop). **Do not run it while a render is running**, and if
  ComfyUI still holds a model, free it first (`POST /free`) or close it.
- The first run downloads the model, 7.2 GB on disk.

## 10. Character swap

`recipes/character_swap.py`: SAM 3.1 selects and tracks, H3 redraws.

- **Person or head.** With `--subject person` the reference character's
  clothing comes along. With `--subject head` only the head is masked;
  clothing, hands and body stay pixel-for-pixel from the source. Head mode is
  what you want most of the time.
- **Name what must stay.** Glasses, a hat, a headset: write them into the
  prompt or they disappear with the old head.
- **Use `--window 39` when the look changes a lot** (a real person into a 2D
  cartoon). With the default 124-frame window the model dropped the cartoon
  after about two seconds and drew the original person again, because each
  window inherits 18 frames of history from the last. With 39-frame windows a
  15 second clip held from start to end.
- **Test with at least 5 seconds.** One-second tests do not show that
  failure.
- **Check the mask first** (`--mask-only`, 1 to 2 minutes). With two people
  close together use a precise subject (*"man's face"*) and `--expand 32` so
  the mask does not spill onto the neighbour.
- **Source clips**: 24 fps H.264, one continuous shot (find cuts with
  ffmpeg's `select='gt(scene,0.3)'` and split there), the person large in
  frame. Vertical 9:16 works best. Convert HDR phone footage to SDR bt709
  first.
- **Shots from behind need their own prompt** that describes the hair from
  the back. If the person turns during the shot, describe the hair from
  every side.
- **Head mode cannot shorten hair.** Only the masked area is redrawn. When
  the source person has longer hair than the reference character, the hair
  below the mask stays in the picture under the new head. Widen the mask
  (`--expand 128`) and say in the prompt that the hair is short on every
  side; check with `--mask-only` that the mask covers the old hair.
- A still image turned into a short clip cannot be repaired by a head swap:
  the model returns the source almost unchanged. Fix stills with the image
  model.
- The output is a cover-crop of the source on a 32 px grid (720x1280 comes
  back as 736x1344). To line it up with the original, scale the original
  with `scale=-2:1344,crop=736:1344`; to return to 9:16, `crop=736:1308`.
- Speed: a 5.7 s vertical clip at 480p took 19 minutes; 7.6 s at 768p took
  49 minutes; 15 s at 768p about 125 minutes. Long clips need a long client
  timeout (the recipe sets 8 hours).

## 11. Blockout to scene

A capsule mannequin on a flat background is enough to direct a shot.
Three modes were tested on a 3 second clip at 480p (about 11 minutes each):

| Mode | Result |
|---|---|
| Whole frame, swap LoRA off (default) | Mannequin and flat background became a real person in a real place. Pose, gesture and head turn follow the blockout; the mouth follows the blockout's audio. This is the most literal mode. |
| Whole frame, swap LoRA on (`--lora 1`) | Same, with a freer interpretation of the background. |
| Masked (`--keep-background`) | SAM finds the mannequin as "person"; only the figure changes. Use it with a real background plate in the blockout. |

Put the line you want spoken under the blockout as audio (a scratch
recording is fine). Say in the prompt that the source is *"only the layout
and motion guide"* and that *"nothing looks like 3D, CGI or a mannequin"*.

- **Use a character reference with a plain background.** With a reference
  picture that showed the character in her workshop, the generated hallway
  turned into that workshop in the last second of the clip. The model takes
  the location from the reference picture when it gets the chance. A
  waist-up picture on flat grey leaves it only the prompt to build the place
  from.
- **Keep a short blockout in one window.** That jump happened at the start of
  a new 39-frame window. The clean render used the plain reference and a
  single window for the whole 3 seconds; the two changes were made together,
  so we cannot say which one mattered more. The recipe's default window is
  124 frames.
- **Describe the location in the prompt**, as you would for a keyframe. A
  flat blockout background says nothing about the place; with a short prompt
  it stayed a flat coloured wall.

## 12. Finishing and upscaling

- **Order matters:** AI upscale on the 24 fps frames, then motion
  interpolation, then the final scale. Interpolating first multiplies the
  frames the upscaler has to process by 2.5.
- **60 fps or 24 fps.** Motion interpolation to 60 fps suits animation and
  talking heads. For a film look stay at 24 fps and skip it.
- **Crop, never stretch,** to the delivery aspect.
- **Cap the bitrate.** Film grain plus a low CRF produced 70 Mbit/s files
  (130 MB for 15 seconds). `-maxrate 14M` gives 26 MB with no visible loss.
- **State the colour space.** Converting through RGB with swscale defaults
  (bt601) shifts colours. The upscaler sets bt709 in both directions.
- **Upscalers, measured** (edge sharpness against a plain lanczos upscale):
  on soft source footage `span` +14%, `esrgan` +34%, `esrgan` at 75% blend
  +22%. H3 output is already sharp: +1%, +10%, +5%. Speed: `span` 10 to 14
  frames/s, `esrgan` 1.4 to 2.2 frames/s.
- **Pure ESRGAN makes skin waxy.** Blend it at 0.75 with the plain upscale
  and add light grain. For cartoon and 3D content pure `esrgan` or `span` is
  fine.
- These upscalers sharpen edges, eyes and hair. They do not invent texture
  that is not in the source. A diffusion upscaler (SeedVR2 was tested) does,
  at about 5.5 s per frame, but it also removes grain and hardens contrast;
  in a side-by-side the blended ESRGAN version was preferred.
- For messaging apps a small copy is enough: H.264 high profile, 30 fps,
  CRF 23, faststart.

## 13. Running long renders

- **Run ComfyUI as its own process**, not as a child of your script or
  terminal session. A render then survives when the script that queued it is
  interrupted.
- **Progress**: `GET /internal/logs` shows the sampler's step counter.
  **Cancel**: `POST /interrupt`.
- **Nobody tells you when it is done.** Redirect the recipe's output to a log
  and look for `DONE`.
- Make long jobs **resumable**: one file per shot or chunk, skip what exists.
  `multi_shot.py` does this. A crash at shot 3 should not cost shots 1 and 2.
- Background watchers on the same machine get killed first when memory runs
  out. Prefer a simple loop that checks for the output file.
- Every recipe keeps the exact graph it sent in
  `output/work/<name>_workflow.json`. When a result surprises you, look
  there first.
- **ComfyUI writes that graph into the files it saves**, including your
  prompt and the names of your input files, as metadata of every PNG and
  MP4. Strip it before you publish a raw output:
  `ffmpeg -i in.mp4 -map_metadata -1 -c copy out.mp4`. Joined and finished
  videos (`multi_shot.py`, `tools/finish.py`) are written without it.
- **A render that starts very slowly is short of RAM**, not broken. With
  memory nearly full the first sampling steps took 55 to 70 seconds each and
  later steps 14 seconds. Check free memory before you cancel.

## 14. Checklist before you call a shot done

1. Contact sheet: one frame every half second in a strip. Look for a cut, a
   pan, an extra limb, a second mouth moving.
2. Transcribe the audio. Is it exactly the line, with nothing before or
   after?
3. First and last frame: do they match the neighbours in the edit?
4. Start of the clip in reference mode: no bars, no stray reference picture.
5. Loudness matches the other shots.
6. If it was a swap: the mask covered what you meant, for the whole clip.
