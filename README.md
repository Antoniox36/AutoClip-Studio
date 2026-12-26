# AutoClip Studio 1.2

- **Inicio** abre proyectos, importa vídeo, busca momentos y divide en partes.
- **Edición** ajusta el intervalo. Abre el reproductor, arrastra el cabezal, corta, mueve con las flechas o quita segmentos. Deshacer recupera el paso anterior. Todo restaura el intervalo. Aplica los cambios y guarda el proyecto. Hasta 64 segmentos por montaje individual. El monitor principal muestra la fuente. Reproduce el montaje en el editor. Los lotes usan sus propios intervalos.
- **Voz e IA** permite doblar una narración en inglés al español con una sola voz por vídeo. Elige la voz en Voz y mezcla y deja vacío el guion. Sustituye toda la pista original, incluido el ambiente. Revisa la traducción, aplica y vuelve a abrir para escuchar los cambios. Si una frase no cabe, acórtala en el editor con idioma Inglés → español y doblaje desactivado, aplica y reactiva el doblaje.
- **Formato** ofrece MP4 vertical, horizontal, cuadrado o 4:5 con 720 o 1080 píxeles de lado corto. Original conserva las dimensiones visibles redondeadas a píxeles pares. Los subtítulos se incrustan y se guardan en SRT cuando están activados.


Editor local de vídeo para Windows x64. Incluye división por duración o cantidad, transcripción multilingüe y traducción local de inglés a español, narración sintética, encuadre, selección de momentos y exportación por lotes.

![Vista del editor](editor.png)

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

