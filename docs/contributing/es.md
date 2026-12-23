# Cómo colaborar con Quickintosh

[English](../../CONTRIBUTING.md) · [Português](pt.md) · Español

Puedes empezar con un informe de error que otra persona pueda reproducir, una instrucción de instalación más clara o la traducción de un menú.

## Informar de un error o proponer una función

Busca primero en las [incidencias existentes](https://github.com/Quickintosh/quickintosh/issues). Si puedes reproducir un problema conocido, añade tus observaciones a la misma conversación.

- Para [informar de un error](https://github.com/Quickintosh/quickintosh/issues/new?title=%5BBug%5D%20), indica los pasos mínimos para reproducirlo. Incluye el resultado esperado, lo que sucedió, la distribución, el método de instalación y la versión o el commit de Quickintosh. Para problemas gráficos, añade la GPU, el controlador, la escala y el número de monitores.
- Para [proponer una función](https://github.com/Quickintosh/quickintosh/issues/new?title=%5BFeature%5D%20), explica qué quieres hacer, qué dificultad encuentras y cómo ayudaría el cambio. Incluye un ejemplo o boceto si resulta útil.

Las incidencias son públicas. Revisa cada fragmento del registro antes de publicarlo. Sustituye nombres, rutas personales, nombres de equipos, direcciones IP y URL privadas por ejemplos. Elimina tokens, cookies, claves, datos de cuentas y mensajes privados. Recorta las capturas para ocultar notificaciones. Nunca publiques un perfil completo ni todas las variables de entorno.

## Cambiar y probar el código

Crea un fork, clónalo y abre una rama para el cambio desde la rama `main` actualizada. Por ejemplo, ejecuta `git switch -c fix/menu-label`. La interfaz está en [shell/src](../../shell/src), QuickGaming en [modules/quickintosh/gaming](../../modules/quickintosh/gaming) y los componentes nativos y la integración con el sistema en [modules/quickintosh](../../modules/quickintosh). [modules/rice.nix](../../modules/rice.nix) lo compila todo. Consulta la [arquitectura](../ARCHITECTURE.md).

Reproduce el problema, añade una prueba de regresión cuando sea posible, aplica la corrección y repite los mismos pasos. Ejecuta las pruebas correspondientes desde la raíz del repositorio.

| Área | Comando |
| --- | --- |
| Instalador de Arch | `python3 tests/test_arch_installer.py` |
| Actualizaciones | `python3 tests/test_system_updates.py` |
| App Store | `python3 tests/test_app_store.py` |
| Traducciones de la interfaz | `python3 tests/test_shell_localization.py` |
| Galería de colaboradores (Pillow) | `python3 tests/test_contributors.py` |
| Paquete de Arch con Nix | `nix build .#arch` |

Consulta las [pruebas de integración continua](../../.github/workflows/tests.yml) para otras comprobaciones. Prueba el escritorio en una sesión aislada con una carpeta personal temporal. Usa Hyprland y el complemento del mismo paquete. Sigue las instrucciones para [Arch](../ARCH.md) o [NixOS](../REPRODUCING.md). La compilación por sí sola no verifica los gráficos ni el inicio de sesión en el equipo.

## Traducir o mejorar la documentación

Para los textos de la interfaz, edita los catálogos de [shell/src/assets/i18n](../../shell/src/assets/i18n). Cada clave necesita una entrada en `en.json`, `pt_BR.json` y `es.json`. Conserva los prefijos de contexto como `clipboard::`, los marcadores como `%1` y las secuencias como `\n`. Comprueba el texto en pantalla en los tres idiomas.

Para corregir la presentación, actualiza las versiones en [inglés](../presentation/en.md), [portugués](../presentation/pt.md) y [español](../presentation/es.md) y el [README](../../README.md). Edita la navegación y los créditos compartidos en [build_readme.py](../../tools/presentation/build_readme.py). Ejecuta `python3 tools/presentation/build_readme.py`, revisa las diferencias y comprueba los enlaces y las imágenes en la vista previa de Markdown. Deja los cambios manuales fuera de los marcadores de colaboradores.

## Abrir un pull request

Incluye en el commit solo los archivos pertinentes, sube la rama a tu fork y [abre un pull request](https://github.com/Quickintosh/quickintosh/compare) hacia `main`. Enlaza la incidencia, explica el cambio e indica los comandos, los resultados y lo que no pudiste probar. Para cambios visuales, incluye capturas de antes y después en los modos claro y oscuro.

## Cómo se reconoce la participación

[GitHub Actions](../../.github/workflows/update-contributors.yml) actualiza la galería a diario con los identificadores, nombres de usuario y avatares públicos de GitHub. Los autores de commits reconocidos por GitHub y de pull requests incorporados a `main` aparecen en **Código y documentación**, incluidas las traducciones. El resto de las personas que abren incidencias públicas aparece en **Ideas y comentarios**. Cada persona aparece una vez, en orden alfabético, con prioridad para el código. No cuentan los bots, las incidencias con las etiquetas `spam` o `invalid`, las estrellas ni los forks. Si tu perfil sigue sin aparecer después de una actualización, comprueba que GitHub haya vinculado el commit a tu cuenta y comparte el enlace público del commit o de la incidencia.
