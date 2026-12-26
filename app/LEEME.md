# AutoClip Studio 1.4

## Tu primer montaje
1. Pulsa **Importar** o Ctrl+I. La biblioteca guarda accesos a los vídeos durante la sesión. En ventanas estrechas usa el selector del visor. Cada montaje parte de un único vídeo. En **Edición** elige inicio y duración antes de cortar.
2. En **Estilo** elige el idioma del audio y la salida. Para conservar el idioma selecciona Original. Ajusta la fuente, el color de la palabra resaltada, el tamaño y la posición. La vista previa aproxima el estilo final. Para vídeo sin voz desactiva los subtítulos.
3. Pulsa **Reproducir**. La primera vez se prepara el intervalo en tu PC. En **Texto**, haz doble clic sobre palabras o tiempos para corregirlos. Las correcciones válidas se incorporan al proyecto. La locución se regenera al volver a reproducir si cambias el texto doblado.
4. Arrastra la regla para avanzar. Selecciona la pista y pulsa **S** para cortar. Arrastra segmentos para reordenarlos. Clic derecho para recortar o restaurar. Usa **Supr**, **Ctrl+Z**, **Ctrl+Y** o **Espacio** con la línea de tiempo enfocada. Hasta 64 segmentos. Las miniaturas son referencias del original. Para intervalos mayores de dos minutos se repite una miniatura.
5. **+ Audio** importa un sonido en el cabezal. Hay dos pistas y hasta 32 clips. Doble clic para el volumen. Al reordenar el vídeo los sonidos adicionales mantienen su posición en el montaje. El audio que exceda la duración se corta.
6. Guarda con **Ctrl+S** antes de cerrar. Mantén los archivos en sus ubicaciones. El proyecto guarda el intervalo activo. Los lotes usan intervalos propios. Elige **Formato** para MP4 vertical, horizontal, cuadrado, 4:5 u original. Pulsa **Exportar**.

## Desinstalación

Cierra AutoClip y elige AutoClip Studio 1.4 en Aplicaciones instaladas de Windows. También puedes ejecutar Desinstalar AutoClip 1.4.exe en la carpeta instalada. Desinstalar conserva tus clips, proyectos y plantillas. La casilla opcional elimina preferencias de ventana, historial de exportaciones y registro de errores compartidos. Se conservan los archivos modificados.

## Dividir un vídeo completo

Pulsa **Dividir** o **Ctrl+D**. Elige segundos por clip (60 por defecto) o número de partes. Con 600 segundos obtienes 10 partes de un minuto. Un resto más corto se incluye por defecto y puedes excluirlo. Con número de partes se reparte todo, redondeando al milisegundo. Los cortes reales dependen de la precisión de la duración del archivo y de los fotogramas. Revisa los nombres y elige una carpeta. Cada lote guarda un Resumen.json.

La división parte del segundo cero, ignora los silencios a recortar y los tiempos y guion del editor individual. Utiliza el encuadre, mezcla y estilo activos. Para no recortar los lados selecciona Plano completo. Se puede narrar cada fila por separado. Hasta 5000 partes por lote. En clips sin habla detectada se guarda solo el vídeo. Consulta los errores por fila antes de cerrar.

## Idioma y traducción

Puedes transcribir en español, inglés, francés, portugués, italiano o alemán y usar detección automática. Hay traducción del inglés al español. Desde las demás opciones de origen, incluido el español, la traducción es hacia inglés. Con detección automática la traducción de salida siempre es al inglés. Selecciona Inglés manualmente para obtener español.

En **Voz e IA** activa Doblar voz y deja el guion vacío. Elige en Estilo los idiomas. En Voz y mezcla prueba las voces compatibles. Ambiente reduce el canal central durante la narración, sin aislar por completo el habla. Puede oírse la voz anterior. Elige Sin ambiente para sustituir el sonido. Revisa cifras, nombres, ritmo y tiempos antes de entregar.

La detección, traducción y generación de voz se ejecutan localmente. El instalador base usa CPU para la transcripción. Para acelerarla coloca Nvidia.data en la carpeta del instalador antes de instalar en un equipo compatible. La codificación NVENC es independiente. Los vídeos largos pueden requerir mucho espacio y memoria, especialmente en el editor con previsualización. Para sesiones largas conviene dividir primero.


