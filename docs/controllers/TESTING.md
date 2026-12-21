# Validação de controles e do QuickGaming

Use a raiz do repositório. Os testes gráficos criam uma sessão Wayland à parte, com HOME, diretório de execução e D-Bus próprios. A entrada virtual vem do executável de testes. Antes de medir ou usar a sequência com SDL, desconecte os controles físicos da máquina de testes. Os procedimentos de bancada ficam em [Validação em hardware](HARDWARE-TESTS.md).

## Código e integração

Para conferir a geometria dos botões sem iniciar a shell, execute `node tests/controller-layouts.cjs`. O teste lê o catálogo empacotado e não baixa as fotografias. Use `bash -n tests/gaming-headless.sh` para verificar a sintaxe do roteiro gráfico.

Os dois alvos Nix abaixo usam as dependências fixadas do projeto. Inclua todos os arquivos da revisão na entrada do flake. O Nix em uma árvore Git pode ignorar arquivos novos fora do índice. Também é possível usar uma cópia local de fontes sem o diretório Git.

```bash
nix build --no-link --cores 1 --max-jobs 1 -L \
  .#gaming-tests .#checks.x86_64-linux.gaming-shell
```

- `gaming-tests` verifica o gerenciador, os controles SDL virtuais, as regras de navegação, o assistente, os perfis e a recuperação. Inclui QtTest, adaptador de InputPlumber em um barramento de teste, biblioteca, executores, downloads, vídeo, música, perfis locais e dois pares de comunicação na própria máquina.
- `gaming-shell` verifica o conteúdo depois dos integradores, os registros QML, os catálogos de idiomas, o gerenciador de produção e a abertura de um executável temporário pela biblioteca montada.
- Os testes privados não acessam contas pessoais. Uma transferência usa o servidor HTTP do próprio teste. O player usa faixas locais. Um serviço MPRIS de teste oferece fila e registra as operações recebidas.

## Streaming

`gaming-tests` inclui `test_game_streaming.py` e `gaming-xbox-session.cjs`. O primeiro verifica a identificação, edições e associação com a biblioteca, contas temporárias, autorização por dispositivo e o protocolo de preferências no núcleo GeForce NOW empacotado. O segundo roda com as bibliotecas Xbox fixadas e substitui rede e chaveiro por respostas de teste. Verifica renovação de acesso, fila, permissão por produto, SDP, ICE, voz e cancelamento.

Os cenários `consolePrefs`, `cloud` e `stream` exercitam a busca, a escolha da versão na loja e na biblioteca, as preferências de vídeo e estatísticas, a seleção persistente de uma região oferecida pelo provedor simulado, o resultado parcial do teste de rede, o erro de acesso, o cancelamento do código de dispositivo, a transição entre fila e vídeo e a devolução do controle ao menu. O serviço e a janela remota são simulados. O ensaio [Xbox em loopback](../../tests/gaming-xbox-loopback.sh) usa o renderizador real em um compositor privado, mídia sintética e uma conexão WebRTC local.

Para validar com contas próprias, siga [Jogar por streaming](STREAMING.md). Registre separadamente o serviço, a região, o tipo de acesso, o título, a edição, o tempo até o vídeo, o áudio e a retomada. Não registre códigos, QR, nomes de conta, tokens ou o conteúdo da sessão. Uma execução local não confirma assinatura, hardware ou aceitação pelo provedor.

Nos ensaios de conexão, confirme que a fila não produz tempo de jogo e que o painel recebe dados apenas enquanto a entrada está liberada. Compare os valores da janela de teste com os exibidos em **Qualidade da conexão**. O ensaio WebRTC mede os fluxos locais. A validação de autenticação, classe do plano, fila real, disponibilidade regional e encerramento pelo provedor exige conta e rede externas.

## Interface nativa

Use caminhos absolutos para o bundle, a árvore QML e o executável de teste da mesma revisão. Quem ainda precisar preparar esses artefatos pode usar as saídas `arch`, `shell-source` e `gaming-test-tools` do flake. O bundle completo inclui o compositor e pode exigir uma compilação longa. Nenhum dos comandos de teste instala o bundle ou ativa a sessão.

