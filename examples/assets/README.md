# Shared example characters

Both people are fictional and AI-generated with FLUX.2 Klein 4B
(`recipes/text_to_keyframe.py`, `recipes/character_reference.py`). They do
not show real persons.

| File | Used in | Seed | Size |
|---|---|---|---|
| `potter.png` | examples 5 and 7 | 12 | 736x1312 |
| `potter_plain.png` | example 6 (character reference on a plain background) | 1 | 736x1312 |
| `silver_hair_woman.png` | example 7 (swap reference) | 21 | 1024x1024 |

**potter.png**

> Photorealistic photograph of a woman in her mid-thirties standing in her pottery studio. She has shoulder-length dark curly hair, warm brown eyes, light brown skin with natural texture and a few freckles, and wears a clay-stained denim apron over a mustard yellow sweater. She looks straight into the camera with a friendly expression, her mouth slightly open as if she is about to speak. Behind her are wooden shelves with unglazed ceramic bowls and cups, softly out of focus. Soft daylight from a window on the left, 50mm lens, shallow depth of field, natural colors. Vertical medium close-up from the waist up, her face in the upper third of the frame. No text, no logos.

**silver_hair_woman.png**

> Photorealistic studio portrait photograph of a woman in her early sixties with short silver-grey hair in a neat pixie cut, round tortoiseshell glasses, blue-grey eyes, fair skin with natural wrinkles and texture, a calm friendly expression with her mouth closed. She wears a plain dark navy crew-neck top. Head and shoulders, facing the camera, even soft light. Plain flat mid-grey background. No text, no logos.

**potter_plain.png** (made from `potter.png` with `recipes/character_reference.py --ref examples/assets/potter.png`)

> The same woman from the reference image: same face, same shoulder-length dark curly hair, same clay-stained denim apron over a mustard yellow sweater. Photorealistic studio photograph from the waist up, facing the camera, calm friendly expression with her mouth closed, even soft light. Plain flat mid-grey background, nothing else in the picture. No text.
