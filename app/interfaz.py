import sys, tempfile, subprocess as sp, os
from pathlib import Path
from PySide6.QtCore import Qt, QThread, Signal, QTimer
from PySide6.QtGui import QPixmap,QColor
from PySide6.QtWidgets import (QApplication,QWidget,QLabel,QPushButton,QComboBox,QCheckBox,QPlainTextEdit,QDoubleSpinBox,QSlider,QHBoxLayout,QVBoxLayout,QFileDialog,QColorDialog,QMessageBox,QFrame)
from studio import ROOT,render,phrase
from editor import Editor
from espacio import *
from acabado import decorate,record
from momentos import analyze
from seleccion import Moments
from lotes import Batch
from partes import split_video
from sonido import DEFAULT,VOICES
from mezclador import Mixer
from encuadre import framing,MODES
from PySide6.QtWidgets import QProgressBar
from estilos import PRESETS,FONTS,write_ass
from recursos import WORK as work,codec
ff=next((work/'libs/imageio_ffmpeg/binaries').glob('*.exe'))
css="""
QWidget{background:#101117;color:#e7e9f2;font:14px 'Segoe UI'}
QFrame#panel{background:#191b25;border:1px solid #2b2e3d;border-radius:16px}
QLabel,QCheckBox,QSlider{background:transparent}
QLabel#brand{font:700 23px 'Segoe UI'}
QLabel#title{font:600 17px 'Segoe UI'}
QLabel#dim{color:#a4abc1;font-size:13px}
QLabel#tag{color:#75e8cc;font:700 12px 'Segoe UI';letter-spacing:1px}
QPushButton,QPlainTextEdit,QDoubleSpinBox,QComboBox{background:#242737;border:1px solid #363a4b;border-radius:8px;padding:8px}
QPushButton:hover,QComboBox:hover{border-color:#8d82ff}
QPushButton#primary{background:#77efd0;color:#0a2522;font-weight:700;padding:11px 24px}
QPushButton#primary:hover{background:#a5ffe6}
QPushButton:disabled{color:#697080}
QCheckBox::indicator{width:17px;height:17px;background:#313649;border-radius:5px}
QCheckBox::indicator:checked{background:#75ebcd;border:4px solid #325c56;width:10px;height:10px}
QSlider::groove:horizontal{height:5px;background:#34384d;border-radius:2px}
QSlider::sub-page:horizontal{background:#9486ff}
QSlider::handle:horizontal{background:#d2ccff;width:15px;margin:-5px 0;border-radius:7px}
"""
class Job(QThread):
    progress=Signal(str)
    ready=Signal(object)
    def __init__(self,fn):
        super().__init__()
        self.fn=fn
    def run(self):
        try: result=self.fn()
        except Exception as e: result=e
        self.ready.emit(result)

def preview(src,start,subs,style,mode,visual):
    with tempfile.TemporaryDirectory() as tmp:
        filters=framing(ff,src,start,1,mode,tmp,True)+',setpts=PTS-STARTPTS'
        filters=decorate(filters,tmp,visual,1,True)
        if subs:
            write_ass(Path(tmp),[[0,2200,[[0,'Tu'],[300,'historia'],[900,'en'],[1200,'vídeo']]]],style)
            filters+=',setpts=PTS+0.5/TB,ass=clip.ass'
        cmd=[ff,'-v','error','-ss',str(start),'-i',src,'-vf',filters+',scale=540:960','-frames:v','1','-f','image2pipe','-vcodec','png','-']
        return sp.run(cmd,cwd=tmp,capture_output=True,creationflags=sp.CREATE_NO_WINDOW).stdout

