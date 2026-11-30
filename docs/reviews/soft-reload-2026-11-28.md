# Abrir, fechar e recarregar a Quickintosh

## Problema observado

Ao iniciar esta revisão, `quickintosh-session.service` estava inativo, sem PID,
e com saída limpa (`Result=success`), não em um ciclo de crash. A shell foi
reaberta pelo serviço existente antes de alterar atalhos.

Super+Shift+F5 chamava `rice-shell restart`. Esse comando executava `stop_all()`
e depois iniciava a shell selecionada. Isso passava por rotinas de outras
shells e, na Quickintosh, pelo caminho de **saída do perfil**: `prepareStop`,
fechamento de Settings, restauração das preferências externas e saída do perfil
da mesa. Esses efeitos não são necessários para recarregar a interface. O
log disponível não estabelece qual etapa interrompeu aquele reinício específico;
não se atribui a falha a uma exceção que não foi registrada.

## Novo fluxo

- Super+Shift+F5 usa o protocolo nativo de atalhos globais do Hyprland para
  chamar `quickintosh:reload`. Não há shell de terminal, script Python, busca de
  processos ou CLI Qt no caminho normal do teclado.
- O handler agenda `Quickshell.reload(false)` no mesmo processo. O Qt recompõe
  o grafo QML e tenta reaproveitar janelas existentes. Isso **não** é um kill,
  um restart do serviço ou um reload do compositor.
- A menubar usa `PersistentProperties` para manter sua visibilidade. O popup
  padrão de sucesso da recarga é suprimido; erros continuam visíveis e o estado
  do erro pode ser consultado em `rice reloadStatus`.
- O comando `rice-shell reload` continua disponível pelo terminal. Se a shell
  está viva e a recarga falha/não existe, preserva o processo em vez de matá-lo.
  Se está ausente, inicia a shell; quando há `quickintosh-session.service`, usa
  o launcher desse serviço, em vez de um launcher de outra geração.
- Pedidos de recarga pelo CLI são descartados quando já há uma operação de
  ciclo de vida em andamento; não se enfileiram reconstruções caras.
- `rice-shell restart` continua sendo o reinício completo. Agora trata apenas
  a shell selecionada. Na Quickintosh preserva Settings e o perfil da mesa;
  não executa `prepareStop`, não desativa Game Mode nem adiciona sua pausa de
  200 ms. A saída/switch explícitos mantêm o comportamento de restauração.
- Se a shell foi parada explicitamente, o atalho global deixa de existir.
  Use `rice-shell reload` ou `rice-shell start` para recuperá-la. Um crash do
  serviço segue coberto pela política de recuperação já existente.

Recarga nativa recompõe QML: pode reiniciar helpers e reconstruir controles
assíncronos. Não é uma promessa de preservação de cada estado transitório ou
reaproveitamento de todas as janelas. Não foi implementada uma falsa recarga
que apenas fecha/abre os painéis ou ignora alterações nos fontes.

## Recurso nativo que se acumulava nas recargas

As conexões `beforeFrameBegin` e `frameSwapped` do `FramePacer` usavam a janela
como contexto. Quando um controlador era destruído e a janela era reaproveitada,
as lambdas continuavam conectadas, conservando seu estado capturado, embora a
flag `stopping` impedisse o trabalho normal. Isso podia acumular callbacks e
pequenos blocos de memória por geração.

As conexões agora pertencem ao próprio controlador e são removidas com ele.
Continuam sendo `Qt::DirectConnection`: executam na mesma thread de renderização,
sem passar o trabalho para a thread de interface nem mudar FPS ou pacing.

Um teste novo sobre a mesma QQuickWindow falhou com a implementação anterior.
Após a correção, passou 100 ciclos: exatamente uma conexão de cada tipo enquanto
o controlador existe, nenhuma conexão extra depois da destruição, e nenhuma
ligação duplicada ao anexar a janela duas vezes. Não se infere daí economia em
gigabytes. O CTest de geometria anterior e o de VideoFrameRelay também passaram.

## Medições e limites

Todos os números a seguir são amostras, não garantias permanentes de latência.
O tempo de IPC inclui inicialização do CLI e não é primeiro frame.

Teste com a shell completa, compositores privados, HOME/config/cache temporários,
bus pessoal indisponível e renderização por software:

| Medida | Resultado |
|---|---:|
| Partida fria até IPC/bandeja prontos | 11.463 ms |
| Recarga com alteração real de QML, primeira | 6.006 ms |
| Recarga com alteração real de QML, segunda | 5.736 ms |
| Parada do processo privado | 169 ms |

