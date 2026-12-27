"""Qt preview for local sound clips anchored to the output clock."""

from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import QFileDialog

from pistas import Clip


class Monitor:
    def __init__(self, editor):
        self.editor = editor
        self.active = {}

    def sync(self):
        e = self.editor
        at = e.track.output_time()
        needed = {}
        if not e.closing and e.playing() and not e.ended:
            for i, c in enumerate(e.track.clips):
                if c.start <= at < c.end and c.gain:
                    needed[i, c] = at - c.start + c.offset
        for key in self.active.keys() - needed.keys():
            player, audio = self.active.pop(key)
            player.stop()
            player.deleteLater()
        for key, ms in needed.items():
            if key not in self.active:
                player = QMediaPlayer(e)
                audio = QAudioOutput(player)
                player.setAudioOutput(audio)
                audio.setVolume(key[1].gain / 100)
                player.setSource(QUrl.fromLocalFile(key[1].path))
                player.setPosition(ms)
                player.play()
                self.active[key] = player, audio
            player, audio = self.active[key]
            audio.setMuted(e.audio.isMuted())
            if abs(player.position() - ms) > 130:
                player.setPosition(ms)

    def add(self):
        e = self.editor
        e.player.pause()
        t = e.track
        if not t.parts or len(t.clips) >= 32:
            t.hint.emit("Espera a que cargue el vídeo. Máximo 32 audios.")
            return
        path, _ = QFileDialog.getOpenFileName(
            e, "Añadir sonido", "", "Audio (*.wav *.mp3 *.m4a *.aac *.flac *.ogg)"
        )
        if not path:
            return
        from partes import probe

        try:
            length, has_audio = probe(Path(path), video=False)
            if not has_audio or length <= 0:
                raise ValueError("No hay audio reproducible.")
            at = min(t.output_time(), t.total() - 1)
            lane = int(any(c.lane == 0 and c.start <= at < c.end for c in t.clips))
            t.add_clip(Clip(path, at, length, lane))
        except Exception as err:
            t.hint.emit(str(err)[:100])
