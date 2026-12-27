from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from momentos import rank
from studio import stamp


class Moments(QDialog):
    def __init__(self, parent, data):
        super().__init__(parent)
        self.data = data
        self.setWindowTitle("AutoClip Studio · Momentos")
        self.resize(970, 510)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(14)
        title = QLabel("Momentos sugeridos")
        title.setObjectName("brand")
        layout.addWidget(title)
        duration, _, levels, cues, warning = data
        summary = f"{stamp(round(duration * 1000))[:8]}   /   " + (
            "Voz reconocida"
            if cues
            else "Sonido sin voz reconocida"
            if levels.max() > 0.001
            else "Sin sonido detectable"
        )
        label = QLabel(summary + "   ·   " + (warning or "Análisis local del vídeo original"))
        label.setObjectName("tag")
        layout.addWidget(label)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.kind = QComboBox()
        self.kind.addItems(["Automático", "Conversación", "Imagen y sonido"])
        self.length = QComboBox()
        self.length.addItems(
            [
                "Duración adaptable",
                "≈ 15 segundos",
                "≈ 30 segundos",
                "≈ 45 segundos",
                "≈ 60 segundos",
            ]
        )
        row.addWidget(self.kind)
        row.addWidget(self.length)
        row.addStretch()
        self.table = t = QTableWidget(0, 5)
        t.setHorizontalHeaderLabels(["Puntos", "Inicio", "Duración", "Título sugerido", "Motivo"])
        t.verticalHeader().hide()
        t.verticalHeader().setDefaultSectionSize(54)
        t.setSelectionBehavior(QAbstractItemView.SelectRows)
        t.setSelectionMode(QAbstractItemView.MultiSelection)
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setStyleSheet(
            "QTableWidget{background:#191b25;gridline-color:#333849;selection-background-color:#5142a8;selection-color:white} QHeaderView::section{background:#272a39;color:#bfc5de;padding:7px;border:none}"
        )
        for i, w in enumerate([75, 102, 90]):
            t.setColumnWidth(i, w)
        for i in (3, 4):
            t.horizontalHeader().setSectionResizeMode(i, QHeaderView.Stretch)
        layout.addWidget(t)
        self.note = QLabel()
        self.note.setWordWrap(True)
        self.note.setObjectName("dim")
        layout.addWidget(self.note)
        buttons = QHBoxLayout()
        layout.addLayout(buttons)
        buttons.addStretch()
        for name, fn in [
            ("Cerrar", self.reject),
            ("Usar recorte", lambda: self.apply(False)),
            ("Reproducir y revisar", lambda: self.apply(True)),
        ]:
            btn = QPushButton(name)
            btn.clicked.connect(fn)
            buttons.addWidget(btn)
        btn.setObjectName("primary")
        self.batch = None
        allbtn = QPushButton("Todos")
        allbtn.clicked.connect(t.selectAll)
        buttons.insertWidget(0, allbtn)
        clear = QPushButton("Ninguno")
        clear.clicked.connect(t.clearSelection)
        buttons.insertWidget(1, clear)
        self.queue = QPushButton("Crear lote")
        buttons.insertWidget(2, self.queue)
        self.queue.setStyleSheet("background:#5142a8;font-weight:600")
        self.queue.clicked.connect(self.enqueue)
        t.itemSelectionChanged.connect(self.count)
        self.kind.currentIndexChanged.connect(self.refresh)
        self.length.currentIndexChanged.connect(self.refresh)
        t.cellDoubleClicked.connect(lambda *_: self.apply(True))
        self.refresh()

    def count(self):
        n = len(self.table.selectionModel().selectedRows())
        self.queue.setText(f"Crear lote ({n})")
        self.queue.setEnabled(n > 0)

    def enqueue(self):
        self.batch = [
            self.items[idx.row()]
            for idx in sorted(self.table.selectionModel().selectedRows(), key=lambda x: x.row())
        ]
        if self.batch:
            self.accept()

    def refresh(self):
        self.items = rank(self.data, self.kind.currentIndex(), self.length.currentIndex() * 15)
        t = self.table
        t.clearSelection()
        t.setRowCount(len(self.items))
        for i, (score, a, d, title, why, voice) in enumerate(self.items):
            for j, value in enumerate(
                (
                    str(score),
                    stamp(round(a * 1000))[:10].replace(",", "."),
                    f"{d:.1f} s",
                    title,
                    why,
                )
            ):
                cell = QTableWidgetItem(value)
                cell.setToolTip(value)
                if j < 3:
                    cell.setTextAlignment(Qt.AlignCenter)
                t.setItem(i, j, cell)
        t.setCurrentCell(0, 0)
        self.count()
        message = "Los puntos comparan momentos del mismo vídeo. Marca varias filas para el lote. Los botones individuales usan la última fila activa."
        if self.kind.currentIndex() == 1 and not any(v[-1] for v in self.items):
            message = "No se encontró conversación suficiente. Se muestran alternativas de imagen y sonido."
        if not self.items[0][0]:
            message = "No se detectaron cambios destacados. Puedes revisar una muestra del inicio."
        self.note.setText(message)

    def apply(self, review):
        if self.table.currentRow() < 0:
            return
        self.selected = self.items[self.table.currentRow()]
        self.review = review
        self.accept()
