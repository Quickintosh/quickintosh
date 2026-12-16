# Modo macOS de janelas

O Quickintosh usa **macOS** como política inicial em workspaces comuns sem uma escolha salva. O perfil de teclado inicial é **macOS**, independente dessa política. Escolhas explícitas anteriores permanecem válidas.

Em **Ajustes → Janelas e efeitos → Window Management**, escolha macOS, Dwindle, Canvas ou Scrolling. O atalho de alternar layout percorre esses quatro modos. A escolha é persistida por workspace. Outros shells mantêm os três modos anteriores.

## Comportamento implementado

- Janelas comuns abrem flutuantes, sem reorganizar automaticamente as outras janelas. O foco acompanha o clique; passar o ponteiro sobre outra janela não troca o foco no modo macOS.
- Maximizar pelos controles Quickintosh e Finder ocupa a área útil e mantém as decorações do cliente; restaurar usa a geometria flutuante preservada pelo compositor. Tela cheia continua disponível pelos atalhos existentes.
- Minimizar pelos controles Quickintosh, Finder, protocolo nativo e pelo perfil de atalhos macOS captura a janela e anima sua textura em uma malha até o ícone correspondente da Dock. A restauração faz o percurso inverso.
- A Dock temporariamente se revela durante a animação. A janela real continua viva em um workspace oculto, sem animação duplicada do compositor. Endereço e PID identificam o cliente.
- Capturas ficam somente na memória, com limite de 12 janelas. Não são gravadas em disco; fechar a janela ou bloquear a sessão libera as capturas. Sem captura, na redução de movimento ou após reiniciar a shell, a operação usa restauração/minimização direta.
- O overlay de animação não recebe teclado nem ponteiro, e só existe durante a operação. Falhas de captura têm limite de tempo e usam a operação direta.
- Sair de Canvas/Scrolling executa a limpeza existente antes de aplicar o novo modo. Voltar a Dwindle desfaz apenas a flutuação gerenciada pelo modo macOS, preservando diálogos originalmente flutuantes.

## Correção do piscar ao trocar atalhos

A troca anterior chamava `hyprctl reload`, reaplicando toda a configuração do compositor. Agora a configuração registra os handles de seus próprios bindings; a operação desativa esses handles e reinstala os bindings do perfil escolhido. Plugins, monitores, animações e política das janelas não são recarregados. Falhas restauram a preferência anterior.

## Diferenças que permanecem

Esta implementação aproxima a interação do macOS; não transforma o Hyprland no WindowServer da Apple. Aplicativos Linux mantêm suas próprias decorações, menus e atalhos internos. Botões desenhados pelo próprio aplicativo podem escolher tela cheia em vez de maximização. Alguns aplicativos ignoram o protocolo de minimizar. Não há menus globais universais, Spaces nativos da Apple ou garantia de gestos idênticos em todos os touchpads.

O efeito usa uma malha e a última imagem capturada, não o compositor/proprietário efeito Genie da Apple. Vídeo fica congelado durante os poucos milissegundos da animação. Quando não há ícone publicado pela Dock, usa o centro inferior da tela como destino. Maximização em outro aplicativo pode seguir regras próprias.

## Validação

A validação é feita em HOME/runtime/D-Bus separados da sessão em uso. Testes Lua cobrem minimizar/restaurar, workspace, PID reutilizado, modos alternativos, maximização decorada e tela cheia; os testes de atalhos cobrem reinstalação sem duplicação e rollback. O build Nix compila shaders e a integração Finder. Evidências adicionais e limitações de teste gráfico constam no relatório de entrega.

