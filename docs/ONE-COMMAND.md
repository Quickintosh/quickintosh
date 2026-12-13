# Quickintosh · Arch Linux & NixOS

```bash
curl -fsSL https://quickintosh.github.io/install.sh | bash
```

## Português

Digite **1** para instalar. Para cancelar, digite **0** ou pressione **Enter**. Se escolher instalar, responda **s** para incluir o Ardia 0.2.51 com os botões de janela do macOS. **Enter** nessa segunda pergunta instala apenas o Quickintosh. O Ardia usa um perfil separado em `~/.local/share/quickintosh/ardia-profile`. Para usar os comandos do menu, permita o controle pela CLI nas configurações do navegador.

Execute no terminal como usuário comum, com sudo disponível. O instalador aceita Linux x86_64 com systemd. Ele detecta Arch, CachyOS, EndeavourOS e sistemas que declaram compatibilidade com Arch. No NixOS usa o Nix do sistema. Reserve dezenas de GB livres e mantenha a conexão ativa. A primeira compilação pode levar horas. O script fixa uma revisão do Quickintosh e usa as versões do compositor e dos plugins definidas nela.

- **Arch** — Revise a atualização completa do pacman. Ela instala o Nix e os serviços necessários. Se houver conflito de pacotes, interrompa e resolva o conflito antes de repetir. O instalador mantém o driver existente. NVIDIA e gráficos híbridos são experimentais.
- **NixOS** — Confirme a preparação para o próximo boot. O instalador salva uma cópia em `/var/backups/quickintosh`, acrescenta um módulo à lista literal `imports = [ ... ];` de `/etc/nixos/configuration.nix` e executa `nixos-rebuild build` e `boot`. Em flakes, o nome da saída deve corresponder ao hostname. Configurações personalizadas sem essa estrutura precisam da [integração manual](../arch/session.nix). Reinicie quando for conveniente.
- **Login** — Escolha Quickintosh no gerenciador de login ou execute `start-quickintosh` em um TTY. O instalador não encerra a sessão atual. Use o comando de instalação novamente fora do Quickintosh para instalar a revisão publicada mais recente.

A primeira versão usa Nix. O instalador portátil e a atualização direta pelas Settings continuam em desenvolvimento. A sessão inclui temas GTK MacTahoe, ícones, fontes, cursores e o Nautilus personalizado do Finder. O KDE Connect requer pareamento e uma rede que permita a descoberta. O instalador prepara o Discord quando falta um cliente nativo e instala o Spotify Flatpak pelo Flathub na conta do usuário. No NixOS essa etapa pode terminar no primeiro login. Abra os aplicativos uma vez e entre nas suas contas. A ponte de voz precisa de um cliente gravável compatível. Reabra o Discord depois da chamada e inicie o Spotify pelo menu do Quickintosh. A instalação preserva chamadas em andamento. Antes de bloquear a tela pela primeira vez, confirme o acesso a um TTY. A compatibilidade gráfica, de áudio, compartilhamento e autenticação depende do sistema local.

## English

Choose **1** to install or press **0** or **Enter** to cancel. Then type **y** to include Ardia 0.2.51 with macOS window buttons or press **Enter** to install only Quickintosh. Ardia uses a separate profile at `~/.local/share/quickintosh/ardia-profile`. For menu commands, enable CLI control in the browser settings.

Run the command as a normal user with sudo on x86_64 Linux with systemd. Allow tens of GB and several hours for the first Nix build. Arch, CachyOS and EndeavourOS use a full pacman upgrade with normal prompts to install Nix and system services. Resolve any package conflicts before continuing. NVIDIA and hybrid graphics are experimental.

On NixOS, confirmation backs up `/etc/nixos/configuration.nix` under `/var/backups/quickintosh`, inserts a session module in its literal imports list and prepares the next boot. A flake must expose the machine hostname and import that configuration. Other layouts require [manual integration](../arch/session.nix). Restart when ready. Select Quickintosh at login or run `start-quickintosh` from a TTY. Re-run the installer outside Quickintosh to update. Settings updates are still in development. The session includes MacTahoe GTK themes, icons, fonts, cursors and customized Nautilus. Pair your devices in KDE Connect on a network that allows discovery. Setup provides Discord if a native client is missing and installs Spotify from Flathub for this user, possibly at first login on NixOS. Open both clients once and sign in. Voice integration requires a supported writable client. Restart Discord after your call and use the application menu for Spotify.

## Español

Elige **1** para instalar o pulsa **0** o **Enter** para cancelar. Después escribe **s** para incluir Ardia 0.2.51 con botones de ventana de macOS o pulsa **Enter** para instalar solo Quickintosh. Ardia usa un perfil separado en `~/.local/share/quickintosh/ardia-profile`. Para usar los comandos del menú, permite el control por CLI en los ajustes del navegador.

Ejecuta el comando como usuario normal con sudo en Linux x86_64 con systemd. Reserva decenas de GB y varias horas para la primera compilación con Nix. En Arch, CachyOS y EndeavourOS, revisa la actualización completa de pacman que instala Nix y los servicios del sistema. Resuelve los conflictos antes de continuar. Las GPU NVIDIA e híbridas son experimentales.

En NixOS, al confirmar se guarda una copia de `/etc/nixos/configuration.nix` en `/var/backups/quickintosh`, se agrega el módulo a la lista literal de imports y se prepara el próximo arranque. La salida de la flake debe coincidir con el nombre del equipo e importar esa configuración. Otros esquemas requieren [integración manual](../arch/session.nix). Reinicia cuando quieras. Selecciona Quickintosh al iniciar sesión o ejecuta `start-quickintosh` en una TTY. Repite el comando fuera de Quickintosh para actualizar. La actualización desde Settings sigue en desarrollo. La sesión incluye temas GTK MacTahoe, iconos, fuentes, cursores y Nautilus personalizado. Empareja tus dispositivos en KDE Connect en una red que permita la detección. El instalador prepara Discord si falta un cliente nativo e instala Spotify desde Flathub para tu usuario. En NixOS puede terminar al iniciar sesión. Abre ambos clientes e inicia sesión. La integración de voz requiere un cliente compatible con permisos de escritura. Reinicia Discord al terminar la llamada y abre Spotify desde el menú.
