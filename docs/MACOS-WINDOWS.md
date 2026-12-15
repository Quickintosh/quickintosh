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

## Controles Tahoe e captura do vidro

Em **Ajustes → Janelas e efeitos → Gerenciamento de janelas → Botões de janela do macOS** é possível mostrar/ocultar os três controles. Eles vêm habilitados; a escolha fica em `~/.config/quickintosh/core/window-buttons`. A mudança não recarrega o compositor. A shell e o Finder acompanham a mesma preferência.

Aplicativos externos recebem uma barra do compositor, baseada no hyprbars fixado pelo upstream para o commit exato do Hyprland. As imagens PNG vêm do mesmo tema MacTahoe fixado que fornece os controles do Quickintosh. Há estados de janela ativa/inativa, hover do grupo, pressionado e aparência clara/escura. Soltar o botão fora do controle cancela a ação; ações usam o endereço da própria janela. A barra reserva espaço, participa das animações e permite arrastar a janela. Não cria superfícies de overlay sobre aplicativos.

Aplicativos que desenham uma barra própria podem mantê-la abaixo da decoração do compositor. Não existe uma API universal para remover ou redesenhar a interface interna de qualquer programa Linux. Assim, os controles compartilham os mesmos recursos visuais do tema Tahoe, mas não há garantia de igualdade pixel a pixel de toda janela com um macOS real.

O desaparecimento do Liquid Glass ocorria porque a exportação do toplevel entrega a imagem do aplicativo sem o vidro composto. O Genie agora captura o resultado composto no monitor e recorta a geometria exata da janela, incluindo a barra do compositor. A janela é elevada sem tomar foco antes da captura. Janelas fora do workspace visível usam minimização direta; cantos são recortados com o raio real da janela. O monitor só é usado transitoriamente para obter esse recorte; somente a imagem recortada permanece no cache, sem gravação em disco.

A imagem de vidro fica congelada durante a curta animação. O vidro volta ao processamento ao vivo quando a janela reaparece. Atualizações do plugin são detectadas pelo atualizador como alteração do compositor; a geração comum é aplicada no próximo login quando necessário.

Validação dos controles e vidro: o plugin fixado compilou contra a mesma ABI do compositor. Em Hyprland privado sobre Sway, a configuração passou sem erros, os controles nativos renderizaram e a minimização/restauração conservou o cache e o liberou após restaurar. A imagem recortada do Genie preservou o corpo de vidro da janela, comparado aos pixels do monitor. O backend aninhado usou um ajuste de protocolo exclusivamente no ambiente de teste; ele não é instalado no Quickintosh. Também passaram a abertura dos Ajustes em Sway privado e os testes de preferência/rollback dos botões.
