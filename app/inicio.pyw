import os,sys,traceback,ctypes
from pathlib import Path
def report(t,e,tb):
    try:
        from recursos import STATE
        (STATE/'ultimo-error.log').write_text(''.join(traceback.format_exception(t,e,tb)),encoding='utf8')
    except Exception:pass
    ctypes.windll.user32.MessageBoxW(None,'AutoClip no pudo completar la operación.\n\n'+str(e)[:350]+'\n\nRevisa el archivo ultimo-error.log en la carpeta de datos.','AutoClip Studio',16)
if __name__=='__main__':
    sys.excepthook=report
    if sys.stdout is None:sys.stdout=open(os.devnull,'w')
    if sys.stderr is None:sys.stderr=open(os.devnull,'w')
    from interfaz import main
    main()