class Studio(Workspace,QWidget):
    def __init__(self):
        super().__init__()
        from PySide6.QtGui import QFontDatabase
        for fontfile in ("segoeui.ttf","segoeuib.ttf","seguisb.ttf","seguisym.ttf"):
            QFontDatabase.addApplicationFont(str(Path(os.environ["WINDIR"])/"Fonts"/fontfile))
        self.setWindowTitle('AutoClip Studio   ·   1.1')
        self.setWindowIcon(icon('logo'))
        self.src=work/'media09/intro.mp4'
        self.busy=False
        self.cache={}
        self.views={}
        self.scratch=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.viewjob=None
        self.timer=QTimer(self,singleShot=True,interval=230)
        self.timer.timeout.connect(self.refresh)
        self.setStyleSheet(css+"""
QWidget{background:#0d1017;color:#edf0f8;font:14px 'Segoe UI'}
QFrame#panel{background:#171c27;border:1px solid #2b3140;border-radius:14px}
QFrame#viewer{background:#090c12;border:1px solid #292f3a;border-radius:14px}
QLabel,QCheckBox,QSlider,QWidget#tab{background:transparent}
QStackedWidget,QTabBar{background:#171c27}
QTabBar::tab{background:#171c27}
QComboBox QAbstractItemView{background:#222b3a;color:#f5f6ff;selection-background-color:#4a4281;padding:4px}
QSpinBox::up-arrow,QDoubleSpinBox::up-arrow{image:url(up.svg);width:11px;height:8px} QSpinBox::down-arrow,QDoubleSpinBox::down-arrow,QComboBox::down-arrow{image:url(down.svg);width:11px;height:8px}
QCheckBox::indicator:checked{border:3px solid #284f4a;background:#77efc6;width:11px;height:11px}
QLabel#brand{font:700 21px 'Segoe UI'}
QLabel#title{font:600 16px 'Segoe UI'}
QLabel#dim{font-size:13px;color:#a0acbf}
QLabel#tag{color:#83ebce;font:700 11px 'Segoe UI';letter-spacing:1px}
QLabel#file{font:600 14px 'Segoe UI';color:#e5e6ee;padding:8px 4px}
QPushButton,QLineEdit,QPlainTextEdit,QDoubleSpinBox,QComboBox{background:#202737;border:1px solid #344053;border-radius:8px;padding:8px 11px;selection-background-color:#6257b7}
QPushButton{font-weight:600}
QPushButton:hover,QComboBox:hover,QPlainTextEdit:focus,QDoubleSpinBox:focus{border-color:#8a81ed;background:#292f43}
QPushButton#primary{background:#79edc9;color:#10251f;border:none;padding:11px 20px}
QPushButton#primary:hover{background:#9ef6db}
QPushButton#ghost{border:1px solid #272d39;background:#161a24;padding:9px 13px}
QPushButton#ghost:hover{background:#262b39}
QPushButton::menu-indicator{width:0}
QPushButton:disabled{color:#718096}
QMenu,QListWidget{background:#1c2130;border:1px solid #363e51;padding:6px}
QMenu::item,QListWidget::item{padding:10px 16px}
QMenu::item:selected,QListWidget::item:selected{background:#353950}
QTabWidget::pane{border:0;background:transparent}
QTabBar::tab{border-bottom:2px solid #343946;color:#a1a9bb;font-weight:600;padding:9px 8px 12px}
QTabBar::tab:selected{color:#87ebcf;border-color:#82ebce}
QCheckBox{spacing:9px}
QSlider::sub-page:horizontal{background:#8579f7}
QSlider::handle:horizontal{background:#e6e1ff}
QToolTip{color:white;background:#242a3a;padding:6px}
""")
        self.setStyleSheet(self.styleSheet().replace('url(up.svg)', 'url("'+(ROOT/'up.svg').as_posix()+'")').replace('url(down.svg)', 'url("'+(ROOT/'down.svg').as_posix()+'")'))
        outer=QVBoxLayout(self)
        outer.setContentsMargins(20,15,20,12)
        outer.setSpacing(12)
        def row(parent):
            r=QHBoxLayout();parent.addLayout(r);return r
        def add(layout,w):
            layout.addWidget(w);return w
        def label(layout,text,kind='dim'):
            w=add(layout,QLabel(text));w.setObjectName(kind);return w
        def button(layout,text,fn):
            w=add(layout,QPushButton(text));w.clicked.connect(fn);w.setCursor(Qt.PointingHandCursor);return w
        head=row(outer)
        mark=label(head,'');mark.setPixmap(icon('logo').pixmap(36,36))
        label(head,' AutoClip Studio','brand')
        label(head,'  1.1   ','tag')
        self.project=button(head,'Proyecto',lambda:None);self.project.setIcon(icon('menu'));self.project.setObjectName('ghost')
        self.menu_actions()
        self.hist=button(head,'Dividir',lambda:split_video(self));self.hist.setIcon(icon('plus'));self.hist.setToolTip('Dividir vídeo completo · Ctrl+D');self.hist.setObjectName('ghost')
        head.addStretch()
        self.recent=None
        self.scan=button(head,'Buscar momentos',self.search)
        self.scan.setIcon(icon('magic','#c3bbff'))
        self.cancel=button(head,'Cancelar análisis',self.stopscan)
        self.cancel.hide()
        self.export=button(head,'Exportar vídeo',self.save)
        self.export.setObjectName('primary');self.export.setIcon(icon('down','#142a26'))
        body=row(outer);body.setSpacing(14)
        def panel():
            p=add(body,QFrame());p.setObjectName('panel')
            l=QVBoxLayout(p);l.setSpacing(10);l.setContentsMargins(17,14,17,14)
            return l
        left=panel();center=panel();right=panel()
        for i,k in enumerate([29,41,30]):body.setStretch(i,k)
        center.parentWidget().setObjectName('viewer')
        label(left,'MATERIAL DE ORIGEN','tag')
        source=row(left)
        film=label(source,'');film.setPixmap(icon('film','#b2acff').pixmap(20,20))
        self.filename=label(source,'Neón 07 · Demo','file');self.filename.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred);source.setStretch(1,1)
        self.select=button(left,'Seleccionar vídeo',self.choose);self.select.setIcon(icon('open'))
        left.addSpacing(5)
        label(left,'Encuadre y duración','title')
        self.mode=add(left,QComboBox());self.mode.addItems(MODES)
        self.mode.setToolTip('Automático sigue rostros compatibles con 9:16. Para juegos, pantallas o grupos muy separados, usa Plano completo.')
        self.mode.currentIndexChanged.connect(self.updateview)
        fields=row(left)
        for attr,title,value,maximum in [('start','Inicio (s)',0,86400),('length','Duración (s)',11,86400)]:
            l=QVBoxLayout();fields.addLayout(l);label(l,title)
            w=add(l,QDoubleSpinBox());w.setDecimals(1);w.setRange(0 if attr=='start' else 1,maximum);w.setValue(value)
            setattr(self,attr,w)
        self.trim=add(left,QCheckBox('Acortar silencios de 0,85 s o más'))
        self.trim.setToolTip('Conserva unos 0,2 segundos a cada lado de la voz. Revisa los cortes antes de exportar.')
        self.trim.toggled.connect(self.updateview)
        self.sound=DEFAULT
        self.mixer=button(left,'Voz, música y título',self.mix)
        self.mixer.setIcon(icon('sound','#86e9ce'))
        self.script=add(left,QPlainTextEdit())
        self.script.setPlaceholderText('Guion opcional · escribe aquí la narración…')
        self.script.setMinimumHeight(56)
        self.soundlabel=label(left,'Dora · 1,00 ×   /   Sin música','dim')
        self.soundlabel.setWordWrap(True)
        monitor=row(center)
        label(monitor,'VISTA PREVIA','tag');monitor.addStretch();label(monitor,'1080 × 1920    ·    9:16')

        self.image=add(center,QLabel('Preparando imagen…'))
        self.image.setAlignment(Qt.AlignCenter)
        self.image.setMinimumSize(185,330)
        self.image.setSizePolicy(self.image.sizePolicy().Policy.Ignored,self.image.sizePolicy().Policy.Expanding)
        self.framebar=add(center,QSlider(Qt.Horizontal));self.framebar.setRange(0,1000)
        self.framebar.valueChanged.connect(self.updateview)
        controls=row(center)
        self.edit=button(controls,'Reproducir y editar',self.review);self.edit.setIcon(icon('play','#c5bbff'))
        self.clock=label(controls,'00:00 / 00:13');controls.addStretch()
        controls.insertStretch(1)
        self.note=label(center,'');self.note.setAlignment(Qt.AlignCenter);self.note.setWordWrap(True)
        side=right
        self.tabs=add(side,QTabWidget());self.tabs.setMinimumWidth(248);self.tabs.setUsesScrollButtons(False)
        def page(name,symbol):
            w=QWidget();w.setObjectName('tab')
            self.tabs.addTab(w,icon(symbol),name)
            box=QVBoxLayout(w);box.setContentsMargins(0,15,0,0);box.setSpacing(10)
            return box
        right=page('Subtítulos','text')
        brand=page('Marca','brand')

        def check(text,on):
            w=add(right,QCheckBox(text));w.setChecked(on);w.toggled.connect(self.updateview);return w
        self.subs=check('Incrustar y guardar SRT',True)
        self.language=add(right,QComboBox())
        for title,code in [('Español','es'),('Inglés','en'),('Detectar idioma','auto'),('Inglés → español','en-es')]:
            self.language.addItem(title,code)
        self.language.setToolTip('Idioma del audio original. Inglés → español traduce subtítulos y SRT sin cambiar la voz. Los guiones propios se conservan.')
        self.language.currentIndexChanged.connect(self.updateview)

        self.preset=add(right,QComboBox());self.preset.addItems(list(PRESETS))
        label(right,'Tipografía')
        self.face=add(right,QComboBox());self.face.addItems(list(FONTS))
        self.swatch=button(right,'',self.pick)
        def slider(title,a,b,v):
            r=row(right);label(r,title);r.addStretch();value=label(r,str(v),'tag')
            w=add(right,QSlider(Qt.Horizontal));w.setRange(a,b);w.setValue(v)
            w.valueChanged.connect(lambda n:value.setText(str(n)))
            w.valueChanged.connect(self.updateview)
            return w
        self.sizebar=slider('Tamaño',60,120,88)
        self.heightbar=slider('Posición vertical',330,1570,1420)
        self.motion=check('Entrada y salida suaves',True)
        self.upper=check('Mayúsculas',False)
        self.effects(brand)
        side.addStretch(0)
        self.tabs.setStyleSheet('QTabWidget::pane{border:0;background:#171c27} QWidget#tab{background:#171c27}')
        self.tabs.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        self.savetemplate=button(side,'Guardar plantilla',lambda:self.save_doc(True))
        self.savetemplate.setIcon(icon('save'))
        self.length.valueChanged.connect(self.updateview)
        self.script.textChanged.connect(self.updateview)
        right.addStretch()
        self.status=label(outer,'Listo   ·   Transcripción local   /   '+('NVIDIA NVENC' if codec(ff)=='h264_nvenc' else 'CPU · H.264'))
        self.status.setWordWrap(True)
        self.progress=QProgressBar()
        self.progress.setRange(0,0);self.progress.setFixedHeight(4)
        self.progress.setStyleSheet('QProgressBar::chunk{background:#75e8cc}')
        outer.addWidget(self.progress);self.progress.hide()
        self.preset.currentTextChanged.connect(self.applystyle)
        self.face.currentTextChanged.connect(self.updateview)
        self.start.valueChanged.connect(self.updateview)
        self.preset.setCurrentText('Gaming')
        self.applystyle()
        geo=QApplication.primaryScreen().availableGeometry()
        self.resize(min(1240,geo.width()-28),min(805,geo.height()-58))
        if geo.height()<800:
            outer.setSpacing(6);outer.setContentsMargins(12,8,12,8)
            for layout in (left,center,side,right,brand):
                layout.setSpacing(6)
            self.image.setMinimumHeight(245)
            self.setStyleSheet(self.styleSheet()+"QPushButton,QComboBox,QDoubleSpinBox{padding:6px;font-size:13px} QLabel#dim,QCheckBox{font-size:12px}")
        if geo.width()<1030:
            self.hist.setText('Dividir');self.hist.setIcon(type(self.hist.icon())())
            self.project.setToolTip('Proyecto')
            if geo.width()<850:self.scan.setText('Momentos');self.export.setText('Exportar')
            self.tabs.setMinimumWidth(216)
        if geo.width()<970:
            tabs=QTabWidget()
            for panel,name in [(left,'Material'),(side,'Ajustes')]:
                pane=panel.parentWidget();body.removeWidget(pane);tabs.addTab(pane,name)
            body.insertWidget(0,tabs,1);body.setStretch(1,1)
            self.resize(max(780,geo.width()-24),geo.height()-60)
        if geo.height()<710:
            from PySide6.QtWidgets import QScrollArea
            self.setMinimumSize(0,0)
            outer.removeItem(body);bodyholder=QWidget();bodyholder.setLayout(body)
            scroll=QScrollArea();scroll.setFrameShape(QFrame.NoFrame);scroll.setWidgetResizable(True)
            scroll.setWidget(bodyholder);outer.insertWidget(1,scroll,1)
            self.resize(min(1120,geo.width()-16),geo.height()-60)
        self.updateview()
    def applystyle(self):
        font,self.color,size=PRESETS[self.preset.currentText()]
        self.face.setCurrentText(font);self.sizebar.setValue(size)
        self.upper.setChecked(self.preset.currentText()=='Gaming')
        self.paintcolor()
    def paintcolor(self):
        self.swatch.setText('Resaltado     '+self.color)
        self.swatch.setStyleSheet('border:1px solid #394353;border-left:12px solid '+self.color+';border-radius:5px')
        self.updateview()
    def pick(self):
        c=QColorDialog.getColor(QColor(self.color),self)
        if c.isValid(): self.color=c.name();self.paintcolor()
    def settings(self):
        return (self.face.currentText(),self.color,self.sizebar.value(),self.heightbar.value(),self.motion.isChecked(),self.upper.isChecked())
    def mix(self):
        dialog=Mixer(self)
        if dialog.exec():
            self.sound=dialog.config
            v,speed,vol,path,*_=self.sound
            self.soundlabel.setText(list(VOICES)[list(VOICES.values()).index(v)].split(' ·')[0]+f' · {speed:.2f} ×   /   '+(Path(path).name[:20] if path else 'Sin música'))
            self.updateview()
        dialog.deleteLater()
    def choose(self):
        path=QFileDialog.getOpenFileName(self,'Abrir vídeo','','Vídeos (*.mp4 *.mkv *.mov *.webm *.avi *.m4v);;Todos (*)')[0]
        if path:
            self.framebar.setValue(0);self.src=Path(path);self.filename.setToolTip(self.src.name);self.filename.setText(self.filename.fontMetrics().elidedText(self.src.name,Qt.ElideMiddle,max(125,self.filename.width()-12)));self.start.setValue(0);self.length.setValue(15);self.updateview()
    def updateview(self,*_):
        if hasattr(self,'note'):
            active=self.cache.get(self.key(),(None,None))[1]
            self.note.setText(('Editor  ·  '+str(len(active))+' frases') if active and self.subs.isChecked() else ('Texto de muestra  ·  9:16' if self.subs.isChecked() else 'Vista sin subtítulos'))
            elapsed=self.length.value()*self.framebar.value()/1000
            self.clock.setText(f'{elapsed:04.1f}  /  {self.length.value():04.1f} s')
        self.timer.start()
    def refresh(self):
        if self.viewjob and self.viewjob.isRunning(): return self.timer.start()
        at=self.start.value()+(self.length.value()-.1)*self.framebar.value()/1000
        args=(self.src,at,self.subs.isChecked(),self.settings(),self.mode.currentIndex(),self.visual())
        self.viewjob=Job(lambda:preview(*args))
        self.viewjob.ready.connect(self.showframe)
        self.viewjob.start()
    def showframe(self,data):
        self.pix=QPixmap()
        if isinstance(data,bytes) and self.pix.loadFromData(data):self.rescale()
        else:self.image.setText('Revisa el vídeo y el inicio.')
    def rescale(self):
        if hasattr(self,'pix') and not self.pix.isNull():self.image.setPixmap(self.pix.scaled(self.image.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))
    def resizeEvent(self,e):
        super().resizeEvent(e);self.rescale()
    def key(self):
        return (self.src,self.start.value(),self.length.value(),self.script.toPlainText().strip(),self.trim.isChecked(),self.language.currentData())+(self.sound[:2] if self.script.toPlainText().strip() else ())
    def lock(self,busy):
        self.busy=busy;self.progress.setVisible(busy)
        for w in self.findChildren(QFrame,'panel'):w.setEnabled(not busy)
        self.project.setEnabled(not busy);self.hist.setEnabled(not busy);self.edit.setEnabled(not busy)
        self.export.setEnabled(not busy)
        self.scan.setEnabled(not busy)
    def search(self):
        try:
            stat=self.src.stat()
        except OSError:
            QMessageBox.warning(self,'AutoClip','Vuelve a seleccionar el vídeo.');return
        key=(self.src,stat.st_size,stat.st_mtime_ns,self.language.currentData())
        if self.recent and self.recent[0]==key:
            self.showmoments(self.recent[1]);return
        self.scan_key=key
        self.lock(True);self.cancel.show();self.scan.hide()
        self.status.setText('Analizando el archivo completo…')
        job=Job(lambda:analyze(key[0],job.progress.emit,job.isInterruptionRequested,key[3]))
        self.job=job
        job.progress.connect(self.status.setText)
        job.ready.connect(self.scanned);job.start()
    def stopscan(self):
        self.job.requestInterruption()
        self.status.setText('Cancelando análisis…')
    def scanned(self,result):
        self.lock(False);self.cancel.hide();self.scan.show()
        if isinstance(result,InterruptedError) or self.job.isInterruptionRequested():
            self.status.setText('Análisis cancelado.');return
        if isinstance(result,Exception):
            self.status.setText('No se pudo completar el análisis.')
            QMessageBox.warning(self,'AutoClip',str(result));return
        self.recent=(self.scan_key,result)
        self.status.setText('Análisis listo. Puedes volver a abrir las sugerencias.')
        self.showmoments(result)
    def showmoments(self,data):
        dialog=Moments(self,data)
        if dialog.exec():
            if dialog.batch:
                batch=Batch(self,dialog.batch,data)
                batch.exec();batch.deleteLater();dialog.deleteLater();return
            _,a,d,title,why,spoken=dialog.selected
            self.start.setValue(a);self.length.setValue(d)
            script=bool(self.script.toPlainText().strip())
            has_voice=spoken or any(x<a+d and y>a for x,y,_ in data[3])
            self.subs.setChecked(script or has_voice)
            if not has_voice and not script:self.trim.setChecked(False)
            self.status.setText('Recorte seleccionado · '+title+('   /   Narración personalizada activa' if script else ''))
            if dialog.review:self.review()
        dialog.deleteLater()
    def review(self):
        key=self.key()
        _,cues=self.cache.get(key,(None,None))
        path=self.views.get((key,self.mode.currentIndex(),self.sound,self.visual()))
        if path and (cues or not self.subs.isChecked()):
            return self.open_editor(path,cues)
        path=Path(self.scratch.name)/('preview'+str(len(list(Path(self.scratch.name).glob('*.mp4'))))+'.mp4')
        captions=self.subs.isChecked()
        self.lock(True)
        self.status.setText('Preparando el reproductor…'+('   ·   Subtítulos: '+self.language.currentText() if captions else ''))
        self.pending=path
        mode=self.mode.currentIndex()
        sound=self.sound;visual=self.visual()
        self.job=Job(lambda:render(key[0],path,*key[1:4],captions,edited=cues,prepare=True,language=key[5],trim=key[4],mode=mode,settings=sound,visual=visual))
        self.job.ready.connect(self.prepared);self.job.start()
    def prepared(self,result):
        self.lock(False)
        if isinstance(result,Exception):
            self.status.setText('Comprueba el recorte y la pista de audio.')
            QMessageBox.warning(self,'AutoClip',str(result));return
        cues,device=result
        self.views[self.key(),self.mode.currentIndex(),self.sound,self.visual()]=self.pending
        self.cache[self.key()]=(self.pending,cues)
        self.open_editor(self.pending,cues)
    def open_editor(self,path,cues):
        dialog=Editor(self,path,cues if self.subs.isChecked() else None,self.settings())
        if dialog.exec() and dialog.result_cues:
            self.cache[self.key()]=(path,dialog.result_cues)
            self.status.setText('Cambios aplicados al recorte actual. Exporta para guardar el MP4 y el SRT.')
        else:self.status.setText('Listo')
        dialog.deleteLater()
        self.updateview()
    def save(self):
        path=QFileDialog.getSaveFileName(self,'Exportar con nombre nuevo','Clip.mp4','Vídeo (*.mp4)')[0]
        if not path:return
        self.target=path
        args=(self.src,path,self.start.value(),self.length.value(),self.script.toPlainText().strip(),self.subs.isChecked(),self.settings(),self.cache.get(self.key(),(None,None))[1])
        self.lock(True);self.status.setText('Procesando el clip en este equipo…')
        mode=self.mode.currentIndex()
        trim=self.trim.isChecked()
        sound=self.sound;visual=self.visual()
        language=self.language.currentData()
        self.job=Job(lambda:render(*args,language=language,trim=trim,mode=mode,settings=sound,visual=visual));self.job.ready.connect(self.done);self.job.start()
    def done(self,result):
        self.lock(False)
        if isinstance(result,Exception):
            self.status.setText('Exportación interrumpida');QMessageBox.warning(self,'AutoClip',str(result))
        else:
            record([self.target])
            self.status.setText('Vídeo guardado'+('   ·   Subtítulos y SRT   /   '+result.upper() if result else ('   ·   SRT guardado' if self.subs.isChecked() else '')))
    def closeEvent(self,e):
        if self.busy:e.ignore();self.status.setText('Espera a que termine la exportación.');return
        self.timer.stop()
        if self.viewjob:self.viewjob.wait()
        if hasattr(self,'job'):self.job.wait()
        self.scratch.cleanup()
        e.accept()
def main():
    app=QApplication(sys.argv)
    app.setStyle('Fusion')
    w=Studio();w.show()
    if '--self-test' in sys.argv:
        from recursos import STATE
        def verify():
            if hasattr(w,'pix') and not w.pix.isNull():
                w.grab().save(str(STATE/'prueba.png'))
                (STATE/'prueba.txt').write_text('OK 1.1 '+codec(ff))
                w.close()
            else:QTimer.singleShot(250,verify)
        QTimer.singleShot(800,verify);QTimer.singleShot(30000,app.quit)
    app.exec()





