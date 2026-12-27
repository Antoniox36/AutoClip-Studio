"""Independent audio clips use output time. Video cuts use source time."""

import subprocess as sp
from dataclasses import asdict, dataclass, replace
from pathlib import Path


@dataclass(frozen=True)
class Clip:
    path: str
    start: int
    duration: int
    lane: int
    gain: int = 35
    offset: int = 0

    @property
    def end(self):
        return self.start + self.duration

    def __post_init__(self):
        if any(
            type(v) is not int
            for v in (self.start, self.duration, self.lane, self.gain, self.offset)
        ):
            raise ValueError("Valores de audio inválidos.")
        if (
            self.lane not in (0, 1)
            or not 0 <= self.gain <= 100
            or min(self.offset, self.start) < 0
            or self.duration < 1
        ):
            raise ValueError("Revisa el volumen y los tiempos del audio.")
        p = Path(self.path)
        if (
            not p.is_absolute()
            or not p.drive.endswith(":")
            or p.suffix.lower() not in (".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg")
        ):
            raise ValueError("Usa un archivo de audio local.")


def load_tracks(data):
    if len(data) > 32:
        raise ValueError("Se admiten hasta 32 clips de audio.")
    return [Clip(**item) for item in data]


class Session:
    """One history for cuts, audio edits and drag operations."""

    def __init__(self, tracks=()):
        self.clips = load_tracks(tracks)
        self.selected = None
        self.parts = []
        self.current = 0
        self.position = self.source = 0
        self.history = []
        self.future = []

    def state(self):
        return ([pair[:] for pair in self.parts], self.current, self.clips.copy(), self.selected)

    def record(self, before):
        if before != self.state():
            self.history = (self.history + [before])[-100:]
            self.future.clear()

    def restore(self, redo):
        src, dst = (self.future, self.history) if redo else (self.history, self.future)
        if not src:
            return False
        dst.append(self.state())
        self.parts, self.current, self.clips, self.selected = src.pop()
        return True

    def reorder(self, index):
        clip = self.parts.pop(self.current)
        self.parts.insert(index, clip)
        self.current = index

    def audio_edit(self, action, at):
        i = self.selected
        clip = self.clips[i]
        cut = at - clip.start
        if action == "delete":
            self.clips.pop(i)
            self.selected = None
        elif action == "mute":
            self.clips[i] = replace(clip, gain=0 if clip.gain else 35)
        elif action in ("split", "in", "out") and 100 <= cut <= clip.duration - 100:
            first = replace(clip, duration=cut)
            last = replace(clip, start=at, duration=clip.duration - cut, offset=clip.offset + cut)
            if action == "split" and len(self.clips) < 32:
                self.clips[i : i + 1] = [first, last]
                self.selected += 1
            elif action != "split":
                self.clips[i] = first if action == "out" else last
            else:
                return False
        else:
            return False
        return True

    def total(self):
        return sum(b - a for a, b in self.parts)

    def output_time(self):
        if not self.parts:
            return 0
        a, b = self.parts[self.current]
        return sum(y - x for x, y in self.parts[: self.current]) + max(
            0, min(b - a, self.position - a)
        )

    def apply_edit(self, action):
        if not self.parts:
            return
        i = self.current
        a, b = self.parts[i]
        pos = self.position
        before = self.state()
        if action in ("undo", "redo"):
            if not self.restore(action == "redo"):
                return
            i = self.current
        elif self.selected is not None and action != "reset":
            if not self.audio_edit(action, self.output_time()):
                raise ValueError("Coloca el cabezal dentro del audio seleccionado.")
            self.record(before)
            return True
        else:
            self.selected = None
            if action == "split":
                if min(pos - a, b - pos) < 100 or len(self.parts) >= 64:
                    raise ValueError(
                        "Deja al menos 0,1 s a cada lado del corte. Máximo 64 segmentos."
                    )
                self.parts[i : i + 1] = [[a, pos], [pos, b]]
                i += 1
            elif action == "delete":
                if len(self.parts) < 2:
                    raise ValueError("Primero divide el vídeo. Debe quedar al menos un segmento.")
                self.parts.pop(i)
            elif action in ("left", "right"):
                j = i + (-1 if action == "left" else 1)
                if j not in range(len(self.parts)):
                    return
                self.parts[i], self.parts[j] = self.parts[j], self.parts[i]
                i = j
            elif action == "reset":
                self.parts = [[0, self.source]]
                i = 0
            elif action in ("in", "out"):
                clip = [pos, b] if action == "in" else [a, pos]
                if clip[1] - clip[0] < 100:
                    raise ValueError("Conserva al menos 0,1 s.")
                self.parts[i] = clip
            else:
                return
            self.record(before)
        self.current = i
        return True

    def record_add(self, clip):
        before = self.state()
        self.selected = len(self.clips)
        self.clips.append(clip)
        self.record(before)

    def data(self):
        return [asdict(c) for c in self.clips]


