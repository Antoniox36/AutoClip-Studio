from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from linea import Timeline, clock
from montaje import rearrange
from sonorizar import Monitor
from studio import as_srt, phrase


def retime(a, b, text, original=None):
    parts = text.split()
    if original:
        x, y, words = original
        if (a, b, text) == (x, y, phrase(words)):
            return original
        if len(parts) == len(words):
            return [
                a,
                b,
                [
                    [a + round((t - x) * (b - a) / max(1, y - x)), (" " if i else "") + parts[i]]
                    for i, (t, _) in enumerate(words)
                ],
            ]
    return [
        a,
        b,
        [[a + (b - a) * i // len(parts), (" " if i else "") + p] for i, p in enumerate(parts)],
    ]


class Editor(QDialog):
    def __init__(self, parent, path, cues, style, parts=None, tracks=()):
        super().__init__(parent)
        self.setWindowTitle("AutoClip Studio   /   Revisar clip")
        self.resize(min(1120, max(810, parent.width() - 40)), min(860, parent.height()))
        self.original = cues or []
        self.result_cues = None
        self.result_parts = None
        self.closing = False
        self.ended = False
        self.theme = style
        self.dirty = False
        self.frame = None
        self.active = -1
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.sink = QVideoSink(self)
        self.player.setVideoSink(self.sink)
        self.sink.videoFrameChanged.connect(self.received)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 18, 20, 18)

        def button(row, name, fn):
            w = QPushButton(name)
            w.setAutoDefault(False)
            w.clicked.connect(fn)
            row.addWidget(w)
            return w

        head = QHBoxLayout()
        outer.addLayout(head)
        title = QLabel("Montaje multipista" if cues else "Montaje")
        title.setObjectName("brand")
        head.addWidget(title)
        head.addStretch()

        if cues:
            button(head, "Guardar SRT", self.save_srt)
        button(head, "Cancelar", self.reject)
        button(head, "Aplicar cambios", self.apply).setObjectName("primary")
        body = QHBoxLayout()
        outer.addLayout(body, 1)
        body.setSpacing(18)
        self.screen = QLabel("Cargando…")
        self.screen.setAlignment(Qt.AlignCenter)
        self.screen.setStyleSheet("background:#090a10;border-radius:10px")
        self.screen.setMinimumSize(200, 180)
        self.screen.setSizePolicy(
            self.screen.sizePolicy().Policy.Ignored, self.screen.sizePolicy().Policy.Ignored
        )
        body.addWidget(self.screen, 4)
        self.table = QTableWidget(0, 3)
        if cues:
            side = QVBoxLayout()
            body.addLayout(side, 7)
            side.addWidget(QLabel("Tiempos del clip original · Doble clic para editar."))
            t = self.table
            t.setShowGrid(False)
            t.verticalHeader().hide()
            t.setAlternatingRowColors(True)
            t.setHorizontalHeaderLabels(["Inicio (s)", "Fin (s)", "Texto"])
            t.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
            t.verticalHeader().setDefaultSectionSize(42)
            t.setColumnWidth(0, 78)
            t.setColumnWidth(1, 78)
            t.setSelectionBehavior(QAbstractItemView.SelectRows)
            t.setSelectionMode(QAbstractItemView.SingleSelection)
            t.setStyleSheet(
                "QTableWidget{background:#121925;alternate-background-color:#18202d;border:none;selection-background-color:#35446a;selection-color:white} QHeaderView::section{background:#202a3b;color:#bfc5de;padding:7px;border:none} QLineEdit{background:#353957;color:white}"
            )
            side.addWidget(t)
            for cue in cues:
                self.insert(t.rowCount(), cue)
            t.cellClicked.connect(self.jump)
            t.cellChanged.connect(self.changed)
            tools = QHBoxLayout()
            side.addLayout(tools)
            button(tools, "+ Frase", self.add)
            button(tools, "Eliminar", self.remove)
            tools.addStretch()
            button(tools, "Restaurar", self.reset)
            helptext = QLabel(
                "Arrastra los clips para moverlos. Doble clic en audio para ajustar el volumen. Usa la regla para avanzar."
            )
            helptext.setWordWrap(True)
            helptext.setObjectName("dim")
            side.addWidget(helptext)
        self.message = QLabel("")
        self.message.setObjectName("tag")
        outer.addWidget(self.message)
        row = QHBoxLayout()
        outer.addLayout(row)
        self.play = button(row, "Reproducir", self.toggle)
        self.play.setMinimumWidth(108)
        self.time = QLabel()
        row.addWidget(self.time)
        row.addStretch()
        self.mute = button(row, "Silenciar", self.sound)
        self.track = Timeline(self, parts, tracks)
        outer.addWidget(self.track)
        self.track.setFocus()
        self.monitor = Monitor(self)
        self.player.playbackStateChanged.connect(lambda _: self.monitor.sync())
        self.track.setFocusPolicy(Qt.StrongFocus)
        from PySide6.QtGui import QShortcut

        for key, op in [
            ("Ctrl+Z", "undo"),
            ("Ctrl+Y", "redo"),
            ("S", "split"),
            ("Delete", "delete"),
        ]:
            shortcut = QShortcut(key, self.track)
            shortcut.setContext(Qt.WidgetShortcut)
            shortcut.activated.connect(lambda code=op: self.track.edit(code))
        shortcut = QShortcut("Space", self.track)
        shortcut.setContext(Qt.WidgetShortcut)
        shortcut.activated.connect(self.toggle)
        self.track.seek.connect(self.seek_source)
        self.track.modified.connect(self.on_edit)
        self.track.hint.connect(self.message.setText)
        tools = QHBoxLayout()
        outer.addLayout(tools)
        tools.setSpacing(5)
        button(tools, "+ Audio", self.monitor.add).setObjectName("primary")
        tools.addStretch()
        for name, code in [
            ("Cortar", "split"),
            ("Inicio aquí", "in"),
            ("Fin aquí", "out"),
            ("Quitar", "delete"),
            ("Deshacer", "undo"),
            ("Rehacer", "redo"),
        ]:
            w = button(tools, name, lambda _, op=code: self.track.edit(op))
            w.setToolTip(
                {
                    "left": "Mover el segmento a la izquierda",
                    "right": "Mover el segmento a la derecha",
                    "reset": "Restaurar el montaje completo",
                    "delete": "Quitar el segmento seleccionado",
                }.get(code, name)
            )
            w.setStyleSheet(
                "QPushButton{padding:6px 8px;background:transparent;border:none} QPushButton:hover{background:#283649}"
            )
        self.player.mediaStatusChanged.connect(self.media_state)
        self.player.durationChanged.connect(self.duration)
        self.player.positionChanged.connect(self.tick)
        self.player.playbackStateChanged.connect(
            lambda _: self.play.setText("Pausa" if self.playing() else "Reproducir")
        )
        self.player.errorOccurred.connect(
            lambda *_: self.message.setText(self.player.errorString())
        )
        self.player.setSource(QUrl.fromLocalFile(str(path.resolve())))
        self.duration(self.player.duration())

    def duration(self, n):
        first = not self.track.parts
        self.track.load(n)
        if first and self.track.parts:
            self.player.setPosition(self.track.position)
        self.changed(initial=True)
        self.tick(self.player.position())

    def insert(self, i, cue):
        a, b, w = cue
        self.table.insertRow(i)
        for j, v in enumerate((f"{a / 1000:.3f}", f"{b / 1000:.3f}", phrase(w))):
            cell = QTableWidgetItem(v)
            if j == 2:
                cell.setData(Qt.UserRole, cue)
            self.table.setItem(i, j, cell)

    def rows(self):
        result = []
        for i in range(self.table.rowCount()):
            cells = [self.table.item(i, j) for j in range(3)]
            try:
                a, b = (round(float(c.text().replace(",", ".")) * 1000) for c in cells[:2])
            except (ValueError, OverflowError):
                raise ValueError(f"Fila {i + 1} · Escribe los tiempos en segundos.")
            text = " ".join(cells[2].text().split())
            if not text or len(text) > 90:
                raise ValueError(f"Fila {i + 1} · Escribe entre 1 y 90 caracteres.")
            if a < 0 or b - a < 50 or (self.player.duration() and b > self.player.duration()):
                raise ValueError(f"Fila {i + 1} · Revisa la duración y los límites del clip.")
            if result and a < result[-1][1]:
                raise ValueError(f"Fila {i + 1} · Hay frases superpuestas o fuera de orden.")
            result.append(retime(a, b, text, cells[2].data(Qt.UserRole)))
        return result

    def changed(self, *_, initial=False):
        if not initial:
            self.dirty = True
        try:
            self.cues = self.rows()
            self.message.setText("Cambios pendientes" if self.dirty else "")
        except ValueError as e:
            self.cues = []
            self.message.setText(str(e))
        self.track.cues = self.cues
        self.track.update()
        self.draw()

    def add(self):
        if not self.valid():
            return
        pos = self.player.position()
        i = next((i for i, c in enumerate(self.cues) if c[1] > pos), len(self.cues))
        if i < len(self.cues) and self.cues[i][0] <= pos:
            i += 1
        a = max(pos, self.cues[i - 1][1] if i else 0)
        b = min(a + 1500, self.cues[i][0] if i < len(self.cues) else self.player.duration())
        if b - a < 50:
            self.message.setText("Deja un espacio libre entre frases para añadir texto.")
            return
        self.table.blockSignals(True)
        self.insert(i, [a, b, [[a, "Nueva frase"]]])
        self.table.blockSignals(False)
        self.changed()
        self.table.selectRow(i)
        self.jump(i)

    def remove(self):
        i = self.table.currentRow()
        if i >= 0 and self.table.rowCount() > 1:
            self.table.removeRow(i)
            self.changed()
        else:
            self.message.setText("Selecciona una fila y conserva al menos una frase.")

    def reset(self):
        if (
            QMessageBox.question(self, "Restaurar", "¿Descartar los cambios de esta revisión?")
            != QMessageBox.Yes
        ):
            return
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        for c in self.original:
            self.insert(self.table.rowCount(), c)
        self.table.blockSignals(False)
        self.changed()

    def valid(self):
        self.changed(initial=True)
        return bool(self.cues)

    def apply(self):
        if not self.track.parts:
            return
        if self.original and not self.valid():
            return
        if any(c.start >= self.track.total() for c in self.track.clips):
            self.message.setText(
                "Un audio quedó fuera del vídeo. Deshaz el recorte o amplía el montaje."
            )
            return
        self.result_tracks = self.track.data()
        self.result_cues = self.cues if self.original else None
        self.result_parts = (
            None if self.track.parts == [[0, self.track.source]] else self.track.parts
        )
        self.accept()

    def save_srt(self):
        if not self.valid():
            return
        dest = QFileDialog.getSaveFileName(
            self, "Guardar copia", "Subtítulos.srt", "Subtítulos (*.srt)"
        )[0]
        if dest:
            try:
                with Path(dest).open("x", encoding="utf8") as f:
                    f.write(as_srt(rearrange(self.cues, self.track.parts)))
                self.message.setText(
                    "SRT guardado. Aplica los cambios para exportarlos en el vídeo."
                )
            except OSError as e:
                self.message.setText("Usa un nombre nuevo. " + str(e)[:90])

    def reject(self):
        if (
            self.dirty
            and QMessageBox.question(self, "Cerrar", "¿Salir sin aplicar las correcciones?")
            != QMessageBox.Yes
        ):
            return
        super().reject()

    def done(self, r):
        self.closing = True
        self.monitor.sync()
        self.player.stop()
        self.player.setSource(QUrl())
        super().done(r)

    def playing(self):
        return self.player.playbackState() == QMediaPlayer.PlayingState

    def toggle(self):
        if self.playing():
            self.player.pause()
        else:
            if not self.track.parts:
                return
            if self.ended:
                self.track.select(0)
            elif (
                not self.track.parts[self.track.current][0]
                <= self.player.position()
                < self.track.parts[self.track.current][1]
            ):
                self.track.select(self.track.current)
            self.ended = False
            self.player.play()

    def sound(self):
        self.audio.setMuted(not self.audio.isMuted())
        self.monitor.sync()
        self.mute.setText("Activar audio" if self.audio.isMuted() else "Silenciar")

    def on_edit(self):
        self.dirty = True
        self.message.setText(
            f"{len(self.track.parts)} segmentos · {clock(self.track.total())} · Cambios pendientes"
        )

    def seek_source(self, ms):
        self.player.pause()
        self.ended = False
        self.player.setPosition(ms)
        self.tick(ms)

    def jump(self, i, *_):
        if i >= len(self.cues):
            return
        a, b, _ = self.cues[i]
        for j, (x, y) in enumerate(self.track.parts):
            if a < y and b > x:
                self.track.current = j
                self.seek_source(max(x, a))
                return
        self.message.setText("Esta frase está fuera del montaje.")

    def media_state(self, state):
        if not self.closing and state == QMediaPlayer.EndOfMedia and not self.ended:
            self.advance()

    def advance(self):
        t = self.track
        if t.current + 1 >= len(t.parts):
            self.ended = True
            self.player.pause()
            if t.parts:
                t.position = t.parts[-1][1]
                t.update()
        else:
            t.current += 1
            self.player.setPosition(t.parts[t.current][0])
            self.player.play()

    def tick(self, pos):
        if self.closing:
            return
        t = self.track
        if t.parts:
            t.position = pos
            t.update()
            self.monitor.sync()
            self.time.setText(
                clock(t.output_time()) + " / " + clock(t.total()) + "    ·    Origen " + clock(pos)
            )
            if self.playing() and pos >= t.parts[t.current][1] and not self.ended:
                self.advance()
        self.draw()

    def received(self, frame):
        if frame.isValid():
            self.frame = frame.toImage()
            self.draw()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if hasattr(self, "screen"):
            self.draw()

    def draw(self):
        if self.frame is None:
            return
        pix = QPixmap.fromImage(self.frame)
        pos = self.player.position()
        for i, (a, b, words) in enumerate(getattr(self, "cues", [])):
            if not a <= pos < b:
                continue
            if self.playing() and self.active != i:
                self.active = i
                self.table.selectRow(i)
            name, color, size, y, _, upper = self.theme
            texts = [w.strip().upper() if upper else w.strip() for _, w in words]
            font = QFont(name)
            font.setBold(True)
            font.setPixelSize(max(1, round(size * 0.84 * min(pix.width(), pix.height()) / 1080)))
            m = QFontMetricsF(font)
            width = lambda t: m.horizontalAdvance(" ".join(t))
            k = len(texts)
            if width(texts) > pix.width() * 0.8 and k > 1:
                k = min(range(1, k), key=lambda j: max(width(texts[:j]), width(texts[j:])))
            lines = [texts[:k]] + ([texts[k:]] if k < len(texts) else [])
            scale = min(1, pix.width() * 0.81 / max(1, max(map(width, lines))))
            painter = QPainter(pix)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.translate(pix.width() / 2, y * pix.height() / 1920)
            painter.scale(scale, scale)
            j = 0
            for l, line in enumerate(lines):
                x = -width(line) / 2
                for word in line:
                    path = QPainterPath()
                    path.addText(
                        x, (l - (len(lines) - 1) / 2) * m.height() + m.ascent() * 0.36, font, word
                    )
                    painter.strokePath(path, QPen(QColor("#101221"), 5))
                    painter.fillPath(
                        path,
                        QColor(
                            color
                            if words[j][0] <= pos < (words[j + 1][0] if j + 1 < len(words) else b)
                            else "#ffffff"
                        ),
                    )
                    x += width([word + " "])
                    j += 1
            painter.end()
            break
        self.screen.setPixmap(
            pix.scaled(self.screen.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )
