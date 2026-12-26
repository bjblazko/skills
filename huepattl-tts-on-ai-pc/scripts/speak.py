"""Speaks lines in a voice, each in its mood, with Qwen3-TTS (runs on the AI PC, see ../SKILL.md and ../references/moods.md).

    python speak.py lines.json out/ [--voices voices] [--voice lyra] [--takes 5] [--only id ...]

lines.json: [{"id": "intro", "lang": "de", "text": "...", "mood": "whisper"}]. Without "mood" a line is spoken
neutral: the calm documentary narrator, one take, always the same. Any other mood is spoken several times; the take
that moves most, still sounds like the voice, stays in its pitch range and keeps a natural pace wins.
out/<lang>/<id>.wav is the chosen take, out/all/<lang>/<id>-<n>.wav all of them, out/report.json the measurements."""
import argparse
import json
import random
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

MODEL, SEED = "Qwen/Qwen3-TTS-12Hz-0.6B-Base", 1977
LANGUAGES = {"de": "German", "en": "English"}
WILD = 4.0  # semitones of spread; above that the pitch tracker has usually tripped over hissing sounds
# Pitch range relative to the calm voice, letters per second, and how much melody counts.
MOODS = {
    "neutral": ((.8, 1.2), (7, 17), 0), "lively": ((.8, 1.18), (7, 16.5), 1), "whisper": ((.88, 1.3), (5, 14), .3), "sad": ((.86, 1.15), (5, 13), .3),
    "wonder": ((.8, 1.25), (6, 16), 1), "startled": ((.85, 1.35), (7, 18), 1), "happy": ((.85, 1.3), (7, 18), 1),
}


def device():
    if not torch.cuda.is_available():
        return ("mps", torch.bfloat16) if torch.backends.mps.is_available() else ("cpu", torch.float32)
    return "cuda", torch.float32 if torch.cuda.get_device_capability()[0] < 8 else torch.bfloat16  # Pascal has no bfloat16


def pitch_of(audio, rate):
    pitch, voiced, _ = librosa.pyin(audio, fmin=90, fmax=520, sr=rate, frame_length=2048)
    return pitch[voiced & ~np.isnan(pitch)]


class Voice:
    """One voice in one language: its calm reference, and the mood references with the calm voice's own colour."""

    def __init__(self, model, folder, name, lang):
        self.model, self.folder, self.name, self.lang, self.prompts = model, folder, name, lang, {}
        self.colour = self.prompt("neutral")[0].ref_spk_embedding
        audio, rate = librosa.load(self.file("neutral"), sr=24000)
        self.height = float(np.median(pitch_of(audio, rate)))

    def file(self, mood):
        return self.folder / f"{self.name}-{self.lang}{'' if mood == 'neutral' else '-' + mood}.wav"

    def prompt(self, mood):
        if mood not in self.prompts:
            file = self.file(mood)
            if mood not in MOODS or not file.exists():
                raise SystemExit(f"No mood '{mood}' for {self.name}-{self.lang}: {file} is missing")
            [item] = self.model.create_voice_clone_prompt(ref_audio=str(file), ref_text=file.with_suffix(".txt").read_text().strip())
            if mood != "neutral":
                item.ref_spk_embedding = self.colour
            self.prompts[mood] = [item]
        return self.prompts[mood]

    def take(self, text, mood, number):
        seed = SEED + number
        random.seed(seed), np.random.seed(seed), torch.manual_seed(seed)
        torch.cuda.empty_cache()
        # The cap (12.5 steps per second) keeps runaway takes short; decoding a long one overflows a 6 GB card.
        wavs, rate = self.model.generate_voice_clone(text=text, language=LANGUAGES[self.lang], voice_clone_prompt=self.prompt(mood), max_new_tokens=int(12.5 * (len(text) / 4 + 3)))
        return np.asarray(wavs[0], dtype=np.float32), rate

    def measure(self, audio, rate):
        pitch = pitch_of(audio, rate)
        steps = 12 * np.log2(pitch / np.median(pitch)) if len(pitch) > 8 else np.zeros(1)
        mine = torch.as_tensor(self.model.model.extract_speaker_embedding(audio=librosa.resample(audio, orig_sr=rate, target_sr=24000), sr=24000))
        return {"spread": float(np.percentile(steps, 90) - np.percentile(steps, 10)) / 2.56, "height": (float(np.median(pitch)) if len(pitch) else 0.0) / self.height,
                "like": float(torch.nn.functional.cosine_similarity(mine.float().flatten().cpu(), torch.as_tensor(self.colour).float().flatten().cpu(), dim=0)),
                "seconds": len(librosa.effects.trim(audio, top_db=35)[0]) / rate}


def score(take, text, mood):
    (low, high), (slow, fast), melody = MOODS[mood]
    pace, slow = len(text) / max(take["seconds"], .1), slow if len(text) > 25 else 3  # short exclamations may take their time
    faults = max(low - take["height"], take["height"] - high, 0) * 10 + max(slow - pace, pace - fast, 0) + max(take["spread"] - WILD, 0) + max(.94 - take["like"], 0) * 20
    return melody * min(take["spread"], WILD) - 4 * faults + 10 * take["like"]


def main():
    args = argparse.ArgumentParser()
    args.add_argument("lines", type=Path), args.add_argument("out", type=Path)
    args.add_argument("--voices", type=Path, default=Path(__file__).parent / "voices"), args.add_argument("--voice", default="lyra")
    args.add_argument("--takes", type=int, default=5), args.add_argument("--only", nargs="*", default=[])
    args = args.parse_args()
    where, precision = device()
    model = Qwen3TTSModel.from_pretrained(MODEL, device_map=where, dtype=precision, attn_implementation="sdpa")
    voices, report = {}, {}
    for line in json.loads(args.lines.read_text()):
        lang, mood, name = line["lang"], line.get("mood", "neutral"), line["id"]
        target = args.out / lang / f"{name}.wav"
        if (args.only and name not in args.only) or (not args.only and target.exists()):
            continue
        voice = voices.setdefault(lang, None) or Voice(model, args.voices, args.voice, lang)
        voices[lang], takes, every = voice, [], args.out / "all" / lang
        target.parent.mkdir(parents=True, exist_ok=True), every.mkdir(parents=True, exist_ok=True)
        for number in range(1 if mood == "neutral" else args.takes):
            audio, rate = voice.take(line["text"], mood, number)
            sf.write(every / f"{name}-{number}.wav", audio, rate)
            takes.append({**voice.measure(audio, rate), "take": number, "audio": audio})
        best = max(takes, key=lambda t: score(t, line["text"], mood))
        sf.write(target, best["audio"], rate)
        report[f"{lang}/{name}"] = {"mood": mood, **{k: round(v, 2) for k, v in best.items() if k != "audio"}}
        print(lang, name, report[f"{lang}/{name}"], flush=True)
    (args.out / "report.json").write_text(json.dumps(report, indent=1))
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
