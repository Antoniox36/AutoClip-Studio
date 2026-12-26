import json
import re
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import (
    QDesktopServices,
    QIcon,
    QKeySequence,
    QPainter,
    QPixmap,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QLabel,
    QListWidget,
    QMenu,
    QMessageBox,
    QPushButton,
    QSlider,
    QVBoxLayout,
)

from acabado import LOG
from estilos import FONTS, PRESETS
from partes import split_video
from sonido import VOICES


def icon(name, color="#cbd1e1"):
    paths = {
        "open": "M3 6V4h7l2 3h9v12H3z M3 10h18",
        "save": "M4 3h13l4 4v14H4z M8 3v7h8V3 M8 20v-6h9v6",
        "play": "M7 4l13 8-13 8z",
        "down": "M4 16v4h16v-4M12 3v12m-5-5 5 5 5-5",
        "film": "M3 4h18v16H3z M7 4v16M17 4v16M3 9h4m10 0h4M3 15h4m10 0h4",
        "sound": "M3 10v4M7.5 6v12M12 2v20M16.5 7v10M21 9v6",
        "magic": "M3 19L15 7l3 3L6 22z M9 4v4M7 6h4M19 2v4M17 4h4M19 15v5M16.5 17.5h5",
        "time": "M4 7a9 9 0 1 1-1 9M3 3v5h5M12 7v6l4 2",
        "brand": "M4 12l8-9 8 9-8 9zM8 12h8",
        "text": "M3 7V4h18v3M12 4v16M8 20h8",
        "menu": "M4 6h16M4 12h16M4 18h16",
        "plus": "M4 12h16M12 4v16",
    }
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none" d="{paths.get(name, "")}"/></svg>'
    if name == "logo":
        svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40"><rect x="0" y="0" width="40" height="40" rx="11" fill="#76f1c9"/><path fill="#10131c" d="M9 29L18 9h5l-9 20zM21 16l11 7-11 7z"/></svg>'
    pix = QPixmap(80, 80)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    QSvgRenderer(svg.encode()).render(painter)
    painter.end()
    return QIcon(pix)


