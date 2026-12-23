"""Local face detection and group-aware 9:16 framing. No identity data is stored."""
from pathlib import Path
import subprocess as sp
import sys
import math
import statistics
import numpy as np

from recursos import WORK,worker
sys.path.insert(0,str(WORK/'vision'))
import cv2
cv2.setNumThreads(2)
MODES=('Automático · rostros y grupos','Plano completo · fondo difuso','Recorte central')
RATE=6
CENTER='scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,format=yuv420p'
FULL=('split=2[bg][fg];[bg]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,'
      'boxblur=14:2,eq=brightness=-0.15,scale=1080:1920:flags=fast_bilinear,setsar=1[blur];'
      '[fg]scale=1080:1920:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1[fit];'
      '[blur][fit]overlay=(W-w)/2:(H-h)/2,setsar=1,format=yuv420p')

def samples(ff,src,start,length,first=False):
    # BMP frames carry their own dimensions, including FFmpeg's display rotation.
    args=[ff,'-v','error','-ss',str(start),'-t',str(length),'-i',src,'-an','-vf',
          ('' if first else 'fps=6:start_time=0:round=up,')+'scale=768:768:force_original_aspect_ratio=decrease:force_divisible_by=2',
          '-pix_fmt','bgr24','-c:v','bmp','-f','image2pipe']
    if first:args+=['-frames:v','1']
    with sp.Popen(args+['-'],stdout=sp.PIPE,stderr=sp.DEVNULL,creationflags=sp.CREATE_NO_WINDOW) as proc:
        detector=None
        while True:
            header=proc.stdout.read(6)
            if not header:break
            if header[:2]!=b'BM':raise ValueError('No se pudo analizar la imagen.')
            buf=header+proc.stdout.read(int.from_bytes(header[2:6],'little')-6)
            frame=cv2.imdecode(np.frombuffer(buf,dtype=np.uint8),cv2.IMREAD_COLOR)
            h,w=frame.shape[:2]
            if abs(w/h-9/16)<.003:
                yield w,h,[],None
                proc.stdout.close()
                return
            if detector is None:
                detector=cv2.FaceDetectorYN.create(str(WORK/'yunet.onnx'),'',(w,h),.72,.3,100)
            faces=detector.detect(frame)[1]
            boxes=[] if faces is None else [tuple(map(float,f[:4])) for f in faces if min(f[2:4])>=15]
            yield w,h,boxes,cv2.resize(frame,(24,16),interpolation=cv2.INTER_AREA)
        if proc.wait():raise ValueError('No se pudo analizar el vídeo. Prueba el modo Plano completo.')

def target(w,h,boxes):
    if not boxes:return None
    horizontal=w/h>=9/16
    span=w if horizontal else h
    crop=h*9/16 if horizontal else w*16/9
    if span-crop<2:return None
    axis=0 if horizontal else 1
    left=min(b[axis]-.17*b[axis+2] for b in boxes)
    right=max(b[axis]+1.17*b[axis+2] for b in boxes)
    left=max(0,left);right=min(span,right)
    if right-left>crop:return False
    return (max(0,right-crop)/(span-crop), min(left,span-crop)/(span-crop),
            max(0,min(1,((left+right-crop)/2)/(span-crop))))

def trajectory(frames):
    # Bridge short misses only within one scene. Stay wide around groups and cuts.
    raw=[target(w,h,b) for w,h,b,_ in frames]
    cuts=[0]+[i for i in range(1,len(raw)) if cv2.absdiff(frames[i-1][3],frames[i][3]).mean()>44]+[len(raw)]
    points=[]
    for a,b in zip(cuts,cuts[1:]):
        segment=raw[a:b]
        last=None
        if len(segment)>3 and sum(bool(v) for v in segment)<2:
            points.extend([None]*len(segment))
            continue
        for i,v in enumerate(segment):
            nearby=segment[max(0,i-2):i+3]
            if False in nearby:
                points.append(None);last=None;continue
            seen=[x for x in nearby if x]
            if not seen or (len(segment)>3 and len(seen)==1 and not v):
                points.append(None);last=None;continue
            x=statistics.median(p[2] for p in seen)
            if last is not None:
                x=last if abs(x-last)<.024 else last+.55*(x-last)
            if v:x=max(v[0],min(v[1],x))
            points.append(x);last=x
    return points,set(cuts)

from functools import lru_cache

@lru_cache(maxsize=18)
def plan(ff,src,start,length,first,mtime,size):
    frames=list(samples(ff,src,start,length,first))
    if not frames:raise ValueError('No hay fotogramas. Comprueba el inicio del recorte.')
    return (*frames[0][:2],*trajectory(frames)) if frames[0][-1] is not None else (*frames[0][:2],[],set())

def framing(ff,src,start,length,mode,tmp,first=False):
    if mode==2:return CENTER
    if mode==1:return FULL
    stat=Path(src).stat()
    w,h,points,cuts=plan(str(ff),str(src),start,length,first,stat.st_mtime_ns,stat.st_size)
    if not points:return CENTER
    if all(p is None for p in points):return FULL
    axis='x' if w/h>=9/16 else 'y'
    extra='iw-ow' if axis=='x' else 'ih-oh'
    initial=next(p for p in points if p is not None)
    commands=[]
    intervals=[]
    for i,p in enumerate(points):
        if p is None:
            if intervals and intervals[-1][1]==i:intervals[-1][1]=i+1
            else:intervals.append([i,i+1])
            continue
        q=points[i+1] if i+1<len(points) and i+1 not in cuts else None
        for j in range(5):
            val=p if q is None else p+(q-p)*j/5
            commands.append(f'{(i+j/5)/RATE:.6f} crop {axis} ({extra})*{val:.6f};')
    Path(tmp,'pan.txt').write_text('\n'.join(commands),encoding='ascii')
    pan=(f'scale=1080:1920:force_original_aspect_ratio=increase,sendcmd=f=pan.txt,'
         f'crop=w=1080:h=1920:{axis}=({extra})*{initial:.6f},setsar=1,format=yuv420p')
    if not intervals:return pan
    enabled='+'.join(f'between(t,{a/RATE:.5f},{b/RATE if b<len(points) else length:.5f})' for a,b in intervals)
    return f"split=2[follow][wide];[follow]{pan}[tight];[wide]{FULL}[all];[tight][all]overlay=enable='{enabled}'"

