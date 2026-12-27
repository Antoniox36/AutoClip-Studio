import json
import os
import re
import subprocess as sp
import tempfile
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from acabado import record
from momentos import FF
from motor import Speech
from sonido import DEFAULT
from studio import render, stamp


def safe(text):
    return re.sub(r"[^\w -]+", "", text.strip()).strip()[:45].strip() or "Clip"


def folder(base, project):
    prefix = safe(project) + " · " + datetime.now().strftime("%Y-%m-%d %H-%M-%S")
    for i in range(1000):
        path = Path(base) / (prefix + ("" if not i else f" ({i + 1})"))
        try:
            path.mkdir()
            return path
        except FileExistsError:
            continue
    raise OSError("Elige otro nombre de proyecto.")


def produce(src, items, root, style, mode, notify=lambda *_: None, stop=lambda: False):
    with Speech() as speech:
        return _produce(src, items, root, style, mode, notify, stop, speech)


def _produce(src, items, root, style, mode, notify, stop, speech):
    records = []
    for i, item in enumerate(items):
        if stop():
            break
        a, d, title = item["start"], item["length"], item["title"]
        name = f"{i + 1:02d} - {safe(title)}"
        record = dict(numero=i + 1, titulo=title, inicio=a, duracion_solicitada=d)
        try:
            with tempfile.TemporaryDirectory(dir=root) as tmp:
                output = Path(tmp) / (name + ".mp4")
                render(
                    src,
                    output,
                    a,
                    d,
                    item.get("script", ""),
                    item["subs"],
                    style,
                    item.get("edited"),
                    settings=item.get("settings", DEFAULT),
                    fmt=item.get("fmt", (0, 0)),
                    dub=item.get("dub", False),
                    ambient=item.get("ambient", 0),
                    speech=speech,
                    allow_empty=True,
                    language=item.get("language", "es"),
                    visual=item.get("visual"),
                    trim=item.get("trim", False),
                    mode=mode,
                    progress=lambda s: notify(i, s),
                )
                notify(i, "Verificando")
                r = sp.run(
                    [
                        FF,
                        "-v",
                        "error",
                        "-xerror",
                        "-i",
                        output,
                        "-map",
                        "0:v:0",
                        "-map",
                        "0:a?",
                        "-f",
                        "null",
                        "-",
                    ],
                    capture_output=True,
                    creationflags=sp.CREATE_NO_WINDOW,
                )
                if r.returncode:
                    raise RuntimeError("No se pudo verificar el archivo exportado.")
                srt = output.with_suffix(".srt")
                output.rename(root / output.name)
                if srt.exists():
                    srt.rename(root / srt.name)
                record.update(
                    estado="Listo",
                    archivo=output.name,
                    idioma=item.get("language", "es"),
                    subtitulos=(root / srt.name).exists(),
                )
        except Exception as error:
            record.update(estado="Error", detalle=str(error)[-350:])
        records.append(record)
        notify(i, record["estado"] + (" · " + record["detalle"] if "detalle" in record else ""))
        (root / "Resumen.json").write_text(
            json.dumps(
                dict(origen=Path(src).name, solicitados=len(items), clips=records),
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf8",
        )
    return records


class Worker(QThread):
    step = Signal(int, str)

    def run(self):
        try:
            self.result = produce(*self.args, self.step.emit, self.isInterruptionRequested)
        except Exception as e:
            self.result = e


class Batch(QDialog):
    def __init__(self, parent, rows, data, continuous=False):
        super().__init__(parent)
        self.setWindowTitle("AutoClip Studio · Producción por lotes")
        self.resize(1080, 550)
        self.busy = False
        self.rows = rows
        self.continuous = continuous
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(13)
        head = QLabel("Cola de exportación")
        head.setObjectName("brand")
        layout.addWidget(head)
        line = QHBoxLayout()
        layout.addLayout(line)
        line.addWidget(QLabel("Cliente o proyecto"))
        self.project = QLineEdit(parent.src.stem[:42])
        self.project.setStyleSheet("background:#242737;padding:8px;border-radius:6px")
        line.addWidget(self.project, 1)
        self.captions = QCheckBox("Subtítulos · " + parent.language.currentText())
        self.captions.setChecked(
            parent.subs.isChecked() and (not continuous or any(x[5] for x in rows))
        )
        line.addWidget(self.captions)
        note = QLabel(
            "Doble clic en un título para cambiar el nombre. Escribe un guion por fila o deja el campo vacío para usar el audio original."
        )
        note.setObjectName("dim")
        layout.addWidget(note)
        self.table = t = QTableWidget(len(rows), 5)
        t.setHorizontalHeaderLabels(
            ["Título del clip", "Inicio", "Duración", "Estado", "Narración opcional"]
        )
        t.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        t.setColumnWidth(3, 158)
        t.setColumnWidth(4, 265)
        t.verticalHeader().setDefaultSectionSize(44)
        t.setStyleSheet(
            "QTableWidget{background:#191b25;gridline-color:#383a49;selection-background-color:#5142a8} QHeaderView::section{background:#252a38;color:white;border:none;padding:8px} QLineEdit{background:#37364d;color:white}"
        )
        self.voice = []
        for i, (_, a, d, title, _, spoken) in enumerate(rows):
            self.voice.append(spoken or any(x < a + d and y > a for x, y, _ in data[3]))
            for j, v in enumerate((title, stamp(round(a * 1000)), f"{d:g} s", "En espera", "")):
                cell = QTableWidgetItem(v)
                if j in (1, 2, 3):
                    cell.setFlags(cell.flags() & ~Qt.ItemIsEditable)
                t.setItem(i, j, cell)
        layout.addWidget(t)
        self.bar = QProgressBar()
        self.bar.setRange(0, len(rows))
        self.bar.setValue(0)
        self.bar.setFormat("%v / %m")
        layout.addWidget(self.bar)
        self.status = QLabel(
            parent.format_label()
            + (
                " · Doblaje activo en filas con voz sin guion propio."
                if parent.dub.isChecked()
                else " · Se guarda en una carpeta nueva."
            )
        )
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        bottom = QHBoxLayout()
        layout.addLayout(bottom)
        bottom.addStretch()
        self.cancel = QPushButton("Cerrar")
        self.cancel.clicked.connect(self.reject)
        bottom.addWidget(self.cancel)
        self.go = QPushButton("Elegir carpeta y exportar")
        self.go.setObjectName("primary")
        self.go.clicked.connect(self.begin)
        bottom.addWidget(self.go)
        for btn in (self.go, self.cancel):
            btn.setAutoDefault(False)

    def begin(self):
        if hasattr(self, "root"):
            os.startfile(self.root)
            return
        base = QFileDialog.getExistingDirectory(self, "Guardar lote dentro de…")
        if not base:
            return
        try:
            self.root = folder(base, self.project.text())
        except OSError as e:
            QMessageBox.warning(self, "Carpeta", str(e))
            return
        p = self.parent()
        items = []
        for i, (_, a, d, title, _, _) in enumerate(self.rows):
            script = self.table.item(i, 4).text().strip()
            trim = not self.continuous and p.trim.isChecked() and (self.voice[i] or bool(script))
            edited = (
                None
                if self.continuous
                else p.cache.get(
                    (p.src, a, d, script, trim, p.language.currentData())
                    + (p.sound[:2] if script else ()),
                    (None, None),
                )[1]
            )
            items.append(
                dict(
                    fmt=p.output_format(),
                    ambient=p.ambient.currentData(),
                    dub=p.dub.isChecked() and not script and self.voice[i],
                    language=p.language.currentData(),
                    start=a,
                    length=d,
                    title=self.table.item(i, 0).text().strip() or title,
                    script=script,
                    visual=p.visual(),
                    subs=self.captions.isChecked() and (self.voice[i] or bool(script)),
                    edited=edited,
                    trim=trim,
                    settings=p.sound,
                )
            )
        self.worker = Worker(self)
        self.worker.args = (p.src, items, self.root, p.settings(), p.mode.currentIndex())
        self.worker.step.connect(self.update_row)
        self.worker.finished.connect(self.finish)
        self.busy = True
        self.go.setEnabled(False)
        self.project.setEnabled(False)
        self.captions.setEnabled(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.cancel.setText("Detener tras este clip")
        self.worker.start()

    def update_row(self, i, s):
        cell = self.table.item(i, 3)
        cell.setText(s)
        cell.setToolTip(s)
        if s == "Listo" or s.startswith("Error"):
            self.bar.setValue(i + 1)
        self.status.setText(f"Clip {i + 1} de {len(self.rows)}   ·   " + s[:125])

    def finish(self):
        self.busy = False
        res = self.worker.result
        self.go.setEnabled(True)
        self.go.setText("Abrir carpeta")
        self.cancel.setText("Cerrar")
        self.cancel.setEnabled(True)
        if isinstance(res, Exception):
            self.status.setText(str(res))
            return
        for i in range(len(res), len(self.rows)):
            self.table.item(i, 3).setText("Cancelado")
        record([self.root / r["archivo"] for r in res if "archivo" in r])
        ok = sum(r["estado"] == "Listo" for r in res)
        self.status.setText(
            f"{ok} listos · {len(res) - ok} errores · {len(self.rows) - len(res)} cancelados    /    {self.root.name}"
        )

    def reject(self):
        if self.busy:
            self.worker.requestInterruption()
            self.cancel.setEnabled(False)
            self.cancel.setText("Finalizando clip…")
        else:
            super().reject()

    def closeEvent(self, event):
        if self.busy:
            self.reject()
            event.ignore()
        else:
            super().closeEvent(event)
