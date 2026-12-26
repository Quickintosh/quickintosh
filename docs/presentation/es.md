<p align="center"><a href="https://quickintosh.github.io/es.html"><img src="../../website/assets/leaf.webp?v=4c693ca31b94" width="132" alt="Quickintosh"></a></p>
<h1 align="center">Quickintosh</h1>
<p align="center"><strong>El MEJOR escritorio Linux inspirado en macOS.</strong></p>
<p align="center">
  <a href="https://quickintosh.github.io/es.html" title="Ver el recorrido"><kbd>&ensp;<strong>Sitio web</strong>&ensp;</kbd></a>
  <a href="#distributions" title="Distribuciones compatibles"><kbd>&ensp;<strong>Distribuciones compatibles</strong>&ensp;</kbd></a>
</p>
<p align="center">
  <a href="https://github.com/Quickintosh/quickintosh/releases" title="Versiones"><img src="badges/versiones.png" height="20" alt="Versiones"></a>
  <a href="../../LICENSE" title="Licencia GPL-3.0"><picture><source media="(max-width: 400px)" srcset="badges/gpl.png"><img src="badges/licencia.png" height="20" alt="Licencia GPL-3.0"></picture></a>
  <a href="#créditos-y-licencias" title="Créditos"><img src="badges/creditos.png" height="20" alt="Créditos"></a>
  <a href="https://github.com/Quickintosh/quickintosh/issues/new" title="Reportar error"><img src="badges/bug-es.png" height="20" alt="Reportar error"></a>
</p>
<p align="center">
  <a href="pt.md" title="Português"><img src="icons/pt.png" width="36" alt="Português"></a>
  <a href="en.md" title="English"><img src="icons/en.png" width="36" alt="English"></a>
  <a href="es.md" title="Español"><img src="icons/es.png" width="36" alt="Español"></a>
</p>

