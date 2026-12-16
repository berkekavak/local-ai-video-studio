# Example 7: head swap in a video

The head of the person in a clip is replaced with the character of a
reference picture. Clothing, hands, the bowl, the room, the motion and the
original audio stay.

```
# check what will be replaced (under a minute)
python recipes/character_swap.py --video examples/07-character-swap/source.mp4 --ref examples/assets/silver_hair_woman.png --out output/mask.mp4 --subject head --expand 128 --mask-only

# the swap
python recipes/character_swap.py --video examples/07-character-swap/source.mp4 --ref examples/assets/silver_hair_woman.png --out output/swapped.mp4 --subject head --expand 128 --prompt-file examples/07-character-swap/prompt.txt --seed 7
```

<img src="local-ai-video-character-swap-example.gif" width="420" alt="Local AI head swap example: source clip on the left, the same clip with a different AI-generated character's head on the right">

Left: [`source.mp4`](source.mp4). Right: [`swapped.mp4`](swapped.mp4) (with sound).

Both characters are fictional and AI-generated. The source clip itself was
made with recipe 5 without a voice sample:

```
python recipes/voice_reference.py --image examples/assets/potter.png --prompt-file examples/07-character-swap/source_prompt.txt --out output/source.mp4 --seed 7
```

Model: SAM 3.1 for the mask, MiniMax H3 reference model with the Character
Swap LoRA and the 8-step turbo LoRA, 480p (512x960), 124 frames (5.2 s).

Notes:
- **Head mode only changes what is inside the mask.** The source character has
  long hair and the new one short hair. With the default mask (`--expand 64`)
  the long curls below the mask stayed in the picture. A wider mask and a
  prompt that says the hair is short everywhere fixed it.
- `--subject person` replaces the whole person; the reference character's
  clothing then comes along.
- Use this only with your own likeness or with people who agreed to it.
