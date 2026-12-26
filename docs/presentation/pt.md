<p align="center"><a href="https://quickintosh.github.io/pt.html"><img src="../../website/assets/leaf.webp?v=4c693ca31b94" width="132" alt="Quickintosh"></a></p>
<h1 align="center">Quickintosh</h1>
<p align="center"><strong>O MELHOR desktop Linux inspirado no macOS.</strong></p>
<p align="center">
  <a href="https://quickintosh.github.io/pt.html" title="Ver o tour do desktop"><kbd>&ensp;<strong>Site</strong>&ensp;</kbd></a>
  <a href="#distributions" title="Distribuições compatíveis"><kbd>&ensp;<strong>Distribuições compatíveis</strong>&ensp;</kbd></a>
</p>
<p align="center">
  <a href="https://github.com/Quickintosh/quickintosh/releases" title="Releases"><img src="badges/releases.png" height="20" alt="Releases"></a>
  <a href="../../LICENSE" title="Licença GPL-3.0"><picture><source media="(max-width: 400px)" srcset="badges/gpl.png"><img src="badges/licenca.png" height="20" alt="Licença GPL-3.0"></picture></a>
  <a href="#créditos-e-licenças" title="Créditos"><img src="badges/creditos.png" height="20" alt="Créditos"></a>
  <a href="https://github.com/Quickintosh/quickintosh/issues/new" title="Reportar bug"><img src="badges/bug-pt.png" height="20" alt="Reportar bug"></a>
</p>
<p align="center">
  <a href="pt.md" title="Português"><img src="icons/pt.png" width="36" alt="Português"></a>
  <a href="en.md" title="English"><img src="icons/en.png" width="36" alt="English"></a>
  <a href="es.md" title="Español"><img src="icons/es.png" width="36" alt="Español"></a>
</p>