Referências: [janelas no macOS](https://support.apple.com/guide/mac-help/work-with-app-windows-mchlp2469/mac), [atalhos Apple](https://support.apple.com/en-us/102650).

Validação desta entrega: build `nix build .#arch`; configuração ativada em HOME temporário aceita por `Hyprland --verify-config`; 20 testes do instalador, 13 do atualizador, 13 do Finder, 9 de personalização e 2 de perfis/política macOS passaram. A captura de buffer e as duas direções do shader renderizaram em Sway privado. A captura específica de um toplevel Hyprland não pôde ser validada nesse ambiente: o backend aninhado falhou ao negociar a versão de protocolo com Sway e Weston. A descoberta global de testes também encontra uma colisão preexistente de nome `test_spotify_bridge`; os conjuntos relacionados acima foram executados separadamente.

## Remoção da decoração extra e resposta da animação

A barra extra de aplicativos e sua opção nos Ajustes foram removidas. Nenhum plugin de botões é instalado; os controles próprios dos aplicativos permanecem sob responsabilidade deles. O perfil macOS de atalhos continua como padrão.

O Genie preserva a imagem composta do vidro e desenha a sombra junto da malha, usando a cor, alcance, deslocamento e potência informados pelo compositor. A sombra acompanha minimizar/restaurar; não é um recorte retangular do wallpaper. A janela real fica sem animação duplicada enquanto está oculta e recupera sua configuração após a restauração.

O tempo fixo de espera de 220 ms foi removido. Uma única consulta nativa obtém a geometria e os parâmetros da sombra, sem iniciar Python e consultas encadeadas. Restaurar usa a imagem já em memória imediatamente; sem imagem, restaura diretamente. A transição usa um funil em duas fases com a mesma trajetória nas duas direções; a duração é de 480 ms, sem atraso fixo antes de começar. A origem da Dock é calculada na posição de repouso, sem esperar sua animação de revelação.

O pacote e o módulo de captura usam a mesma versão fixada do Hyprland e fazem parte da geração persistente. O caso de instalação Arch/NVIDIA está adiado e não integra esta alteração.

A captura usa uma fonte de textura oculta (`hideSource`), impedindo que a cópia do monitor seja desenhada no overlay. A janela real só é ocultada após a apresentação do primeiro quadro da animação, e o último quadro permanece enquanto a restauração nativa é apresentada. O deslocamento de sombra usa o tipo `Config::VEC2` da ABI do Hyprland, com validação de limites; a leitura incorreta como `Vector2D` podia produzir coordenadas enormes e malhas fora da tela.

Verificação visual desta revisão: minimização e restauração foram gravadas em Hyprland privado com os mesmos plugins de vidro e captura. Foram inspecionados os quadros em velocidade normal e em câmera lenta, incluindo o início, o funil, o destino e a troca de volta para a janela real. A captura fica fora da cena visível, sem cursor, e o primeiro quadro é apresentado antes de ocultar o cliente. A origem da Dock é congelada durante cada transição. O efeito aproxima a trajetória do Genie; não se afirma igualdade pixel a pixel com o compositor proprietário da Apple.

Correção posterior: restaurar uma janela minimizada agora usa o workspace ativo no momento da abertura, mesmo que ela tenha sido minimizada em outro. A captura permanece posicionada fora da tela, além de oculta, e o shader só aparece com a textura pronta. A saída do shader é limitada a cores com alfa pré-multiplicado válido; o namespace da animação é excluído explicitamente do vidro a cada recarga de configuração.

## Foco e alternância entre janelas

- **Alt+Tab / ⌘Tab** mostram uma entrada por janela, da mais recente para a mais antiga, com as minimizadas no fim. Quando um aplicativo tem várias janelas, a legenda mostra o título. Escolher uma janela minimizada a restaura.
- O painel só aparece depois de 100 ms. Um toque rápido troca de janela sem criar a superfície que captura o teclado. O compositor informa a soltura de Alt/Super (`switcher-release`), pois a superfície pode ainda não ter o teclado nesse momento. Depois de exibido, o foco espera o fechamento do painel: o Hyprland recusa foco de janela enquanto uma camada tem teclado exclusivo.
- O Hyprland foca sem trazer para a frente. No modo macOS, `macos-windows.lua` eleva toda janela que recebe foco, venha ele da Dock, de ⌘`, de notificações ou de menus.
- Passar o ponteiro sobre a área de trabalho não tira mais o teclado da janela ativa, e clicar nela sempre o devolve. A política fica em `quickintosh-capture-guard` (`focus-restore-policy.hpp`) e vale com `follow_mouse` 0 ou 2. O modo macOS usa 2: só o clique move o teclado, mas o ponteiro pertence ao que está sob ele, e por isso a Dock percebe quando ele sai e a rolagem alcança janelas sem foco. Clicar na área de trabalho continua lhe dando o teclado.
- A Dock escolhe a última janela usada pelo histórico atual do compositor. Os ícones em execução mantêm sua posição quando uma janela é elevada.
- Escolher outra janela enquanto uma restauração ainda anima mantém o foco na escolhida; a restaurada volta sem tomar o teclado. A regra só vale no modo macOS, pois nos demais o ponteiro sozinho move o foco.
- Um aplicativo que ativa a própria janela minimizada ou oculta (notificação, link) fazia o Hyprland abrir o workspace `special:hidden_*` como sobreposição, que prendia o foco. `macos-windows.lua` agora devolve a janela à área de trabalho.
- O workspace atual da janela decide se ela está minimizada. O registro em memória guarda apenas a origem e não impede minimizar de novo uma janela trazida de volta por outro caminho.

Testes: `tests/test_window_switcher.mjs`, `tests/test_minimize_dock.mjs`, `tests/test_dock_focus.py`, `tests/test_macos_windows.py`, `tests/test_macos_shortcuts.py` e `focus-restore-policy-test.cpp` (executado no build do plugin).
