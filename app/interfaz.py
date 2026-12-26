import os
import subprocess as sp
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QColorDialog,
    QFileDialog,
    QFrame,
    QMessageBox,
    QWidget,
)

from acabado import decorate, record
from encuadre import framing
from espacio import Workspace, icon
from estilos import PRESETS, write_ass
from formato import FORMATS, canvas, dimensions, proxy, resize
from lotes import Batch
from mezclador import Mixer
from momentos import analyze
from recursos import WORK as work
from recursos import codec
from seleccion import Moments
from sonido import VOICES
from studio import render

ff = next((work / "libs/imageio_ffmpeg/binaries").glob("*.exe"))
import preferencias
from idiomas import voice_for


class Job(QThread):
    progress = Signal(str)
    ready = Signal(object)

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    def run(self):
        try:
            result = self.fn()
        except Exception as e:
            result = e
        self.ready.emit(result)


def preview(src, start, subs, style, mode, visual, fmt=(0, 0), cues=None, pos=0):
    size = dimensions(fmt, ff, src)
    layout = canvas(size)
    with tempfile.TemporaryDirectory() as tmp:
        filters = (
            framing(ff, src, start, 1, 2 if fmt[0] == 4 else mode, tmp, True, layout)
            + ",setpts=PTS-STARTPTS"
        )
        filters = decorate(filters, tmp, visual, 1, True)
        if subs:
            write_ass(
                Path(tmp),
                (
                    [[0, 2200, [[0, w] for _, w in words]] for a, b, words in cues if a <= pos < b]
                    if cues
                    else [
                        [0, 2200, [[0, "Tu"], [300, " historia"], [900, " en"], [1200, " vídeo"]]]
                    ]
                ),
                style,
                layout,
            )
            filters += ",setpts=PTS+0.5/TB,ass=clip.ass"
        cmd = [
            ff,
            "-v",
            "error",
            "-ss",
            str(start),
            "-i",
            src,
            "-vf",
            filters + resize(proxy(size)),
            "-frames:v",
            "1",
            "-f",
            "image2pipe",
            "-vcodec",
            "png",
            "-",
        ]
        return sp.run(cmd, cwd=tmp, capture_output=True, creationflags=sp.CREATE_NO_WINDOW).stdout