[![Quickintosh](../../website/assets/desktop-dark.webp?v=00312fa94b32)](https://quickintosh.github.io/pt.html)

Acompanhe downloads, troque de faixa ou abra arquivos na Dynamic Island. O Liquid Glass reflete as cores do seu wallpaper nos painéis da mesa.

## <img src="../../shell/src/assets/icons/settings-png/dark/island.png" width="36" align="absmiddle" alt=""> Dynamic Island

Música, calendário e clima dividem o mesmo lugar. Abra um painel, troque de função ou personalize os widgets.

[![Dynamic Island](../../website/assets/widget-editor.gif?v=6495039caffd)](https://quickintosh.github.io/pt.html#widgets)

### <img id="chamadas-do-discord" src="icons/discord.png" width="36" align="absmiddle" alt=""> Chamadas do Discord

Veja avatares dos participantes e detalhes do canal, silencie o microfone, desative o áudio ou saia da chamada pela Dynamic Island. O instalador de um comando instala automaticamente um companion local nas instalações oficiais compatíveis e graváveis pelo usuário do Discord Stable, PTB e Canary. Não é necessário instalar o Vencord. Um monitor da sessão verifica atualizações e restaura o companion quando compatível.

Se o Discord já estava aberto, feche e reabra o aplicativo depois da chamada. Sem o companion, a detecção de áudio pode indicar uma chamada, mas não mostra participantes nem permite controlá-la. Consulte o [guia de configuração e solução de problemas do Discord](../DISCORD.md) para NixOS e outras configurações.

### <img id="fila-do-spotify" src="icons/spotify.png" width="36" align="absmiddle" alt=""> Fila do Spotify

Abra **Playing Next** para ver as faixas na fila e as próximas músicas da playlist atual. Arraste as faixas para reordená-las quando o cliente Spotify permitir.

A configuração automática está disponível somente para o [Spotify Flatpak](https://flathub.org/apps/com.spotify.Client) e usa uma extensão Spicetify incluída em uma cópia privada do aplicativo. Abra o Spotify uma vez para criar suas preferências. Se esta for a primeira abertura, feche o Spotify e reinicie o Quickintosh para concluir a configuração. Depois, abra o Spotify pelo lançador configurado no menu de aplicativos. Executar `flatpak run com.spotify.Client` diretamente ignora a integração da fila.

## <img src="../../shell/src/assets/icons/settings-png/activity.png" width="36" align="absmiddle" alt=""> Onde você passa mais tempo?

Compare o uso dos apps por dia, semana ou mês. Nos ajustes, escolha quais controles ficam na barra de menus.

<table><tr><td width="50%"><a href="https://quickintosh.github.io/pt.html#workspace"><img src="../../website/assets/usage.gif?v=50056a8c30f2" alt="Uso de apps" width="100%"></a><br><strong>Uso de apps</strong></td><td width="50%"><a href="https://quickintosh.github.io/pt.html#workspace"><img src="../../website/assets/preferences.gif?v=4b4b54d632ff" alt="Ajustes" width="100%"></a><br><strong>Ajustes</strong></td></tr></table>

## <img src="../../shell/src/assets/icons/finder.png" width="36" align="absmiddle" alt=""> Arquivos na mesa e na nuvem

Deixe arquivos na bandeja enquanto troca de app. Conecte o Google Drive, Dropbox ou iCloud Drive em Servidores de Arquivos.

<table><tr><td width="50%"><a href="https://quickintosh.github.io/pt.html#files"><img src="../../website/assets/file-tray.webp?v=5eccafc84041" alt="Bandeja de arquivos" width="100%"></a><br><strong>Bandeja de arquivos</strong></td><td width="50%"><a href="https://quickintosh.github.io/pt.html#files"><img src="../../website/assets/drives.webp?v=f5dc88e324b6" alt="Drives em nuvem" width="100%"></a><br><strong>Drives em nuvem</strong></td></tr></table>

[Cloud drives](../CLOUD-DRIVES.md) · [Quick Look](https://quickintosh.github.io/pt.html#files) · [Liquid Glass](https://quickintosh.github.io/pt.html#glass) · [Spotlight](https://quickintosh.github.io/pt.html#desktop)

## <img src="../../shell/src/assets/icons/settings-png/lock.png" width="36" align="absmiddle" alt=""> Até a pausa merece cuidado.

[![Até a pausa merece cuidado.](../../website/assets/lock-screen.webp?v=2e1324e09781)](https://quickintosh.github.io/pt.html#lock)

## <img id="instalação-e-código" src="../../shell/src/assets/icons/settings-png/updates.png" width="36" align="absmiddle" alt=""> Instalação e código

<a id="distributions"></a>

| Pacotes do sistema | Detectadas pelo instalador |
| --- | --- |
| `pacman`<br>[Guia do Arch](../ARCH.md)<br>Atualização completa do sistema | <kbd><img src="icons/arch.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Arch&nbsp;Linux&ensp;</kbd> <kbd><img src="icons/cachyos.png" width="36" height="36" align="absmiddle" alt="">&nbsp;CachyOS&ensp;</kbd> <kbd><img src="icons/endeavouros.png" width="36" height="36" align="absmiddle" alt="">&nbsp;EndeavourOS&ensp;</kbd> <kbd><img src="icons/manjaro.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Manjaro&ensp;</kbd> <kbd><img src="icons/omarchy.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Omarchy&ensp;</kbd> |
| `dnf` | <kbd><img src="icons/fedora.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Fedora&ensp;</kbd> |
| `apt` | <kbd><img src="icons/debian.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Debian&ensp;</kbd> <kbd><img src="icons/ubuntu.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Ubuntu&ensp;</kbd> <kbd><img src="icons/linuxmint.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Linux&nbsp;Mint&ensp;</kbd> <kbd><img src="icons/pop.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Pop!_OS&ensp;</kbd> <kbd><img src="icons/zorin.png" width="36" height="36" align="absmiddle" alt="">&nbsp;Zorin&nbsp;OS&ensp;</kbd> <kbd><img src="icons/elementary.png" width="36" height="36" align="absmiddle" alt="">&nbsp;elementary&nbsp;OS&ensp;</kbd> |
| `nixos-rebuild`<br>[Guia do NixOS](../REPRODUCING.md) | <kbd><img src="icons/nixos.png" width="36" height="36" align="absmiddle" alt="">&nbsp;NixOS&ensp;</kbd> |

Os testes de lançamento verificam a instalação e a remoção no **Arch Linux, Fedora, Ubuntu e Linux Mint** em máquinas virtuais. Para outras derivadas, o instalador também consulta `ID_LIKE` em `/etc/os-release`.

### Instalar

Você precisa de x86_64, systemd, sudo e vários GB para o primeiro download. Execute como usuário comum, **sem sudo**.

```bash
curl -fsSL https://quickintosh.github.io/install.sh | bash
```

Escolha **1** para instalar o Nix e abrir a configuração (cerca de 300 MB) ou pressione **0** ou **Enter** para cancelar. Revise as opções de ambiente gráfico e os aplicativos opcionais antes de confirmar. No NixOS, siga as instruções no terminal e confirme antes de preparar a próxima inicialização.

### Desinstalar

```bash
curl -fsSL https://quickintosh.github.io/install.sh | bash -s -- --uninstall
```

[Requisitos e recuperação · PT / EN / ES](../ONE-COMMAND.md) · [Releases](https://github.com/Quickintosh/quickintosh/releases)

[Media](MEDIA.md) · [Validation](VALIDATION.md) · [Capture sources](PRODUCTION.md) · [Keyboard shortcuts](SHORTCUTS.md)

<!-- CONTRIBUTORS:START -->

## <img id="contribuidores" src="../../shell/src/assets/icons/settings-png/users.png" width="36" align="absmiddle" alt=""> Contribuidores

**5 participantes** · Agradecemos a quem ajuda a construir o Quickintosh. Participe testando uma correção, traduzindo um menu ou compartilhando uma ideia.

<p>
  <a href="../../docs/contributing/pt.md"><kbd>&ensp;<strong>Guia&nbsp;de&nbsp;contribuição</strong>&ensp;</kbd></a>
  <a href="https://github.com/Quickintosh/quickintosh/issues/new?title=%5BBug%5D%20"><kbd>&ensp;<strong>Reportar&nbsp;bug</strong>&ensp;</kbd></a>
  <a href="https://github.com/Quickintosh/quickintosh/issues/new?title=%5BFeature%5D%20"><kbd>&ensp;<strong>Sugerir&nbsp;recurso</strong>&ensp;</kbd></a>
</p>

### Código e documentação

<p>
  <a href="https://github.com/7291"><kbd><img src="avatars/50723167.png" width="48" height="48" align="absmiddle" alt="Avatar">&nbsp;<strong>@7291</strong>&ensp;</kbd></a>
  <a href="https://github.com/cazzubat"><kbd><img src="avatars/66221633.png" width="48" height="48" align="absmiddle" alt="Avatar">&nbsp;<strong>@cazzubat</strong>&ensp;</kbd></a>
</p>

### Ideias e relatos

<p>
  <a href="https://github.com/ohtrava"><kbd><img src="avatars/49361875.png" width="48" height="48" align="absmiddle" alt="Avatar">&nbsp;<strong>@ohtrava</strong>&ensp;</kbd></a>
  <a href="https://github.com/qpanx"><kbd><img src="avatars/98268557.png" width="48" height="48" align="absmiddle" alt="Avatar">&nbsp;<strong>@qpanx</strong>&ensp;</kbd></a>
  <a href="https://github.com/shreyasspoojary531-ux"><kbd><img src="avatars/225688314.png" width="48" height="48" align="absmiddle" alt="Avatar">&nbsp;<strong>@shreyasspoojary531-ux</strong>&ensp;</kbd></a>
</p>

<!-- CONTRIBUTORS:END -->

## <img id="créditos-e-licenças" src="../../shell/src/assets/icons/settings-png/about.png" width="36" align="absmiddle" alt=""> Créditos e licenças

O visual do desktop se inspira no macOS Tahoe, no Liquid Glass e na Dynamic Island.

O Quickintosh é um projeto independente para Linux, sem vínculo, patrocínio ou endosso da Apple Inc. Apple e macOS são [marcas da Apple Inc.](https://www.apple.com/legal/intellectual-property/trademark/appletmlist.html). A [licença do Quickintosh](../../LICENSE) não concede direitos sobre fontes, ícones ou outras obras da Apple.

[Licenças de terceiros](../../THIRD_PARTY.md)