O ambiente precisa de Bash, Python 3, Sway com backend headless, Quickshell, D-Bus, PipeWire, WirePlumber e grim. Para áudio, vídeo e transferências, disponibilize também mpv, FFmpeg, wf-recorder e aria2. Os comandos do runtime do bundle têm prioridade dentro do ambiente privado.

```bash
export BUNDLE="$(realpath ./result-arch)"
export SOURCE="$(realpath ./result-source)"
export TOOLS="$(realpath ./result-tools)"
export PATH="$BUNDLE/runtime/bin:$PATH"
export QA="$(mktemp -d)"
python3 tests/gaming-suite.py "$BUNDLE" "$SOURCE" "$QA/inicio" smoke \
  --fixture "$TOOLS/bin/gaming-virtual" --lang pt_BR
```

Os nomes `result-arch`, `result-source` e `result-tools` representam os links locais para cada saída. Use um diretório de resultados novo por execução. Cada roteiro inicia com dados descartáveis e escreve um log e o resumo `results.json`. Um passo só passa quando a interface reporta o estado esperado.

| Grupo | O que verificar |
| --- | --- |
| `smoke` | Configuração, abertura por Guide e busca, retorno seguro sem janela, música e notificações |
| `pads` | Assistente, identificação e combinações de botões, joystick bruto, calibração, Ilha, bateria, perfis, multiplayer, diagnóstico, exportação, teclado, Central de Controle e mesa |
| `console` | Ajustes, busca, áudio por aplicativo, Wi-Fi e Bluetooth em barramento privado, saída, painel, player, gravações, transferência local, perfis, conversa offline e atualização de um arquivo de conquistas escolhido |
| `games` | Jogo em foco, outro aplicativo em foco, segundo título, troca, fechamento, saída, reentrada e tempo observado |
| `performance` | Três medições comparáveis em repouso e 100 mudanças de seleção com um controle SDL virtual |

Os casos de biblioteca usam apenas o catálogo temporário. `navigation` percorre as abas, a navegação inversa, pôsteres, favoritos e uma seleção vazia. `collections` cria uma coleção, inclui e remove membros, renomeia e confere a confirmação de exclusão. `settingsGame` troca entre Wine e Proton, abre a lista de versões sem solicitar download e reabre os ajustes do título após salvar. `editorSafety` cobre validação, descarte, restauração e inclusão explícita de um aplicativo da sessão privada.

O caso `keyNavigation` usa eventos Qt no compositor descartável, com teclado virtual Wayland. Digita QuickGaming na busca, abre o primeiro resultado, troca o jogo em foco, seleciona favoritos, abre o organizador e edita uma busca antes de visitar Loja, Mídia, Social e Ajustes. A confirmação de saída devolve o foco à mesa de teste. `panelkeys` percorre o player, a fila e os avisos com eventos Qt. As rotas exercitadas com o controle são registradas à parte.

O caso `displays` usa um `hyprctl` privado que só aceita mudanças no primeiro conector de teste. Confere a seleção da tela, a frequência compatível, o cancelamento, os 15 segundos de reversão automática e o arquivo final. O teste `test_display_transactions` também exercita perda da tela, falha ao iniciar o processo de reversão e alterações concorrentes. Os testes de mudança de modo não acionam o monitor da sessão pessoal.

O caso `consoleAccess` verifica as marcas de enquadramento da TV, os símbolos mostrados sem mudar os comandos, o relógio e o idioma, as maiúsculas, a repetição e a saída do campo de teste. O caso `consolePrefs` testa busca, navegação e retorno, preferências, volume e mudo. Gera um sinal de 440 Hz por um player descartável na saída virtual. Um microfone de teste separado confirma que alterar o ganho mantém o mudo. O som da sessão pessoal fica fora do teste.

O caso `connections` usa um segundo barramento D-Bus, descartável e restrito ao diretório do ensaio. Os serviços de teste respondem à interface nativa do NetworkManager e do BlueZ. O roteiro rejeita uma senha, verifica a reversão, repete a conexão e percorre a opção de rede oculta. Em seguida, busca um fone, cancela, pareia, conecta, desconecta e reconecta. As ações são contadas sem registrar argumentos. O teste falha se os textos de senha do ensaio aparecerem nos registros. Não valida rádio ou autenticação físicos.

Os casos `switch` e `closeParked` usam duas janelas locais distintas no compositor privado. O teste chama a mesma navegação que recebe o teclado se o jogo mantiver o controle em modo direto. Isso valida a escolha da janela e o foco da interface. A entrega exclusiva dos eventos físicos ao jogo exige o ensaio de hardware.

