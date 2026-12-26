import json
import os
import sys
from pathlib import Path

from recursos import WORK as base

bins = list((Path(sys.prefix) / "Lib/site-packages/nvidia").glob("*/bin"))
os.environ["PATH"] = os.pathsep.join([str(p) for p in bins] + [os.environ["PATH"]])
handles = [os.add_dll_directory(str(p)) for p in bins]
from faster_whisper import WhisperModel


def stamp(ms):
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


import re
from functools import lru_cache


@lru_cache(maxsize=1)
def translator():
    import ctranslate2
    import sentencepiece as spm

    folder = base / "en_es"
    return (
        spm.SentencePieceProcessor(model_file=str(folder / "sentencepiece.model")),
        ctranslate2.Translator(
            str(folder / "model"), device="cpu", compute_type="int8", intra_threads=4
        ),
    )


def translate(groups):
    # Pool cues into sentences before translation, then redistribute the translated words.
    from types import SimpleNamespace

    sentences = []
    chunk = []
    for g in groups:
        if chunk and (g[0].start - chunk[-1].end > 0.75 or g[-1].end - chunk[0].start > 12):
            sentences.append(chunk)
            chunk = []
        chunk.extend(g)
        if re.search(r"[.!?]$", g[-1].word):
            sentences.append(chunk)
            chunk = []
    if chunk:
        sentences.append(chunk)
    if not sentences:
        return []
    tokenizer, engine = translator()
    inputs = [tokenizer.encode("".join(w.word for w in s).strip(), out_type=str) for s in sentences]
    output = engine.translate_batch(inputs, beam_size=4, max_batch_size=12, repetition_penalty=1.08)
    result = []
    for original, response in zip(sentences, output):
        text = tokenizer.decode(response.hypotheses[0]).strip()
        if not text:
            raise ValueError("Traducción vacía. Revisa el audio de origen.")
        start = original[0].start
        duration = original[-1].end - start
        tokens = text.split()
        total = sum(len(t) + 1 for t in tokens)
        group = []
        offset = 0
        for t in tokens:
            a = start + duration * offset / total
            offset += len(t) + 1
            b = start + duration * offset / total
            if group and (
                b - group[0].start > 3.2 or sum(len(w.word) for w in group) + len(t) > 31
            ):
                result.append(group)
                group = []
            group.append(SimpleNamespace(start=a, end=b, word=(" " if group else "") + t))
        if group:
            result.append(group)
    return result


@lru_cache(maxsize=1)
def load_model(device):
    return WhisperModel(
        str(base / "small"),
        device=device,
        compute_type="float16" if device == "cuda" else "int8",
        cpu_threads=4,
    )


def serve():
    import ctranslate2

    try:
        gpu = bool(bins) and ctranslate2.get_cuda_device_count() > 0
    except RuntimeError:
        gpu = False
    for line in sys.stdin:
        try:
            directory, language = json.loads(line)
            device = "cuda" if gpu else "cpu"
            try:
                transcribe(str(Path(directory) / "voz16.wav"), device, language, directory, True)
            except (RuntimeError, OSError):
                if not gpu:
                    raise
                gpu = False
                device = "cpu"
                load_model.cache_clear()
                transcribe(str(Path(directory) / "voz16.wav"), device, language, directory, True)
            answer = {"device": device}
        except Exception as exc:
            answer = {"error": str(exc)[-450:]}
        print(json.dumps(answer), flush=True)


def transcribe(audio, device, language="es", directory=".", allow_empty=False):
    import wave

    import numpy as np

    with wave.open(audio, "rb") as wav:
        audio = (
            np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(np.float32) / 32768
        )
    model = load_model(device)
    from idiomas import route

    source, target = route(language)
    task = "translate" if target == "en" else "transcribe"
    segments, info = model.transcribe(
        audio,
        language=source,
        task=task,
        word_timestamps=True,
        condition_on_previous_text=False,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=400, speech_pad_ms=250),
    )
    from types import SimpleNamespace

    segments = list(segments)
    # A repeated sentence can be skipped by the decoder. Retry only an uncovered tail.
    if segments and info.duration - segments[-1].end >= 2:
        offset = float(segments[-1].end) + 0.12
        tail, _ = model.transcribe(
            audio[int(offset * 16000) :],
            language=info.language,
            task=task,
            word_timestamps=True,
            condition_on_previous_text=False,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=400, speech_pad_ms=250),
        )
        for seg in tail:
            if seg.avg_logprob > -1.0 and seg.no_speech_prob < 0.6:
                segments.append(
                    SimpleNamespace(
                        words=[
                            SimpleNamespace(
                                start=w.start + offset,
                                end=min(info.duration, w.end + offset),
                                word=w.word,
                            )
                            for w in seg.words or []
                        ]
                    )
                )
    groups = []
    group = []
    for seg in segments:
        for word in seg.words or []:
            if group and (
                word.end - group[0].start > 3
                or word.start - group[-1].end > 0.5
                or len("".join(w.word for w in group) + word.word) > 30
            ):
                groups.append(group)
                group = []
            group.append(word)
            if word.word.endswith((".", "?", "!")):
                groups.append(group)
                group = []
    if group:
        groups.append(group)
    if language == "en-es":
        groups = translate(groups)
    lines = []
    cues = []
    for i, g in enumerate(groups):
        start = round(g[0].start * 1000)
        limit = round((groups[i + 1][0].start if i + 1 < len(groups) else info.duration) * 1000)
        end = min(limit, max(start + 500, round(g[-1].end * 1000) + 120))
        if end > start:
            cues.append([start, end, [[round(w.start * 1000), w.word] for w in g]])
            lines.append(
                f"{len(lines) + 1}\n{stamp(start)} --> {stamp(end)}\n"
                + "".join(w.word for w in g).strip()
                + "\n"
            )
    if not lines and not allow_empty:
        raise ValueError("No se detectó voz. Prueba otro fragmento o desactiva los subtítulos.")
    (Path(directory) / "words.json").write_text(json.dumps(cues), encoding="utf8")
    (Path(directory) / "clip.srt").write_text("\n".join(lines), encoding="utf8")


if __name__ == "__main__":
    if sys.argv[1] == "--serve":
        serve()
    else:
        transcribe(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "es")