class Studio(Workspace, QWidget):
    def __init__(self):
        super().__init__()
        from PySide6.QtGui import QFontDatabase

        for fontfile in ("segoeui.ttf", "segoeuib.ttf", "seguisb.ttf", "seguisym.ttf"):
            QFontDatabase.addApplicationFont(str(Path(os.environ["WINDIR"]) / "Fonts" / fontfile))
        self.setWindowTitle("AutoClip Studio   ·   1.4")
        self.setWindowIcon(icon("logo"))
        self.src = work / "media09/intro.mp4"
        self.busy = False
        self.mixpanel = None
        self.cache = {}
        self.views = {}
        self.cuts = {}
        self.tracks = {}
        self.scratch = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.viewjob = None
        self.timer = QTimer(self, singleShot=True, interval=230)
        self.timer.timeout.connect(self.refresh)
        from diseno import build

        build(self)
        preferencias.restore(self)

    def output_format(self):
        return self.shape.currentIndex(), self.quality.currentIndex()

    def format_label(self):
        i, j = self.output_format()
        if i == 4:
            return "Resolución original"
        w, h = list(FORMATS.values())[i]
        if j:
            w, h = w * 2 // 3, h * 2 // 3
        return f"{w} × {h}  ·  " + self.shape.currentText().split("·")[-1].strip()

    def montage_key(self):
        key = self.key()
        return key[:5] + key[6:]

    def view_key(self):
        return (
            self.key(),
            self.mode.currentIndex(),
            self.sound,
            self.visual(),
            self.output_format(),
            self.ambient.currentData(),
            self.dub.isChecked(),
        )

    def dubbing(self, on):
        self.ambient.setEnabled(on)
        self.language.refresh()
        self.tabs.setCurrentIndex(0)
        self.updateview()

    def applystyle(self):
        font, self.color, size = PRESETS[self.preset.currentText()]
        self.face.setCurrentText(font)
        self.sizebar.setValue(size)
        self.upper.setChecked(self.preset.currentText() == "Gaming")
        self.paintcolor()

    def paintcolor(self):
        self.swatch.setText("Resaltado     " + self.color)
        self.swatch.setStyleSheet(
            "border:1px solid #394353;border-left:12px solid " + self.color + ";border-radius:5px"
        )
        self.updateview()

    def pick(self):
        c = QColorDialog.getColor(QColor(self.color), self)
        if c.isValid():
            self.color = c.name()
            self.paintcolor()

    def settings(self):
        return (
            self.face.currentText(),
            self.color,
            self.sizebar.value(),
            self.heightbar.value(),
            self.motion.isChecked(),
            self.upper.isChecked(),
        )

    def mix(self):
        if self.mixpanel is None:
            self.mixpanel = Mixer(self)
            self.tabs.addTab(self.mixpanel, "Audio")
        self.tabs.setCurrentWidget(self.mixpanel)
        self.inspector.verticalScrollBar().setValue(0)

    def choose(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Importar vídeos", "", "Vídeos (*.mp4 *.mkv *.mov *.webm *.avi *.m4v)"
        )
        for path in paths:
            self.library.remember(Path(path), False)
        if paths:
            self.activate_media(Path(paths[0]))

    def reset_workspace(self):
        self.editor.unload()
        self.editor.scope = None
        self.editor.version = None

    def activate_media(self, path):
        if self.busy or path == self.src:
            return
        if not path.is_file():
            self.status.setText("No se encontró el vídeo.")
            return
        self.reset_workspace()
        self.src = path
        self.filename.setText(
            self.filename.fontMetrics().elidedText(path.name, Qt.ElideMiddle, 260)
        )
        self.filename.setToolTip(path.name)
        self.start.setValue(0)
        from partes import probe

        try:
            length, has_audio = probe(self.src)
            if not has_audio and not self.script.toPlainText().strip():
                self.subs.setChecked(False)
                self.trim.setChecked(False)
                self.dub.setChecked(False)
            self.length.setValue(min(15, length / 1000))
        except Exception:
            self.length.setValue(15)
        self.updateview()

    def updateview(self, *_):
        if hasattr(self, "editor"):
            self.library.remember(self.src)
            self.media_select.setCurrentIndex(self.media_select.findData(str(self.src)))
            v = self.sound[0]
            if self.dub.isChecked():
                v = voice_for(self.language.currentData(), v)
            name = next(n for n, k in VOICES.items() if k == v)
            self.soundlabel.setText(name + f"  /  {self.sound[1]:.2f} ×")
            self.editor.sync()
            self.sheet.request()
            self.sizeinfo.setText(self.format_label())
            self.mode.setEnabled(self.shape.currentIndex() != 4)
            self.quality.setEnabled(self.shape.currentIndex() != 4)
            active = self.cache.get(self.key(), (None, None))[1]
            self.note.setText(
                ("Editor  ·  " + str(len(active)) + " frases")
                if active and self.subs.isChecked()
                else ("Texto de muestra" if self.subs.isChecked() else "Vista sin subtítulos")
            )
            if self.dub.isChecked():
                v = voice_for(self.language.currentData(), self.sound[0])
                name = next(n for n, k in VOICES.items() if k == v)
                self.note.setText(
                    self.language.currentText()
                    + "  ·  "
                    + name
                    + "  ·  "
                    + self.ambient.currentText()
                )
            if self.editor.loaded is None:
                self.timer.start()

    def refresh(self):
        if self.viewjob and self.viewjob.isRunning():
            return self.timer.start()
        if self.editor.loaded is not None:
            return
        at = self.start.value() + self.editor.track.position / 1000
        args = (
            self.src,
            at,
            self.subs.isChecked(),
            self.settings(),
            self.mode.currentIndex(),
            self.visual(),
            self.output_format(),
            self.editor.cues,
            self.editor.track.position,
        )
        self.viewjob = Job(lambda: preview(*args))
        self.viewjob.ready.connect(self.showframe)
        self.viewjob.start()

    def showframe(self, data):
        if self.editor.loaded is not None:
            return
        self.pix = QPixmap()
        if isinstance(data, bytes) and self.pix.loadFromData(data):
            self.rescale()
        else:
            self.image.setText("Revisa el vídeo y el inicio.")

    def rescale(self):
        if hasattr(self, "pix") and not self.pix.isNull():
            self.image.setPixmap(
                self.pix.scaled(self.image.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if hasattr(self, "library"):
            self.library.setVisible(self.width() >= 1060)
            self.media_select.setVisible(self.width() < 1060)
            self.filename.setVisible(self.width() >= 1060)
            self.editor.tight(self.width() < 1050)
            self.inspector.setFixedWidth(362 if self.width() > 1050 else 318)
            if self.editor.loaded is not None:
                self.editor.draw()
                return
        self.rescale()

    def key(self):
        return (
            self.src,
            self.start.value(),
            self.length.value(),
            self.script.toPlainText().strip(),
            self.trim.isChecked(),
            self.language.currentData(),
        ) + (self.sound[:2] if self.script.toPlainText().strip() else ())

    def lock(self, busy):
        self.ribbon.setEnabled(not busy)
        self.tools.setEnabled(not busy)
        self.busy = busy
        self.progress.setVisible(busy)
        for w in self.findChildren(QFrame, "panel"):
            w.setEnabled(not busy)
        self.project.setEnabled(not busy)
        self.hist.setEnabled(not busy)
        self.editor.setEnabled(not busy)
        self.library.setEnabled(not busy)
        self.media_select.setEnabled(not busy)
        if busy:
            self.editor.player.pause()
        self.export.setEnabled(not busy)
        self.scan.setEnabled(not busy)

    def search(self):
        try:
            stat = self.src.stat()
        except OSError:
            QMessageBox.warning(self, "AutoClip", "Vuelve a seleccionar el vídeo.")
            return
        key = (self.src, stat.st_size, stat.st_mtime_ns, self.language.currentData())
        if self.recent and self.recent[0] == key:
            self.showmoments(self.recent[1])
            return
        self.scan_key = key
        self.lock(True)
        self.cancel.show()
        self.scan.hide()
        self.status.setText("Analizando el archivo completo…")
        job = Job(lambda: analyze(key[0], job.progress.emit, job.isInterruptionRequested, key[3]))
        self.job = job
        job.progress.connect(self.status.setText)
        job.ready.connect(self.scanned)
        job.start()

    def stopscan(self):
        self.job.requestInterruption()
        self.status.setText("Cancelando análisis…")

    def scanned(self, result):
        self.lock(False)
        self.cancel.hide()
        self.scan.show()
        if isinstance(result, InterruptedError) or self.job.isInterruptionRequested():
            self.status.setText("Análisis cancelado.")
            return
        if isinstance(result, Exception):
            self.status.setText("No se pudo completar el análisis.")
            QMessageBox.warning(self, "AutoClip", str(result))
            return
        self.recent = (self.scan_key, result)
        self.status.setText("Análisis listo. Puedes volver a abrir las sugerencias.")
        self.showmoments(result)

    def showmoments(self, data):
        dialog = Moments(self, data)
        if dialog.exec():
            if dialog.batch:
                batch = Batch(self, dialog.batch, data)
                batch.exec()
                batch.deleteLater()
                dialog.deleteLater()
                return
            _, a, d, title, why, spoken = dialog.selected
            self.start.setValue(a)
            self.length.setValue(d)
            script = bool(self.script.toPlainText().strip())
            has_voice = spoken or any(x < a + d and y > a for x, y, _ in data[3])
            self.subs.setChecked(script or has_voice)
            if not has_voice and not script:
                self.trim.setChecked(False)
            self.status.setText(
                "Recorte seleccionado · "
                + title
                + ("   /   Narración personalizada activa" if script else "")
            )
            if dialog.review:
                self.review()
        dialog.deleteLater()

    def review(self, play=True):
        if self.busy:
            return
        if self.editor.invalid:
            self.tabs.setCurrentWidget(self.editor.caption_page)
            return
        self.editor.player.pause()
        self.autoplay = play
        key = self.key()
        _, cues = self.cache.get(key, (None, None))
        path = self.views.get(self.view_key())
        if path and (cues or not (self.subs.isChecked() or self.dub.isChecked())):
            return self.open_editor(path, cues)
        path = Path(self.scratch.name) / (
            "preview" + str(len(list(Path(self.scratch.name).glob("*.mp4")))) + ".mp4"
        )
        captions = self.subs.isChecked()
        self.lock(True)
        self.status.setText(
            "Preparando el reproductor…"
            + ("   ·   Subtítulos: " + self.language.currentText() if captions else "")
        )
        self.pending = path
        mode = self.mode.currentIndex()
        sound = self.sound
        visual = self.visual()
        ambient = self.ambient.currentData()
        fmt = self.output_format()
        dub = self.dub.isChecked()
        self.job = Job(
            lambda: render(
                key[0],
                path,
                *key[1:4],
                captions,
                edited=cues,
                prepare=True,
                allow_empty=not dub,
                fmt=fmt,
                dub=dub,
                ambient=ambient,
                language=key[5],
                trim=key[4],
                mode=mode,
                settings=sound,
                visual=visual,
            )
        )
        self.job.ready.connect(self.prepared)
        self.job.start()

    def prepared(self, result):
        self.lock(False)
        if isinstance(result, Exception):
            self.status.setText("Comprueba el recorte y la pista de audio.")
            QMessageBox.warning(self, "AutoClip", str(result))
            return
        cues, device = result
        silent = self.subs.isChecked() and not cues
        if silent:
            self.subs.setChecked(False)
            cues = None
        self.views[self.view_key()] = self.pending
        self.cache[self.key()] = (self.pending, cues)
        self.open_editor(self.pending, cues)
        if silent:
            self.status.setText("No se detectó voz. Puedes continuar sin subtítulos.")

    def open_editor(self, path, cues):
        self.timer.stop()
        self.editor.attach(path, cues, self.autoplay)
        if not self.dub.isChecked():
            self.note.setText(
                f"{len(cues)} frases" if cues and self.subs.isChecked() else "Vista sin subtítulos"
            )
        self.status.setText(
            "Listo   ·   Ctrl+S guarda el proyecto. Los cambios se incluyen al exportar."
        )

    def save(self):
        if self.editor.invalid:
            self.tabs.setCurrentWidget(self.editor.caption_page)
            return
        self.editor.player.pause()
        path = QFileDialog.getSaveFileName(
            self, "Exportar con nombre nuevo", "Clip.mp4", "Vídeo (*.mp4)"
        )[0]
        if not path:
            return
        self.target = path
        args = (
            self.src,
            path,
            self.start.value(),
            self.length.value(),
            self.script.toPlainText().strip(),
            self.subs.isChecked(),
            self.settings(),
            self.cache.get(self.key(), (None, None))[1],
        )
        self.lock(True)
        self.status.setText("Procesando el clip en este equipo…")
        mode = self.mode.currentIndex()
        trim = self.trim.isChecked()
        sound = self.sound
        visual = self.visual()
        language = self.language.currentData()
        ambient = self.ambient.currentData()
        fmt = self.output_format()
        dub = self.dub.isChecked()
        parts = self.cuts.get(self.montage_key())
        tracks = self.tracks.get(self.montage_key(), [])
        self.job = Job(
            lambda: render(
                *args,
                fmt=fmt,
                dub=dub,
                ambient=ambient,
                parts=parts,
                tracks=tracks,
                language=language,
                trim=trim,
                mode=mode,
                settings=sound,
                visual=visual,
            )
        )
        self.job.ready.connect(self.done)
        self.job.start()

    def done(self, result):
        self.lock(False)
        if isinstance(result, Exception):
            self.status.setText("Exportación interrumpida")
            QMessageBox.warning(self, "AutoClip", str(result))
        else:
            record([self.target])
            self.status.setText(
                "Vídeo guardado"
                + (
                    "   ·   Subtítulos y SRT   /   " + result.upper()
                    if result and self.subs.isChecked()
                    else ("   ·   SRT guardado" if self.subs.isChecked() else "")
                )
            )

    def closeEvent(self, e):
        if self.busy:
            e.ignore()
            self.status.setText("Espera a que termine la exportación.")
            return
        if self.mixpanel is not None:
            if self.mixpanel.busy:
                e.ignore()
                self.status.setText("Espera a que termine la prueba de voz.")
                return
            self.mixpanel.reject()
        preferencias.save(self)
        self.closing = True
        self.editor.shutdown()
        self.sheet.kill()
        self.sheet.waitForFinished(1500)
        self.timer.stop()
        if self.viewjob:
            self.viewjob.wait()
        if hasattr(self, "job"):
            self.job.wait()
        self.scratch.cleanup()
        e.accept()


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    w = Studio()
    w.show()
    if "--self-test" in sys.argv:
        from recursos import STATE

        def verify():
            if hasattr(w, "pix") and not w.pix.isNull():
                w.grab().save(str(STATE / "prueba.png"))
                (STATE / "prueba.txt").write_text("OK 1.4 " + codec(ff))
                w.close()
            else:
                QTimer.singleShot(250, verify)

        QTimer.singleShot(800, verify)
        QTimer.singleShot(30000, app.quit)
    app.exec()
