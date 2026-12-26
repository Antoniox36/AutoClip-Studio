from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSlider,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from editor import Editor
from encuadre import MODES
from espacio import icon
from estilos import FONTS, PRESETS
from formato import FORMATS, SIZES
from partes import split_video
from recursos import WORK as work
from recursos import codec
from sonido import DEFAULT
from studio import ROOT

ff = next((work / "libs/imageio_ffmpeg/binaries").glob("*.exe"))
from PySide6.QtWidgets import QScrollArea

from biblioteca import Library, Sheet
from selector import Languages
from tema import style


def build(self):
    self.setStyleSheet(style(ROOT))
    outer = QVBoxLayout(self)
    outer.setContentsMargins(20, 15, 20, 12)
    outer.setSpacing(12)

    def row(parent):
        r = QHBoxLayout()
        parent.addLayout(r)
        return r

    def add(layout, w):
        layout.addWidget(w)
        return w

    def label(layout, text, kind="dim"):
        w = add(layout, QLabel(text))
        w.setObjectName(kind)
        return w

    def button(layout, text, fn):
        w = add(layout, QPushButton(text))
        w.clicked.connect(fn)
        w.setCursor(Qt.PointingHandCursor)
        return w

    from PySide6.QtWidgets import QStackedWidget, QTabBar

    outer.setContentsMargins(16, 10, 16, 10)
    outer.setSpacing(9)
    head = row(outer)
    head.setSpacing(10)
    mark = label(head, "")
    mark.setPixmap(icon("logo").pixmap(32, 32))
    label(head, "AutoClip Studio", "brand")
    label(head, "1.4   ", "tag")
    self.tools = add(head, QTabBar())
    self.tools.setObjectName("tools")
    self.tools.setExpanding(False)
    self.tools.setDrawBase(False)
    head.addStretch()
    self.cancel = button(head, "Cancelar análisis", self.stopscan)
    self.cancel.hide()
    self.export = button(head, "Exportar", self.save)
    self.export.setObjectName("primary")
    self.export.setIcon(icon("down", "#142a26"))
    self.ribbon = add(outer, QStackedWidget())
    self.ribbon.setObjectName("ribbon")
    self.ribbon.setFixedHeight(58)
    self.tools.currentChanged.connect(self.ribbon.setCurrentIndex)

    def strip(text):
        frame = QFrame()
        frame.setObjectName("commands")
        self.ribbon.addWidget(frame)
        self.tools.addTab(text)
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(13, 8, 13, 8)
        layout.setSpacing(9)
        return layout

    def rule(layout):
        line = add(layout, QFrame())
        line.setFixedSize(1, 25)
        line.setStyleSheet("background:#344153")

    def command(layout, title, symbol, fn):
        action = button(layout, title, fn)
        action.setIcon(icon(symbol, "#90e8d0"))
        return action

    home = strip("Inicio")
    edit = strip("Edición")
    voice = strip("Voz e IA")
    output = strip("Formato")
    self.project = command(home, "Proyecto", "menu", lambda: None)
    self.menu_actions()
    self.select = command(home, "Importar", "open", self.choose)
    self.select.setShortcut("Ctrl+I")
    rule(home)
    self.recent = None
    self.scan = command(home, "Buscar momentos", "magic", self.search)
    self.hist = command(home, "Dividir en partes", "plus", lambda: split_video(self))
    self.hist.setToolTip("Dividir vídeo completo · Ctrl+D")
    rule(home)
    command(home, "Historial", "time", self.history)
    home.addStretch()
    for attr, title, value, minimum in [
        ("start", "Inicio", 0, 0),
        ("length", "Duración", 11, 1),
    ]:
        label(edit, title)
        w = add(edit, QDoubleSpinBox())
        w.setDecimals(1)
        w.setRange(minimum, 86400)
        w.setValue(value)
        w.setSuffix(" s")
        setattr(self, attr, w)
    rule(edit)
    self.trim = add(edit, QCheckBox("Acortar silencios"))
    self.trim.setToolTip("Acorta pausas de al menos 0,85 s antes de montar.")
    self.trim.toggled.connect(self.updateview)
    edit.addStretch()
    self.sound = DEFAULT
    self.dub = add(voice, QCheckBox("Doblar voz"))
    self.dub.setToolTip("Traduce la voz según el idioma de salida y ajusta el fondo con Ambiente.")
    self.ambient = add(voice, QComboBox())
    for text, value in [
        ("Sin ambiente", 0),
        ("Ambiente 20%", 20),
        ("Ambiente 40%", 40),
        ("Ambiente 70%", 70),
    ]:
        self.ambient.addItem(text, value)
    self.ambient.setCurrentIndex(1)
    self.ambient.setEnabled(False)
    self.ambient.setToolTip("Reduce el centro durante el doblaje. Puede quedar voz original.")
    rule(voice)
    self.mixer = command(voice, "Voz y mezcla", "sound", self.mix)
    self.soundlabel = label(voice, "Dora · 1,00 ×   /   Sin música", "dim")
    self.soundlabel.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
    voice.setStretchFactor(self.soundlabel, 1)
    command(voice, "Guion", "text", lambda: self.tabs.setCurrentIndex(2))
    label(output, "Lienzo")
    self.shape = add(output, QComboBox())
    self.shape.addItems(list(FORMATS))
    self.quality = add(output, QComboBox())
    self.quality.addItems(SIZES)
    rule(output)
    label(output, "Encuadre")
    self.mode = add(output, QComboBox())
    self.mode.addItems(MODES)
    self.mode.setToolTip(
        "Automático sigue rostros y grupos. Plano completo conserva los bordes con un fondo difuminado."
    )
    self.mode.currentIndexChanged.connect(self.updateview)
    output.addStretch()
    body = row(outer)
    body.setSpacing(8)
    outer.setStretch(2, 1)
    self.library = Library(self)
    body.addWidget(self.library)
    self.library.selected.connect(self.activate_media)

    def panel():
        p = add(body, QFrame())
        p.setObjectName("panel")
        l = QVBoxLayout(p)
        l.setSpacing(9)
        l.setContentsMargins(15, 12, 15, 12)
        return l

    center = panel()
    right = panel()
    body.setStretch(1, 1)
    inspector = QScrollArea()
    inspector.setFrameShape(QFrame.NoFrame)
    inspector.setWidgetResizable(True)
    inspector.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    inspector.setFixedWidth(362)
    inspector.setWidget(right.parentWidget())
    body.addWidget(inspector)
    self.inspector = inspector
    right.parentWidget().setMinimumHeight(550)

    center.parentWidget().setObjectName("viewer")
    source = row(center)
    film = label(source, "")
    film.setPixmap(icon("film", "#90e8d0").pixmap(19, 19))
    self.filename = label(source, "Neón 07 · Demo", "file")
    self.filename.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
    source.setStretch(1, 1)
    self.media_select = add(source, QComboBox())
    self.media_select.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    self.media_select.activated.connect(
        lambda i: self.activate_media(Path(self.media_select.itemData(i)))
    )
    source.setStretch(2, 1)
    self.library.selector = self.media_select
    self.sizeinfo = label(source, "1080 × 1920    ·    9:16", "tag")
    self.image = add(center, QLabel("Preparando imagen…"))
    self.image.setAlignment(Qt.AlignCenter)
    self.image.setMinimumSize(160, 150)
    self.image.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
    self.note = label(center, "")
    self.note.setAlignment(Qt.AlignCenter)
    self.note.setWordWrap(True)
    side = right
    self.tabs = add(side, QTabWidget())
    self.tabs.setMinimumWidth(260)
    self.tabs.setUsesScrollButtons(True)

    def page(name, symbol):
        w = QWidget()
        w.setObjectName("tab")
        self.tabs.addTab(w, name)
        box = QVBoxLayout(w)
        box.setContentsMargins(0, 15, 0, 0)
        box.setSpacing(10)
        return box

    right = page("Estilo", "text")
    brand = page("Marca", "brand")
    script = page("Guion", "sound")
    label(script, "Narración personalizada", "title")
    tip = label(
        script,
        "El guion sustituye el audio original. Para traducir y doblar, deja este campo vacío y usa Voz e IA.",
    )
    tip.setWordWrap(True)
    self.script = add(script, QPlainTextEdit())
    self.script.setPlaceholderText("Escribe aquí la narración…")
    button(script, "Voz, música y título", self.mix)
    self.ambient.currentIndexChanged.connect(self.updateview)
    self.dub.toggled.connect(self.dubbing)
    self.shape.currentIndexChanged.connect(self.updateview)
    self.quality.currentIndexChanged.connect(self.updateview)

    def check(text, on):
        w = add(right, QCheckBox(text))
        w.setChecked(on)
        w.toggled.connect(self.updateview)
        return w

    self.subs = check("Incrustar y guardar SRT", True)
    label(right, "Audio original    →    Salida")
    self.language = add(right, Languages(self))
    self.language.currentIndexChanged.connect(self.updateview)
    label(right, "Estilo de subtítulos")
    self.preset = add(right, QComboBox())
    self.preset.addItems(list(PRESETS))
    label(right, "Tipografía")
    self.face = add(right, QComboBox())
    self.face.addItems(list(FONTS))
    from PySide6.QtGui import QFont

    for i, f in enumerate(FONTS):
        self.face.setItemData(i, QFont(f, 11, QFont.Bold), Qt.FontRole)
    self.face.setToolTip("Elige una fuente para previsualizar los subtítulos")
    self.swatch = button(right, "", self.pick)
    palette = row(right)

    def apply_color(value):
        self.color = value
        self.paintcolor()

    for value in ("#FFFFFF", "#FFE35D", "#FF8D93", "#68F2CF", "#95CDFF", "#D2ACFF"):
        sample = button(palette, "", lambda _, color=value: apply_color(color))
        sample.setFixedHeight(20)
        sample.setAccessibleName("Resaltado " + value)
        sample.setStyleSheet(
            "QPushButton{border:1px solid #222c3c;border-radius:5px;background:"
            + value
            + "} QPushButton:hover{border-color:white}"
        )

    def slider(title, a, b, v):
        r = row(right)
        label(r, title)
        r.addStretch()
        value = label(r, str(v), "tag")
        w = add(right, QSlider(Qt.Horizontal))
        w.setRange(a, b)
        w.setValue(v)
        w.valueChanged.connect(lambda n: value.setText(str(n)))
        w.valueChanged.connect(self.updateview)
        return w

    self.sizebar = slider("Tamaño", 60, 120, 88)
    self.heightbar = slider("Posición vertical", 330, 1570, 1420)
    self.motion = check("Entrada y salida suaves", True)
    self.upper = check("Mayúsculas", False)
    self.effects(brand)
    side.addStretch(0)
    self.tabs.setStyleSheet(
        "QTabWidget::pane{border:0;background:#171c27} QWidget#tab{background:#171c27}"
    )
    self.tabs.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    self.savetemplate = button(side, "Guardar plantilla", lambda: self.save_doc(True))
    self.savetemplate.setIcon(icon("save"))
    self.length.valueChanged.connect(self.updateview)
    self.script.textChanged.connect(self.updateview)
    right.addStretch()
    self.status = label(
        outer,
        "Listo   ·   Transcripción local   /   "
        + ("NVIDIA NVENC" if codec(ff) == "h264_nvenc" else "CPU · H.264"),
    )
    self.status.setWordWrap(True)
    self.status.setMinimumHeight(16)
    self.progress = QProgressBar()
    self.progress.setRange(0, 0)
    self.progress.setFixedHeight(4)
    self.progress.setStyleSheet("QProgressBar::chunk{background:#75e8cc}")
    outer.addWidget(self.progress)
    self.progress.hide()
    self.preset.currentTextChanged.connect(self.applystyle)
    self.face.currentTextChanged.connect(self.updateview)
    self.start.valueChanged.connect(self.updateview)
    self.preset.setCurrentText("Gaming")
    self.applystyle()
    geo = QApplication.primaryScreen().availableGeometry()
    self.resize(min(1440, geo.width() - 24), min(960, geo.height() - 40))
    if geo.height() < 830 or geo.width() < 1020:
        outer.setSpacing(5)
        outer.setContentsMargins(9, 6, 9, 6)
        for layout in (center, side, right, brand, script):
            layout.setSpacing(5)
            layout.setContentsMargins(6, 5, 6, 5)
        self.setStyleSheet(
            self.styleSheet()
            + """
QPushButton,QComboBox,QDoubleSpinBox,QFrame#commands QPushButton{padding:5px 6px;font-size:12px}
QLabel#dim,QCheckBox{font-size:12px}
QTabBar#tools::tab{padding:8px}
QLabel#brand{font-size:17px}
"""
        )
    self.closing = False
    self.editor = Editor(self)
    outer.insertWidget(3, self.editor)
    self.sheet = Sheet(self, ff)
    self.tabs.setCurrentIndex(0)
    self.tabs.currentChanged.connect(lambda _: self.inspector.verticalScrollBar().setValue(0))

    self.updateview()
