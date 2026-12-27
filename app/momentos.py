"""Análisis local. Las puntuaciones ordenan propuestas del mismo vídeo."""

import json
import math
import re
import subprocess as sp
import tempfile
import wave
from pathlib import Path

import numpy as np

from recursos import WORK, worker

FF = next(WORK.glob("libs/imageio_ffmpeg/binaries/*.exe"))
PY = worker("asr")
HIDDEN = sp.CREATE_NO_WINDOW
RATE = 4


def check(stop):
    if stop():
        raise InterruptedError("Análisis cancelado.")


def stream(args, size, stop, optional=False):
    with sp.Popen(
        [FF, "-v", "error", "-nostdin", *args, "-"],
        stdout=sp.PIPE,
        stderr=sp.DEVNULL,
        creationflags=HIDDEN,
    ) as proc:
        try:
            while True:
                check(stop)
                buf = proc.stdout.read(size)
                if not buf:
                    break
                yield buf
            if proc.wait() and not optional:
                raise ValueError("No se pudo leer el vídeo.")
        finally:
            if proc.poll() is None:
                proc.kill()


def visual(src, stop):
    prev = None
    result = []
    for data in stream(
        [
            "-i",
            src,
            "-an",
            "-vf",
            "fps=4:start_time=0:round=up,scale=96:54",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
        ],
        96 * 54 * 3,
        stop,
    ):
        frame = np.frombuffer(data, np.uint8).astype(np.float32)
        result.append(0 if prev is None else float(np.abs(frame - prev).mean()))
        prev = frame
    if not result:
        raise ValueError("No se encontraron imágenes para analizar.")
    return np.asarray(result)


def recognize(folder, buf, stop, language):
    with wave.open(str(folder / "audio.wav"), "wb") as w:
        w.setparams((1, 2, 16000, 0, "NONE", "NONE"))
        w.writeframes(buf)
    for device in ("cuda", "cpu"):
        with sp.Popen(
            [
                PY,
                "-s",
                "-X",
                "utf8",
                Path(__file__).with_name("subtitulos.py"),
                "audio.wav",
                device,
                language,
            ],
            cwd=folder,
            stderr=sp.PIPE,
            creationflags=HIDDEN,
        ) as proc:
            while True:
                try:
                    err = proc.communicate(timeout=0.3)[1]
                    break
                except sp.TimeoutExpired:
                    if stop():
                        proc.kill()
                        proc.wait()
                        check(stop)
            if not proc.returncode:
                return json.loads((folder / "words.json").read_text(encoding="utf8"))
            if b"No se detect" in err:
                return []
    raise RuntimeError("Transcripción no disponible")


def analyze(src, report=lambda x: None, stop=lambda: False, language="es"):
    report("Analizando movimiento y cambios de plano…")
    delta = visual(src, stop)
    duration = len(delta) / RATE
    meta = sp.run(
        [FF, "-hide_banner", "-i", src], capture_output=True, creationflags=HIDDEN
    ).stderr.decode(errors="ignore")
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", meta)
    if m:
        h, mm, s = map(float, m.groups())
        duration = min(duration, h * 3600 + mm * 60 + s)
    if duration < 1:
        raise ValueError("Selecciona un vídeo de al menos un segundo.")
    voice = []
    power = []
    warning = ""
    report("Buscando voz y cambios de intensidad sonora…")
    with tempfile.TemporaryDirectory() as tmp:
        chunks = stream(
            [
                "-i",
                src,
                "-vn",
                "-t",
                str(duration),
                "-af",
                "aresample=async=1:first_pts=0",
                "-ar",
                "16000",
                "-ac",
                "1",
                "-f",
                "s16le",
            ],
            32000,
            stop,
            True,
        )
        block = bytearray()
        offset = 0

        def process():
            nonlocal warning
            if warning or not block or max(power[offset * RATE :], default=0) < 0.001:
                return
            report(f"Transcripción local · minuto {offset // 60 + 1} de {math.ceil(duration / 60)}")
            try:
                rows = recognize(Path(tmp), block, stop, language)
            except (RuntimeError, FileNotFoundError):
                warning = "No se pudo transcribir. Se usaron imagen y sonido."
                return
            for a, b, words in rows:
                if offset + a / 1000 < duration:
                    voice.append(
                        (
                            offset + a / 1000,
                            min(duration, offset + b / 1000),
                            "".join(x[1] for x in words).strip(),
                        )
                    )

        for data in chunks:
            block.extend(data)
            x = np.frombuffer(data, np.int16).astype(float) / 32768
            power.extend(
                np.sqrt(np.mean(np.pad(x * x, (0, (-len(x)) % 4000)).reshape(-1, 4000), axis=1))
            )
            if len(block) >= 32000 * 180:
                process()
                offset += 180
                block.clear()
        process()
    check(stop)
    if not power and "Audio:" in meta:
        warning = "No se pudo decodificar la pista de audio."
    levels = np.zeros(len(delta))
    levels[: min(len(power), len(delta))] = power[: len(delta)]
    return duration, delta, levels, voice, warning