class Workspace:
    def visual(self):
        return (
            self.logo,
            self.corner.currentIndex(),
            self.alpha.value(),
            self.transition.currentIndex(),
            self.look.currentIndex(),
        )

    def effects(self, layout):
        self.logo = ""

        def heading(title):
            w = QLabel(title)
            w.setObjectName("dim")
            layout.addWidget(w)

        def combo(values):
            w = QComboBox()
            w.addItems(values)
            layout.addWidget(w)
            w.currentIndexChanged.connect(self.updateview)
            return w

        def button(name, fn):
            w = QPushButton(name)
            w.clicked.connect(fn)
            layout.addWidget(w)
            return w

        heading("Logotipo o marca de agua")
        self.logobtn = button("Seleccionar imagen", self.openlogo)
        button("Quitar logotipo", lambda: self.logochange(""))
        self.corner = combo(
            [
                "Arriba a la izquierda",
                "Arriba a la derecha",
                "Abajo a la izquierda",
                "Abajo a la derecha",
            ]
        )
        self.corner.setCurrentIndex(1)
        self.alpha = QSlider(Qt.Horizontal)
        self.alpha.setRange(10, 100)
        self.alpha.setValue(85)
        self.percent = QLabel("Opacidad    85 %")
        layout.addWidget(self.percent)
        layout.addWidget(self.alpha)
        self.alpha.valueChanged.connect(lambda n: self.percent.setText(f"Opacidad    {n} %"))
        self.alpha.valueChanged.connect(self.updateview)
        heading("Entrada y salida del clip")
        self.transition = combo(["Corte directo", "Fundido a negro", "Fundido a blanco"])
        heading("Color de imagen")
        self.look = combo(["Original", "Intenso", "Blanco y negro", "Cálido"])
        layout.addStretch()

    def logochange(self, path):
        self.logo = path
        self.logobtn.setText(Path(path).name[:26] if path else "Seleccionar imagen")
        self.updateview()

    def openlogo(self):
        path = QFileDialog.getOpenFileName(
            self, "Logotipo", "", "Imagen (*.png *.jpg *.jpeg *.webp)"
        )[0]
        if path:
            self.logochange(path)

    def menu_actions(self):
        menu = QMenu(self)
        for label, fn, shortcut in [
            ("Abrir proyecto", lambda: self.load_doc(False), "Ctrl+O"),
            ("Guardar proyecto", lambda: self.save_doc(False), "Ctrl+S"),
            ("Guardar plantilla de cliente", lambda: self.save_doc(True), "Ctrl+Shift+S"),
            ("Aplicar plantilla", lambda: self.load_doc(True), "Ctrl+Shift+O"),
            ("Dividir vídeo completo", lambda: split_video(self), "Ctrl+D"),
            ("Historial de exportación", self.history, "Ctrl+H"),
        ]:
            action = menu.addAction(label)
            action.triggered.connect(lambda checked=False, f=fn: f() if not self.busy else None)
            action.setShortcut(QKeySequence(shortcut))
            self.addAction(action)
        self.project.setMenu(menu)

    def snapshot(self, template):
        data = dict(
            version=14,
            ambient=self.ambient.currentData(),
            fmt=self.output_format(),
            dub=self.dub.isChecked(),
            language=self.language.currentData(),
            template=template,
            style=self.settings(),
            preset=self.preset.currentText(),
            visual=self.visual(),
            sound=(*self.sound[:-1], "" if template else self.sound[-1]),
            mode=self.mode.currentIndex(),
            subs=self.subs.isChecked(),
            trim=self.trim.isChecked(),
        )
        if not template:
            data.update(
                tracks=self.tracks.get(self.montage_key(), []),
                parts=self.cuts.get(self.montage_key()),
                source=str(self.src),
                start=self.start.value(),
                length=self.length.value(),
                script=self.script.toPlainText(),
                cues=self.cache.get(self.key(), (None, None))[1],
            )
        return data

    def save_doc(self, template):
        if not template and self.editor.invalid:
            self.tabs.setCurrentWidget(self.editor.caption_page)
            return
        ext = ".actema" if template else ".aclip"
        name = QFileDialog.getSaveFileName(
            self,
            "Guardar plantilla" if template else "Guardar proyecto",
            ("Cliente" if template else self.src.stem) + ext,
            "AutoClip (*" + ext + ")",
        )[0]
        if not name:
            return
        try:
            path = Path(name)
            if path.suffix.lower() != ext:
                path = Path(name + ext)
            path.write_text(
                json.dumps(self.snapshot(template), ensure_ascii=False, indent=2), encoding="utf8"
            )
            self.status.setText("Guardado   /   " + path.name)
        except Exception as e:
            QMessageBox.warning(self, "No se pudo guardar", str(e))

    def load_doc(self, template):
        name = QFileDialog.getOpenFileName(
            self,
            "Aplicar plantilla" if template else "Abrir proyecto",
            "",
            "AutoClip (*.actema)" if template else "AutoClip (*.aclip)",
        )[0]
        if not name:
            return
        try:
            data = json.loads(Path(name).read_text(encoding="utf8"))
            self.restore(data, template)
            self.status.setText("Cargado   /   " + Path(name).name)
        except Exception as e:
            QMessageBox.warning(self, "No se pudo abrir", str(e))

    def restore(self, d, template):
        if d["version"] not in (9, 10, 11, 12, 13, 14) or d["template"] != template:
            raise ValueError("Tipo de archivo incompatible.")
        font, color, size, y, animate, upper = d["style"]
        logo, corner, opacity, transition, look = d["visual"]
        v, s, vol, music, mvol, clean, title = d["sound"]
        if not (
            font in FONTS
            and v in VOICES.values()
            and re.fullmatch("#[a-fA-F0-9]{6}", color)
            and d["preset"] in PRESETS
            and 0.8 <= s <= 1.25
            and 0 <= vol <= 180
            and 0 <= mvol <= 100
        ):
            raise ValueError("Ajustes inválidos.")
        for path in [logo, music] + ([] if template else [d["source"]]):
            if path and (str(path).startswith(("//", "\\\\")) or not Path(path).is_file()):
                raise ValueError("No se encontró el archivo local " + str(path))
        if not template:
            self.reset_workspace()
            self.src = Path(d["source"])
            self.filename.setToolTip(self.src.name)
            self.filename.setText(
                self.filename.fontMetrics().elidedText(
                    self.src.name, Qt.ElideMiddle, max(125, self.filename.width() - 12)
                )
            )
            self.start.setValue(d["start"])
            self.length.setValue(d["length"])
            self.script.setPlainText(d["script"])
            self.recent = None
            self.views.clear()
        self.sound = (v, s, vol, music, mvol, clean, self.sound[-1] if template else title)
        self.soundlabel.setText(
            list(VOICES)[list(VOICES.values()).index(v)].split(" ·")[0]
            + f"  /  {s:.2f} ×  /  "
            + (Path(music).name[:15] if music else "Sin música")
        )
        self.preset.setCurrentText(d["preset"])
        self.face.setCurrentText(font)
        self.sizebar.setValue(size)
        self.heightbar.setValue(y)
        self.color = color
        self.paintcolor()
        self.motion.setChecked(animate)
        self.upper.setChecked(upper)
        fmt = d.get("fmt", [0, 0])
        self.shape.setCurrentIndex(fmt[0])
        self.quality.setCurrentIndex(fmt[1])
        from pistas import load_tracks

        load_tracks(d.get("tracks", []))
        self.ambient.setCurrentIndex(max(0, self.ambient.findData(d.get("ambient", 0))))
        self.dub.setChecked(False)
        self.language.setCurrentIndex(max(0, self.language.findData(d.get("language", "es"))))
        self.subs.setChecked(d["subs"])
        self.trim.setChecked(d["trim"])
        self.mode.setCurrentIndex(d["mode"])
        self.logochange(logo)
        self.corner.setCurrentIndex(corner)
        self.alpha.setValue(opacity)
        self.transition.setCurrentIndex(transition)
        self.look.setCurrentIndex(look)
        self.dub.setChecked(d.get("dub", False))
        if not template:
            self.cache[self.key()] = (None, d["cues"])
            self.tracks[self.montage_key()] = d.get("tracks", [])
            self.cuts[self.montage_key()] = d.get("parts")
            self.reset_workspace()
            self.views.clear()
        self.updateview()

    def history(self):
        dialog = QDialog(self)
        dialog.resize(735, 420)
        dialog.setWindowTitle("Exportaciones recientes")
        layout = QVBoxLayout(dialog)
        box = QListWidget()
        layout.addWidget(box)
        records = json.loads(LOG.read_text(encoding="utf8")) if LOG.exists() else []
        for date, path in records:
            box.addItem(date + "     " + Path(path).name)
        if not records:
            box.addItem("Todavía no hay vídeos exportados.")

        def folder():
            i = box.currentRow()
            if 0 <= i < len(records):
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(records[i][1]).parent)))

        button = QPushButton("Abrir carpeta")
        button.clicked.connect(folder)
        layout.addWidget(button)
        box.itemDoubleClicked.connect(lambda *_: folder())
        box.setCurrentRow(0)
        dialog.exec()