O caso `mailfocus` injeta avisos pela sessão D-Bus privada enquanto o usuário navega e enquanto a ação de dispensar está selecionada. O caso `inbox` cobre contagem por página, mudança de página e confirmação de limpeza com uma chegada simultânea. O caso `video` usa um vídeo local gerado para o ensaio. `report` verifica a confirmação de sobrescrita em uma pasta temporária.

Também se pode escolher um caso pelo nome. `--help` lista os casos disponíveis. A opção `--fail-fast` interrompe o conjunto após uma falha. `--screenshots` salva imagens dos passos e `--record` grava as transições de abertura. Os casos específicos de vídeo e captura exercitam o gravador mesmo sem esses parâmetros.

```bash
python3 tests/gaming-suite.py "$BUNDLE" "$SOURCE" "$QA/teclado" keyboard \
  --fixture "$TOOLS/bin/gaming-virtual" --lang es --theme light \
  --mode 1920x1080 --scale 1.25 --screenshots
python3 tests/gaming-suite.py "$BUNDLE" "$SOURCE" "$QA/painel" center \
  --lang pt_BR --mode 1280x720 --font 1.3 --contrast --screenshots
```

As variantes `--solid`, `--contrast` e `--motion` permitem comparar transparência, contraste e transições. Use `--photos` apenas com um pacote de fotos já disponível localmente. Compare português, inglês e espanhol, telas portáteis, Full HD, QHD, ultrawide e 4K. Inspecione o foco e as margens em 75%, 100%, 125%, 150% e 200%, onde a resolução lógica permitir. Uma captura isolada não comprova a qualidade da transição.

### Revisões pontuais dos controles

Use apenas a rota alterada durante o desenvolvimento. Reserve o conjunto completo para uma revisão candidata à instalação. As páginas de console dependem da entrada SDL do executável de teste. As fotos opcionais usam o catálogo local indicado em `--photos`. O cenário de perfis precisa de pelo menos um título na biblioteca temporária.

| Cenário | O que observar |
| --- | --- |
| `padLinks` | Ajuda por modelo, busca e cancelamento, pareamento e desconexão em barramento de teste. O registro é `blue.actions` |
| `players` | Quatro dispositivos virtuais, mudança de posição durante confirmação, navegação, modelos, apelido e saída do assistente |
| `calibration` | Repouso, deslocamento indevido, curso em um único sentido, par de eixos incompleto e cancelamento |
| `padConsole` | Assistente, troca de ação, ensaio de 15 s, restauração, criação de perfil e seletor de arquivos |
| `padTuning` | Resposta individual, traçado circular, centro e curso, motores, parada e retorno |
| `padSensors` | Telemetria distinta, calibração em repouso, cancelamento da cor, menus e contatos de duas superfícies |
| `padNavigation` | Desktop, teclado e layout, repetição, símbolos, gestos, acessibilidade, remapeamento e retorno ao cancelar a recuperação |
| `padDiagnostics` | Foco em dados longos, log voluntário, privacidade ao sair e exportação |
| `padProfiles` | Edição com teclado, regra por jogo, prioridade, importação validada, exportação e exclusão confirmada |

Os testes de `tst_ControllerTravel.qml` verificam estabilidade e preservação das entradas que não atingiram o curso necessário. Em `tst_AccessoryPower.qml`, a seleção do aparelho para desconectar usa identificadores fictícios, inclusive dois dispositivos com o mesmo nome. Nenhum desses testes muda uma conexão real.

As comparações da iluminação e dos gestos podem usar capacidades simuladas no processo de teste. O arquivo importado passa pelo leitor normal. A verificação do mascaramento de dados usa o gravador de relatórios real. O teste nativo de LEDs usa uma árvore privada com o formato das classes do kernel. Registre o resultado do controle conectado somente na [matriz física](HARDWARE-TESTS.md).

A rota `padNavigation` separa a conferência de telas da prova de entrada. Se o gerenciador da sessão virtual for anterior aos novos tempos, o teste injeta as capacidades só nas duas telas que precisam delas e remove os dados antes de editar o perfil. Use `gaming-guide.py` com o gerenciador atualizado para conferir os eventos, o tempo entre toques, o fim de uma sequência e a prioridade da ação explícita. `gaming-routing.py` também confere a recusa de alterações atrasadas no aparelho que deixou de estar selecionado.