def rank(data, mode=0, seconds=0):
    duration, delta, levels, cues, warning = data
    # Quarter-second signals, with robust scaling and a floor for static scenes.
    motion = np.clip(delta / max(6, np.percentile(delta, 95)), 0, 1)
    cuts = (delta > max(22, np.median(delta) * 4)).astype(float)
    energy = np.clip(levels / max(0.02, np.percentile(levels, 95)), 0, 1)
    audio = np.clip(0.45 * energy + np.abs(np.diff(energy, prepend=0)), 0, 1)
    peaks = np.maximum(motion, cuts)
    signal = 0.55 * motion + 0.22 * cuts + 0.23 * audio
    proposals = []

    def stats(a, b):
        lo = int(a * RATE)
        hi = max(lo + 1, math.ceil(b * RATE))
        return (
            float(signal[lo:hi].mean()),
            float(peaks[lo:hi].max()),
            float(audio[lo:hi].max()),
            int(cuts[lo:hi].sum()),
        )

    def offer(a, b, score, title, reason, spoken):
        a = max(0, math.floor(a * 10) / 10)
        b = min(math.floor(duration * 10) / 10, a + 60, math.ceil(b * 10) / 10)
        if b - a >= 0.999:
            proposals.append((min(99, round(score)), a, round(b - a, 1), title, reason, spoken))

    if mode != 2:
        # Join Whisper groups into sentences before choosing conversational boundaries.
        phrases = []
        for a, b, text in cues:
            if (
                phrases
                and a - phrases[-1][1] < 0.65
                and not phrases[-1][2].endswith((".", "?", "!"))
                and b - phrases[-1][0] < 14
            ):
                phrases[-1] = (phrases[-1][0], b, phrases[-1][2] + " " + text)
            else:
                phrases.append((a, b, text))
        for i, (a, b, text) in enumerate(phrases):
            for size in [seconds] if seconds else [15, 30, 45]:
                end = b
                parts = [text]
                spoken = b - a
                for x, y, t in phrases[i + 1 : i + 50]:
                    if x - end > 3 or y - a > min(59.4, size + 3):
                        break
                    end = y
                    spoken += y - x
                    parts.append(t)
                    if end - a >= size - 1:
                        break
                msg = " ".join(parts)
                if len(msg.split()) < 2:
                    continue
                hook = bool(
                    re.search(
                        r"[¿?¡!]|(?:\b(?:cómo|por qué|error|secreto|resultado|problema|solución|truco|consejo|clave|primero|how|why|mistake|secret|result|problem|solution|trick|tip|key|first)\b)",
                        text,
                        re.I,
                    )
                )
                density = min(1, spoken / max(1, end - a))
                fit = min(1, (end - a) / size)
                quality = (
                    25
                    + 18 * density
                    + 16 * fit
                    + 18 * hook
                    + 9 * msg.endswith((".", "?", "!"))
                    + 10 * stats(a, end)[0]
                )
                # Avoid repetitive transcript loops being chosen as highlights.
                tokens = re.findall(r"\w+", msg.casefold())
                if len(tokens) >= 10 and len(set(tokens)) / len(tokens) < 0.32:
                    quality *= 0.4
                title = " ".join(text.split()[:11]) + ("…" if len(text.split()) > 11 else "")
                reason = (
                    "Pregunta y contexto"
                    if "?" in text or "¿" in text
                    else "Frase destacada"
                    if hook
                    else "Conversación"
                )
                offer(
                    max(0, a - 0.2),
                    min(duration, max(a + 1.2, end + 0.28)),
                    quality,
                    title,
                    reason,
                    True,
                )
    has_dialogue = bool(proposals)
    if mode != 1 or not proposals:
        for size in [seconds] if seconds else [12, 22, 35]:
            width = min(size, duration)
            for a in sorted(
                set(
                    [max(0, duration - width)]
                    + list(np.arange(0, max(0.1, duration - width), max(1, size // 10)))
                )
            ):
                b = a + width
                avg, peak, sound, count = stats(a, b)
                if peak < 0.11 and sound < 0.12:
                    continue
                if count and avg < 0.08:
                    title = "Cambio de escena"
                elif sound > peak:
                    title = "Acento sonoro"
                elif count:
                    title = "Acción y cambios de plano"
                else:
                    title = "Movimiento en escena"
                reason = f"Movimiento {peak:.0%} · sonido {sound:.0%}"
                # Reward events away from the edges of a window.
                middle = stats(a + width * 0.2, b - width * 0.2)
                if width >= 4 and max(middle[1:3]) < 0.1 and avg < 0.035:
                    continue
                score = (
                    15
                    + 50 * avg
                    + 20 * peak
                    + 15 * sound
                    + 12 * min(1, count / 3)
                    + 12 * max(middle[1:3])
                    + 10 * middle[0]
                )
                if mode == 0 and has_dialogue:
                    if peak < 0.15 and sound > 0.1 and any(x < b and y > a for x, y, _ in cues):
                        continue
                    if any(x < b and y > a for x, y, _ in cues):
                        score *= 0.55
                offer(a, b, score, title, reason, False)
    if not proposals:
        offer(
            0, min(seconds or 15, duration), 0, "Muestra inicial", "Sin actividad destacada", False
        )
    chosen = []
    for item in sorted(proposals, key=lambda v: -v[0]):
        score, a, d, *_ = item
        if any(min(a + d, x + y) - max(a, x) > 0.001 for _, x, y, *_ in chosen):
            continue
        chosen.append(item)
        if len(chosen) >= 8:
            break
    return chosen