Nessa execução final de persistência, o PID permaneceu igual, o estado coincidiu
antes/depois (inclusive menubar escondida), e as três superfícies que estavam
visíveis foram reaproveitadas. Uma execução anterior com menubar visível reteve
apenas uma de cinco superfícies: não se afirma que toda janela é sempre mantida.
Introduzir QML inválido deixou a geração anterior pronta; restaurar o arquivo
válido permitiu recarregar de novo. O teste força alterações de revisão para
não confundir uma operação sem mudança com uma recarga efetiva.

Na sessão pessoal, antes do caminho direto de teclado:

- Uma instalação controlada levou 333 ms para parar e 8.313 ms para iniciar
  até o IPC pronto. A instalação da correção de ownership levou 309/7.466 ms.
- Duas recargas pelo comando mantiveram o PID e o estado. A reconstrução medida
  entre entrada no método QML e `reloadCompleted` levou 4.046/4.022 ms.
- O total do pedido pelo comando até confirmação externa foi 6.057/6.593 ms.
  Essa diferença motivou o caminho direto de atalho nativo.

Após ativar o atalho direto, uma chamada pelo mesmo dispatcher nativo manteve
o PID e o estado e mediu **3.801 ms** dentro do QML. A confirmação externa por
CLI levou 5.669 ms; esse total inclui as consultas usadas somente pelo teste,
que não fazem parte do atalho de teclado. É uma amostra, não evidência de que
a diferença de 221 ms entre reconstruções seja um ganho estatístico.
O caminho do teclado elimina os processos intermediários por construção.

O teste privado final do protocolo nativo também passou: registro de
`quickintosh:reload`, recarga com alteração real de QML disparada pela API Lua,
PID constante, persistência, retenção de uma das três superfícies, erro e
recuperação. A partida ficou em 11.396 ms, e as duas recargas até confirmação em
6.377/6.218 ms; esses totais de software não são o tempo do teclado no driver real.

Esses números não são um A/B da versão antiga completa, nem mostram melhora no
tempo de abrir um painel durante uso normal. Não foram reduzidos prewarm,
resolução, FPS, intensidade do vidro, qualidade dos ícones ou animações para
obter esses tempos. Um reload continua podendo levar segundos; não se anuncia
recarga instantânea.

## Verificação

- 26 testes do roteador passaram, cobrindo a recarga sem stop/scan, preservação
  do processo em erro, recuperação de shell ausente, partida pelo serviço,
  restart sem restaurar perfil e descarte de pedidos concorrentes.
- 11 testes do rice-manager passaram.
- Compilação Python e `git diff --check` passaram.
- O build Nix do módulo nativo concluiu e os dois CTest passaram, incluindo os
  100 ciclos de ownership e mais de 10 mil pacotes de geometria equivalentes.
- `tests/check_soft_reload_ui.py` reproduz a shell completa e testa recarga real,
  identidade de PID, persistência, superfícies, erro e recuperação. Só aceita
  runtime privado e bus pessoal desabilitado.
- A tentativa de executar `test_nix_cli.py` não passou da importação: o fixture
  antigo aponta para `scripts/nix-cli/nix_cli.py`, ausente no checkout. Não foi
  contado como teste aprovado e não foi alterado fora deste escopo.

A primeira tentativa de acionar o atalho no teste privado usou o dispatcher CLI
legado e falhou (exit 7). O harness usa a API efetiva desta versão Lua do
Hyprland: `hl.dispatch(hl.dsp.global("quickintosh:reload"))` e verifica o registro
antes de acionar. O erro inicial não foi contado como validação do atalho.

Os registros locais ficam em `~/.local/state/quickintosh/active-review/` e os
logs isolados em `~/.local/state/quickintosh/reviews/soft-reload*-20261128/`.
Backups do launcher e da configuração de Hyprland foram preservados. O ajuste
de configuração local é restrito ao atalho; não foi substituído pelo template
inteiro do repositório nem houve switch de NixOS ou reinício do compositor.

Referência primária: [Quickshell 0.3.1 — reload e sinais de conclusão/erro](https://quickshell.org/docs/v0.3.1/types/Quickshell/Quickshell/).

## Estado final da sessão

O handler QML, o atalho global e a biblioteca com correção de ownership estão
ativos. O serviço foi conferido ativo e sem reinícios por falha. A recarga final
manteve o mesmo PID, tema, menubar, Dock, DND e preferências. O atalho foi
verificado como uma única associação Super+Shift+F5 ao dispatcher global.
Não foram encerrados aplicativos durante as ativações controladas.

O roteador atualizado foi disponibilizado no PATH do usuário por uma ligação
em `~/.local/bin/rice-shell` ao wrapper local de revisão. Esse wrapper conserva
as dependências e o Python do wrapper instalado e aponta ao roteador novo. Na
montagem canônica, as mesmas mudanças são fornecidas por `modules/rice.nix` e
pelo código Lua atualizado; os caminhos particulares de revisão não são
necessários numa instalação nova. A biblioteca ativa tem raiz Nix local para
não ser coletada enquanto esse launcher for usado.
