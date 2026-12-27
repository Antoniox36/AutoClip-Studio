"""Non-destructive edit decisions, measured in milliseconds of the processed clip."""

import subprocess as sp
from pathlib import Path

from recursos import encoder


def validate(parts, limit):
    if not isinstance(parts, (list, tuple)) or not 1 <= len(parts) <= 64:
        raise ValueError("Usa entre 1 y 64 segmentos.")
    for a, b in parts:
        if not isinstance(a, int) or not isinstance(b, int) or a < 0 or b <= a or b > limit + 100:
            raise ValueError("Los cortes están fuera del clip. Restaura la línea de tiempo.")
    return [list(x) for x in parts]


def rearrange(cues, parts):
    if not parts:
        return cues
    output = []
    offset = 0
    for left, right in parts:
        for a, b, words in cues or []:
            x, y = max(left, a), min(right, b)
            if y - x < 20:
                continue
            selected = []
            for i, (t, w) in enumerate(words):
                end = words[i + 1][0] if i + 1 < len(words) else b
                if t < y and end > x:
                    selected.append(
                        [max(t, x) - left + offset, (" " if selected else "") + w.strip()]
                    )
            if selected:
                output.append([x - left + offset, y - left + offset, selected])
        offset += right - left
    return output


def assemble(ff, args, vf, opts, parts, length, progress, captions=False):
    # Seek independently in a high-quality proxy with PCM. This keeps RAM bounded
    # even when the last portion of a long video is moved to the beginning.
    parts = validate(parts, round(length * 1000))
    master = Path(opts["cwd"]) / "master.mkv"
    progress("Preparando cortes")
    r = sp.run(
        args + ["-vf", vf, "-t", str(length), *encoder(ff, 14), "-c:a", "pcm_s16le", master], **opts
    )
    if r.returncode:
        raise ValueError(r.stderr.decode(errors="replace")[-450:])
    audio = b"Audio:" in sp.run([ff, "-hide_banner", "-i", master], **opts).stderr
    cmd = [ff, "-v", "error", "-n"]
    graph = []
    labels = []
    for i, (a, b) in enumerate(parts):
        seconds = (b - a) / 1000
        cmd += ["-threads", "1", "-ss", str(a / 1000), "-t", str(seconds), "-i", master]
        graph.append(f"[{i}:v]setpts=PTS-STARTPTS[v{i}]")
        labels.append(f"[v{i}]")
        if audio:
            graph.append(f"[{i}:a]asetpts=PTS-STARTPTS,apad,atrim=duration={seconds}[a{i}]")
            labels.append(f"[a{i}]")
    graph.append(
        "".join(labels) + f"concat=n={len(parts)}:v=1:a={int(audio)}[v]" + ("[a]" if audio else "")
    )
    if captions:
        graph.append("[v]ass=clip.ass[final]")
    cmd += ["-filter_complex", ";".join(graph), "-map", "[final]" if captions else "[v]"]
    if audio:
        cmd += ["-map", "[a]"]
    return cmd, sum(b - a for a, b in parts) / 1000
