from pathlib import Path
import os,sys,json
from recursos import WORK as base
bins=list((Path(sys.prefix)/'Lib/site-packages/nvidia').glob('*/bin'))
os.environ['PATH']=os.pathsep.join([str(p) for p in bins]+[os.environ['PATH']])
handles=[os.add_dll_directory(str(p)) for p in bins]
from faster_whisper import WhisperModel

def stamp(ms):
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'

def transcribe(audio,device):
    import wave, numpy as np
    with wave.open(audio,'rb') as wav:
        audio=np.frombuffer(wav.readframes(wav.getnframes()),dtype='<i2').astype(np.float32)/32768
    model=WhisperModel(str(base/'small'),device=device,compute_type='float16' if device=='cuda' else 'int8',cpu_threads=4)
    segments,info=model.transcribe(audio,language='es',word_timestamps=True,condition_on_previous_text=False,vad_filter=True,vad_parameters=dict(min_silence_duration_ms=400,speech_pad_ms=250))
    from types import SimpleNamespace
    segments=list(segments)
    # A repeated sentence can be skipped by the decoder. Retry only an uncovered tail.
    if segments and info.duration-segments[-1].end>=2:
        offset=float(segments[-1].end)+0.12
        tail,_=model.transcribe(audio[int(offset*16000):],language="es",word_timestamps=True,condition_on_previous_text=False,vad_filter=True,vad_parameters=dict(min_silence_duration_ms=400,speech_pad_ms=250))
        for seg in tail:
            if seg.avg_logprob > -1.0 and seg.no_speech_prob < .6:
                segments.append(SimpleNamespace(words=[SimpleNamespace(start=w.start+offset,end=min(info.duration,w.end+offset),word=w.word) for w in seg.words or []]))
    groups=[]
    group=[]
    for seg in segments:
        for word in seg.words or []:
            if group and (word.end-group[0].start>3 or word.start-group[-1].end>.5 or len(''.join(w.word for w in group)+word.word)>30):
                groups.append(group)
                group=[]
            group.append(word)
            if word.word.endswith(('.','?','!')):
                groups.append(group)
                group=[]
    if group: groups.append(group)
    lines=[]
    cues=[]
    for i,g in enumerate(groups):
        start=round(g[0].start*1000)
        limit=round((groups[i+1][0].start if i+1<len(groups) else info.duration)*1000)
        end=min(limit,max(start+500,round(g[-1].end*1000)+120))
        if end>start:
            cues.append([start,end,[[round(w.start*1000),w.word] for w in g]])
            lines.append(f'{len(lines)+1}\n{stamp(start)} --> {stamp(end)}\n'+''.join(w.word for w in g).strip()+'\n')
    if not lines: raise ValueError('No se detectó voz. Prueba otro fragmento o desactiva los subtítulos.')
    Path('words.json').write_text(json.dumps(cues),encoding='utf8')
    Path('clip.srt').write_text('\n'.join(lines),encoding='utf8')
if __name__=='__main__':
    transcribe(sys.argv[1],sys.argv[2])


