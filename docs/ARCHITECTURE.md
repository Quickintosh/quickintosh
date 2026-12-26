# Arquitetura

`flake.nix` exporta o módulo NixOS e os pacotes. `flake.lock` fixa as revisões remotas. O código da shell fica em `shell/src`, na mesma disposição em que é instalado.

`shell/default.nix` monta a shell, `modules/packages/` a empacota com os aplicativos e comandos do desktop e `modules/rice.nix` instala tudo no sistema e define os serviços. A receita copia `shell/src`, acrescenta os arquivos do QuickGaming listados em `shell/gaming.txt` e os avisos listados em `shell/notices.txt`, compila os shaders de `shell/shaders.json` e troca as marcas `@@nome@@` pelos caminhos dos programas no Nix store (`shell/build.py`). A shell final não depende de arquivos de desenvolvimento fora do checkout.

| Parte | Fonte |
| --- | --- |
| Dynamic Island | `rosa/`, `RosaIntegration.qml`, `island-shelf/` |
| [Controles e QuickGaming](controllers/ARCHITECTURE.md) | `Controller*.qml`, `Pad*.qml`; `modules/quickintosh/controllers/` e `modules/quickintosh/gaming/` |
| Finder | `modules/quickintosh/finder/`, `finder-glass.css` e `desktop-profile.py` no mesmo módulo |
| Quick Look | `quicklook/` |
| Quickshot | `capture/` |
| Dock e pilhas | `ui/dock/`, `tahoedock/` |
| Settings | `settings.qml`, `ui/settings/`, `settingsapp/` |
| Widgets | `ui/widgets/`, `ui/desktop/` |
| Barra de menus e Central de Controle | `ui/topbar/` |
| Tela de bloqueio | `ui/lockscreen/` |
| Alternador de janelas e visão geral | `ui/switcher/`, `workspaceoverview/` |
| Serviços compartilhados | `services/`, `core/` |
| Vidro e shaders | `components/glass/`, `assets/shaders/`, `shell/shaders/` |
| Ícones | `assets/icons/`, `layered-icons/`; `modules/quickintosh/icon-styles/`; originais em `artwork/` |
| Textos em cada idioma | `assets/i18n/`, `rosa/lang/` |
| Temas de aplicativos | `theming/`; `defaults/` na raiz |
| Hyprland e atalhos | `modules/hyprland-lua/`, `modules/infinite-desktop/`, `modules/quickintosh/compositor/` |
| Seleção de shell | `modules/rice/rice-shell.py` |

Os processos auxiliares da shell esperam quase o tempo todo. Um que só responde a pedidos usa `services/OnDemandWorker.qml`: nasce com o primeiro pedido e termina quando descansa; com `keep: RenderingState.prewarm` ele fica pronto onde há memória para isso (posição dos emojis, capturas). Esperar um arquivo ou uma ligação não pede um processo: `FolderWatch` avisa que um arquivo ficou pronto numa pasta, e `PortWatch` que alguém chama uma porta, para então iniciar o serviço dela (chamadas de voz). Os dois ficam no módulo `Quickintosh.Render`. O auxiliar do Dock continua aberto, porque responde a cada troca de aplicativo. Bibliotecas grandes carregam no primeiro uso (`tools/first_use.py`). O que precisa seguir o D-Bus continuamente fica em `services/appmenu-broker.py`, que já existe para os menus, e o que segue o PipeWire em `tools/pipewire-watch.py`: privacidade, áudio e chamadas usam o mesmo monitor. O compositor avisa das mudanças por eventos; os temporizadores de 5 s só corrigem o que não tem evento.

O que nenhum evento avisa só é consultado enquanto alguém vê: quem mostra o estado cria um `components/Viewing.qml`, e o serviço conta os seus `viewers` (brilho, modelos do Ollama). O que termina logo ao começar, por falta de um programa, volta por `services/Retry.qml`, cada vez mais devagar. Com a sessão bloqueada, `RenderingState.covered` para o desenho da área de trabalho, da barra e do Dock; ela volta antes de a tela de bloqueio sumir.

