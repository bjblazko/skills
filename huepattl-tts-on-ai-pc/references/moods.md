# Moods

Default is **neutral**: the calm documentary narrator, one take, reproducible. Use another mood only where the
owner or the script asks for one, line by line; a text in which every line is excited has no excitement left.

| Mood | For | Range measured against the calm voice |
|---|---|---|
| `neutral` | documentary, explanations, tours, meditation. **Default.** | 1.0 |
| `lively` | storytelling without a special feeling; about twice the melody of neutral | 0.8 - 1.18 |
| `whisper` | secrets, tension, "shh" | 0.88 - 1.3 |
| `wonder` | discoveries, awe | 0.8 - 1.25 |
| `startled` | worry, danger; hushed and tense, never shouted | 0.85 - 1.35 |
| `sad` | loss, silence; slow | 0.86 - 1.15 |
| `happy` | joy, success, a smile | 0.85 - 1.3 |

Set it per line: `{"id": "intro", "lang": "de", "mood": "whisper", "text": "Psst! Komm näher."}`

## How it works

1. The clone model (0.6B) takes no directions; it copies the tone of its reference recording.
2. So each mood has a reference per language (`voices/lyra-<lang>-<mood>.wav` + `.txt`), designed once with the
   1.7B VoiceDesign model, which does follow directions (`scripts/design_moods.py`).
3. `scripts/speak.py` combines the mood's reference with the **calm** voice's speaker embedding: feeling from one,
   voice from the other.
4. It speaks each line five times, measures melody, pitch, pace and likeness, and keeps the best. All takes stay in
   `out/all/`, so a better one can be picked by ear.

## What the owner's ears taught (Paula, 2026-12-26)

- First moods: "a bit too bright, a touch less emotion". They sat near 400 Hz, the calm voice at 166. Directions such as
  "her voice rising high", "higher than usual", "laughing" cause that. Ask for "low-pitched, dark and velvety, not bright,
  not airy", "gentle", "warm, never shrill".
- Loud alarm became another woman, far too bright. Too low (0.9 of the calm pitch) sounded like a man. **1.14 was right.**
- Likeness (cosine) alone does not catch this: the "man" scored 0.974. Check pitch as well, then let the owner listen.
- A spread above about 5 semitones is mostly a measuring error from hissing sounds, not melody.
- Drama comes from pauses too. Leave them out of the text and put silence between short lines.
- Final mix, a little warmer: `bass=g=1.5:f=180,treble=g=-2.5:f=4500` before `loudnorm`.

Before speaking everything, send the owner one short sample per new or changed mood.
