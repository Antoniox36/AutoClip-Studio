# Revisión antes de distribuir

Conservar avisos, licencias y versiones, revisar condiciones de modelos y voces y preparar las fuentes correspondientes cuando proceda. Lista preliminar.

- [Python integrado](https://www.python.org/downloads/release/python-31210/) y paquetes de runtime/Lib/site-packages.
- [Qt y PySide6](https://www.qt.io/licensing/open-source-lgpl-obligations). Revisar sustitución de bibliotecas y avisos.
- [FFmpeg](https://ffmpeg.org/legal.html) con GPL y version3 habilitados y [eSpeak NG](https://github.com/espeak-ng/espeak-ng). Revisar fuentes y obligaciones de distribución.
- [CUDA y cuBLAS](https://docs.nvidia.com/cuda/eula/index.html). Comprobar componentes redistribuibles.
- [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), [YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) y [Whisper small](https://huggingface.co/Systran/faster-whisper-small). Verificar cada archivo de voz y la procedencia de los medios.
