from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QWidget

from idiomas import SOURCES, targets


class Languages(QWidget):
    currentIndexChanged = Signal()

    def __init__(self, parent):
        super().__init__()
        self.dub = parent.dub
        self.source, self.target = QComboBox(), QComboBox()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        for widget, name in [(self.source, "Idioma del audio"), (self.target, "Idioma de salida")]:
            widget.setToolTip(name)
            widget.setAccessibleName(name)
            widget.setMinimumWidth(0)
            widget.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            layout.addWidget(widget, 1)
        for k, v in SOURCES.items():
            self.source.addItem(v, k)
        self.codes = list(SOURCES) + [s + "-" + targets(s) for s in SOURCES]
        self.source.currentIndexChanged.connect(self.refresh)
        self.target.currentIndexChanged.connect(lambda _: self.currentIndexChanged.emit())
        self.refresh()

    def refresh(self):
        code = self.source.currentData()
        translate = bool(self.target.currentData()) or self.dub.isChecked()
        self.target.blockSignals(True)
        self.target.clear()
        if not self.dub.isChecked():
            self.target.addItem("Original", "")
        dest = targets(code)
        self.target.addItem(SOURCES[dest], dest)
        self.target.setCurrentIndex(self.target.count() - 1 if translate else 0)
        self.target.blockSignals(False)
        self.currentIndexChanged.emit()

    def currentData(self):
        return self.source.currentData() + (
            "-" + self.target.currentData() if self.target.currentData() else ""
        )

    def currentText(self):
        return self.source.currentText() + " → " + self.target.currentText()

    def findData(self, code):
        return self.codes.index(code) if code in self.codes else -1

    def setCurrentIndex(self, i):
        src, _, target = self.codes[i].partition("-")
        self.source.setCurrentIndex(self.source.findData(src))
        self.target.setCurrentIndex(max(0, self.target.findData(target)))
