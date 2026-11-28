# Auditoria aprofundada: eficiência sem alterar os painéis

## Restrição e resultado

Nenhum QML de painel, animação, prewarm, captura, shader, tamanho, resolução,
FPS ou intervalo de atualização da interface foi alterado nesta rodada. A
sessão atual não foi reiniciada. As duas melhorias abaixo estão implementadas
no código e testadas, mas não foram ativadas nos processos já em execução.

As medidas anteriores de aproximadamente 990 MiB logo após um reinício não
estabelecem um teto de memória: a navegação aquece caches e o consumo pode
crescer. Também não demonstram, isoladamente, uma redução permanente nem a
origem de toda a memória. Esta auditoria mantém essa distinção.

## Medição real, sem intervenção na sessão

Amostra de 12 segundos do processo principal, via `/proc`, sem abrir ou fechar
painéis e sem inserir debugger no processo pessoal:

| Grupo | CPU, percentual de um núcleo |
|---|---:|
| Thread principal | 13,41% |
| Maior thread de renderização Qt | 3,08% |
| Outra thread de renderização Qt | 1,17% |
| Thread de submissão gráfica | 2,08% |
| Duas threads de eventos Wayland | 1,25% e 1,08% |
| Threads nomeadas Stream / VideoR / Demuxer | 0,67%, 0,58%, 0,58% |
| Todas as threads do processo somadas | 27,17% |

Esses valores são uma amostra, não uma média permanente nem porcentagem de toda
a máquina. Não permitem atribuir todo o custo da thread principal a JavaScript.
Havia 21 processos descendentes, com aproximadamente 233 MiB somando PSS e swap
proporcional. Isso não é 233 MiB de memória inteiramente recuperável: há
serviços que precisam permanecer prontos para evitar atraso na primeira ação.
O maior helper era o compositor de materiais de ícones, com cerca de 26 MiB
PSS, seguido por serviços de Dock, bandeja, Quick Look e voz.

O índice de materiais de ícones tinha 968 entradas e aproximadamente 326 KiB
em disco. Ele não explica consumo em gigabytes. O cache de campos preparados
já é limitado a 24 materiais; seus cinco planos float32 de 192×192 representam
aproximadamente 16,9 MiB no limite, sem contar objetos auxiliares. Reduzir esse
limite poderia tornar mudanças de paleta mais lentas, portanto foi preservado.

## Melhorias implementadas e verificadas

### 1. Não reler a arte de um ícone imutável a cada preparação

`layered-icons/fast-renderer.py` relia os bytes do arquivo e calculava SHA-256
antes de verificar os campos já preparados. Agora conserva somente o hash do
conteúdo associado a um fingerprint: device, inode, tamanho, mtime e ctime em
nanosegundos. Ainda verifica `stat` em cada consulta. Alteração in-place,
substituição atômica, exclusão e variação de matte invalidam corretamente o
resultado. O pequeno cache de metadados é limitado a 128 entradas.

Os campos de imagem, a arte, o algoritmo, o tamanho, o nome do resultado em
cache e as opções de renderização permanecem iguais. O teste forçou remoção dos
campos de RAM e do NPZ em disco e obteve PNG final idêntico byte a byte.

Microbenchmark com a arte existente no repositório, cinco amostras de 1.000
consultas já aquecidas:

| Antes | Depois |
|---:|---:|
| Mediana 64,61 ms | Mediana 18,29 ms |

Isso mede somente a preparação repetida do material. Não significa que toda a
shell ficou 3,5 vezes mais rápida, nem promete grande economia de RAM. O ganho
é evitar I/O e hash redundantes, conservando o caminho rápido de troca de cor.

### 2. Heartbeat da fila do Spotify não é mudança de fila

`island-shelf/spotify_bridge.py` publicava a fila inteira novamente em cada POST
aceito, mesmo com conteúdo idêntico. A extensão envia um heartbeat a cada três
segundos. Agora a validade da informação é renovada em todo POST, mas o backend
só publica quando há mudança real ou recuperação de uma lease já expirada.

Não foi aumentado nenhum intervalo, adicionado debounce nem removido o envio
imediato ao mudar a música. Mudança de título, ordem, itens, limpeza e
recuperação após 15 segundos continuam produzindo evento imediatamente. O
pareamento/autenticação local não foi modificado. A existência da configuração
local foi verificada sem ler ou expor sua credencial no relatório.

Num teste sintético de 500 POSTs idênticos com 200 itens: 500 notificações antes,
1 depois. O tempo total de validação/publicação foi de 552,09 ms para 494,86 ms.
A sanitização de cada entrada continua sendo executada; só se elimina a
publicação redundante. Não é uma medida do uso normal ou da RAM da interface.

Validação: quatro testes da bridge, cinco testes novos de cache e três testes
existentes de materiais passaram (12 no total). Os testes cobrem lease,
modificações reais, entradas inválidas, invalidação de arquivo, limite do cache
e equivalência do resultado renderizado. Três testes existentes do monitor de
PipeWire também passaram; o monitor não foi modificado.

## Demais áreas examinadas