### Comparação com os modelos

Execute os cenários com `--screenshots` no mesmo tamanho, tema e idioma do modelo. A opção `--game-cache` usa imagens de uma cópia privada do cache e requer `--examples` com os identificadores locais na ordem desejada. Não grave esse material no repositório. Para o teste de controles, `--photos` deve apontar para um pacote de fotos com índice.

O cenário `capture` controla o gravador com uma janela local no compositor de teste. Verifica os ajustes, o contador e a troca de pasta. Depois de desativar o replay, decodifica os dois vídeos e confirma que não têm faixa de áudio com o som desligado. O cenário `recordAudio` usa um tom de 440 Hz e uma saída virtual em PipeWire e PulseAudio privados. Verifica o destino escolhido pelo controle, a faixa AAC e o nível de áudio do MP4 com FFprobe e FFmpeg. `clips` cria quatro vídeos a partir de imagens locais na HOME de teste. A duração e as miniaturas vêm dos arquivos gerados. O fluxo abre a galeria por **Mídia**, renomeia, cancela a exclusão, filtra, recorta e exporta. O arquivo de destino é comparado ao original com `cmp`. O cenário `recovery` usa segmentos descartáveis para verificar recuperação após interrupção. Esses ensaios não acessam jogos pessoais.

O cenário `shopFilters` alterna a prioridade da biblioteca, cancela e confirma uma mudança de posição, verifica a ordem dos métodos de instalação e combina filtros de conta e de nome. Em seguida, usa a lista de desejos para consultar e remover jogos. A conta e a fonte ficam no diretório temporário. `store` usa um arquivo ZIP inofensivo no servidor local para confirmar os detalhes da transferência, pausa, retomada e extração.

Os cenários opcionais `queueGallery` e `queueGame` usam quatro títulos de teste e arquivos artificiais servidos por HTTP na interface local isolada. Eles testam priorização, limites, filtros por origem e retorno ao jogo com a transferência ativa. O conteúdo não é executável. Os testes não acessam contas pessoais. São verificações virtuais.

O cenário `socialGallery` cria seis contatos desconectados e conversas na base temporária. Ele verifica a lista, a preferência de prévias, a navegação até o contato, a volta ao chat e o histórico local de foco. `listening` usa áudio de teste e sete JPGs locais com os nomes `midnight`, `currents`, `depression`, `discovery`, `fantasy`, `youth` e `dawn`. Esses arquivos não são distribuídos. Os identificadores de exemplo abaixo pressupõem que o cache já contém essas artes.

```bash
python3 tests/gaming-suite.py "$BUNDLE" "$SOURCE" "$QA/telas" navigation settingsGame listening socialGallery shopFilters queueGallery queueGame \
  --fixture "$TOOLS/bin/gaming-virtual" --albums "$ALBUNS" --game-cache "$ART" --examples 383870 1551360 1977170 638230 753640 384190 1382070 683320 \
  --mode 1600x900 --screenshots --lang pt_BR --motion

python3 tests/quickgaming-design/compare.py "$MODELOS" "$QA/comparacao" "$QA/telas" \
  --require quickHome library gameOptions
```

O diretório de cenários precisa de `results.json` e dos PNGs de passos aprovados. Cada par mostra o modelo à esquerda e a captura nativa à direita. Quando há várias capturas para o mesmo modelo, o comparador prioriza as que têm as dimensões da referência. Em caso de empate usa a última encontrada. Confira a origem e o cenário no relatório antes de comparar versões. Verifique o painel de diferenças, os recortes, as áreas de foco e a navegação real. O relatório separa topo, conteúdo e rodapé. Horário, foto de perfil, glifos e dados dos clientes variam conforme a sessão. Um resultado estatístico isolado não comprova a aprovação do design. Para transições, confira também as gravações em velocidade normal e com movimento reduzido.

### Cartões dos jogos em execução

O caso `cards` cria duas janelas locais e pede a abertura de um terceiro título sem iniciá-lo. Verifica que a mesma instância visual acompanha o jogo na ida, na volta e na nova seleção, inclusive com movimento reduzido. Para comparar os vídeos, use as três artes do exemplo na ordem indicada e o mesmo tamanho da referência. Esta medição depende de FFmpeg, Pillow e das imagens locais.

