"""Local Spanish narration. Keep pauses between sentences and avoid moving the picture."""

import json
import subprocess as sp
import wave
from pathlib import Path

from recursos import worker

RATE = 24000


def sentences(cues):
    result = []
    for a, b, words in cues:
        text = " ".join(w.strip() for _, w in words).strip()
        if not text:
            continue
        if (
            result
            and a - result[-1][1] < 520
            and b - result[-1][0] < 14000
            and len(result[-1][2]) + len(text) < 280
            and not result[-1][2].endswith((".", "!", "?", "…"))
        ):
            result[-1][1] = b
            result[-1][2] += " " + text
        else:
            result.append([a, b, text])
    return result


def dub_track(ff, tmp, cues, settings, length, progress):
    tmp = Path(tmp)
    voice, speed = settings[:2]
    if voice not in ("ef_dora", "em_alex", "em_santa", "af_heart", "am_michael"):
        raise ValueError("Selecciona una voz local compatible.")
    phrases = sentences(cues)
    if not phrases:
        raise ValueError("No se encontró texto para doblar.")
    progress(
        "Sintetizando voz en inglés" if voice.startswith("a") else "Sintetizando voz en español"
    )
    (tmp / "doblaje.json").write_text(json.dumps([s for a, b, s in phrases]), encoding="utf8")
    r = sp.run(
        [
            worker("voz08"),
            "-s",
            "-X",
            "utf8",
            Path(__file__).with_name("locutor.py"),
            voice,
            str(speed),
        ],
        cwd=tmp,
        creationflags=sp.CREATE_NO_WINDOW,
        capture_output=True,
    )
    if r.returncode:
        raise ValueError(
            "No se pudo sintetizar la voz. " + r.stderr.decode(errors="replace")[-320:]
        )
    spans = json.loads((tmp / "frases.json").read_text())
    if len(spans) != len(phrases):
        raise ValueError("Comprueba las frases del doblaje.")
    (tmp / "voz.wav").replace(tmp / "natural.wav")
    finish = round(length * 1000)
    with (
        wave.open(str(tmp / "natural.wav"), "rb") as original,
        wave.open(str(tmp / "voz.wav"), "wb") as out,
    ):
        out.setparams((1, 2, RATE, 0, "NONE", "NONE"))

        def pad(n):
            while n > 0:
                step = min(n, RATE * 10)
                out.writeframesraw(bytes(step * 2))
                n -= step

        for i, ((a, b, text), (x, y, _)) in enumerate(zip(phrases, spans)):
            progress(f"Sincronizando voz · {i + 1}/{len(phrases)}")
            limit = phrases[i + 1][0] if i + 1 < len(phrases) else finish
            room = min(finish, limit) - a
            if room < 50:
                raise ValueError("Revisa la duración de la última frase del doblaje.")
            original.setpos(x * 24)
            raw = original.readframes((y - x) * 24)
            # Borrow a little trailing silence, then time-stretch without changing pitch.
            target = min(room, max(b - a, min(b - a + 280, y - x)))
            ratio = max(0.92, (y - x) / max(1, target - 18))
            if ratio > 1.42 and room > target:
                ratio = max(1.0, (y - x) / max(1, room - 18))
            if ratio > 1.55:
                raise ValueError(
                    f"La frase de {a / 1000:.2f} s es demasiado larga para doblarla con claridad. Acorta el texto en el editor o aumenta la velocidad en Voz y mezcla."
                )
            if abs(ratio - 1) > 0.025 or y - x > room:
                cmd = [
                    ff,
                    "-v",
                    "error",
                    "-f",
                    "s16le",
                    "-ar",
                    "24000",
                    "-ac",
                    "1",
                    "-i",
                    "pipe:0",
                    "-af",
                    f"atempo={ratio:.6f}",
                    "-f",
                    "s16le",
                    "pipe:1",
                ]
                raw = sp.run(
                    cmd,
                    input=raw,
                    capture_output=True,
                    creationflags=sp.CREATE_NO_WINDOW,
                    check=True,
                ).stdout
            if len(raw) > room * 48 + 48 * 35:
                raise ValueError(f"Falta espacio para la voz en {a / 1000:.2f} s. Acorta la frase.")
            pad(a * 24 - out.tell())
            out.writeframesraw(raw[: room * 48])
        pad(finish * 24 - out.tell())
