"""Worker for the project's isolated Kokoro environment."""

import json
import re
import sys
import wave
from pathlib import Path

import numpy as np
from kokoro_onnx import Kokoro

from recursos import WORK

folder = WORK / "kokoro"
voice, speed = sys.argv[1:]
engine = Kokoro(str(folder / "kokoro-v1.0.onnx"), str(folder / "voices-v1.0.bin"))
if Path("doblaje.json").exists():
    chunks = json.loads(Path("doblaje.json").read_text(encoding="utf8"))
else:
    text = Path("guion.txt").read_text(encoding="utf8")
    chunks = [s.strip() for s in re.split(r"(?<=[.?!…])\s+|\n+", text) if s.strip()]
rate = 24000
samples = [np.zeros(round(0.26 * rate), np.float32)]
intervals = []
for sentence in chunks:
    if len(sentence) > 310:
        raise ValueError("Divide las oraciones largas con puntos o saltos de línea.")
    audio, sr = engine.create(
        sentence, voice=voice, speed=float(speed), lang="en-us" if voice.startswith("a") else "es"
    )
    indices = np.flatnonzero(abs(audio) > 0.008)
    if not indices.size:
        raise ValueError("No se pudo sintetizar la frase.")
    audio = audio[max(0, indices[0] - 1200) : indices[-1] + 2100]
    start = sum(map(len, samples))
    intervals.append([round(start / 24), round((start + len(audio)) / 24), sentence])
    samples.extend(
        [audio, np.zeros(int(rate * (0.34 if sentence.endswith("?") else 0.26)), np.float32)]
    )
result = np.concatenate(samples)
result *= 0.86 / max(0.01, float(abs(result).max()))
with wave.open("voz.wav", "wb") as wav:
    wav.setparams((1, 2, rate, 0, "NONE", "NONE"))
    wav.writeframes((result * 32767).astype("<i2").tobytes())
Path("frases.json").write_text(json.dumps(intervals), encoding="utf8")