| Área | Achado | Decisão |
|---|---|---|
| Painéis e prewarm | Preparação evita reconstrução na abertura; reclamá-la pode custar latência | Intactos, conforme a restrição |
| Retenção de capturas | O ciclo de vida está ligado à prontidão do vidro e às transições | Intacto; sem descarte agressivo |
| Cena gráfica e layers | Cada layer tem custo de textura e pode impedir batching | Não desativar layers usados pelos efeitos |
| Geometria nativa | Já evita publicar mapa igual; drena datagramas e respeita o limite configurado | Não reduzir frequência nem precisão |
| MPRIS | Relógio de posição compartilhado, condicionado aos consumidores | Preservado |
| Recursos do sistema | Consultas de métricas condicionadas a watchers | Preservado; sem aumentar intervalos |
| Rede | Eventos já agrupados; usa monitor em vez de varredura completa constante | Preservado |
| PipeWire | Metadados filtrados para Node/Client/Link e atualizações agrupadas | Preservado; sem atrasar indicadores de privacidade |
| Dois pw-dump | Voz/chamada e classificação de privacidade têm consumidores distintos | Consolidação exige provar equivalência; não aplicada |
| Serviços Python prontos | Custam memória, mas evitam inicialização síncrona na ação | Não encerrar nem iniciar sob demanda |
| Miniaturas do Dock | Fila limitada a 128, dois workers e retry de falhas com backoff | Já tem limites; não alterar respostas |
| Miniaturas da bandeja | `preview_pending` acumula chaves concluídas; inspeção encontrou ausência de remoção | Candidato futuro; mexer em retry/entrega toca o fluxo de arquivos, não nesta rodada |
| Catálogo de aplicativos | Reutiliza entradas por fingerprint, revalida disponibilidade | Sem cache que possa esconder instalação/remoção |
| Catálogo de ícones | Índice de caminhos é pequeno; campos de imagem têm LRU | Preservar campos para troca rápida de paleta |
| GIF/capas e Canvas | Experimento anterior não demonstrou ganho consistente | Não retomar sem medida específica |
| Alocador malloc | Experimento anterior com quatro arenas não mostrou ganho consistente | Não alterar arenas nem forçar trim |
| Garbage collector QML | Coleta forçada pode interromper execução | Não introduzir coleta periódica |
| Wallpaper | Amostra não aponta decodificação como maior consumidor | Manter qualidade, FPS e backend |
| VAAPI/zero-copy | Depende de driver, FFmpeg e integração Qt | Não forçar variáveis de ambiente sem validação dedicada |
| Compilação QML para C++ | Pode reduzir heap/execução, mas exige revisar arquitetura/empacotamento Quickshell | Projeto futuro, sem promessa de equivalência automática |

Os achados de inspeção são candidatos, não vazamentos provados. Em particular,
a existência de muitos objetos/caches não implica que todos possam ser
removidos sem afetar a velocidade.

## Perfil isolado e limites da conclusão

Foram coletados perfis QML de JavaScript, bindings e sinais em compositores
privados, com logs preservados. Os primeiros incluíam inicialização/prewarm;
não foram tratados como custo exclusivo de uma mesa estabilizada. O teste
posterior remove a espera por debugger e posterga a gravação para separar esses
custos. Nenhum profiler foi anexado ao processo da sessão pessoal. A captura final, após
45 segundos de aquecimento e sem `--waitfordebug`, concluiu com sucesso: 4.933
eventos JavaScript (806,48 ms agregados), 1.411 handlers (526,13 ms) e 1.637
bindings (111,67 ms). São tempos inclusivos, não somáveis como CPU exclusiva.
Os hotspots remanescentes incluem o poll de clientes/janela ativa da Dock a cada
1,5 segundo e consultas de rede (5 s) e mídia (3 s) da Central de Controle,
inclusive fechada. Eles não foram alterados. Reutilizar inventários e serviços
compartilhados pode reduzir subprocessos, mas exige validação específica do
painel e está fora desta rodada. O bus pessoal ausente pode acentuar fallbacks.

Correção de metodologia: o primeiro harness da auditoria de memória anterior
copiava `shell-config.json` para XDG_CONFIG_HOME, mas ShellConfig consulta
HOME/.config diretamente. Aquela captura exercitava defaults e não comprova
reprodução do wallpaper pessoal. A cópia foi corrigida nos novos perfis e o
relatório local anterior foi anotado. Os testes sintéticos de equivalência
visual e a medição real via `/proc` não dependem dessa cópia.

Não há redução global de RAM ou CPU atribuída a estas duas melhorias sem uma
medição equivalente após ativação. A sessão foi preservada e os helpers atuais
continuam com o código carregado anteriormente. As alterações seguem as receitas
de montagem já existentes e não introduzem dependências novas.

## Referências oficiais consultadas

- [Qt Quick — Performance considerations](https://doc.qt.io/qt-6/qtquick-performance.html): medir antes de trocar CPU por memória ou alterar bindings/caches.
- [Qt Quick Item — Memory and Performance](https://doc.qt.io/qt-6/qml-qtquick-item.html#memory-and-performance): custo de layers e limites de batching; não é recomendação para removê-los dos efeitos existentes.
- [Qt QML — Memory management](https://doc.qt.io/qt-6/qtqml-javascript-memory.html): distinguir heap, objetos e reservas do engine.
- [Qt Multimedia — Advanced FFmpeg configuration](https://doc.qt.io/qt-6/advanced-ffmpeg-configuration.html): aceleração e conversão de texturas dependem de disponibilidade e estabilidade do backend.

Os dados privados de processo, traces e os microbenchmarks locais estão em
`~/.local/state/quickintosh/reviews/background-*-20261128/`. Não foram enviados
perfis pessoais ou credenciais ao GitHub.
