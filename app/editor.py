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
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from biblioteca import Zoom
from frases import Captions
from linea import Timeline, clock
from pistas import Session
from sonorizar import Monitor


class Editor(QWidget, Captions):
    def __init__(self, studio):
        super().__init__(studio)
        self.studio = studio
        self.screen = studio.image
        self.invalid = False
        self.loaded = None
        self.scope = None
        self.version = None
        self.closing = False
        self.ended = False
        self.original = []
        self.cues = []
        self.theme = studio.settings()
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
        outer.setContentsMargins(0, 0, 0, 0)

        def button(row, name, fn):
            w = QPushButton(name)
            w.setAutoDefault(False)
            w.clicked.connect(fn)
            row.addWidget(w)
            return w

        self.caption_page = QWidget()
        self.caption_page.setObjectName("tab")
        studio.tabs.addTab(self.caption_page, "Texto")
        side = QVBoxLayout(self.caption_page)
        side.setContentsMargins(0, 6, 0, 0)
        self.generate = button(side, "Generar subtítulos", self.generate_text)
        self.table = QTableWidget(0, 3)
        t = self.table
        t.setShowGrid(False)
        t.verticalHeader().hide()
        t.setAlternatingRowColors(True)
        t.setHorizontalHeaderLabels(["Inicio", "Fin", "Texto"])
        t.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        t.verticalHeader().setDefaultSectionSize(42)
        t.setColumnWidth(0, 56)
        t.setColumnWidth(1, 56)
        t.setSelectionBehavior(QAbstractItemView.SelectRows)
        t.setSelectionMode(QAbstractItemView.SingleSelection)
        t.setStyleSheet(
            "QTableWidget{background:#121925;alternate-background-color:#18202d;border:none;selection-background-color:#35446a;selection-color:white} QHeaderView::section{background:#202a3b;color:#bfc5de;padding:7px;border:none} QLineEdit{background:#353957;color:white}"
        )
        side.addWidget(t)
        t.cellClicked.connect(self.jump)
        t.cellChanged.connect(self.changed)
        tools = QHBoxLayout()
        side.addLayout(tools)
        button(tools, "+ Frase", self.add)
        button(tools, "Eliminar", self.remove)
        tools.addStretch()
        button(tools, "Restaurar", self.reset)
        button(side, "Guardar SRT", self.save_srt)
        self.message = studio.status
        tools = QHBoxLayout()
        outer.addLayout(tools)
        self.play = button(tools, "Reproducir", self.toggle)
        self.play.setObjectName("primary")
        self.time = QLabel("00:00")
        tools.addWidget(self.time)
        self.mute = button(tools, "Silenciar", self.sound)
        self.track = Timeline(self)
        self.track.frames = []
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
        tools.addStretch()
        button(tools, "+ Audio", self.monitor.add)
        for name, code in [
            ("Cortar", "split"),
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

        self.zoom = Zoom(self.track, tools)
        outer.addWidget(self.zoom)
        self.track.setToolTip(
            "Arrastra para mover · Clic derecho para recortar · Doble clic en audio para volumen"
        )
        self.track.setContextMenuPolicy(Qt.CustomContextMenu)
        self.track.customContextMenuRequested.connect(self.menu)

    def tight(self, compact):
        self.zoom.slider.setFixedWidth(52 if compact else 88)
        self.setStyleSheet(
            "QPushButton{padding:5px 6px;font-size:12px} QLabel{font-size:11px}" if compact else ""
        )

    def menu(self, point):
        from PySide6.QtWidgets import QMenu

        menu = QMenu(self)
        for label, op in [
            ("Recortar inicio aquí", "in"),
            ("Recortar fin aquí", "out"),
            ("Restaurar vídeo", "reset"),
        ]:
            menu.addAction(label, lambda checked=False, op=op: self.track.edit(op))
        menu.exec(self.track.mapToGlobal(point))

    def generate_text(self):
        self.studio.subs.setChecked(True)
        self.studio.review(False)

    def unload(self):
        self.loaded = None
        self.player.stop()
        self.player.setSource(QUrl())
        self.frame = None
        self.ended = False

    def sync(self):
        s = self.studio
        key = s.key()
        scope = s.montage_key()
        if self.loaded is not None and self.loaded != s.view_key():
            self.unload()
        if scope != self.scope:
            self.scope = scope
            t = self.track
            Session.__init__(t, s.tracks.get(scope, []))
            t.initial = s.cuts.get(scope)
            t.load(round(s.length.value() * 1000))
            self.zoom.slider.setValue(1)
            self.update_clock()
        self.theme = s.settings()
        if self.version != key:
            self.version = key
            self.populate(s.cache.get(key, (None, None))[1])
        self.track.update()
        if self.loaded is not None:
            self.draw()

    def populate(self, cues):
        self.original = cues or []
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        for cue in self.original:
            self.insert(self.table.rowCount(), cue)
        self.table.blockSignals(False)
        self.changed(initial=True)
        self.generate.setVisible(not self.original)
        if not self.original:
            self.message.setText(
                "Arrastra la regla para buscar   ·   S corta   ·   Clic derecho para recortar   ·   Ctrl+S guarda"
            )
        self.table.setVisible(bool(self.original))

    def attach(self, path, cues, play):
        self.populate(cues)
        self.loaded = self.studio.view_key()
        self.resume = play
        self.ended = False
        self.player.setSource(QUrl.fromLocalFile(str(path.resolve())))

    def duration(self, n):
        if not n or self.loaded is None:
            return
        t = self.track
        if abs(n - t.source) > 100:
            if t.parts == [[0, t.source]]:
                t.parts = [[0, n]]
                t.source = n
            elif any(b > n + 100 for _, b in t.parts):
                self.message.setText(
                    "El recorte cambió la duración. Restaura el vídeo con clic derecho antes de editar."
                )
                self.resume = False
        self.player.setPosition(min(n - 1, t.position))
        if self.resume:
            self.resume = False
            self.player.play()

    def update_clock(self):
        t = self.track
        self.time.setText(clock(t.output_time()) + " / " + clock(t.total()))

    def shutdown(self):
        self.closing = True
        self.monitor.sync()
        self.unload()

    def playing(self):
        return self.player.playbackState() == QMediaPlayer.PlayingState

    def toggle(self):
        if self.loaded is None:
            self.studio.review(True)
            return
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
        t = self.track
        self.studio.cuts[self.scope] = (
            None if t.parts == [[0, t.source]] else [part[:] for part in t.parts]
        )
        self.studio.tracks[self.scope] = t.data()
        self.update_clock()
        self.message.setText(
            f"{len(t.parts)} tramos · {len(t.clips)} audios añadidos · Ctrl+S para guardar proyecto"
        )

    def seek_source(self, ms):
        self.track.position = ms
        self.track.update()
        self.update_clock()
        if self.loaded is None:
            self.studio.timer.start()
            return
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
        if self.closing or self.loaded is None:
            return
        t = self.track
        if t.parts:
            t.position = pos
            t.update()
            self.monitor.sync()
            if self.playing() and pos >= t.parts[t.current][1] and not self.ended:
                self.advance()
        self.update_clock()
        if self.playing():
            self.zoom.ensureVisible(
                88 + round(t.output_time() * (t.width() - 98) / max(1, t.total())), 30
            )
        self.draw()

    def received(self, frame):
        if self.loaded is not None and frame.isValid():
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
            if not self.studio.subs.isChecked() or not a <= pos < b:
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
