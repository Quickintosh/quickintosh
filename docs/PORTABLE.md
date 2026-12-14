# Quickintosh portable · Development preview

[Português](#português) · [English](#english) · [Español](#español) · [Tests](#tests)

## Português

O instalador universal ainda não foi publicado. Continue usando os guias de [NixOS](REPRODUCING.md) e [Arch](ARCH.md) para as instalações atuais. A versão em desenvolvimento destina-se a VMs descartáveis x86_64 com systemd. Não migre sua sessão principal.

Em uma VM com um candidato assinado, execute `sudo ./quickintosh-install install`. A opção recomendada instala dependências pelo gerenciador de pacotes. Use `--yes --skip-packages` somente em imagens já preparadas. No NixOS, importe o módulo `nix/portable.nix` e habilite `quickintoshPortable.enable` na configuração da VM. Entre pelo gerenciador de login ou execute `start-quickintosh` em um TTY como usuário comum.

Em **Settings → General → Software Update**, consulte a nova versão e confirme a instalação via Polkit. Confira a versão depois de entrar novamente. O compositor em execução conserva o conjunto de plugins da sessão. O quadro de recuperação abaixo também vale para instalações sem acesso à interface gráfica.

## English

The universal installer is unpublished. Use the existing [NixOS](REPRODUCING.md) or [Arch](ARCH.md) guide for current installations. Test signed candidates only in disposable x86_64 systemd VMs. Keep existing desktop sessions intact.

Run `sudo ./quickintosh-install install` in the guest. The recommended option installs host dependencies. Reserve `--yes --skip-packages` for preconfigured images. On NixOS import `nix/portable.nix` and enable `quickintoshPortable.enable` in the guest configuration. Select Quickintosh at login or run `start-quickintosh` from a user TTY.

Check **Settings → General → Software Update**, authorize through Polkit and confirm the installed version after logging in again. The running compositor keeps its matching plugins. Recovery commands also work from a TTY.

## Español

El instalador universal aún no está publicado. Para las instalaciones actuales, sigue la guía de [NixOS](REPRODUCING.md) o [Arch](ARCH.md). Prueba los candidatos firmados en máquinas virtuales desechables x86_64 con systemd. Conserva la sesión principal.

Ejecuta `sudo ./quickintosh-install install` dentro de la máquina virtual. La opción recomendada instala las dependencias del sistema. Reserva `--yes --skip-packages` para imágenes preparadas. En NixOS importa `nix/portable.nix` y activa `quickintoshPortable.enable` en la configuración de la máquina virtual. Selecciona Quickintosh al iniciar sesión o ejecuta `start-quickintosh` en una TTY como usuario normal.

Busca la versión nueva en **Settings → General → Software Update**, autoriza con Polkit y comprueba la versión después de volver a iniciar sesión. El compositor mantiene los complementos de la sesión en curso. Los comandos de recuperación también funcionan desde una TTY.

## Recovery · Recuperação · Recuperación

Use `/opt/quickintosh/bin/quickintosh-update` with one argument below. Administrative commands require `sudo` or `pkexec`.

| Argument | Português | English | Español | Admin |
|---|---|---|---|---|
| `diagnose` | Verificar integridade | Check integrity | Verificar integridad | — |
| `check` | Consultar versão | Check for updates | Buscar versión | — |
| `download` | Pré-baixar para o usuário | Prefetch for this user | Descargar para el usuario | — |
| `update` | Consultar e instalar | Refresh and install | Buscar e instalar | ✓ |
| `repair` | Reparar versão ativa | Repair active version | Reparar versión activa | ✓ |
| `rollback` | Restaurar anterior | Restore previous version | Restaurar anterior | ✓ |
| `uninstall` | Remover após sair da sessão | Remove after logout | Eliminar tras cerrar sesión | ✓ |

Personal settings, user downloads and shared host packages are retained. On NixOS also remove the declarative session module from the guest configuration.

## Tests

| Target | CLI transactions | Full Mesa lifecycle |
|---|---|---|
| Arch Linux | [Passed in diagnostic TCG mode](portable-results/arch-transactions.json) | Pending |
| CachyOS | [Passed in diagnostic TCG mode](portable-results/cachyos-transactions.json) | Pending |
| EndeavourOS | [Passed in diagnostic TCG mode](portable-results/endeavouros-transactions.json) | Pending |
| Ubuntu LTS | [Passed with preinstalled packages](portable-results/ubuntu-transactions.json) | Pending |
| Linux Mint | [Passed on live ISO](portable-results/linuxmint-transactions.json) | Pending |
| Debian Stable | [Passed with APT setup](portable-results/debian-transactions.json) | Pending |
| Fedora Workstation | [Passed in diagnostic TCG mode](portable-results/fedora-transactions.json) | Pending |
| NixOS Stable | [Passed on minimal ISO](portable-results/nixos-transactions.json) | Pending |

The eight transaction reports cover signed CLI probes. Only Debian exercised the recommended package installation. No distribution has passed the graphical release gate.

CachyOS and EndeavourOS used live images with guest service watchdogs disabled under TCG. Fedora Workstation 45 used instruction counting to avoid a timeout during system environment generation. The Fedora test reached exit zero, then dracut reported a busy root filesystem and terminated remaining processes during shutdown. Standard boot, persistent package installation and desktop approval remain pending on all three.

The first full Debian desktop test installed the previous build and reached Hyprland through tty1. The shell failed to start. This attempt was stopped before the Settings update.

A second full Debian installation used the corrected shell router. A [diagnostic VirGL login](portable-results/debian-desktop-diagnostic.json) on its overlay reached the Dock, bar and compositor. Seven plugins loaded, and a screenshot showed the notification for 2026.12.13.2. The screen also showed a configuration error for cursor-locate.lua. The accessibility driver could not find Check Now. This run exited with an error before applying the update.

Linux Mint passed the CLI tests and powered off without SquashFS read errors when attached as a read-only virtio disk. The live session reported a busy loop device on shutdown. The optical drive configuration encountered read errors after the tests.

Arch used a Nehalem CPU model under TCG with service watchdogs disabled inside the guest. Its two-user CLI transaction test used existing packages. A standard boot, pacman installation and graphical validation remain outstanding.

[Debian 13.8](portable-results/debian-transactions.json) completed the recommended CLI path with signed probe releases on a disposable cloud disk. APT installed the dependencies from Debian archives. Both guest accounts authenticated with the host PAM policy. The test rejected low space, a network outage, corrupted bytes and a failed readiness response. It resumed at byte 32, updated, repaired deliberate damage, rolled back and uninstalled while preserving both private profiles. The readiness response came from the test script. The graphical Settings flow and lock screen remain unverified.

[NixOS 26.11](portable-results/nixos-transactions.json) passed a CLI transaction test on the minimal live ISO. Two small signed probes exercised install, low space, an HTTP outage, corrupted data, partial transfer resume, update, damage detection, repair, rollback and uninstall. Guest user and PAM checks were excluded. The guest powered down with a udev worker warning. The guest retained its native Nix store. The declarative module and graphical login are pending.

[Ubuntu 24.04.5 LTS](portable-results/ubuntu.json) and [Debian 13.8](portable-results/debian.json) each ran Hyprland 0.57.2 and Quickshell f308426 with `--version` from a read-only payload. Both guests checked for the absence of `/nix/store` before and after the commands and returned zero. The serial digest covers raw bytes through the last digit of the guest exit marker.

A separate minimal QEMU guest with no host mount, network, disk or Nix store loaded Hyprland 0.57.2 and Quickshell f308426 with `--version`. Qt warned about a missing UTF-8 locale. This checks dynamic loading only. NVIDIA and hybrid graphics remain experimental.

## Publication · Publicação · Publicación

The [local VM inventory](portable-results/desktop-inventory.json) covers 1,487 components. The scanner found potential notice files in 171 components. The presence or absence of these filenames does not establish redistribution rights. All components still require review.

- **PT** Mantenha a publicação suspensa até revisar as licenças, validar as oito distribuições e aprovar a migração. O site deve receber o script gerado para a mesma versão assinada.
- **EN** Hold publication until license review, eight distribution tests and migration approval. Deploy the generated bootstrap for the same signed release.
- **ES** Espera la revisión de licencias, las pruebas de las ocho distribuciones y la aprobación de la migración. Publica el script generado para la misma versión firmada.

See [build and validation notes](../universal/README.md).

## Integrations · Integrações · Integraciones

**Português** — Em Settings → Integrations, o Discord e o Spotify começam desligados. O Discord nativo usa um perfil separado. Abra-o pelo botão do cliente e entre nessa conta. Após a instalação do complemento, reabra o cliente quando terminar a chamada. Para remover o complemento, desligue a integração e use Remove. O perfil continua salvo. A fila do Spotify usa uma cópia privada do cliente Flatpak. A abertura dessa cópia solicita o Spicetify. Os dois fluxos ainda precisam de validação com clientes reais.

**English** — Both switches start off in Settings → Integrations. Open a native Discord client from this page and sign into the separate profile. After companion installation, reopen the client when your call ends. Switch the integration off before selecting Remove. The private Discord profile is retained. The Spotify queue uses a private copy of the Flatpak client and requests Spicetify on launch. Validation with real clients is pending.

**Español** — En Settings → Integrations, ambas opciones empiezan desactivadas. Abre el cliente nativo de Discord desde esta página e inicia sesión en el perfil independiente. Cuando termine tu llamada, vuelve a abrir Discord para cargar el complemento. Desactiva la integración antes de pulsar Remove. El perfil privado se conserva. La cola de Spotify utiliza una copia privada del cliente Flatpak y solicita Spicetify al abrirla. Falta la validación con clientes reales.
