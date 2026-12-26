"""Editable track. Clip-local times stay stable as the user changes playback order."""
from PySide6.QtCore import Qt,QRectF,Signal
from PySide6.QtGui import QColor,QPainter,QPen,QFont
from PySide6.QtWidgets import QWidget
from montaje import validate

def clock(ms):
    s=ms//1000
    return f'{s//60:02d}:{s%60:02d}.{ms//100%10}'

class Timeline(QWidget):
    seek=Signal(int)
    modified=Signal()
    hint=Signal(str)

    def __init__(self,parent,parts=None):
        super().__init__(parent)
        self.parts=[];self.current=0;self.source=0;self.position=0
        self.initial=parts;self.history=[];self.cues=[]
        self.setMinimumHeight(83);self.setMaximumHeight(94)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip('Haz clic o arrastra para recorrer el montaje. Selecciona un bloque para editarlo.')
        self.setAccessibleName('Línea de tiempo del montaje')

    def load(self,duration):
        if duration<=0 or self.parts:return
        self.source=duration
        try:self.parts=validate(self.initial,duration) if self.initial else [[0,duration]]
        except ValueError:
            self.parts=[[0,duration]]
            self.hint.emit('El clip cambió. Revisa los cortes antes de aplicar.')
        self.position=self.parts[0][0];self.update()
    def total(self):return sum(b-a for a,b in self.parts)
    def output_time(self):
        if not self.parts:return 0
        a,b=self.parts[self.current]
        return sum(y-x for x,y in self.parts[:self.current])+max(0,min(b-a,self.position-a))
    def point(self,ms):
        if not self.parts:return
        ms=max(0,min(ms,self.total()-1))
        for i,(a,b) in enumerate(self.parts):
            if ms<b-a:
                self.current=i;self.position=a+ms;self.seek.emit(self.position);self.update();return
            ms-=b-a
    def select(self,i):
        self.current=max(0,min(i,len(self.parts)-1))
        self.position=self.parts[self.current][0];self.seek.emit(self.position);self.update()
    def edit(self,action):
        if not self.parts:return
        i=self.current;a,b=self.parts[i];pos=self.position
        before=([s[:] for s in self.parts],i)
        if action=='undo':
            if not self.history:return
            self.parts,i=self.history.pop()
        else:
            if action=='split':
                if min(pos-a,b-pos)<100 or len(self.parts)>=64:
                    self.hint.emit('Deja al menos 0,1 s a cada lado del corte. Máximo 64 segmentos.');return
                self.parts[i:i+1]=[[a,pos],[pos,b]];i+=1
            elif action=='delete':
                if len(self.parts)<2:self.hint.emit('Primero divide el vídeo. Debe quedar al menos un segmento.');return
                self.parts.pop(i)
            elif action in ('left','right'):
                j=i+(-1 if action=='left' else 1)
                if j not in range(len(self.parts)):return
                self.parts[i],self.parts[j]=self.parts[j],self.parts[i];i=j
            elif action=='reset':self.parts=[[0,self.source]];i=0
            elif action in ('in','out'):
                clip=[pos,b] if action=='in' else [a,pos]
                if clip[1]-clip[0]<100:self.hint.emit('Conserva al menos 0,1 s.');return
                self.parts[i]=clip
            else:return
            self.history.append(before);self.history=self.history[-100:]
        self.select(i);self.modified.emit()
    def mousePressEvent(self,e):
        self.point(round((e.position().x()-9)/max(1,self.width()-18)*self.total()))
    def mouseMoveEvent(self,e):
        if e.buttons() & Qt.LeftButton:self.mousePressEvent(e)
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(),QColor('#101620'))
        if not self.parts:return
        p.setFont(QFont('Segoe UI',9))
        width=self.width()-18;scale=width/self.total()
        n=max(1,width//110)
        for j in range(n+1):
            x=9+width*j/n
            p.setPen(QColor('#455268'));p.drawLine(int(x),20,int(x),25)
            p.setPen(QColor('#a1b1c6'));p.drawText(int(min(x+3,width-42)),15,clock(round(j*self.total()/n)))
        off=0
        for i,(a,b) in enumerate(self.parts):
            x=9+off*scale;w=(b-a)*scale
            chosen=i==self.current
            p.setBrush(QColor('#17483f' if chosen else '#23334c'));p.setPen(QPen(QColor('#72ebc5' if chosen else '#415979'),1))
            p.drawRoundedRect(QRectF(x,28,max(1,w-3),32),5,5)
            p.setPen(QColor('#d9fff2' if chosen else '#c2d4ef'))
            if w>32:p.drawText(int(x+8),49,f'{i+1:02d}'+(f'    {clock(a)}  –  {clock(b)}' if w>170 else ''))
            p.fillRect(QRectF(x,65,max(1,w-3),10),QColor('#223041'))
            for begin,end,_ in self.cues:
                if end<=a:continue
                if begin>=b:break
                p.fillRect(QRectF(x+(max(begin,a)-a)*scale,65,max(1,(min(b,end)-max(begin,a))*scale-1),10),QColor('#a598f9'))
            off+=b-a
        x=round(9+self.output_time()*scale)
        p.setPen(QPen(QColor('#ffca75'),2));p.drawLine(x,21,x,79)
        p.fillRect(x-4,20,9,5,QColor('#ffca75'))
