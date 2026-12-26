import json
import subprocess as sp
import tempfile
from pathlib import Path

from acabado import decorate
from doblaje import dub_track
from encuadre import framing
from estilos import write_ass
from formato import canvas, dimensions, proxy, resize
from montaje import assemble, rearrange
from motor import Speech
from pistas import ambience, mix_tracks
from recursos import WORK, encoder
from sonido import DEFAULT, heading, script_cues, sound, speak

ROOT = Path(__file__).resolve().parent


def stamp(ms):
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def phrase(words):
    return "".join(w for _, w in words).strip()


def as_srt(cues):
    return "\n".join(
        f"{i}\n{stamp(a)} --> {stamp(b)}\n{phrase(words)}\n"
        for i, (a, b, words) in enumerate(cues, 1)
    )


def keep_ranges(ff, opts):
    import re
    import wave

    with wave.open(str(Path(opts["cwd"]) / "analysis.wav"), "rb") as f:
        end = f.getnframes() / f.getframerate()
    result = sp.run(
        [
            ff,
            "-hide_banner",
            "-i",
            "analysis.wav",
            "-af",
            "silencedetect=noise=-38dB:d=0.85",
            "-f",
            "null",
            "-",
        ],
        **opts,
    )
    if result.returncode:
        raise RuntimeError("No se pudieron analizar las pausas.")
    events = re.findall(
        r"silence_(start|end): ([0-9.e+-]+)", result.stderr.decode(errors="replace")
    )
    spans = []
    last = 0
    for kind, t in events:
        t = float(t)
        if kind == "start" and t - last > 0.08:
            spans.append((last, min(t + 0.2, end)))
        if kind == "end":
            last = max(0, t - 0.2)
    if not events:
        return []
    if end - last > 0.25:
        spans.append((last, end))
    if not spans:
        raise ValueError("No hay suficiente audio para recortar las pausas.")
    return spans


