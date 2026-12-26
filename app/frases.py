from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QMessageBox,
    QTableWidgetItem,
)

from montaje import rearrange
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


class Captions:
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
            if a < 0 or b - a < 50 or (self.track.source and b > self.track.source):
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
            self.message.clear()
            self.invalid = False
            if not initial:
                self.studio.cache[self.studio.key()] = (None, self.cues)
                if self.loaded is None:
                    self.studio.timer.start()
                if self.studio.dub.isChecked():
                    self.studio.views.pop(self.studio.view_key(), None)
                    self.unload()
                    self.message.setText("Pulsa reproducir para actualizar la voz.")
        except ValueError as e:
            self.invalid = True
            self.cues = []
            self.message.setText(str(e))
        self.track.cues = self.cues
        self.track.update()
        self.draw()

    def add(self):
        if not self.valid():
            return
        pos = self.track.position
        i = next((i for i, c in enumerate(self.cues) if c[1] > pos), len(self.cues))
        if i < len(self.cues) and self.cues[i][0] <= pos:
            i += 1
        a = max(pos, self.cues[i - 1][1] if i else 0)
        b = min(a + 1500, self.cues[i][0] if i < len(self.cues) else self.track.source)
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
                self.message.setText("SRT guardado.")
            except OSError as e:
                self.message.setText("Usa un nombre nuevo. " + str(e)[:90])
