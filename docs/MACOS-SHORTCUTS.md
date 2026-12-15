# Relatório de atalhos macOS no Quickintosh

Implementação de 15 de dezembro de 2026. A referência é a [lista oficial de atalhos da Apple](https://support.apple.com/en-us/102650), complementada pelos guias de [Spaces](https://support.apple.com/guide/mac-help/work-in-multiple-spaces-mh14112/mac) e [Mission Control](https://support.apple.com/en-ie/guide/mac-help/mh35798/mac). A documentação consultada distingue os atalhos gerais dos que dependem do aplicativo e do teclado. A tabela abaixo descreve o comportamento implementado no Quickintosh.

## Perfil e teclas

O perfil padrão é **Quickintosh clássico**. Em **Ajustes → Teclado → Atalhos de teclado → Perfil de atalhos**, é possível selecionar **macOS**. O perfil de atalhos é independente do modo macOS de gerenciamento de janelas. Trocar de perfil reinstala somente os bindings pertencentes ao Quickintosh, sem recarregar o compositor, monitores, plugins ou layout e sem encerrar os aplicativos. Se a recarga falhar, a escolha anterior é restaurada.

| Símbolo | Tecla no Quickintosh |
|---|---|
| ⌘ Command | Super, normalmente Command no teclado Apple e Windows no teclado PC |
| ⌥ Option | Alt |
| ⌃ Control | Ctrl |
| ⇧ Shift | Shift |
| ⌫ Delete do teclado Apple | Backspace |

O perfil mantém os atalhos Ctrl dos aplicativos Linux. As personalizações individuais têm prioridade. Se um atalho personalizado ocupar uma combinação do perfil macOS, a combinação personalizada permanece e o equivalente novo pode ficar indisponível. Isso é especialmente relevante para quem personalizou ⌘C, ⌘V ou ⌘Espaço anteriormente. Os valores de fábrica mostrados nos Ajustes acompanham o perfil escolhido.

O perfil se aplica ao Quickintosh. As outras shells mantêm seus bindings. As teclas físicas não são trocadas por XKB, o layout de digitação é preservado e o usuário pode revisar suas próprias trocas de modificadores nos Ajustes.

## Aplicativos e texto

Os atalhos são encaminhados pelo dispatcher nativo do Hyprland à superfície que já tem foco. Essa ponte não inicia um programa por tecla, não lê o clipboard e não precisa mudar o foco. Aplicativos Wayland e XWayland continuam recebendo suas combinações Linux.

| Atalho | Comportamento implementado |
|---|---|
| ⌘C / ⌘V / ⌘X | Copiar, colar e recortar, encaminhando Ctrl+C/V/X |
| ⌘A | Selecionar tudo |
| ⌘Z / ⇧⌘Z | Desfazer / refazer com Ctrl+Z / Ctrl+Shift+Z |
| ⌘F / ⌘G / ⇧⌘G | Buscar, próxima ocorrência e anterior, conforme o aplicativo |
| ⌘S / ⇧⌘S | Salvar / salvar como, conforme o aplicativo |
| ⌘O / ⌘N / ⇧⌘N | Abrir, nova janela/documento e nova pasta/janela privada, conforme o aplicativo |
| ⌘T / ⇧⌘T | Nova aba / reabrir aba, conforme o aplicativo |
| ⌘P | Imprimir |
| ⌘L / ⌘R | Barra de endereço / recarregar, onde o aplicativo oferece essas ações |
| ⌘B / ⌘I / ⌘U | Ctrl+B/I/U, por exemplo negrito, itálico e sublinhado em editores que usam essas combinações |
| ⌘+ / ⌘− / ⌘0 | Zoom do aplicativo, por Ctrl+igual / Ctrl+menos / Ctrl+0 |
| ⌘, | Preferências em aplicativos que reconhecem Ctrl+vírgula |
| ⌘← / ⌘→ | Home / End, geralmente início/fim da linha |
| ⌘↑ / ⌘↓ | Ctrl+Home / Ctrl+End, geralmente início/fim do documento, com exceções do Finder abaixo |
| ⇧⌘setas | Os mesmos deslocamentos com seleção de texto |
| ⌘[ / ⌘] | Voltar / avançar por Alt+seta, quando suportado |

No terminal, ⌘C/V usam Ctrl+Shift+C/V. ⌘F/N/T e zoom têm encaminhamentos próprios para terminais reconhecidos, incluindo Kitty, Alacritty, WezTerm, Foot, GNOME Terminal e Konsole. As ações disponíveis ainda dependem do terminal. Atalhos como ⌘Z e ⌘S são bloqueados nesse contexto para não enviar acidentalmente os controles de suspensão e de fluxo da sessão de terminal. Ctrl+C e os demais controles do shell de comandos continuam normais.

## Janelas, desktop e sessão

| Atalho | Comportamento |
|---|---|
| ⌘W | Fechar a aba em navegadores reconhecidos e no Finder, ou a janela nos demais aplicativos. Terminais reconhecidos recebem Ctrl+Shift+W |
| ⌘Q | Solicitar fechamento de todas as janelas do aplicativo ativo, agrupadas pela classe do aplicativo |
| ⌥⌘W | Fechar as janelas do aplicativo ativo |
| ⌘H / ⌥⌘H | Ocultar o aplicativo ativo / os outros aplicativos |
| ⌘M / ⌥⌘M | Minimizar a janela ativa / as janelas do aplicativo |
| ⌘Tab / ⇧⌘Tab | Alternar aplicativos pelo seletor existente. Alt+Tab continua disponível |
| ⌘` / ⇧⌘` | Circular pelas janelas do mesmo aplicativo, por ordem estável de endereço. Usa a tecla física acima de Tab para funcionar também com acento morto em US internacional |
| ⌃⌘F | Alternar fullscreen |
| ⌃← / ⌃→ | Workspace anterior / seguinte |
| F11 / ⌘F3 | Mostrar a mesa, ocultando as janelas do workspace atual. Repetir restaura as janelas |
| F3 / ⌃↑ | Abrir o seletor de aplicativos como aproximação da visão geral |
| ⌃↓ | Circular pelas janelas do aplicativo atual como aproximação do App Exposé |
| ⌘Espaço | Spotlight |
| ⌃⌘Espaço | Seletor de emoji |
| ⌥⌘D | Alternar a ocultação automática da Dock, mantendo a Dock habilitada |
| ⌃⌘Q | Bloquear a tela |
| ⇧⌘Q | Abrir as opções de sessão com confirmação |
| ⌥⌘Esc | Abrir o Monitor de Atividade para revisar e encerrar aplicativos |
| ⌥Volume | Abrir Ajustes de Som |
| ⌥Brilho | Abrir Ajustes de Telas |

Ocultar e minimizar usam os workspaces especiais que a Dock já reconhece. A origem é guardada no compositor. O seletor restaura janelas ocultas ao selecioná-las. Mostrar a mesa considera o workspace atual e não fecha processos. As solicitações de fechamento usam o protocolo normal de fechar janela, permitindo que o aplicativo apresente confirmação de documentos não salvos.

## Captura e Finder

| Atalho | Comportamento |
|---|---|
| ⇧⌘3 | Capturar a tela sob o ponteiro com o mecanismo existente |
| ⇧⌘4 / ⇧⌘5 | Abrir a seleção de captura e seus controles existentes |
| ⌘↑ no Finder | Pasta superior, por Alt+↑ |
| ⌘↓ no Finder | Abrir o item selecionado, por Return |
| ⌘I no Finder | Informações/propriedades, por Alt+Return |
| ⇧⌘N | Nova pasta por Ctrl+Shift+N |
| ⇧⌘G no Finder | Campo de localização, por Ctrl+L |
| ⇧⌘. no Finder | Mostrar/ocultar arquivos ocultos, por Ctrl+H |
| ⌘1 / ⌘2 | Ícones/lista no Finder. Em navegadores, Ctrl+1/2 continua selecionando abas |
| ⌘[ / ⌘] | Pasta anterior/seguinte |
| ⌘⌫ no Finder | Enviar seleção à lixeira, sem exclusão permanente |
| Espaço / ⌘Y no Finder | Quick Look. Na mesa, ⌘Y também usa a seleção existente |
| Return no Finder/mesa | Renomear, conforme a implementação já existente |
| ⌥⌘Espaço | Abrir janela do Finder |
| ⇧⌘H / ⇧⌘D / ⇧⌘O / ⌥⌘L | Abrir pasta pessoal, mesa, documentos e downloads |
| ⇧⌘C / ⇧⌘K | Abrir Computador / Rede |
| ⌘K no Finder | Abrir localização para digitar um endereço de servidor |

As pastas pessoais usam as definições XDG. Esses atalhos de pasta abrem o Finder mesmo quando outro aplicativo tem foco. As combinações de Captura mantêm o fluxo de seleção, editor, OCR e gravação já existente no Quickintosh, com ações e interface próprias.

## Ações antigas realocadas

| Ação Quickintosh | Perfil macOS |
|---|---|
| Abrir configurações da shell | ⌃⌘, |
| Navegador padrão | ⌥⌘B |
| Histórico de clipboard | ⇧⌘V |
| Central de Controle / barra | ⌃⌘C / ⌃⌘B |
| Desktop infinito | ⌃⌘I |
| Alternar foco flutuante/canvas | ⌃⌘T |
| Fixar janela | ⌃⌘Z |
| Foco direcional / pan por modo | ⌃⌥⌘setas |
| Mover janela direcionalmente | ⌃⇧⌘setas |
| Workspace 1–9 | ⌃⌘1–9 |
| Mover janela ao workspace 1–9 | ⌃⇧⌘1–9 |
| Scratchpad / stream / direito / esquerdo | ⌃⌘S / ⌃⌘W / ⌃⌘D / ⌃⌘A |
| Enviar janela ao scratchpad direito/esquerdo/stream | ⌃⌥⌘D / ⌃⌥⌘A / ⌃⌥⌘W |
| Mostrar workspaces especiais na transmissão | ⌃⇧⌘S |
| Luz noturna / tema escuro | ⌃⌘N / ⌃⌘M |
| Desligar monitores | ⌃⌥⌘M |
| Centralizar janela | ⌃⌘R |
| Zoom do cursor | ⌃⌘+ / ⌃⌘− / ⌃⌘0 |
| Reset de zoom do canvas | ⌃⇧⌘0 |
| Largura da coluna | ⌃⇧⌘+ / ⌃⇧⌘− |
| Gravador de replay, iniciar/parar / salvar clipe | ⌃⌥⌘R / ⌃⌥⌘C |
| Reconhecer música / perfis da shell | ⌃⌥⌘F / ⌃⌥⌘P |
| Mostrar atalhos | ⌃⌘/ |
| Bordas da janela / seletor de cores | ⌃⌘Y / ⌃⌘U |

O restante dos bindings anteriores é mantido quando não há conflito. Atalhos individuais podem ser reconfigurados nos Ajustes. Restaurar os padrões respeita o perfil atual.

## Diferenças que ainda podem causar dificuldade

- **Menus dos aplicativos** podem continuar mostrando Ctrl, mesmo quando o equivalente Command funciona. A tradução de teclas não altera os menus de aplicativos de terceiros.
- **⌘Q** fecha janelas e não garante o encerramento de processos em bandeja ou serviços. Agrupamento por classe pode diferir da identidade de aplicativos no macOS. Não é enviado SIGKILL.
- **Mission Control e App Exposé** não são reproduzidos. Os atalhos abrem o seletor ou circulam janelas. A ordem de ⌘` também não é a ordem recente do macOS.
- **⌘W** reconhece Firefox, LibreWolf, Chromium/Chrome, Brave, Vivaldi, Edge, Ardia e Finder para fechar a aba. Em aplicativos não reconhecidos, fecha a janela pelo compositor. Aplicativos com abas próprias podem precisar de ajuste específico.
- **Texto** depende do aplicativo. Home/End podem ter semântica diferente em editores, páginas e campos multilinha. Option+setas e Option+Delete mantêm os comportamentos Linux. Não há tradução geral da exclusão de linha por Command+Delete.
- **Terminal** reconhece apenas as famílias listadas e preserva os atalhos de controle. Multiplexadores, shells e terminais personalizados podem exigir configuração própria.
- **Finder** não recebe modos de colunas/galeria por ⌘3/4. ⌘D para duplicar, copiar e depois mover por ⌥⌘V, ejetar por ⌘E, AirDrop e atalhos de iCloud não foram implementados. Duplicar continua disponível no menu. Recortar/colar pode ser usado para mover arquivos. ⌘E mantém o atalho anterior de abrir o Finder.
- **Busca no Finder** por ⌥⌘Espaço abre a janela, sem iniciar automaticamente uma busca global. ⌘K usa o campo de localização, em vez de uma folha nativa de conexão do macOS.
- **Capturas** não reproduzem todas as variantes Apple, como Ctrl para escolher exclusivamente clipboard, seleção de uma janela por Espaço e captura simultânea de todos os monitores por ⇧⌘3.
- **Dock** e o seletor usam os workspaces do Hyprland. Fullscreen não cria automaticamente um Space dedicado com a semântica do macOS.
- **Fn/Globe, Touch ID e teclas especiais Apple** dependem do driver e do hardware. Fn-E, Fn-Q, ditado, gestos e Control-clique não foram acrescentados. F3 e F11 podem exigir Fn ou ajustes de modo das teclas de função.
- **Desligar e reiniciar por combinações de energia** não foram adicionados. As opções de sessão com confirmação ficam disponíveis pelo menu.
- **Personalizações anteriores** podem ocupar as novas combinações. O perfil clássico e a restauração individual permitem ajustar a transição.

## Verificações e aplicação

Foram executados testes do Lua de produção com um modelo de compositor para os dois perfis, conferindo 187 bindings únicos no perfil macOS, tradução para aplicativos, encaminhamento a campos da shell, proteção dos controles de terminal, navegação do Finder, fechamento e ocultação por classe. Os testes Python conferem mudança de perfil, persistência, conflito, restauração individual e recuperação de uma recarga falha.

O pacote Nix completo compilou. A página dos perfis foi verificada em um Sway privado em português, inglês e espanhol. O próprio Hyprland validou o módulo de bindings com `--verify-config`, retornando `config ok`. O teste adicional de eventos em um Hyprland aninhado não conseguiu iniciar neste ambiente. O compositor rejeitou a versão do protocolo `xdg_wm_base` oferecida pelo Sway isolado. Isso limita a evidência de ponta a ponta para aplicativos reais. Não foi usado input automatizado na sessão do usuário e não foi testado hardware Apple físico.

A configuração persistente fica em `~/.config/quickintosh/core/keyboard-profile`. A mudança de bindings faz parte da geração completa do Quickintosh e requer aplicação dessa geração no próximo login quando a configuração do compositor mudar. A implementação também deixa o download automático do atualizador habilitado por padrão, preservando uma desativação explícita anterior.
