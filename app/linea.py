"""Editable track. Clip-local times stay stable as the user changes playback order."""

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from montaje import validate


def clock(ms):
    s = ms // 1000
    return f"{s // 60:02d}:{s % 60:02d}.{ms // 100 % 10}"


from dataclasses import replace
from pathlib import Path

from PySide6.QtWidgets import QInputDialog

from pistas import Session


class Timeline(QWidget, Session):
    seek = Signal(int)
    modified = Signal()
    hint = Signal(str)

    def __init__(self, parent, parts=None, tracks=()):
        super().__init__(parent)
        Session.__init__(self, tracks)
        self.drag = None
        self.setMouseTracking(True)

        self.initial = parts
        self.cues = []
        self.setFixedHeight(154)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(
            "Arrastra clips para moverlos. Usa la regla para buscar. Doble clic en audio para ajustar el volumen."
        )
        self.setAccessibleName("Línea de tiempo del montaje")

    def load(self, duration):
        if duration <= 0 or self.parts:
            return
        self.source = duration
        try:
            self.parts = validate(self.initial, duration) if self.initial else [[0, duration]]
        except ValueError:
            self.parts = [[0, duration]]
            self.hint.emit("El clip cambió. Revisa los cortes antes de aplicar.")
        self.position = self.parts[0][0]
        self.update()

    def point(self, ms):
        if not self.parts:
            return
        ms = max(0, min(ms, self.total() - 1))
        for i, (a, b) in enumerate(self.parts):
            if ms < b - a:
                self.current = i
                self.position = a + ms
                self.seek.emit(self.position)
                self.update()
                return
            ms -= b - a

    def select(self, i):
        self.current = max(0, min(i, len(self.parts) - 1))
        self.position = self.parts[self.current][0]
        self.seek.emit(self.position)
        self.update()

    def edit(self, action):
        try:
            if self.apply_edit(action):
                if action not in ("undo", "redo") and any(
                    c.start >= self.total() for c in self.clips
                ):
                    self.restore(False)
                    self.future.clear()
                    self.hint.emit("Mueve primero los audios que quedarían fuera del montaje.")
                    return
                if self.selected is None:
                    self.select(self.current)
                else:
                    self.point(self.clips[self.selected].start)
                self.modified.emit()
                self.update()
        except ValueError as err:
            self.hint.emit(str(err))

    def add_clip(self, clip):
        self.record_add(clip)
        self.modified.emit()
        self.update()

    def at(self, x):
        return max(
            0, min(self.total() - 1, round((x - 88) * self.total() / max(1, self.width() - 98)))
        )

    def mousePressEvent(self, e):
        if not self.parts or e.button() != Qt.LeftButton:
            return
        x, y = e.position().toTuple()
        at = self.at(x)
        self.drag = None
        if y < 25:
            self.point(at)
            self.drag = ("seek",)
            return
        self.selected = None
        if y >= 86:
            for i in reversed(range(len(self.clips))):
                c = self.clips[i]
                if c.lane == int((y - 86) // 31) and c.start <= at < c.end:
                    self.selected = i
                    break
        self.point(at)
        if self.selected is not None or 25 <= y < 60:
            self.drag = ("move", x, at, self.state())
            self.setCursor(Qt.ClosedHandCursor)
        self.update()

    def mouseMoveEvent(self, e):
        x, y = e.position().toTuple()
        if not self.drag:
            self.setCursor(Qt.OpenHandCursor if 25 <= y < 60 or y >= 86 else Qt.PointingHandCursor)
            return
        at = self.at(x)
        if self.drag[0] == "seek":
            self.point(at)
            return
        _, origin, start, before = self.drag
        if abs(x - origin) < 4 and self.selected is None:
            return
        if self.selected is not None:
            c = before[2][self.selected]
            pos = min(self.total() - 1, max(0, c.start + at - start))
            self.clips[self.selected] = replace(c, start=pos, lane=int(y >= 117))
        else:
            self.parts = [p[:] for p in before[0]]
            self.current = before[1]
            target = 0
            while (
                target < len(self.parts) - 1 and at >= self.parts[target][1] - self.parts[target][0]
            ):
                at -= self.parts[target][1] - self.parts[target][0]
                target += 1
            self.reorder(target)
            self.position = (
                start - sum(b - a for a, b in before[0][: before[1]]) + self.parts[target][0]
            )
        self.update()

    def mouseReleaseEvent(self, e):
        if self.drag and self.drag[0] == "move":
            before = self.drag[3]
            if self.parts != before[0] or self.clips != before[2]:
                self.record(before)
                self.modified.emit()
        self.drag = None
        self.setCursor(Qt.OpenHandCursor)

    def mouseDoubleClickEvent(self, e):
        if self.selected is None or e.position().y() < 86:
            return
        self.drag = None
        i = self.selected
        c = self.clips[i]
        gain, ok = QInputDialog.getInt(self, "Nivel de audio", "Volumen (%)", c.gain, 0, 100)
        if ok:
            before = self.state()
            self.clips[i] = replace(c, gain=gain)
            self.record(before)
            self.modified.emit()
            self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#101620"))
        if not self.parts:
            return
        p.setFont(QFont("Segoe UI", 9))
        width = self.width() - 98
        scale = width / self.total()
        n = max(1, width // 118)
        for j in range(n + 1):
            x = 88 + width * j / n
            p.setPen(QColor("#293449"))
            p.drawLine(int(x), 19, int(x), 147)
            p.setPen(QColor("#a1b1c6"))
            p.drawText(int(min(x + 3, self.width() - 59)), 15, clock(round(j * self.total() / n)))
        for y, label in [(48, "Vídeo"), (77, "Texto"), (105, "Audio 1"), (136, "Audio 2")]:
            p.setPen(QColor("#b3c3da"))
            p.drawText(10, y, label)
            p.fillRect(88, y - 18, width, 23, QColor("#192332"))

        def block(start, end, y, h, color, title, active=False):
            w = max(1, (min(end, self.total()) - start) * scale - 3)
            rect = QRectF(88 + start * scale, y, w, h)
            p.setBrush(QColor(color))
            p.setPen(QPen(QColor("#89ffe2"), 2) if active else Qt.NoPen)
            p.drawRoundedRect(rect, 4, 4)
            if w > 25 and not (y == 26 and getattr(self, "frames", []) and w > 107):
                p.setPen(QColor("#f0f7ff"))
                p.drawText(
                    rect.adjusted(7, 0, -3, 0),
                    Qt.AlignVCenter,
                    p.fontMetrics().elidedText(title, Qt.ElideRight, int(w - 10)),
                )

        off = 0
        for i, (a, b) in enumerate(self.parts):
            active = i == self.current and self.selected is None
            block(
                off,
                off + b - a,
                26,
                32,
                "#18584e" if active else "#294669",
                f"{i + 1:02d}    {clock(a)} – {clock(b)}",
                active,
            )
            frames = getattr(self, "frames", [])
            if frames and b > a and (b - a) * scale > 110:
                x = 88 + off * scale
                n = int(((b - a) * scale - 8) // 53)
                for j in range(n):
                    frame = min(
                        len(frames) - 1, int((a + j * (b - a) / n) * len(frames) / self.source)
                    )
                    p.drawPixmap(round(x + 4 + j * 53), 29, 51, 26, frames[frame])
            for begin, end, words in self.cues:
                if end <= a:
                    continue
                if begin >= b:
                    break
                block(
                    off + max(begin, a) - a,
                    off + min(b, end) - a,
                    61,
                    22,
                    "#574a94",
                    "".join(w for _, w in words),
                )
            off += b - a
        for i, c in enumerate(self.clips):
            if c.start < self.total():
                block(
                    c.start,
                    c.end,
                    86 + c.lane * 31,
                    26,
                    "#205a82" if c.gain else "#39414b",
                    f"{c.gain}%   {Path(c.path).name}",
                    i == self.selected,
                )
        x = round(88 + self.output_time() * scale)
        p.setPen(QPen(QColor("#ffca75"), 2))
        p.drawLine(x, 21, x, 148)
        p.fillRect(x - 4, 20, 9, 5, QColor("#ffca75"))