Abre AutoClip.exe o el acceso directo de AutoClip Studio. La demo de carrera carga con narración y música. Selecciona tu vídeo para empezar un trabajo propio. La regla de tiempo permite recorrer el montaje. Pulsa Reproducir para comprobar los cambios.

## Proyectos y clientes

- Ctrl+S guarda el recorte activo en un proyecto .aclip junto con guion, ajustes y correcciones de ese recorte. Ctrl+O lo recupera.
- Ctrl+Mayús+S crea una plantilla .actema. Ctrl+Mayús+O aplica encuadre, estilo, ajustes de sonido, música y marca sin sustituir vídeo, tiempos, título ni guion.
- Ctrl+H muestra las últimas 120 exportaciones registradas. Selecciona una para abrir la carpeta que la contiene.
- Marca permite elegir logotipo, esquina, opacidad, perfil de color y fundido de entrada y salida. No hay transiciones entre dos vídeos distintos.
- En Crear lote puedes escribir una narración diferente en la última columna de cada fila con doble clic. Una celda vacía conserva el audio original. Todos los clips comparten los demás ajustes de mezcla y marca.

Guarda antes de cambiar de recorte o cerrar. Los proyectos y plantillas contienen rutas locales y no empaquetan vídeos, música ni logotipos. Conserva el material en su ubicación y no compartas estos archivos sin revisar las rutas. El instalador incluye los modelos y el entorno de ejecución para Windows x64.



## Locución, música y título

Escribe un guion en la ventana principal y pulsa Voz y mezcla. Escucha la prueba y comprueba la duración antes de exportar. Dora, Álex y Santa hablan español. Heart y Michael hablan inglés. Las cinco voces se generan localmente con Kokoro. Sabina usa Windows y no tiene control de velocidad. Separa las frases con puntos o saltos de línea. Si hay guion se sustituye el sonido original. Deja el campo vacío para conservarlo.

Puedes elegir un archivo musical o la pieza instrumental Órbita. El volumen de la pista principal y el de la música son independientes. La reducción de ruido actúa sobre el audio original. La prueba de voz sirve para comprobar el timbre y la velocidad. Usa Reproducir para oír la mezcla. El título se muestra al principio durante un máximo de 4,2 segundos.

Las voces de Kokoro usan el guion como fuente de subtítulos cuando no se acortan silencios. Los tiempos de cada frase provienen de la voz y los de las palabras se estiman. Revísalos en el editor. La cola usa el título y los ajustes de mezcla del editor, y usa el guion específico de cada fila cuando lo hayas escrito.

Se reutilizan en memoria las últimas seis locuciones y hasta dieciocho análisis de encuadre. Al cerrar la aplicación se liberan. Mantén los recursos de la instalación juntos. Modelo de voz en https://huggingface.co/hexgrad/Kokoro-82M.


## Producción por lotes

Selecciona un vídeo, el estilo de subtítulos y el encuadre. Pulsa Buscar momentos y elige el filtro y la duración antes de marcar filas. Cada clic añade o quita una propuesta. Todos y Ninguno permiten cambiar la selección completa. Cambiar el filtro vuelve a generar la lista.

Pulsa Crear lote, escribe el nombre del cliente o proyecto y cambia los títulos con doble clic. La cola usa el audio original, salvo que añadas un guion a la fila correspondiente. Los subtítulos y el recorte de pausas se aplican solo a segmentos con voz detectada cuando la opción correspondiente está activa. Se reutilizan las correcciones de la sesión si coinciden archivo, tiempos, recorte de pausas y audio original.

Elige la carpeta de destino. Se crea una subcarpeta nueva con fecha y hora. Los MP4 se verifican antes de pasar al siguiente. Resumen.json incluye los tiempos originales y el estado de cada elemento. Detener tras este clip conserva los resultados terminados. Si un elemento falla, revisa el detalle del error antes de repetirlo.

## Rendimiento

Acortar silencios es opcional. Detecta audio por debajo de −38 dB durante al menos 0,85 segundos y conserva un margen junto a la voz. Puede afectar a voces bajas o a escenas sin diálogo. Si necesitas mantener todo el vídeo, deja esa opción apagada.

La aplicación comprueba NVENC y usa H.264 por CPU si no está disponible. El reconocimiento intenta usar CUDA y puede recurrir a CPU.