```bash
python3 tests/gaming-suite.py "$BUNDLE" "$SOURCE" "$QA/transicoes" cards \
  --mode 1280x720 --motion --lang pt_BR --record --game-cache "$ART" \
  --examples 1977170 1551360 383870 638230 753640 384190 1382070 683320 \
  --shots-for cardAsk cardBrowse cardOther cardBack cardAgain
python3 tests/quickgaming-design/measure-cards.py "$MODELOS/cartoes-420ms.mp4" \
  "$QA/transicoes" "$QA/movimento.json"
```

A análise acompanha uma região vermelha da segunda capa a 30 amostras por segundo. Mede a travessia entre regiões estáveis e descarta a variação mínima nas duas pontas. Mudar os jogos, a ordem, a arte ou a resolução invalida essa comparação. Revise também a gravação original para conferir foco, texto, tempo e interrupções.

## Shell completa e isolamento

`tests/gaming-shell.sh` usa Bubblewrap, sem a pasta pessoal, sockets da sessão, barramento de sistema real ou acesso externo. Verifica duas entradas e saídas, suspensão e restauração da mesa, leituras de CPU e memória, fila da Ilha, notificações silenciosas e um processo iniciador que termina antes de a janela aparecer.

```bash
bash tests/gaming-shell.sh "$BUNDLE" "$SOURCE" "$QA/shell"
```

A etapa seguinte requer o Hyprland e o plugin compilados juntos para a revisão sob teste. Defina `HYPR` com a saída `hyprland` e `GLASS` com a saída `glass-plugin`. Use apenas o compositor privado criado por esses scripts. Se o backend Wayland de teste precisar de uma versão compatível de Aquamarine, indique o diretório da biblioteca em `QI_TEST_AQ` para o transporte aninhado.

```bash
QI_MULTI=1 QI_GLASS="$GLASS/lib/hyprglass.so" \
  bash tests/gaming-isolation.sh "$HYPR" "$BUNDLE" "$QA/isolamento"
QI_GLASS="$GLASS/lib/hyprglass.so" \
  bash tests/gaming-shell.sh "$BUNDLE" "$SOURCE" "$QA/shell-protegida" "$HYPR"
```

O primeiro teste compara pixels, janelas admitidas, foco, monitor secundário, classes compartilhadas, identidade do processo e restauração das opções anteriores. O segundo testa a shell completa nesse compositor. O modo de teste em Sway isolado, por si só, comprova apenas a parte da shell.

## Medições

```bash
python3 tests/gaming-performance.py "$MANAGER/bin/quickintosh-controllers" \
  "$TOOLS/bin/gaming-virtual" --seconds 30 --cycles 100 --soak 1200
```

`MANAGER` é a saída `controllers`. Acompanhe CPU de um núcleo, memória privada e proporcional em KiB e descritores no começo e no fim. Exija quatro identidades e quatro jogadores distintos a cada reconexão. A saída `soak sample` é intermediária. Use o resultado `soak` e o código de saída do processo para considerar a duração completa.

No grupo `performance`, compare as mesmas superfícies após 20 s de estabilização e 45 s de medição. A referência `baseline` omite o coordenador e a navegação, `current` os habilita e `connected` acrescenta um controle virtual. As amostras incluem o processo de controle quando presente. Essa comparação cobre um subconjunto da shell. A frequência de trocas voluntárias de contexto é registrada separadamente dos despertares fornecidos pelo kernel.

O caso `frames` mede da injeção no dispositivo SDL até a seleção e o sinal `frameSwapped` do Qt. Registre o renderizador e as condições da máquina. A meta de dois quadros a 60 Hz equivale a 33,33 ms no percentil 95. A leitura não inclui a latência física do controle nem o tempo de apresentação no painel.

## Limites

O uso de um jogo de teste comprova identidade, foco e retorno. Não fornece histórico de partidas ou progresso. A atividade usa tempo observado e arquivos vinculados pelo usuário. Testes com duas máquinas, Steam Input, controles físicos, gráficos reais sob carga, retomada de suspensão e integração com launchers de contas reais exigem registros próprios. Consulte a [matriz de requisitos](STATUS.md) antes de considerar uma versão aprovada.
