"""Millisecond partitioning and preview for whole-video exports."""

import re
import subprocess as sp

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from lotes import Batch
from momentos import FF


def probe(src, video=True):
    meta = sp.run(
        [FF, "-hide_banner", "-i", src],
        capture_output=True,
        timeout=12,
        creationflags=sp.CREATE_NO_WINDOW,
    ).stderr.decode(errors="replace")
    match = re.search(r"Duration: (\d+):(\d+):([\d.]+)", meta)
    if not match or (video and "Video:" not in meta):
        raise ValueError("No se pudo leer la duración del vídeo.")
    h, m, s = map(float, match.groups())
    return round((3600 * h + 60 * m + s) * 1000), "Audio:" in meta


def parts(total, value, count=False, tail=True):
    if value <= 0 or total <= 0:
        raise ValueError("Elige una duración válida.")
    n = value if count else (total + value * 1000 - 1) // (value * 1000)
    if n > 5000:
        raise ValueError("Aumenta la duración. Máximo 5000 partes por lote.")
    if count and n > 1 and total < n * 1000:
        raise ValueError("Elige menos partes para dejar al menos un segundo por clip.")
    edges = [i * total // n if count else min(total, i * value * 1000) for i in range(n + 1)]
    if not count and not tail and total % (value * 1000):
        edges.pop()
    return [(a / 1000, (b - a) / 1000) for a, b in zip(edges, edges[1:])]


class Split(QDialog):
    def __init__(self, parent, total, audio):
        super().__init__(parent)
        self.total = total
        self.audio = audio
        self.setWindowTitle("Dividir vídeo completo")
        self.setMinimumWidth(420)
        box = QVBoxLayout(self)
        box.setContentsMargins(22, 20, 22, 20)
        box.setSpacing(14)
        heading = QLabel("Dividir en partes")
        heading.setObjectName("brand")
        box.addWidget(heading)
        note = QLabel(
            f"Desde el inicio  ·  {total / 1000:g} s  ·  "
            + ("Con audio" if audio else "Sin pista de audio")
        )
        box.addWidget(note)
        row = QHBoxLayout()
        box.addLayout(row)
        self.kind = QComboBox()
        self.kind.addItems(["Segundos por clip", "Número de partes iguales"])
        row.addWidget(self.kind, 1)
        self.value = QSpinBox()
        self.value.setRange(1, 86400)
        self.value.setValue(60)
        row.addWidget(self.value)
        self.tail = QCheckBox("Incluir el último fragmento aunque sea más corto")
        self.tail.setChecked(True)
        box.addWidget(self.tail)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setObjectName("tag")
        box.addWidget(self.summary)
        note = QLabel(
            "Se conservan el encuadre y el estilo. Se usa el audio original sin recortar silencios. Puedes añadir narración por fila en la cola."
        )
        note.setWordWrap(True)
        box.addWidget(note)
        self.ok = QPushButton("Revisar lote")
        self.ok.setObjectName("primary")
        box.addWidget(self.ok)
        self.ok.clicked.connect(self.accept)
        self.kind.currentIndexChanged.connect(self.switch)
        self.tail.toggled.connect(self.refresh)
        self.value.valueChanged.connect(self.refresh)
        self.refresh()

    def switch(self, i):
        self.tail.setVisible(not i)
        self.value.setMaximum(5000 if i else 86400)
        self.value.setValue(max(1, min(10, self.total // 1000)) if i else 60)
        self.refresh()

    def refresh(self, *_):
        self.ranges = []
        try:
            self.ranges = parts(
                self.total,
                self.value.value(),
                bool(self.kind.currentIndex()),
                self.tail.isChecked(),
            )
            if not self.ranges:
                raise ValueError("Incluye el último fragmento o reduce la duración.")
            a, d = self.ranges[-1]
            text = f"{len(self.ranges)} clips  ·  Último de {d:g} s  ·  Total {a + d:.3f} s"
        except ValueError as exc:
            text = str(exc)
        self.ok.setEnabled(bool(self.ranges))
        self.summary.setText(text)


def split_video(parent):
    if parent.busy:
        return
    try:
        total, audio = probe(parent.src)
    except (OSError, ValueError, sp.TimeoutExpired) as exc:
        QMessageBox.warning(parent, "Dividir", str(exc))
        return
    dlg = Split(parent, total, audio)
    if dlg.exec():
        rows = [(0, a, d, f"Parte {i:02d}", "", audio) for i, (a, d) in enumerate(dlg.ranges, 1)]
        batch = Batch(parent, rows, (None, None, None, []), continuous=True)
        batch.exec()
        batch.deleteLater()
    dlg.deleteLater()
