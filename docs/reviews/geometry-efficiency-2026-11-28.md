# Mais testes de eficiência sem reduzir a interface

## Restrição e estado da entrega

Preservar aparência, Liquid Glass vivo, painéis preparados, animações, resolução,
FPS e cadência de atualização. Não descarregar componentes para baixar RAM.
Nenhum compositor, aplicação, chamada ou shell pessoal foi reiniciado nesta
rodada. A implementação abaixo foi compilada e validada em isolamento; **a
biblioteca da sessão pessoal continuou sendo a anterior durante os testes**. Não foi modificado
seu launcher nem instalado um override de ambiente na sessão.

O código está integrado à receita normal do módulo nativo, portanto uma futura
compilação/ativação dessa receita incluirá a mudança. A validação atual demonstra
um ganho no processamento de pacotes repetidos, não uma melhora global de FPS,
latência, memória ou autonomia. A ativação em hardware real e uma medição
comparável posterior continuam necessárias para atribuir ganho à sessão.

## Diagnóstico real de 12 segundos

O processo principal usou 32,70% de um núcleo, somando suas threads. A thread de
interface ficou em 14,65%, e as três maiores threads Qt de renderização em
2,98%, 1,82% e 1,08%. Não são percentuais da CPU inteira nem médias permanentes.

O processo apresentou 1.365.640 KiB RSS, 1.185.593 KiB PSS e 257.300 KiB de swap
proporcional. O aquecimento e o histórico de uso diferem das rodadas anteriores;
isso não é uma comparação antes/depois nem evidência de regressão isolada.

Os contadores DRM do cliente gráfico principal indicaram 4,06% de ocupação do
engine gráfico e 19,52% do decoder durante a amostra. Engines diferentes não
são somados como um percentual global de GPU. Não foram reduzidas qualidade ou
cadência de vídeo/captura para baixar esses números. Os contadores de memória
DRM também não devem ser somados cegamente ao RSS/PSS.

## Trabalho redundante encontrado e implementação

Uma assinatura de leitura no socket de geometria recebeu 364 pacotes em 5,02 s.
363 eram idênticos ao imediatamente anterior; o maior tinha 383 bytes. A
assinatura temporária foi encerrada e seu socket removido após a medição.
Nenhum payload pessoal de geometria foi incluído neste relatório/repositório.

`FramePacer::consumeGeometry` interpretava JSON e reconstruía um QVariantMap
mesmo quando todos os bytes eram iguais ao último pacote já aceito. Agora
conserva um único pacote aceito para reconhecer essa situação. Um pacote igual
renova a validade do fluxo sem interpretar JSON nem criar outro mapa. Se o
fluxo havia expirado, conserva a notificação de recuperação e atualiza o timer.

Qualquer pacote diferente invalida essa identificação **antes** de analisar
JSON e aplicar o limite configurado. Isso evita reutilizar a política de um
pacote antigo quando um novo pacote alterou `animating`/`refreshHz`, mas foi
suprimido pelo limite de entrega. Pacotes inválidos, respostas pelo socket de
fallback e mudanças de disponibilidade continuam no caminho normal.

Não se ignora tráfego novo, não se adiciona debounce, não se limita FPS e não
se congela a geometria. As transições continuam recebendo seus mapas novos.
A retenção adicional é de apenas um pacote, não de um histórico. Na amostra,
isso equivale a 383 bytes de payload; não é uma otimização de RAM residente.

## Validação e dimensão real do ganho

- Compilação Nix do módulo nativo concluiu. Ambos os CTest passaram:
  `video_frame_relay` e `geometry_packets`.
- A regressão de geometria compara a implementação anterior e a candidata em
  mais de 10 mil entregas: mapas, disponibilidade, atividade do timer, política
  de animação/refresh e contagem de notificações iguais. Inclui duplicatas,
  180 passos de movimento, interrupção/recuperação, pacotes inválidos, mapa
  vazio, fallback, alteração de refresh e a invalidação ao atingir o cap.
- Quatro microtestes de 100 mil pacotes idênticos, com um mapa sintético de três
  janelas/295 bytes: mediana de **10.713 ns para 64 ns por pacote**. Isso é uma
  redução de trabalho dessa função de aproximadamente 167 vezes, não da shell.
- Extrapolando apenas esse custo à taxa de duplicatas observada, a economia é
  aproximadamente **0,077 ponto percentual de um núcleo**. É pequena frente
  aos 32,70% medidos no processo completo e não foi demonstrada como diferença
  global de CPU em uma medição da sessão. Não prometer aceleração perceptível.
