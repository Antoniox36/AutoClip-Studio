# AutoClip Studio 1.3

- **Inicio** abre proyectos, importa vídeo, busca momentos y divide en partes.
- **Edición** ajusta el intervalo. Pulsa **Abrir línea de tiempo** bajo el visor. Busca sobre la regla, corta y arrastra un bloque de vídeo sobre otro para reordenarlos. Los subtítulos y el sonido principal siguen los cortes. Se pueden combinar hasta 64 tramos de un vídeo. El visor principal muestra la fuente y el editor reproduce el montaje.
- **+ Audio** coloca un archivo local en la posición actual. Arrastra horizontalmente o entre las dos pistas y haz doble clic para ajustar el volumen. Admite hasta 32 clips adicionales. Los sonidos permanecen en su tiempo de salida al mover el vídeo y se recortan al final. Mantén los archivos en su ubicación al guardar el proyecto. Los lotes usan sus propios intervalos y mezcla general.
- Con la línea de tiempo enfocada usa **Espacio** para reproducir, **S** para cortar, **Supr** para quitar y **Ctrl+Z / Ctrl+Y** para deshacer o rehacer el montaje. Para cortar audio, selecciónalo y sitúa el cabezal en la regla. Aplica los cambios antes de guardar el proyecto.
- **Voz e IA** permite doblar una narración en inglés al español con una sola voz por vídeo. Elige la voz en Voz y mezcla y deja vacío el guion. Ambiente conserva parte del original y atenúa el centro durante la locución. Puede quedar diálogo, especialmente en pausas o con voces laterales. Elige Sin ambiente para reemplazar todo el sonido. Los proyectos anteriores empiezan sin ambiente. Revisa la traducción, aplica y vuelve a abrir para escuchar los cambios. Si una frase no cabe, acórtala en el editor con idioma Inglés → español y doblaje desactivado, aplica y reactiva el doblaje.
- **Formato** ofrece MP4 vertical, horizontal, cuadrado o 4:5 con 720 o 1080 píxeles de lado corto. Original conserva las dimensiones visibles redondeadas a píxeles pares. Los subtítulos se incrustan y se guardan en SRT cuando están activados.


## Dividir un vídeo completo

Pulsa **Dividir** o **Ctrl+D**. Elige segundos por clip (60 por defecto) o número de partes. Con 600 segundos obtienes 10 partes de un minuto. Un resto más corto se incluye por defecto y puedes excluirlo. Con número de partes se reparte todo, redondeando al milisegundo. Los cortes reales dependen de la precisión de la duración del archivo y de los fotogramas. Revisa los nombres y elige una carpeta. Cada lote guarda un Resumen.json.

La división parte del segundo cero, ignora los silencios a recortar y los tiempos y guion del editor individual. Utiliza el encuadre, mezcla y estilo activos. Para no recortar los lados selecciona Plano completo. Se puede narrar cada fila por separado. Hasta 5000 partes por lote. En clips sin habla detectada se guarda solo el vídeo. Consulta los errores por fila antes de cerrar.

## Idioma y traducción

En Subtítulos selecciona Español, Inglés, Detectar idioma (transcripción original) o Inglés → español. Esta última opción mantiene el audio y traduce los subtítulos incrustados y el SRT. Revisa nombres propios, cifras y sincronía antes de entregar. El tiempo de cada palabra traducida se estima dentro de la frase. Para traducir deja el guion vacío y activa los subtítulos. Los guiones escritos sustituyen la voz y conservan su texto. Se guarda el idioma en proyectos y plantillas. Proyectos 0.9 y 1.0 abren en español.

La detección, traducción y generación de voz se ejecutan localmente. El instalador base usa CPU para la transcripción. Para acelerarla coloca Nvidia.data en la carpeta del instalador antes de instalar en un equipo compatible. La codificación NVENC es independiente. Los vídeos largos pueden requerir mucho espacio y memoria, especialmente en el editor con previsualización. Para sesiones largas conviene dividir primero.


Abre AutoClip.exe o el acceso directo de AutoClip Studio. La demo de carrera carga con narración y música. Selecciona tu vídeo para empezar un trabajo propio. El deslizador central explora el original. Usa Reproducir y editar para comprobar el clip procesado y aplicar correcciones.

## Proyectos y clientes

- Ctrl+S guarda el recorte activo en un proyecto .aclip junto con guion, ajustes y correcciones de ese recorte. Ctrl+O lo recupera.
- Ctrl+Mayús+S crea una plantilla .actema. Ctrl+Mayús+O aplica encuadre, estilo, ajustes de sonido, música y marca sin sustituir vídeo, tiempos, título ni guion.
- Ctrl+H muestra las últimas 120 exportaciones registradas. Selecciona una para abrir la carpeta que la contiene.
- Marca permite elegir logotipo, esquina, opacidad, perfil de color y fundido de entrada y salida. No hay transiciones entre dos vídeos distintos.
- En Crear lote puedes escribir una narración diferente en la última columna de cada fila con doble clic. Una celda vacía conserva el audio original. Todos los clips comparten los demás ajustes de mezcla y marca.

Guarda antes de cambiar de recorte o cerrar. Los proyectos y plantillas contienen rutas locales y no empaquetan vídeos, música ni logotipos. Conserva el material en su ubicación y no compartas estos archivos sin revisar las rutas. El instalador incluye los modelos y el entorno de ejecución para Windows x64.



## Locución, música y título

