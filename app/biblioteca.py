"""Session media and a bounded contact sheet, generated outside the GUI thread."""

from pathlib import Path

from PySide6.QtCore import QProcess, QSize, Qt, Signal
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
)

from espacio import icon


class Library(QFrame):
    selected = Signal(object)

    def __init__(self, studio):
        super().__init__()
        self.setObjectName("library")
        self.setFixedWidth(194)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 14, 10, 10)
        label = QLabel("Medios")
        label.setObjectName("title")
        layout.addWidget(label)
        self.list = QListWidget()
        self.list.setIconSize(QSize(60, 48))
        self.list.setSpacing(2)
        self.list.itemClicked.connect(lambda item: self.selected.emit(Path(item.data(Qt.UserRole))))
        self.list.setTextElideMode(Qt.ElideMiddle)
        layout.addWidget(self.list)
        self.add = QPushButton("+  Importar vídeos")
        self.add.clicked.connect(studio.choose)
        layout.addWidget(self.add)
        self.items = {}
        self.setToolTip("Los archivos de esta sesión se conservan en su ubicación original.")

    def remember(self, path, active=True):
        key = str(path)
        if key not in self.items:
            item = QListWidgetItem(icon("film"), path.name)
            item.setData(Qt.UserRole, key)
            item.setToolTip(key)
            self.list.addItem(item)
            self.selector.addItem(path.name, key)
            self.items[key] = item
        if active:
            self.list.setCurrentItem(self.items[key])


class Sheet(QProcess):
    def __init__(self, studio, ff):
        super().__init__(studio)
        self.studio = studio
        self.ff = ff
        self.key = None
        self.finished.connect(self.collect)

    def request(self):
        s = self.studio
        key = (s.src, s.start.value(), s.length.value())
        if key == self.key:
            return
        if self.state() != QProcess.NotRunning:
            self.kill()
            return
        self.key = key
        s.editor.track.frames = []
        path, start, duration = key
        # Timestamp sampling is bounded to short intervals to avoid decoding long recordings.
        if duration > 120:
            duration = 1
        self.count = 10 if duration >= 2 else 1
        vf = f"fps={self.count / duration},scale=84:46:force_original_aspect_ratio=increase,crop=84:46,tile={self.count}x1:nb_frames={self.count}"
        self.start(
            str(self.ff),
            [
                "-v",
                "error",
                "-ss",
                str(start),
                "-t",
                str(duration),
                "-i",
                str(path),
                "-an",
                "-vf",
                vf,
                "-frames:v",
                "1",
                "-c:v",
                "png",
                "-f",
                "image2pipe",
                "-",
            ],
        )

    def collect(self, *_):
        if self.studio.closing:
            return
        pix = QPixmap()
        if pix.loadFromData(bytes(self.readAllStandardOutput())):
            self.studio.library.items[str(self.key[0])].setIcon(QIcon(pix.copy(0, 0, 84, 46)))
            track = self.studio.editor.track
            track.frames = [pix.copy(i * 84, 0, 84, 46) for i in range(self.count)]
            track.update()
        self.request()


class Zoom(QScrollArea):
    def __init__(self, track, row):
        super().__init__()
        self.setWidget(track)
        self.setFixedHeight(170)
        self.setFrameShape(QFrame.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(1, 8)
        self.slider.setFixedWidth(88)
        self.slider.setToolTip("Ampliar línea de tiempo")
        row.addWidget(QLabel("Zoom"))
        row.addWidget(self.slider)
        self.slider.valueChanged.connect(self.fit)
        self.setStyleSheet(
            "QScrollBar:horizontal{height:10px;background:#121724}QScrollBar::handle:horizontal{background:#44546a;border-radius:4px;min-width:25px}"
        )

    def fit(self):
        self.widget().resize(max(1, self.viewport().width()) * self.slider.value(), 154)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.widget() and hasattr(self, "slider"):
            self.fit()
