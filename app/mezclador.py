import tempfile
from pathlib import Path

from PySide6.QtCore import QThread, QUrl, Signal
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from idiomas import voice_for
from recursos import WORK
from sonido import VOICES, speak


class TestVoice(QThread):
    ready = Signal(object)

    def run(self):
        try:
            self.ready.emit(speak(*self.args))
        except Exception as e:
            self.ready.emit(e)


class Mixer(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.studio = parent

        self.setStyleSheet(
            "QSpinBox,QLineEdit{background:#252939;border:1px solid #383e50;border-radius:7px;padding:8px}"
        )
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.busy = False
        v, s, vol, self.path, bg, clean, title = parent.sound
        l = QVBoxLayout(self)
        l.setContentsMargins(4, 6, 4, 6)
        l.setSpacing(7)

        def label(txt, kind="dim"):
            w = QLabel(txt)
            w.setObjectName(kind)
            w.setWordWrap(True)
            l.addWidget(w)
            return w

        def row():
            r = QHBoxLayout()
            l.addLayout(r)
            return r

        def btn(r, txt, fn):
            b = QPushButton(txt)
            b.setAutoDefault(False)
            b.clicked.connect(fn)
            r.addWidget(b)
            return b

        def gain(r, txt, val, limit):
            r.addWidget(QLabel(txt))
            w = QSpinBox()
            w.setRange(0, limit)
            w.setSuffix(" %")
            w.setValue(val)
            r.addWidget(w)
            return w

        label("Voz y mezcla", "brand")
        label(
            "Para doblar, selecciona el idioma de salida en Estilo. Pulsa Aplicar para conservar la mezcla."
        )
        r = row()
        self.voice = QComboBox()
        if parent.dub.isChecked():
            lang = parent.language.currentData()
            v = voice_for(lang, v)
            self.voice.addItems([name for name, k in VOICES.items() if voice_for(lang, k) == k])
        else:
            self.voice.addItems(list(VOICES))
        self.voice.setCurrentText(next(name for name, k in VOICES.items() if k == v))
        r.addWidget(self.voice, 1)
        self.speed = QDoubleSpinBox()
        self.speed.setRange(0.8, 1.25)
        self.speed.setSingleStep(0.05)
        self.speed.setValue(s)
        self.speed.setSuffix(" ×")
        r.addWidget(self.speed)
        self.voice.currentTextChanged.connect(self.enable)
        self.enable()
        r = row()
        self.listen = btn(r, "Escuchar voz", self.test)
        btn(r, "Detener", self.player.stop)
        self.level = gain(row(), "Volumen principal", vol, 180)
        self.info = label("La prueba usa el guion actual o una frase de ejemplo.", "tag")
        self.clean = QCheckBox("Reducir ruido constante del audio original")
        self.clean.setChecked(clean)
        l.addWidget(self.clean)
        label("Música de fondo", "title")
        r = row()
        btn(r, "Elegir archivo", self.pick)
        btn(r, "Órbita", lambda: self.music(str(WORK / "orbit.wav")))
        btn(r, "Quitar", lambda: self.music(""))
        self.bg = gain(row(), "Volumen de fondo", bg, 100)
        self.track = label("")
        self.music(self.path)
        label("Título de apertura · hasta 4,2 segundos", "title")
        self.title = QLineEdit(title)
        self.title.setMaxLength(58)
        self.title.setPlaceholderText("Opcional · máximo 58 caracteres")
        l.addWidget(self.title)
        r = row()
        r.addStretch()
        btn(r, "Cancelar", self.reject)
        self.ok = btn(r, "Aplicar", self.save)
        self.ok.setObjectName("primary")

    def enable(self):
        self.speed.setEnabled(VOICES[self.voice.currentText()] != "sabina")

    def music(self, path):
        self.path = path
        self.track.setText(Path(path).name if path else "Sin música")

    def pick(self):
        path = QFileDialog.getOpenFileName(
            self, "Elegir música", "", "Audio (*.mp3 *.flac *.m4a *.wav *.ogg *.aac)"
        )[0]
        if path:
            self.music(path)

    def test(self):
        self.player.stop()
        text = self.studio.script.toPlainText().strip() or (
            "What does an aurora look like from space?"
            if "inglés" in self.voice.currentText()
            else "¿Cómo se ve una aurora desde el espacio? Mira el horizonte."
        )
        self.worker = TestVoice(self)
        self.worker.args = (text, VOICES[self.voice.currentText()], self.speed.value())
        self.busy = True
        self.listen.setEnabled(False)
        self.ok.setEnabled(False)
        self.info.setText("Generando voz en este equipo…")
        self.worker.ready.connect(self.play)
        self.worker.start()

    def play(self, result):
        self.worker.wait()
        self.busy = False
        self.listen.setEnabled(True)
        self.ok.setEnabled(True)
        if isinstance(result, Exception):
            self.info.setText(str(result)[-170:])
            return
        audio, seconds, _ = result
        path = Path(self.tmp.name) / f"{id(audio)}.wav"
        if not path.exists():
            path.write_bytes(audio)
        self.player.setSource(QUrl.fromLocalFile(str(path)))
        self.player.play()
        self.info.setText(
            f"Voz · {seconds:.1f} s"
            + (" · amplía el recorte" if seconds > self.studio.length.value() else "")
        )

    def save(self):
        self.config = (
            VOICES[self.voice.currentText()],
            self.speed.value(),
            self.level.value(),
            self.path,
            self.bg.value(),
            self.clean.isChecked(),
            self.title.text().strip(),
        )
        self.studio.sound = self.config
        self.reject()
        self.studio.updateview()

    def reject(self):
        if self.busy:
            return
        self.player.stop()
        self.player.setSource(QUrl())
        self.tmp.cleanup()
        tabs = self.studio.tabs
        tabs.removeTab(tabs.indexOf(self))
        self.studio.mixpanel = None
        tabs.setCurrentIndex(0)
        self.deleteLater()
