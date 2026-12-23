from pathlib import Path
import sys,tempfile
from recursos import WORK,STATE,worker
import studio,interfaz
from sonido import speak
from momentos import analyze,rank
from PySide6.QtWidgets import QApplication
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtCore import QTimer,QUrl
print('Runtime',sys.path,flush=True)
assert all('AppData\\Roaming' not in f for f in sys.path)
print('Voz',speak('Hola, esta es una prueba de voz.','ef_dora',1.0)[1],flush=True)
src=WORK/'media09/intro.mp4'
with tempfile.TemporaryDirectory() as tmp:
    out=Path(tmp)/'demo.mp4'
    print('ASR',studio.render(src,out,0,6,'',True),out.stat().st_size,out.with_suffix('.srt').read_text(encoding='utf8')[:110],flush=True)
    import recursos
    recursos.codec=lambda ff:'libx264'
    studio.render(src,Path(tmp)/'cpu.mp4',0,1,'',False)
    print('cpu OK',flush=True)
    from encuadre import samples
    print('cv',next(samples(interfaz.ff,out,0,1,True))[0])
    app=QApplication([])
    player=QMediaPlayer();player.setSource(QUrl.fromLocalFile(str(out)))
    QTimer.singleShot(1800,app.quit);app.exec()
    print('player',player.duration(),player.errorString(),flush=True)
    assert player.duration()>5000

    player.stop();player.setSource(QUrl());app.processEvents()
