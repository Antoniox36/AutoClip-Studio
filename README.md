# AutoClip Studio 1.1

Editor local de vídeo vertical para Windows x64. Incluye división por duración o cantidad, transcripción multilingüe y traducción local de inglés a español, narración sintética, encuadre, selección de momentos y exportación por lotes.

![Vista compacta del editor](editor.png)

## Desarrollo

Este repositorio requiere el archivo privado AutoClip.data de la versión 1.1 con CPython 3.12, bibliotecas, modelos y medios de prueba. En una copia limpia, con Python 3.12 y el compilador de .NET Framework 4 instalado, ejecuta desde la raíz en PowerShell.

    python windows/prepare.py "D:\Instalador\AutoClip.data"
    .\AutoClip.exe

Para comprobar el editor y la exportación en una sesión de prueba usa los siguientes comandos.

    $env:QT_QPA_PLATFORM="offscreen"
    .\AutoClip.exe --self-test
    .\runtime\python.exe -s -X utf8 tests/smoke.py

El instalador utiliza windows/Setup.cs como plantilla. DATAHASH, APPHASH y GPUHASH se sustituyen por las sumas SHA-256 de AutoClip.data, Programa.data y el complemento opcional Nvidia.data en mayúsculas antes de compilar. Programa.data es un ZIP con AutoClip.exe y app/. No se incluyen binarios de distribución.

Consulta la [guía de edición](app/LEEME.md) y las [dependencias](THIRD_PARTY.md). Versión de prueba interna. No se ha elegido una licencia de publicación.

