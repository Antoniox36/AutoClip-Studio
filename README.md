# AutoClip Studio 1.4

Editor local de vídeo para Windows x64. El visor, los ajustes de estilo, el texto, la mezcla de voz y la línea de tiempo comparten una ventana. El sistema reconoce varios idiomas, con subtítulos y doblaje en ambas direcciones entre inglés y español. [Guía del editor](app/LEEME.md).

**Alcance de esta publicación.** Puedes consultar el código, las pruebas y las capturas del editor. Para ejecutar la aplicación se necesita un paquete privado de dependencias. El repositorio no incluye el instalador compilado, las bibliotecas, los modelos ni las voces.

![Espacio de edición](editor.png)

## Módulos

- interfaz.py coordina la ventana y los trabajos en segundo plano. diseno.py y tema.py organizan los paneles y estilos.
- biblioteca.py gestiona los medios de la sesión, las miniaturas y el zoom.
- editor.py conecta la reproducción con el montaje. frases.py gestiona la edición de texto. linea.py dibuja las pistas y pistas.py mantiene el historial y la mezcla.
- idiomas.py define las rutas de idioma y las voces compatibles. selector.py las presenta al usuario.
- studio.py prepara la vista previa y exporta. espacio.py guarda proyectos y plantillas.

![Montaje y texto](timeline.png)

## Desarrollo

Este repositorio requiere el archivo privado AutoClip.data de la versión 1.1 con CPython 3.12, bibliotecas, modelos y medios de prueba. En una copia limpia, con Python 3.12 y el compilador de .NET Framework 4 instalado, ejecuta desde la raíz en PowerShell.

    python windows/prepare.py "D:\Instalador\AutoClip.data"
    .\AutoClip.exe

Para comprobar el editor y la exportación en una sesión de prueba usa los siguientes comandos.

    $env:QT_QPA_PLATFORM="offscreen"
    .\AutoClip.exe --self-test
    .\runtime\python.exe -s -X utf8 tests/smoke.py
    .\runtime\python.exe -s -X utf8 -m unittest discover -s tests

El instalador utiliza windows/Setup.cs como plantilla. DATAHASH, APPHASH y GPUHASH se sustituyen por las sumas SHA-256 de AutoClip.data, Programa.data y el complemento opcional Nvidia.data en mayúsculas antes de compilar. Programa.data es un ZIP con AutoClip.exe y app/. No se incluyen binarios de distribución.

Consulta la [guía de edición](app/LEEME.md) y las [dependencias](THIRD_PARTY.md). El código y los recursos propios se publican para consulta, sin una licencia de código abierto. Los componentes externos conservan sus respectivas licencias. Antes de distribuir una compilación hay que revisar sus condiciones y avisos.



## Mantenimiento en Windows

Para crear el inventario que valida la desinstalación, ejecuta después de empaquetar y antes de compilar.

    python windows/manifest.py files.txt AutoClip.data Programa.data Nvidia.data

Compila la plantilla de Setup.cs con las sumas de los paquetes sustituidas y con windows/Uninstall.cs. Incluye los recursos /resource:files.txt,files.txt y /resource:editor.png,studio.png. El desinstalador verifica las rutas y el contenido antes de retirar los archivos instalados. La opción de limpiar preferencias también elimina el historial y registro compartidos. Las pruebas de mantenimiento usan un directorio temporal propio.

### Registro de Windows

El asistente registra la aplicación en la cuenta actual y comprueba el desinstalador y los accesos antes de confirmar la instalación. Si faltan el registro o el acceso de Inicio, vuelve a ejecutar el instalador y elige Reparar registro.

- El botón Instalar y la opción de consola --install usan el mismo proceso. Esta última crea los dos accesos directos y devuelve cero al terminar correctamente.
- --verify-install se reserva para extraer una copia aislada y no registra la aplicación. No admite la carpeta habitual de instalación.
- Para comprobar la instalación actual sin modificarla, ejecuta tests/registration.ps1 en PowerShell.
