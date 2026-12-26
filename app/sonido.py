import functools
import json
import subprocess as sp
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent
from recursos import worker

VOICES = {
    "Dora · español": "ef_dora",
    "Álex · español": "em_alex",
    "Santa · español": "em_santa",
    "Heart · inglés": "af_heart",
    "Michael · inglés": "am_michael",
    "Sabina · Windows": "sabina",
}
DEFAULT = ("ef_dora", 1.0, 100, "", 12, False, "")


@functools.lru_cache(maxsize=6)
def speak(text, voice, speed):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / "guion.txt").write_text(text, encoding="utf8")
        if voice == "sabina":
            command = """$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Speech
$s=New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoice('Microsoft Sabina Desktop')
$s.SetOutputToWaveFile((Join-Path (Get-Location) 'voz.wav'))
$s.Speak([IO.File]::ReadAllText((Join-Path (Get-Location) 'guion.txt')))
$s.Dispose()"""
            args = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command]
        else:
            args = [worker("voz08"), "-s", "-X", "utf8", ROOT / "locutor.py", voice, str(speed)]
        proc = sp.run(args, cwd=tmp, capture_output=True, creationflags=sp.CREATE_NO_WINDOW)
        if proc.returncode:
            raise ValueError("Error de voz. " + proc.stderr.decode(errors="replace")[-360:])
        with wave.open(str(path / "voz.wav"), "rb") as wav:
            duration = wav.getnframes() / wav.getframerate()
        intervals = json.loads((path / "frases.json").read_text()) if voice != "sabina" else []
        return (path / "voz.wav").read_bytes(), duration, intervals


def script_cues(intervals):
    result = []
    for a, b, s in intervals:
        words = s.split()
        weights = [max(2, len(w)) + 0.8 for w in words]
        total = sum(weights)
        times = [a + round((b - a) * sum(weights[:i]) / total) for i in range(len(words) + 1)]
        # Balance reading time across phrases, avoiding one-word flashes.
        scores = {len(words): (0, [])}
        for i in reversed(range(len(words))):
            options = []
            for j in range(i + 1, len(words) + 1):
                chars = len(" ".join(words[i:j]))
                if chars > 31 and j > i + 1:
                    break
                duration = times[j] - times[i]
                cost = 1 + ((chars - 22) / 13) ** 2 + max(0, 900 - duration) / 120
                if j < len(words) and words[j - 1].lower() in (
                    "la",
                    "el",
                    "los",
                    "las",
                    "en",
                    "de",
                    "y",
                    "del",
                    "un",
                    "una",
                    "sobre",
                    "para",
                    "que",
                ):
                    cost += 1.8
                if j - i == 1:
                    cost += 3
                options.append((cost + scores[j][0], [(i, j)] + scores[j][1]))
            scores[i] = min(options)
        for i, j in scores[0][1]:
            result.append(
                [
                    times[i],
                    times[j],
                    [[times[k], (" " if k > i else "") + words[k]] for k in range(i, j)],
                ]
            )
    return result


def sound(ff, args, opts, src, start, length, script, settings):
    voice, speed, vol, music, mvol, clean, title = settings
    if not music and vol == 100 and not clean and not script:
        return args
    soundfile = Path(opts["cwd"]) / "voz.wav" if script else src
    pre = [
        ff,
        "-v",
        "error",
        "-ss",
        str(0 if script else start),
        "-t",
        str(length),
        "-i",
        soundfile,
    ]
    f = (
        ("afftdn=nr=10:nf=-35," if clean and not script else "")
        + (
            "highpass=f=65,acompressor=threshold=0.12:ratio=2:attack=12:release=130:makeup=1.5,"
            if script
            else ""
        )
        + f"volume={vol / 100},aresample=44100"
    )
    if music:
        pre += ["-stream_loop", "-1", "-i", music]
        fade = f"afade=t=in:d=0.35,afade=t=out:st={max(0, length - 0.7)}:d=0.7"
        bg = f"[1:a]volume={mvol / 100},aresample=44100,{fade}"
        mix = (
            bg
            + "[bg];[0:a]"
            + f
            + "[main];[main][bg]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=.91:level=0"
        )
        cmd = pre + ["-filter_complex", mix]
    else:
        cmd = pre + ["-af", f + ",alimiter=limit=.91:level=0"]
    tail = ["-t", str(length), "-ac", "2", "-ar", "44100", "-vn", "mezcla.wav"]
    r = sp.run(cmd + tail, **opts)
    if r.returncode and music and not script and b"matches no streams" in r.stderr:
        r = sp.run(
            [
                ff,
                "-v",
                "error",
                "-y",
                "-stream_loop",
                "-1",
                "-i",
                music,
                "-af",
                f"volume={mvol / 100}," + fade,
            ]
            + tail,
            **opts,
        )
    if r.returncode:
        raise ValueError(
            "Comprueba la pista de sonido. " + r.stderr.decode(errors="replace")[-260:]
        )
    return [
        ff,
        "-v",
        "error",
        "-n",
        "-ss",
        str(start),
        "-t",
        str(length),
        "-i",
        src,
        "-i",
        "mezcla.wav",
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
    ]


def heading(tmp, title, canvas=(1080, 1920)):
    W, H = canvas
    title = " ".join(title.split()).replace("\\", "").replace("{", "").replace("}", "")[:58]
    font = min(95, 1650 // max(1, len(title))) if len(title) < 26 else 57
    from estilos import write_ass

    write_ass(Path(tmp), [], ("Segoe UI", "#FFFFFF", font, 330, False, False), canvas)
    file = Path(tmp) / "clip.ass"
    header = file.read_text(encoding="utf-8-sig").replace("WrapStyle: 2", "WrapStyle: 0")
    header += (
        r"Dialogue: 0,0:00:00.00,0:00:04.20,Main,,75,75,0,,{\move(540,385,540,340,0,300)\fad(250,420)}"
        + title
        + "\n"
    )
    header = header.replace(
        "540,385,540,340", f"{W // 2},{round(H * 0.20)},{W // 2},{round(H * 0.177)}"
    )
    (Path(tmp) / "titulo.ass").write_text(header, encoding="utf-8-sig")