def mix_tracks(ff, opts, video, out, tracks):
    """Remux the picture without a second video encode, even for silent sources."""
    cmd = [ff, "-v", "error", "-n", "-i", video]
    info = sp.run([ff, "-hide_banner", "-i", video], **opts)
    inputs = ["[0:a:0]"] if b"Audio:" in info.stderr else []
    filters = []
    for i, c in enumerate(load_tracks(tracks), 1):
        if not Path(c.path).is_file():
            raise ValueError("Falta la pista " + Path(c.path).name)
        cmd += ["-ss", str(c.offset / 1000), "-t", str(c.duration / 1000), "-i", c.path]
        filters.append(
            f"[{i}:a:0]aresample=44100,asetpts=PTS-STARTPTS,volume={c.gain / 100},adelay={c.start}:all=1[t{i}]"
        )
        inputs.append(f"[t{i}]")
    filters.append(
        "".join(inputs)
        + f"amix=inputs={len(inputs)}:normalize=0,alimiter=limit=0.94:level=0:latency=1,apad[mix]"
    )
    cmd += [
        "-filter_complex",
        ";".join(filters),
        "-map",
        "0:v:0",
        "-map",
        "[mix]",
        "-shortest",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-ac",
        "2",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        out,
    ]
    result = sp.run(cmd, **opts)
    if result.returncode:
        raise ValueError("Error de mezcla. " + result.stderr.decode(errors="replace")[-280:])


def ambience(ff, opts, src, start, length, level):
    """Keep stereo differences and duck the centre under speech, including mono."""
    if not 0 < level <= 100:
        raise ValueError("Nivel de ambiente inválido.")
    graph = (
        "[0:a:0]aresample=44100,aformat=channel_layouts=stereo,asplit=2[room][centre];"
        "[room]pan=stereo|c0=0.5*c0-0.5*c1|c1=0.5*c1-0.5*c0[side];"
        "[centre]pan=stereo|c0=0.5*c0+0.5*c1|c1=0.5*c0+0.5*c1[mid];"
        "[1:a]aresample=44100,asplit=2[voice][key];"
        "[mid][key]sidechaincompress=threshold=0.012:ratio=12:attack=8:release=260[soft];"
        f"[side][soft]amix=inputs=2:normalize=0,volume={level / 100}[bed];"
        "[voice][bed]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.92:level=0:latency=1[a]"
    )
    cmd = [
        ff,
        "-v",
        "error",
        "-ss",
        str(start),
        "-t",
        str(length),
        "-i",
        src,
        "-i",
        "voz.wav",
        "-filter_complex",
        graph,
        "-map",
        "[a]",
        "-ac",
        "2",
        "-c:a",
        "pcm_s16le",
        "ambiente.wav",
    ]
    r = sp.run(cmd, **opts)
    if r.returncode:
        raise ValueError(
            "No se pudo mezclar el ambiente. " + r.stderr.decode(errors="replace")[-260:]
        )
    folder = Path(opts["cwd"])
    (folder / "ambiente.wav").replace(folder / "voz.wav")