[![Quickintosh](../../website/assets/desktop-dark.webp?v=00312fa94b32)](https://quickintosh.github.io/es.html)

Consulta descargas, cambia de canción o abre archivos desde Dynamic Island. Liquid Glass refleja los colores del fondo en los paneles del escritorio.

## <img src="../../shell/src/assets/icons/settings-png/dark/island.png" width="36" align="absmiddle" alt=""> Dynamic Island

Música, calendario y clima comparten un lugar. Abre un panel, cambia de función o elige tus widgets.

[![Dynamic Island](../../website/assets/widget-editor.gif?v=6495039caffd)](https://quickintosh.github.io/es.html#widgets)

### <img id="llamadas-de-discord" src="icons/discord.png" width="36" align="absmiddle" alt=""> Llamadas de Discord

Consulta los avatares de los participantes y los detalles del canal, silencia el micrófono, desactiva el audio o sal de la llamada desde Dynamic Island. El instalador de un comando instala automáticamente un companion local en las instalaciones oficiales compatibles de Discord Stable, PTB y Canary en las que el usuario puede escribir. No necesitas instalar Vencord. Un monitor de la sesión comprueba las actualizaciones y restaura el companion cuando es compatible.

Si Discord ya estaba abierto, ciérralo y vuelve a abrirlo después de la llamada. Sin el companion, la detección de audio puede indicar una llamada, pero no muestra participantes ni permite controlarla. Consulta la [guía de configuración y solución de problemas de Discord](../DISCORD.md) para NixOS y otras configuraciones.

### <img id="cola-de-spotify" src="icons/spotify.png" width="36" align="absmiddle" alt=""> Cola de Spotify

Abre **Playing Next** para ver las canciones en cola y las próximas de la playlist actual. Arrastra las canciones para reordenarlas cuando el cliente Spotify lo permita.

La configuración automática está disponible solo para [Spotify Flatpak](https://flathub.org/apps/com.spotify.Client) y usa una extensión Spicetify incluida en una copia privada de la aplicación. Abre Spotify una vez para crear sus preferencias. Si es la primera vez, cierra Spotify y reinicia Quickintosh para completar la configuración. Después, abre Spotify desde el lanzador configurado en el menú de aplicaciones. Ejecutar `flatpak run com.spotify.Client` directamente omite la integración de la cola.

## <img src="../../shell/src/assets/icons/settings-png/activity.png" width="36" align="absmiddle" alt=""> ¿Dónde pasas más tiempo?

Compara el uso de apps por día, semana o mes. En Ajustes, elige los controles de la barra de menús.

<table><tr><td width="50%"><a href="https://quickintosh.github.io/es.html#workspace"><img src="../../website/assets/usage.gif?v=50056a8c30f2" alt="Uso de apps" width="100%"></a><br><strong>Uso de apps</strong></td><td width="50%"><a href="https://quickintosh.github.io/es.html#workspace"><img src="../../website/assets/preferences.gif?v=4b4b54d632ff" alt="Ajustes" width="100%"></a><br><strong>Ajustes</strong></td></tr></table>

## <img src="../../shell/src/assets/icons/finder.png" width="36" align="absmiddle" alt=""> Archivos locales y en la nube

Deja archivos en la bandeja mientras cambias de app. Conecta Google Drive, Dropbox o iCloud Drive desde Servidores de archivos.

<table><tr><td width="50%"><a href="https://quickintosh.github.io/es.html#files"><img src="../../website/assets/file-tray.webp?v=5eccafc84041" alt="Bandeja de archivos" width="100%"></a><br><strong>Bandeja de archivos</strong></td><td width="50%"><a href="https://quickintosh.github.io/es.html#files"><img src="../../website/assets/drives.webp?v=f5dc88e324b6" alt="Discos en la nube" width="100%"></a><br><strong>Discos en la nube</strong></td></tr></table>

[Cloud drives](../CLOUD-DRIVES.md) · [Quick Look](https://quickintosh.github.io/es.html#files) · [Liquid Glass](https://quickintosh.github.io/es.html#glass) · [Spotlight](https://quickintosh.github.io/es.html#desktop)

## <img src="../../shell/src/assets/icons/settings-png/lock.png" width="36" align="absmiddle" alt=""> Hasta una pausa merece cuidado.

[![Hasta una pausa merece cuidado.](../../website/assets/lock-screen.webp?v=2e1324e09781)](https://quickintosh.github.io/es.html#lock)

## <img id="instalación-y-código" src="../../shell/src/assets/icons/settings-png/updates.png" width="36" align="absmiddle" alt=""> Instalación y código

<a id="distributions"></a>

| Paquetes del sistema | Detectadas por el instalador |
| --- | --- |
| `pacman`<br>[Guía de Arch](../ARCH.md)<br>Actualización completa del sistema | <kbd><img src="icons/arch.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Arch&nbsp;Linux&ensp;</kbd> <kbd><img src="icons/cachyos.png" width="36" height="36" align="absmiddle" alt="">&nbsp;CachyOS&ensp;</kbd> <kbd><img src="icons/endeavouros.png" width="36" height="36" align="absmiddle" alt="">&nbsp;EndeavourOS&ensp;</kbd> <kbd><img src="icons/manjaro.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Manjaro&ensp;</kbd> <kbd><img src="icons/omarchy.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Omarchy&ensp;</kbd> |
| `dnf` | <kbd><img src="icons/fedora.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Fedora&ensp;</kbd> |
| `apt` | <kbd><img src="icons/debian.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Debian&ensp;</kbd> <kbd><img src="icons/ubuntu.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Ubuntu&ensp;</kbd> <kbd><img src="icons/linuxmint.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Linux&nbsp;Mint&ensp;</kbd> <kbd><img src="icons/pop.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Pop!_OS&ensp;</kbd> <kbd><img src="icons/zorin.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Zorin&nbsp;OS&ensp;</kbd> <kbd><img src="icons/elementary.png" width="36" height="36" align="absmiddle" alt="">&nbsp;elementary&nbsp;OS&ensp;</kbd> |
| `nixos-rebuild`<br>[Guía de NixOS](../REPRODUCING.md) | <kbd><img src="icons/nixos.png" width="36" height="36" align="absmiddle" alt="">&nbsp;NixOS&ensp;</kbd> |

Las pruebas de cada versión verifican la instalación y la desinstalación en **Arch Linux, Fedora, Ubuntu y Linux Mint** en máquinas virtuales. Para otras derivadas, el instalador también consulta `ID_LIKE` en `/etc/os-release`.

### Instalar

Necesitas x86_64, systemd, sudo y varios GB para la primera descarga. Ejecuta el comando como usuario normal, **sin sudo**.

```bash
curl -fsSL https://quickintosh.github.io/install.sh | bash
```

Elige **1** para instalar Nix y abrir la configuración (unos 300 MB) o pulsa **0** o **Enter** para cancelar. Revisa las opciones de escritorio y las aplicaciones opcionales antes de confirmar. En NixOS, sigue las instrucciones de la terminal y confirma antes de preparar el próximo arranque.

### Desinstalar

```bash
curl -fsSL https://quickintosh.github.io/install.sh | bash -s -- --uninstall
```

[Requisitos y recuperación · PT / EN / ES](../ONE-COMMAND.md) · [Versiones](https://github.com/Quickintosh/quickintosh/releases)

[Media](MEDIA.md) · [Validation](VALIDATION.md) · [Capture sources](PRODUCTION.md) · [Keyboard shortcuts](SHORTCUTS.md)

<!-- CONTRIBUTORS:START -->

## <img id="colaboradores" src="../../shell/src/assets/icons/settings-png/users.png" width="36" align="absmiddle" alt=""> Colaboradores

**5 participantes** · Gracias a quienes ayudan a crear Quickintosh. Participa probando una corrección, traduciendo un menú o compartiendo una idea.

<p>
  <a href="../../docs/contributing/es.md"><kbd>&ensp;<strong>Guía&nbsp;de&nbsp;contribución</strong>&ensp;</kbd></a>
  <a href="https://github.com/Quickintosh/quickintosh/issues/new?title=%5BBug%5D%20"><kbd>&ensp;<strong>Reportar&nbsp;error</strong>&ensp;</kbd></a>
  <a href="https://github.com/Quickintosh/quickintosh/issues/new?title=%5BFeature%5D%20"><kbd>&ensp;<strong>Sugerir&nbsp;función</strong>&ensp;</kbd></a>
</p>

### Código y documentación

<p>
  <a href="https://github.com/7291"><kbd><img src="avatars/50723167.png" width="48" height="48" align="absmiddle" alt="Avatar">&nbsp;<strong>@7291</strong>&ensp;</kbd></a>
  <a href="https://github.com/cazzubat"><kbd><img src="avatars/66221633.png" width="48" height="48" align="absmiddle" alt="Avatar">&nbsp;<strong>@cazzubat</strong>&ensp;</kbd></a>
</p>

### Ideas y comentarios

<p>
  <a href="https://github.com/ohtrava"><kbd><img src="avatars/49361875.png" width="48" height="48" align="absmiddle" alt="Avatar">&nbsp;<strong>@ohtrava</strong>&ensp;</kbd></a>
  <a href="https://github.com/qpanx"><kbd><img src="avatars/98268557.png" width="48" height="48" align="absmiddle" alt="Avatar">&nbsp;<strong>@qpanx</strong>&ensp;</kbd></a>
  <a href="https://github.com/shreyasspoojary531-ux"><kbd><img src="avatars/225688314.png" width="48" height="48" align="absmiddle" alt="Avatar">&nbsp;<strong>@shreyasspoojary531-ux</strong>&ensp;</kbd></a>
</p>

<!-- CONTRIBUTORS:END -->

## <img id="créditos-y-licencias" src="../../shell/src/assets/icons/settings-png/about.png" width="36" align="absmiddle" alt=""> Créditos y licencias

El diseño del escritorio se inspira en macOS Tahoe, Liquid Glass y Dynamic Island.

Quickintosh es un proyecto independiente para Linux, sin afiliación, patrocinio ni respaldo de Apple Inc. Apple y macOS son [marcas de Apple Inc.](https://www.apple.com/legal/intellectual-property/trademark/appletmlist.html). La [licencia de Quickintosh](../../LICENSE) no concede derechos sobre fuentes, iconos ni otras obras de Apple.

[Licencias de terceros](../../THIRD_PARTY.md)