def render(
    src,
    out,
    start,
    length,
    script,
    captions=False,
    style=None,
    edited=None,
    prepare=False,
    trim=False,
    mode=0,
    progress=lambda s: None,
    settings=DEFAULT,
    visual=None,
    language="es",
    speech=None,
    allow_empty=False,
    fmt=(0, 0),
    dub=False,
    parts=None,
    tracks=(),
    ambient=0,
):
    src = str(Path(src).resolve())
    out = str(Path(out).resolve())
    srt = Path(out).with_suffix(".srt")
    if captions and srt.exists():
        raise ValueError("Ya existe ese SRT. Elige otro nombre.")
    ff = next((WORK / "libs/imageio_ffmpeg/binaries").glob("*.exe"), None)
    if not ff:
        import imageio_ffmpeg

        ff = imageio_ffmpeg.get_ffmpeg_exe()
    size = dimensions(fmt, ff, src)
    layout = canvas(size)
    if dub and script:
        raise ValueError("Vacía el guion manual para doblar el audio original.")
    if dub:
        from idiomas import voice_for

        if "-" not in language:
            language = "en-es"
        settings = (voice_for(language, settings[0]), *settings[1:])
    if Path(out).exists():
        raise ValueError("Elige un nombre nuevo para evitar sobrescribir archivos.")
    if not (0 <= start and 0 < length <= 86400):
        raise ValueError("Usa un inicio positivo o cero y una duración de hasta 24 horas.")
    with tempfile.TemporaryDirectory() as tmp:
        args = [ff, "-v", "error", "-n", "-ss", str(start), "-t", str(length), "-i", src]
        if script:
            wav = Path(tmp) / "voz.wav"
            progress("Generando voz")
            data, duration, intervals = speak(script, *settings[:2])
            if duration > length + 0.02:
                raise ValueError(
                    f"La voz dura {duration:.1f} s. Aumenta la duración o acorta el guion."
                )
            wav.write_bytes(data)
            if intervals and captions and edited is None and not trim:
                edited = script_cues(intervals)
            args += ["-i", wav, "-map", "0:v:0", "-map", "1:a:0"]
        else:
            args += ["-map", "0:v:0", "-map", "0:a:0?"]
        vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,format=yuv420p"
        opts = dict(cwd=tmp, capture_output=True, creationflags=sp.CREATE_NO_WINDOW)
        device = ""
        if trim:
            # Keep the same speech timeline for the player, Whisper and final encoding.
            audio = [ff, "-v", "error"]
            if not script:
                audio += ["-ss", str(start)]
            audio += [
                "-i",
                wav if script else src,
                "-t",
                str(length),
                "-vn",
                "-ac",
                "1",
                "-ar",
                "16000",
                "analysis.wav",
            ]
            if sp.run(audio, **opts).returncode:
                raise ValueError("El recorte de pausas requiere audio.")
            spans = keep_ranges(ff, opts)
            if spans:
                filters = []
                for i, (a, b) in enumerate(spans):
                    filters.append(f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS[v{i}]")
                    filters.append(
                        f"[{1 if script else 0}:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS[a{i}]"
                    )
                filters.append(
                    "".join(f"[v{i}][a{i}]" for i in range(len(spans)))
                    + f"concat=n={len(spans)}:v=1:a=1[v][a]"
                )
                cut = args[: args.index("-map")] + [
                    "-filter_complex",
                    ";".join(filters),
                    "-map",
                    "[v]",
                    "-map",
                    "[a]",
                    *encoder(ff, 16),
                    "-c:a",
                    "pcm_s16le",
                    "cut.mkv",
                ]
                result = sp.run(cut, **opts)
                if result.returncode:
                    raise RuntimeError(result.stderr.decode(errors="replace")[-400:])
                src = str(Path(tmp) / "cut.mkv")
                script = ""
                start = 0
                args = [ff, "-v", "error", "-n", "-i", src]
        if dub or (allow_empty and captions and not script):
            import re

            meta = sp.run([ff, "-hide_banner", "-i", src], **opts).stderr
            match = re.search(rb"Duration: (\d+):(\d+):([\d.]+)", meta)
            if match:
                h, m, s = map(float, match.groups())
                length = min(length, h * 3600 + m * 60 + s - start)
                if length <= 0:
                    raise ValueError("El inicio está fuera del vídeo.")
            if allow_empty and b"Audio:" not in meta:
                dub = False
                captions = False
        progress("Encuadrando")
        vf = framing(ff, src, start, length, 2 if fmt[0] == 4 else mode, tmp, size=layout)
        if (captions or dub) and edited is None:
            progress("Transcribiendo")
            audio = [ff, "-v", "error"]
            if not script:
                audio += ["-ss", str(start)]
            audio += [
                "-i",
                wav if script else src,
                "-t",
                str(length),
                "-vn",
                "-ac",
                "1",
                "-ar",
                "16000",
                "voz16.wav",
            ]
            if sp.run(audio, **opts).returncode:
                raise ValueError(
                    "No se pudo leer el audio. Comprueba el vídeo o desactiva los subtítulos."
                )
            if speech is not None:
                device = speech.read(tmp, language)
            else:
                with Speech() as session:
                    device = session.read(tmp, language)
            edited = json.loads((Path(tmp) / "words.json").read_text(encoding="utf8"))
            if not edited:
                if not allow_empty:
                    raise ValueError(
                        "No se detectó voz. Elige otro fragmento o desactiva los subtítulos."
                    )
                captions = False
                dub = False
                device = ""
        if dub:
            dub_track(ff, tmp, edited, settings, length, progress)
            if ambient:
                ambience(ff, opts, src, start, length, ambient)
            script = "Doblaje"
        args = sound(ff, args, opts, src, start, length, script, settings)
        if settings[-1]:
            heading(tmp, settings[-1], layout)
            vf += ",ass=titulo.ass"
        if captions and not prepare:
            write_ass(Path(tmp), rearrange(edited, parts), style, layout)
            if not parts:
                vf += ",ass=clip.ass"
        if visual:
            if visual[3]:
                import re

                info = sp.run([ff, "-hide_banner", "-i", src], **opts)
                match = re.search(rb"Duration: (\d+):(\d+):([\d.]+)", info.stderr)
                if match:
                    hh, mm, ss = map(float, match.groups())
                    length = min(length, hh * 3600 + mm * 60 + ss - start)
            vf = decorate(vf, tmp, visual, length)
        vf += resize(proxy(size) if prepare else size)
        if parts and not prepare:
            args, length = assemble(ff, args, vf, opts, parts, length, progress, captions)
            edited = rearrange(edited, parts)
            vf = None
        target = Path(tmp) / "picture.mp4" if tracks and not prepare else out
        progress("Codificando")
        r = sp.run(
            args
            + (["-vf", vf] if vf else [])
            + [
                "-t",
                str(length),
                *encoder(ff, 20),
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                target,
            ],
            **opts,
        )
        if r.returncode:
            raise RuntimeError(r.stderr.decode(errors="replace")[-600:])
        if tracks and not prepare:
            progress("Mezclando pistas")
            mix_tracks(ff, opts, target, out, tracks)
        if Path(out).stat().st_size < 1024:
            raise ValueError("No se generó vídeo. Comprueba el segundo de inicio.")
        if prepare:
            return edited, device
        if captions:
            with srt.open("xb") as f:
                f.write(as_srt(edited).encode("utf8"))
        return device


if __name__ == "__main__":
    from interfaz import main

    main()
