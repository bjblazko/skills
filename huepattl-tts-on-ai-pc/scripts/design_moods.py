"""Designs a voice's mood references with the VoiceDesign model, which follows stage directions (the fast clone model does
not; it copies the tone of its reference). Each mood is designed several times; the take that sounds most like the calm voice
and sits near its pitch wins, the others stay for choosing by ear. Too big for a 6 GB card: runs on the CPU, about 1.5 to 2
minutes per mood and language. Needs voices/lyra-<lang>.wav beside it; writes voices/lyra-<lang>-<mood>.wav and .txt.

    python design_moods.py <folder of the 1.7B VoiceDesign model>"""
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

here, TAKES, LYRA = Path(__file__).parent, 4, {"de": 166, "en": 157}  # Hertz
MOODS = {
    "whisper": ("She speaks very softly, almost whispering, close to the listener, slowly and full of mystery, as if sharing a secret with a child, with long pauses.",
                  "Pst ... ganz leise jetzt. Hörst du das? Da ist jemand ... gleich hinter der Tür.", "Shh ... very quiet now. Do you hear that? Somebody is there ... right behind the door."),
    "wonder": ("She is full of quiet wonder and gentle amazement, her melody rising and sinking, drawing out the important words, like a storyteller reading to children. Warm, never shrill.",
                "Oh! Sieh doch nur! So etwas Wunderbares ... das habe ich noch nie gesehen!", "Oh! Just look at that! Something so wonderful ... I have never seen it before!"),
    # Loud alarm came out as another, much brighter woman. Quiet and tense, she stays Lyra.
    "startled": ("She speaks in a low, hushed and tense voice, worried and a little breathless, urgent but quiet, close to the listener, like a storyteller reading to children at an exciting moment. Her voice stays deep.",
                    "Oh nein ... was ist das denn? Da stimmt etwas nicht. Bleib ganz nah bei mir, hörst du?", "Oh no ... what is that? Something is not right. Stay very close to me, do you hear?"),
    "sad": ("She is sad and hushed, speaking low and slowly, with a heavy heart and long pauses, like a storyteller for children at the saddest moment.",
                "Und dann war es still. Ganz still. Niemand wusste, ob das Licht je wiederkommt.", "And then it was quiet. So very quiet. Nobody knew whether the light would ever return."),
    "happy": ("She is delighted, warm and playful, with an audible smile and a lively melody, like a storyteller reading to children. Never shrill.",
             "Ja, tatsächlich! Es hat geklappt! Ist das nicht großartig? Schau, wie es sich dreht!", "Yes, it really worked! Is that not marvellous? Look how it is spinning!"),
}
# The voice's description without "calm" and "slowly", which would dampen every mood.
WHO = {"de": "A warm female narrator in her forties. Her voice is low-pitched, dark and velvety, with a rich chest resonance - not bright, not airy. A native German speaker from Germany: flawless standard High German pronunciation, no foreign accent at all. ",
       "en": "A warm female narrator in her forties. Her voice is low-pitched, dark and velvety, with a rich chest resonance - not bright, not airy. A native British English speaker: Received Pronunciation. "}
LANGUAGES = {"de": "German", "en": "English"}

torch.set_num_threads(8)
out = here / "voices"
out.mkdir(exist_ok=True)
judge = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-0.6B-Base", device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
voice = lambda audio, rate: torch.as_tensor(judge.model.extract_speaker_embedding(audio=librosa.resample(audio, orig_sr=rate, target_sr=24000), sr=24000)).float().flatten()
own = {code: voice(*(lambda a: (a[0].astype(np.float32), a[1]))(sf.read(here / "voices" / f"lyra-{code}.wav"))) for code in LANGUAGES}
model = Qwen3TTSModel.from_pretrained(sys.argv[1], device_map="cpu", dtype=torch.float32, attn_implementation="sdpa")
print("LOADED", flush=True)
for code, language in LANGUAGES.items():
    for mood, (how, german, english) in MOODS.items():
        target, text, takes = out / f"lyra-{code}-{mood}.wav", german if code == "de" else english, []
        if target.exists():
            continue
        for i in range(TAKES):
            torch.manual_seed(1977 + i), np.random.seed(1977 + i)
            wavs, rate = model.generate_voice_design(text=text, language=language, instruct=WHO[code] + how, max_new_tokens=220)
            audio = np.asarray(wavs[0], dtype=np.float32)
            pitch, voiced, _ = librosa.pyin(audio, fmin=90, fmax=520, sr=rate, frame_length=2048)
            high = float(np.nanmedian(pitch[voiced])) / LYRA[code] if voiced.any() else 1.0
            takes.append((float(torch.nn.functional.cosine_similarity(voice(audio, rate), own[code], dim=0)) - .25 * max(high - 1.2, 0) - .4 * max(1 - high, 0), audio, high))
            sf.write(out / f"lyra-{code}-{mood}-take{i}.wav", audio, rate)
        _, audio, _ = max(takes, key=lambda t: t[0])
        sf.write(target, audio, rate)
        target.with_suffix(".txt").write_text(text + "\n")
        print(mood, code, [(round(t[0], 3), round(t[2], 2)) for t in takes], round(len(audio) / rate, 1), flush=True)
print("DONE", flush=True)