- Comparação isolada de Central de Controle, ordem baseline/candidata/candidata/
  baseline, quatro reaberturas por fase: 16 reaberturas. Mediana da conclusão
  da animação medida dentro do Qt: **482 ms antes / 486 ms depois**; intervalos
  280–647 ms e 233–527 ms. A diferença de 4 ms, com essa dispersão e apenas oito
  amostras por variante, não estabelece melhora nem equivalência estatística.
  O ambiente usa renderização por software e não é o desktop pessoal.
- Cinco pares finais de capturas foram idênticos em RGB e alpha; os dados de
  mídia/rede e o estado final do painel também coincidiram. Esse teste exercita
  a importação da biblioteca nova e o painel, mas não substitui o teste nativo
  de transições nem demonstra identidade de todos os painéis da shell.

A primeira execução visual falhou: capturou o puxador de brilho durante seu
fade de 1.100 ms após a atualização do valor, numa fase, e já oculto na outra.
A diferença foi inspecionada nas imagens. O teste passou a aceitar uma espera
opcional de estabilização **somente antes da captura**; a medida de conclusão
da abertura é tomada antes dessa espera. A repetição usou 1,6 s e passou. Não
foi alterado o timer nem qualquer controle da interface de produção.

O harness aceita `QI_NATIVE_BASELINE`/`QI_NATIVE_CANDIDATE` para escolher a
biblioteca por processo privado e `QI_VISUAL_SETTLE_SECONDS` para a captura.
Grava também as amostras por fase para preservar diagnóstico em caso de falha.
Não usar seu roundtrip de IPC como tempo de primeiro frame.

## Outra hipótese verificada e descartada

Consultamos o código e a documentação oficial de QProcess/Quickshell para
verificar a possibilidade de evitar a cópia de tabelas de páginas ao iniciar
helpers. Um teste com a versão instalada, HOME privado, plataforma offscreen e
`strace` de criação de processos mostrou **20 inicializações com CLONE_VFORK**.
O caminho já usa vfork; não foi aplicada uma alteração sem benefício nesse ponto.
O trace contém apenas o aplicativo sintético, sem anexar debugger às aplicações
pessoais.

Não há nesta rodada redução comprovada de RAM total, GPU ou tempo global de
abertura. Preservar os recursos preparados, a resolução, os efeitos e os clocks
foi preferido a uma redução de consumo que prejudicasse o uso.

Evidência local: `~/.local/state/quickintosh/reviews/efficiency-next-20261128/`,
`geometry-fast-visuals-20261128/` (primeira tentativa) e
`geometry-fast-quiet-20261128/` (repetição). Fontes e testes editáveis estão no
repositório; traces pessoais, variáveis de ambiente e configurações não foram
publicados.

Referências primárias consultadas:
[QProcess](https://doc.qt.io/qt-6/qprocess.html),
[implementação Qt 6.11.2](https://github.com/qt/qtbase/blob/v6.11.2/src/corelib/io/qprocess_unix.cpp),
[Process do Quickshell 0.3.1](https://github.com/quickshell-mirror/quickshell/blob/v0.3.1/src/io/process.cpp).

## Ativação posterior solicitada pelo usuário

Após a revisão acima, o usuário solicitou explicitamente a ativação na sessão
atual. Foi substituída somente a referência à biblioteca nativa no launcher
local, conservando todos os fontes QML e preferências ativos. Houve um reinício
controlado somente da shell. Doze processos auxiliares do Helium encontrados no
cgroup da shell foram previamente transferidos para o scope já existente de seu
navegador, com verificação de executável e sobrevivência dos PIDs. Nenhuma
aplicação foi fechada; essa transferência não representa economia de memória.

O serviço retornou ativo, sem reinícios por falha; a biblioteca nova foi
confirmada em `/proc/PID/maps`. O estado da shell coincidiu antes/depois, e a
bandeja respondeu `ready`. Os limites de FPS continuaram em zero (sem cap).
Foi mantida uma cópia do launcher anterior para rollback e criada uma raiz Nix
local para preservar a biblioteca contra coleta. O registro da ativação está
em `~/.local/state/quickintosh/active-review/geometry-fast-activation.json`.
Não se atribui a esta mudança qualquer queda de RAM observada após reiniciar.
A ativação não acrescenta uma medição global de ganho de CPU/GPU ou fluidez.