Escribe un guion en la ventana principal y pulsa Voz, música y título. Escucha la prueba y comprueba la duración antes de exportar. Dora, Álex y Santa se generan localmente con Kokoro. Sabina usa Windows y no tiene control de velocidad. Separa las frases con puntos o saltos de línea. Si hay guion se sustituye el sonido original. Deja el campo vacío para conservarlo.

Puedes elegir un archivo musical o la pieza instrumental Órbita. El volumen de la pista principal y el de la música son independientes. La reducción de ruido actúa sobre el audio original. La prueba de voz sirve para comprobar el timbre y la velocidad. Usa Reproducir y editar para oír la mezcla. El título se muestra al principio durante un máximo de 4,2 segundos.

Las tres voces nuevas usan el guion como fuente de subtítulos cuando no se acortan silencios. Los tiempos de cada frase provienen de la voz y los de las palabras se estiman. Revísalos en el editor. La cola usa el título y los ajustes de mezcla del editor, y usa el guion específico de cada fila cuando lo hayas escrito.

Se reutilizan en memoria las últimas seis locuciones y hasta dieciocho análisis de encuadre. Al cerrar la aplicación se liberan. Mantén los recursos de la instalación juntos. Modelo de voz en https://huggingface.co/hexgrad/Kokoro-82M.


## Producción por lotes

Selecciona un vídeo, el estilo de subtítulos y el encuadre. Pulsa Buscar momentos y elige el filtro y la duración antes de marcar filas. Cada clic añade o quita una propuesta. Todos y Ninguno permiten cambiar la selección completa. Cambiar el filtro vuelve a generar la lista.

Pulsa Crear lote, escribe el nombre del cliente o proyecto y cambia los títulos con doble clic. La cola usa el audio original, salvo que añadas un guion a la fila correspondiente. Los subtítulos y el recorte de pausas se aplican solo a segmentos con voz detectada cuando la opción correspondiente está activa. Se reutilizan las correcciones de la sesión si coinciden archivo, tiempos, recorte de pausas y audio original.

Elige la carpeta de destino. Se crea una subcarpeta nueva con fecha y hora. Los MP4 se verifican antes de pasar al siguiente. Resumen.json incluye los tiempos originales y el estado de cada elemento. Detener tras este clip conserva los resultados terminados. Si un elemento falla, revisa el detalle del error antes de repetirlo.

## Análisis y edición

Abre Abrir.cmd y selecciona un vídeo. Pulsa Buscar momentos para analizar todo el archivo original, incluso si elegiste antes un recorte corto. Puedes cancelar desde la barra superior. El análisis es local y se reutiliza para el mismo archivo mientras no analices otro.

Automático combina la voz detectada, actividad visual y sonido. Conversación busca frases completas, preguntas y respuestas. Imagen y sonido prioriza movimiento, cambios de plano y sonido sin exigir rostros ni narración. Los puntos son una comparación de señales, no una predicción de audiencia. El análisis muestrea cuatro imágenes por segundo y puede omitir eventos fugaces.

Elige duración adaptable o un objetivo aproximado de 15, 30, 45 o 60 segundos. Pulsa Usar recorte para ajustar los tiempos en la ventana principal o Reproducir y revisar para abrir el editor. El programa activa subtítulos cuando hay voz detectada o narración personalizada. Sin voz desactiva los subtítulos y el recorte de silencios. La narración personalizada no se borra al elegir una sugerencia.

 El ejemplo inicial permite practicar. Define el inicio y una duración de hasta 24 horas. La narración opcional sustituye el audio. Elige el encuadre antes de revisar el vídeo.

Automático analiza seis imágenes por segundo con YuNet y suaviza los movimientos del recorte. Si las caras detectadas caben juntas, intenta conservarlas en el encuadre. Si están separadas o faltan durante varios fotogramas, usa el plano completo. No identifica al hablante. Las caras pequeñas, ocultas o a contraluz pueden pasar inadvertidas.

Plano completo conserva los bordes sobre fondo difuminado. Es la opción recomendada para pantallas, juegos y gráficos, incluso cuando aparece una cámara pequeña. Recorte central mantiene el centro fijo.

Los cambios de encuadre conservan las correcciones de texto. Pulsa Reproducir y editar para revisar el seguimiento en movimiento. Si el vídeo no tiene voz, desmarca Incrustar y guardar SRT. Si no tiene pista de audio, desactiva también Acortar silencios.

1. Elige un estilo y activa los subtítulos. La ventana principal solo ilustra el diseño.
2. Pulsa Reproducir y editar. El primer análisis puede tardar. En el reproductor arrastra la barra para desplazarte o pulsa una fila para saltar a su inicio.
3. Haz doble clic para cambiar el texto o los segundos de inicio y fin. Los tiempos son relativos al clip procesado. Para añadir una frase, deja espacio entre dos entradas. Restaurar vuelve a la última versión aplicada durante esta revisión.
4. Aplica los cambios antes de exportar. Guardar SRT crea solo una copia de texto. Elige nombres nuevos. Las correcciones se conservan en memoria por archivo, recorte, guion y ajuste de silencios hasta cerrar el programa.
5. Exporta el MP4 y el SRT. Revisa las palabras, tiempos y cortes. El reproductor aproxima el estilo del MP4. Las animaciones finales se aplican al exportar.

Acortar silencios es opcional. Detecta audio por debajo de −38 dB durante al menos 0,85 segundos y conserva un margen junto a la voz. Puede afectar a voces bajas o a escenas sin diálogo. Si necesitas mantener todo el vídeo, deja esa opción apagada.

La aplicación comprueba NVENC y usa H.264 por CPU si no está disponible. El reconocimiento intenta usar CUDA y puede recurrir a CPU.


