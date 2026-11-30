# Validação e ativação das otimizações de background — 28/11/2026

## Aplicado na sessão

Foram ativadas somente as duas alterações dos workers descritas em
[background-efficiency-2026-11-28.md](background-efficiency-2026-11-28.md):

1. Cache de fingerprints/hashes dos arquivos de arte, evitando reler conteúdo
   imutável a cada preparação de material. Não altera o cache de campos,
   resolução, shader, paleta ou resultado PNG.
2. Supressão de publicações idênticas da fila do Spotify. Todo heartbeat ainda
   renova a validade; mudanças e recuperação após expiração são imediatas.

O overlay da sessão altera apenas `layered-icons/fast-renderer.py` e
`island-shelf/spotify_bridge.py`. Foi conferida a igualdade byte a byte dos
arquivos críticos da interface: shell, Central de Controle, Dock, Island,
player, prewarm e backdrop. Nenhum deles foi modificado na versão ativada.
As receitas de produção já copiam esses dois workers. Não há dependência nova.

O serviço da shell ficou ativo com `rice status=ready`, a bandeja retornou
`ready=true` e tema, Dock, menubar e DND foram preservados. Os aplicativos não
foram reiniciados. Na preparação do reload, auxiliares existentes do Discord
que estavam no cgroup da shell foram preservados no scope já existente do
próprio Discord; seus PIDs continuaram vivos após a ativação.

## O que foi rejeitado

Foi testado substituir seis comandos de leitura de mídia por variantes com
`exec`, preservando as mesmas consultas e seus parsers. O rastreamento confirmou
um processo filho a menos por consulta. A saída foi equivalente, inclusive em
erro e binário ausente, e o visual ficou idêntico. Porém os ensaios de abertura
não comprovaram ausência de regressão com confiança suficiente. Essa mudança
**não foi aplicada** e **não é chamada por `modules/rice.nix`**. A experiência e
seus testes estão em `modules/quickintosh/background-efficiency/`, explicitamente
marcada como rejeitada para impedir ativação acidental.

Também permanecem sem mudança: unificação de players, consolidação de rede,
consultas da Dock, liberação de capturas/prewarm, polling, alocador/GC,
resolução/FPS do vídeo e backend gráfico. Não houve prova suficiente de ganho
sem mudar comportamento/responsividade para promovê-los nesta rodada.

## Verificações executadas

| Verificação | Resultado |
|---|---|
| Workers: bridge Spotify, cache de fontes e materiais existentes | 12 testes passaram |
| Experimento de comandos: normalização, erro/ausência e escopo da edição | 3 testes passaram, sem promover o experimento |
| Qt real, StdioCollector | 18 pares equivalentes em sucesso, falha e ausência do binário; todos os 36 collectors concluíram |
| Painéis e abas da Island em compositor privado com capture guard | 64 pares de abertura/fechamento concluídos entre base e candidato inicial |
| Central de Controle, dados e RGBA | 5 imagens equivalentes por comparação, incluindo quatro reaberturas |
| Workers apenas, ordem alternada candidato/base/base/candidato | 16 reaberturas com estados finais equivalentes; RGBA idêntico |
| Arquivos críticos de UI da versão ativada | Idênticos byte a byte |
| Inventário de inputs e helpers | Sem arquivos ausentes |
| Ativação real | Shell e bandeja prontas, sem restart por falha na checagem inicial |

Os testes de painéis gerais incluíram o candidato inicial com o experimento
`exec`; a comparação final de dados/pixels e ordem alternada foi repetida com
**somente os workers**, que é a versão efetivamente ativada.

## Velocidade: interpretação correta

O microbenchmark dos workers, separado da interface, encontrou mediana de
64,61 ms para 18,29 ms em 1.000 consultas aquecidas de material. A arte final
foi idêntica byte a byte, inclusive após expulsar campos da RAM e apagar o NPZ.
No teste de 500 snapshots idênticos da fila, houve 1 publicação em vez de 500,
sem perder renovação de validade ou notificações de mudanças reais.

Os ensaios completos em renderização por software sofreram interferência de
I/O do host, inclusive pausas de segundos no cliente de teste. O build iniciado
pela auditoria foi interrompido antes da repetição; esses resultados ruidosos
não foram usados como prova de aceleração da interface.

Na repetição alternada dos workers apenas, os tempos medidos dentro do Qt foram:

- Candidato: 597, 262, 304, 331, 282, 619, 539 e 424 ms.
- Base: 537, 514, 391, 285, 248, 555, 284 e 348 ms.

As medianas foram 377,5 e 369,5 ms, diferença de 8 ms, abaixo de um frame a 60 Hz.
A dispersão e o contexto de software rendering não permitem atribuir essa
pequena diferença aos workers nem prometer esses tempos no desktop real.
Não foi introduzida espera, alteração de animação ou descarte/recriação de
painel. A evidência de aparência é a igualdade dos pixels e do código de UI;
a de eficiência dos workers é o trabalho evitado e os microbenchmarks.

A montagem Nix do candidato com a experiência `exec` concluiu. O build da
versão sem essa experiência foi interrompido para cessar a disputa por I/O;
não é contado como um build completo final bem-sucedido. A versão aplicada
é o overlay restrito aos dois Python já testados, sem recompilar ou substituir
compositor/plugins. Testes Python, Qt e checagem de inputs foram concluídos.

## Escopo da garantia

Os casos acima foram efetivamente verificados. Não se afirma ausência de
qualquer regressão possível em todo hardware ou em sessões indefinidas. Não
foi atribuída uma nova redução global de RAM ao reinício da shell. Os arquivos
anteriores e o plano/registro de ativação ficaram preservados localmente para
rollback, em `~/.local/state/quickintosh/active-review/`.

Evidências locais: `reviews/background-apply-20261128`,
`reviews/background-panels-20261128`, `reviews/background-visuals-timing-20261128`
e `reviews/background-workers-quiet-20261128`, sob
`~/.local/state/quickintosh/`. Traces pessoais e ambientes de processo não
foram enviados ao GitHub.