O Qt redesenha a janela inteira a cada quadro e diz ao compositor que tudo mudou. A área de trabalho tem o tamanho da tela, então um relógio que anda fazia o compositor redesenhar a tela toda. `DamageArea`, no módulo `Quickintosh.Render`, nomeia os itens que mudam sozinhos (os widgets): quando nada mais mudou, o Quickshell informa só essa parte (`nix/quickshell/swap-damage.patch`) e o Hyprland desenha só ela (`modules/hyprland-0.57-layer-damage.patch`). Os dois são necessários. Um quadro com qualquer outra mudança é informado inteiro. Um `Animator` do Qt muda um item sem marcá-lo: a janela que usa um precisa desligar as suas áreas, como faz a área de trabalho com o disco de `MusicSticker`. `tests/test_damage_area_ui.py` compara cada quadro parcial com o inteiro.

Uma animação que começa também fazia o Qt redesenhar todas as janelas da shell, mesmo as que não mudaram. `FramePacer` liga só o temporizador das animações quando há mais de uma janela na tela (`tests/test_animation_frames_ui.py`). Isso vale para o laço `threaded`. Com o driver da NVIDIA o Qt usa o laço `basic` no Wayland (QTBUG-95817): todas as janelas são desenhadas na linha principal, e qualquer trabalho longo nela para a shell inteira. Por isso a lista de aplicativos não pode procurar ícones à toa: um `IconImage` do Qt sem `source` percorre o tema inteiro (use um `Loader`), e o Quickshell lembra quais ícones o tema tem (`nix/quickshell/icon-names.patch`), pois o Qt só guarda 100. Pelo mesmo motivo essa linha não espera pelo disco nem pelo quadro anterior (`nix/quickshell/window-drawing.patch`): o cache de shaders que o Qt grava ao fechar cada janela fica na pasta de execução, em memória, e vai para o disco depois, em segundo plano (`tests/test_window_drawing_ui.py`). No nível `low`, `RenderingState.smallMotion` para o que se move sem fim: sob uma janela translúcida, cada quadro da shell pode custar um novo desfoque da tela inteira.

As cores de código no Quick Look vêm de `CodeColors`, no módulo `modules/quickintosh/rendering/native`. O texto entra depois do marcador: colorir um texto já montado refaz o seu layout a cada linha.

Os caminhos abreviados na tabela são relativos a `shell/src/`. `modules/quickintosh/` guarda o que não faz parte da shell: componentes nativos, patches, pacotes e integração com o sistema.

O overlay Nix fornece o Hyprland modificado e o portal compatível. O módulo exportado configura o usuário indicado em `quickintosh.user`, sem fixar o monitor, resolução ou nome de usuário do desenvolvedor. Não importa módulos pessoais de rede, WireGuard, discos ou serviços privados.

Os padrões de aparência ficam em `defaults/` e no perfil visual de `profiles/current-desktop/`. Na primeira instalação isolada, `setup-defaults.py` cria apenas as preferências visuais de widgets. O serviço `WidgetState` lê a disposição dos widgets e ícones em `~/.config/quickintosh/core/widgets.json`. Atualizações preservam esse arquivo. Não são exportados caches, históricos de clipboard, chamadas, recentes, fotos de perfil, contas, senhas ou a biblioteca pessoal de wallpapers. Assets de exemplo do upstream permanecem disponíveis.

`upstream/SOURCES.json` registra o repositório e a revisão de origem da shell. O sufixo de versão de `quickintosh-source` vem do caminho da árvore `shell/` no Nix store. De `upstream/quickintosh` restam os temas de ícones em `assets/icons_desktop`, com seus autores e licenças.

Os nomes usados no projeto estão no [glossário](../GLOSSARY.md) e as decisões de estrutura em [docs/adr](adr/). Veja também a [revisão de distribuição](DISTRIBUTION-REVIEW.md) para conferir procedência, compatibilidade e empacotamento. A prévia de arquivos está descrita em [Quick Look](QUICK-LOOK.md).
