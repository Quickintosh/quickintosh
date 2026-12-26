# Verificação de compatibilidade da shell

## Relógios

A referência desta etapa é o pacote Arch da revisão `296e68c79baa38f8f1554c9c0274836069c2da39`. O pacote original ficou preservado na Nix store antes das mudanças. A nova implementação compartilha o cálculo de prazos entre Foco e Temporizador e o acionamento dos sons com Alarmes. O Cronômetro acumula intervalos de execução. Os arquivos de interface e o Liquid Glass nativo permaneceram intactos.

O teste visual usa os widgets reais de tamanho médio em um compositor privado. São 40 capturas em estados estáveis e 56 durante as animações, nos temas claro e escuro e nas escalas 100%, 125%, 150% e 200%. O anel de Foco dura 500 ms e o de Temporizador dura 1.000 ms. A união dos instantes 0%, 25%, 50%, 75% e 100% das duas animações dá sete quadros por combinação de tema e escala. O teste confere os valores interpolados antes de gravar os pixels, inclusive a curva cúbica de Foco.

Capturas iniciais baseadas no tempo de espera do sistema apresentaram diferenças em 7 de 40 imagens aos 900 ms e em 2 de 40 aos 1.450 ms. Esses ensaios foram guardados em separado. Para reproduzir os mesmos instantes, o teste final avança o relógio do Qt em um processo privado com OpenGL e o laço de renderização básico. O plugin é exclusivo dos testes. Nenhum arquivo da shell é modificado para a captura.

### Reprodução

Use a mesma versão de Qt do Quickshell, com os módulos de importação do pacote, Pillow, Sway e um diretório novo de trabalho. Defina `BASE` e `NEW` com os caminhos dos dois pacotes Arch, `QUICKINTOSH_TEST_QS` e `QUICKINTOSH_TEST_SWAY` com os respectivos executáveis. Para o teste em GPU, defina `QUICKINTOSH_TEST_DRM` com o nó de renderização privado. O teste também admite OpenGL por software. Compare os dois pacotes no mesmo ambiente.

```sh
set -eu
work=$(mktemp -d)
sh tools/visual/build_review_time.sh "$work/ReviewClock"
python3 tools/visual/review_clocks.py --plugins "$work" --source "$BASE/shell" --output "$work/base"
chmod -R a-w "$work/base"
python3 tools/visual/review_clocks.py --plugins "$work" --source "$NEW/shell" --output "$work/new" --reference "$work/base"
QUICKINTOSH_TEST_SOURCE="$NEW/shell" python3 tests/test_clock_services.py
QI_REFERENCE_BUNDLE="$BASE" QI_CANDIDATE_BUNDLE="$NEW" python3 tests/test_bundle_upgrade.py
```

A ferramenta verifica o manifesto SHA-256 da referência, recusa diretórios de saída existentes e registra as diferenças em `results.json` sem máscaras ou redimensionamento. A comparação local usou uma Radeon RX 580, Mesa 26.2.1 e Qt 6.11.2. O hash SHA-256 do manifesto de referência foi `fe76e9a58642f2a10378c578d2bcb5c851336f9d43e5e030de70d82e78c4c2d5`. Outros drivers, fontes ou versões do Qt podem gerar imagens diferentes.

As 96 comparações do pacote com os novos serviços foram idênticas pixel a pixel. Em três execuções de quatro segundos por versão com os três relógios ativos, as duas versões registraram 16 atualizações do Temporizador, 15 do Foco e 121 do Cronômetro por execução. Durante uma janela de três segundos, as medianas do tempo de CPU do processo foram 20 ms e 10 ms, respectivamente, com resolução de 10 ms. As medianas de memória residente foram 69.236 e 69.312 KiB. A amostra é curta demais para concluir que houve ganho de desempenho ou para avaliar o custo da sessão completa.

Os testes de serviço usam saída de som simulada e preferências temporárias. A ativação limpa, a atualização e a desinstalação são feitas em diretórios pessoais descartáveis. A comparação cobre os três widgets e as duas animações descritas. A ilha, a tela de bloqueio, a reprodução de áudio real, o login e uma sessão completa em outra máquina exigem validação própria.

## Procedência

Ainda há componentes herdados na shell, por exemplo os glifos e os efeitos da tela de bloqueio, os menus e partes do painel da ilha. Os [avisos de distribuição](../THIRD_PARTY.md) continuam aplicáveis. A igualdade de pixels mede a compatibilidade visual. A análise da origem do código é feita separadamente.

## Shaders

A referência anterior à limpeza é `9ccfa524`. O pacote passou de 54 para 44 binários QSB. Todos os 44 presentes na nova compilação são idênticos byte a byte aos correspondentes anteriores, incluindo `splitglass.frag.qsb`, agora compilado do fonte. A verificação de variantes OpenGL ES passou.

A primeira comparação da tela inteira capturou de seis a oito pixels de diferença fora da área do vidro, na notificação temporária do Hyprland privado. Após dispensar a notificação em ambas as execuções, os três quadros de 1920 × 1080 foram idênticos, incluindo o quadro após recarregar a configuração. O teste valida os erros de configuração antes da captura.

Na primeira comparação dos widgets, dois quadros a 150% variaram em um nível de cor no rótulo do botão. Com a semente de hash do Qt fixada em zero somente no teste, a nova comparação passou em 96 de 96 quadros. O manifesto dessa referência tem SHA-256 `affbfb3fac05666721be46ce6d8062580b40aedb3cd3f3629521b671ec19e863`. As capturas anteriores continuam separadas.

## Tarefas e menus

A referência é `71e750ac`. O teste `tests/test_menu_services.py` usa um instalador simulado, uma lista de tarefas nova e outra com dados antigos. Ele exercita os quatro eventos de troca de área de trabalho, os pedidos de confirmação de energia, a seleção de uma página do instalador e o histórico XBEL com caracteres especiais. Nenhuma ação de energia é executada.

Para repetir a comparação do widget de tarefas e da lista na ilha, use `--scene TaskReview` nas duas chamadas de `review_clocks.py`, com novos diretórios de saída. O teste captura 13 instantes por combinação de tema e escala. Eles incluem os quartos das animações de opacidade, altura e rotação do editor, que duram 220, 280 e 320 ms. As duas execuções locais coincidiram com a referência nos 104 quadros. O manifesto tem SHA-256 `37af0e8fc48ffd83d6080307e90dce7dfa4e184295986616b80ca1e18fa0475f`.

## Inventário de fontes

Use `python3 tools/reviews/source_inventory.py ARVORE.json --revision HEAD` com a resposta recursiva completa da API Git Trees da revisão de origem. O relatório compara os identificadores de conteúdo do Git em toda a pasta `shell`, incluindo `shell/src` e `shell/shaders`, para QML, JavaScript, GLSL, Lua, shell, Python, C e C++. Ele detecta cópias idênticas mesmo quando o caminho mudou. Arquivos adaptados, binários e recursos gráficos precisam de revisão separada.

| Revisão externa | Em `296e68c7` | Após as mudanças nos serviços e shaders |
| --- | ---: | ---: |
| `6e8f51b87f66ad33b295694a042e50410bc06263` | 64 | 51 |
| `a4144b3db29f9c075545524efc268e6f66e77ba5` | 3 | 3 |

As três correspondências da segunda linha também aparecem na primeira. São o auxiliar de vídeo da tela bloqueada e os shaders de transição de capa e de degradê. Compilar a partir dos fontes mantém a procedência desses componentes.

## Degradê vertical da tela bloqueada

A partir de `b3a6dcac`, a variante vertical usa a máscara de texto da Rosa. O fonte horizontal original tem SHA-256 `672081544d92c232043e26e70ad16b4f3542ae6d76367a51d58b7c5262787cb9`, idêntico ao arquivo `config/quickshell/f/design/shaders/edgefade.frag` da revisão `19445006164bd7b1aae3b775f52deade131b3f20` de Rosa fixada no projeto. A versão horizontal recompilada manteve o binário original.

O teste `--scene EdgeReview` usa texto de teste e uma faixa de cor sólida para conferir a opacidade, sem ativar a tela de bloqueio. As 40 imagens da rolagem coincidiram com a referência, cujo manifesto tem SHA-256 `509f6c0fc69af670ff0ab792de3c0a467ccf1db9bd56a867802dacc5bb11a90d`. O inventário passou a 50 e 2 correspondências, respectivamente.

Em um barramento privado, os 16 comandos de reprodução e pausa com o serviço MPRIS simulado funcionaram em cada versão. A latência mediana foi de 128 ms antes e 139 ms depois. O máximo passou de 174 ms a 152 ms, abaixo do limite de 600 ms do teste. Essas medições incluem a comunicação do teste com o processo e não isolam o custo da GPU.

## Estágio de vértices do vidro

Na revisão `bd641b45`, cinco fontes de vértices eram idênticos e outro invertia o eixo vertical da textura. O [estágio de vértices compartilhado](../shell/shaders/grxframe.vert) do Quickintosh agora compila as variantes necessárias. A opção `GLASS_UV=1` preserva as coordenadas e `GLASS_UV=2` inverte o eixo vertical. O [manifesto](../shell/shaders.json) conserva os nomes dos binários usados pelos componentes QML. Os avisos originais continuam a documentar a origem dos materiais.

Use `python3 tools/visual/compare_shaders.py "$BASE/shell" "$NEW/shell"` para conferir todos os arquivos QSB de duas compilações. O comando falha se faltar um arquivo, se aparecer um arquivo extra ou se qualquer conteúdo mudar. Para verificar o próprio comparador, a comparação entre a revisão anterior ao novo degradê de texto e `bd641b45` detectou exatamente a troca de `fade.frag.qsb`.

A comparação com `bd641b45` confirmou que todos os 44 arquivos QSB permaneceram idênticos. O pacote passou em 71 testes de serviços, interface e distribuição e em 49 verificações no ambiente gráfico privado, com cobertura parcialmente comum. As comparações exatas passaram em 96 imagens de relógios, 104 de tarefas, 40 de degradê e três do vidro nativo. A ativação em diretório pessoal vazio e a atualização desde `296e68c7` preservaram as preferências de teste. O inventário de fontes passou a 44 e 2 correspondências. A consolidação de estágios de vértices elimina arquivos duplicados e mantém os créditos dos materiais que ainda são distribuídos.

## Troca de páginas e fechamento dos painéis

A referência da revisão `e33a04e3` tem manifesto SHA-256 `411d75033cdf8d33b5605fd7c9e1627d2948930132912e39c5b74c8e74c54edb`. A cena `--scene PageReview` usa o componente de navegação da ilha com as páginas reais de Foco e Temporizador. Cada sentido da troca é capturado em dez instantes, incluindo os quartos da saída de 120 ms, da entrada de 240 ms e da transição completa. O painel de teste usa fundos fixos, sem dados da sessão do usuário.

O teste `tests/test_panel_lifetime.py` interrompe a troca de página, solicita uma terceira página, reabre o painel durante a saída e alterna para movimento reduzido. O teste `tests/test_dock_glass_exit.py` também verifica se a captura do Dock continua ativa até o fim do movimento. Use `QUICKINTOSH_TEST_SOURCE` com o diretório da shell montada e `QUICKINTOSH_TEST_QS` com seu executável Quickshell.

O pacote manteve os 160 quadros idênticos pixel a pixel, com as mesmas posições e opacidades registradas pelo Qt. Todos os 44 shaders permaneceram idênticos. A instalação limpa e a atualização isolada passaram. O teste de reversão da ilha usava o antigo marcador `waves` e um caminho desatualizado para `demoWide`. Com a leitura limitada ao bloco de rastro e os dados de teste atualizados, ele passou tanto na referência quanto no pacote novo.

## Menus de teclado dos aplicativos

A cena `MenuReview` usa a referência de `45c42c44` com manifesto SHA-256 `fca13969f90c235bb92465945f1a2c85682f8aa397d9aea273650e00ad6ece7c`. Nos dois temas e nas quatro escalas, os 136 quadros do primeiro menu de cada categoria e da abertura do menu do navegador coincidiram pixel a pixel. A captura visual cobre o inglês. O teste `review_application_menus.py` comparou os 13 catálogos em inglês, português brasileiro e espanhol, incluindo o VS Code como controle. Os 39 resultados coincidiram com a referência de SHA-256 `e83ff499f762e423fe6bfce72fa8373e51f18861cbd203ca9c54fa51721bf503`.

O pacote passou em 76 testes, na instalação limpa e na atualização isolada. Os 44 shaders permaneceram idênticos. Em uma rodada de 13 mil consultas por idioma, a referência levou 27, 22 e 35 ms e o pacote novo levou 23, 39 e 44 ms, respectivamente. A variação exige novas medições antes de concluir sobre desempenho. A centralização de 12 perfis conserva os dados de compatibilidade e as atribuições.

Em seis rodadas alternando a ordem das duas versões, as medianas das 13 mil consultas foram de 26, 24 e 35,5 ms na referência e 23,5, 33,5 e 28,5 ms no novo catálogo. O resultado em português ainda precisa de investigação. A comparação de conteúdo passou nas doze execuções.

Com afinidade fixa em um núcleo e 130 mil consultas, quatro rodadas por versão deram medianas de 220, 189 e 186 ms na referência e 215,5, 197 e 178 ms no novo catálogo. A diferença em português caiu para cerca de 0,06 µs por consulta. Esse ensaio mede a consulta em memória, sem a renderização do menu.

## Transição de capas e histórico de bateria

A cena `CoverReview` exercita o shader empacotado com gradientes sintéticos, sem acessar um reprodutor ou bloquear a sessão. A referência de `7626484a` tem manifesto SHA-256 `edcd127d226657ccfedb1c5a7e852c777c2c579476c1f1a18923bdd0a65015a1`. A cena contém uma capa de 384 px e duas de 58 px com três sementes fixas. Duas usam a curva cúbica de 1.100 ms e uma usa progresso linear. O teste verifica as cores das duas capas, a presença de ambas no meio da transição e o recorte dos cantos. Nos dois temas e nas quatro escalas, os 40 quadros coincidiram pixel a pixel.

O shader processa as linhas da célula em paralelo e, nos extremos, usa uma única textura sem calcular o ruído. O campo de interpolação mantém os parâmetros visuais da adaptação de Rickky. A comparação cobre o OpenGL do ambiente de teste e não mede o tempo de GPU em outros drivers.

O teste `tests/test_battery_collector.py` simula UPower e Hyprland. Verifica a retenção de dez dias, a migração de linhas sem estado de tela, monitores ligados e desligados e a ausência de bateria ou porcentagem. Com 1.441 amostras sintéticas e 20 execuções alternadas por versão, a mediana da coleta caiu de 34,03 para 22,97 ms. O tempo inclui os processos simulados. A interface dos gráficos e o formato CSV permanecem iguais.

A instalação limpa, a atualização desde `7626484a` e a restauração em diretórios temporários passaram. Dos 44 shaders compilados, só o de transição das capas mudou. A verificação final comparou 23.688.000 pixels sem diferenças.

## Animações de fundo do player

A referência do auxiliar vem do pacote de `5b511926`. Os cinco testes iniciais de `tests/test_canvas_art.py` foram executados primeiro nessa versão. O novo auxiliar também passou nos casos de falha ao publicar um arquivo e de remoção de dados sensíveis dos diagnósticos. A simulação usa respostas em memória, diretórios temporários, identificadores fictícios e um substituto de `playerctl`. Nenhuma conta ou mídia externa foi usada. A disponibilidade do serviço real e a decodificação de vídeos do serviço permanecem sem validação.

O teste de cache com arquivo sintético incluiu a abertura de um novo processo Python em cada consulta. Em 20 execuções alternadas por versão, a mediana caiu de 94,11 para 40,69 ms. O pacote passou na instalação limpa, na atualização e na restauração isoladas. A única diferença entre as árvores montadas da shell foi `assets/lockscreen/spotify-canvas.py`. Os 44 shaders permaneceram idênticos e a cena `CoverReview` repetiu os 40 quadros sem diferenças.

O teste `test_control_media_events_ui.py` usou um serviço MPRIS privado nas quatro escalas. Os 16 estados coincidiram após excluir o tempo de resposta da comparação. A latência máxima foi de 161 ms na referência e 163 ms na revisão, dentro do limite de 600 ms. O teste verifica o player, a capa alternativa e os controles. Ele não aciona o serviço externo de animações.

As oito capturas assíncronas feitas após cliques variaram tanto ao repetir a própria referência (96,65 a 99,92% de pixels iguais) quanto na revisão (94,53 a 99,81%). Elas ficam fora da contagem de quadros idênticos. A variação precisa ser investigada com o tempo de animação controlado.

A busca por blocos de três linhas normalizadas em 105 fontes de MacShell e MacLock encontrou 38 arquivos com pelo menos três blocos em comum, incluindo declarações genéricas de shaders. A tela de bloqueio e os componentes do player têm correspondências extensas. Os avisos de autoria foram mantidos.

## Rolagem e substituição de texto no player

A referência de `abcf7713` para `TitleReview` tem manifesto SHA-256 `4b45384b27b1d87fd210d635fb23ef81f841910dd99b9ee60a3f287e2c81c684`. A cena combina texto curto, rolagem após 2.400 ms, troca com corte à direita, alinhamento, relógio com renderização de curvas e mudança instantânea sem desfoque. Uma segunda troca interrompe a anterior. A nova versão mede a própria legenda visível e usa duas curvas de animação para coordenar as camadas de texto.

As 120 imagens do pacote, com 15 instantes por tema e escala, reproduziram os 71.064.000 pixels da referência. Também coincidiram os registros de largura, posição e desfoque. A instalação limpa, a atualização e a restauração em diretórios temporários passaram. Os 44 shaders permaneceram idênticos.

Com `QI_SETTLE_MEDIA=1`, o teste `test_control_media_events_ui.py` mede o clique, aguarda 1,3 s e captura a coluna de texto do player e o desktop privado. Os 16 estados MPRIS coincidiram. A latência mediana passou de 137 para 138 ms e o máximo de 186 para 160 ms. Na primeira comparação, 11 das 16 imagens da coluna foram idênticas. Nas outras cinco variaram um ou dois pixels por imagem, com diferença máxima de dois níveis por canal. As 16 capturas de desktop inteiro apresentaram diferenças, inclusive entre pacotes com o mesmo QML. Elas não entram no total de imagens idênticas da cena controlada.

Na repetição com `QT_HASH_SEED=0` e `QSG_RENDER_LOOP=basic`, os 16 pares de imagens da coluna coincidiram pixel a pixel, tanto entre versões quanto em duas execuções da referência. Os desktops completos ainda diferiram nas duas comparações. O resultado de igualdade se limita aos componentes de texto. A busca de blocos semelhantes em 105 fontes do MacShell deixou de apontar os dois componentes revisados e ainda aponta 36 arquivos que precisam de avaliação.

## Iluminação do campo de senha

A cena isolada `GlowReview` usa a referência de `1f50dd9e` com manifesto SHA-256 `af10078848c6f880a3deb6cafcf7f754b6c58842c99658f06ef2f873e52d41e2`. Ela testa quatro cápsulas de larguras 189, 210, 236 e 295 px, com o ponteiro no centro, nas pontas ou perto da borda. Cada entrada, pressão e saída é observada em 0, 80, 160, 240 e 320 ms. O teste verifica o valor da intensidade durante a curva e o retorno à imagem inicial. A cena não instancia autenticação nem bloqueia a sessão.

O efeito calcula a distância até o segmento central da cápsula, dispensa o cálculo de iluminação fora do campo e usa uma única intensidade para os canais branco e alfa. O componente atende ao único uso na shell, com brilho branco e raio de metade da altura. A referência ao contorno foi retirada da lista de adaptações. A atribuição de Rickky permanece para os demais componentes, incluindo a transição das capas.

A instalação limpa, a atualização e a restauração em diretórios temporários passaram, assim como 64 testes no ambiente isolado. Apenas `ui/lockscreen/mac/contourglow.frag.qsb` mudou entre os 44 shaders. A verificação dos fontes do MacShell encontrou 34 arquivos com pelo menos três blocos normalizados em comum. Esse inventário também inclui declarações padrão de shaders.

Na comparação final do pacote em OpenGL, coincidiram os 71.064.000 pixels dos 120 quadros nos temas claro e escuro e nas escalas de 100, 125, 150 e 200%. Não foi medido o tempo de GPU em outros drivers.

## Identificação de aplicativos e menus do editor

Para verificar a classificação, execute `tools/visual/review_menu_routing.py` com a shell montada de `90aa90c2` e um caminho de saída novo. Execute novamente com o pacote candidato e passe o arquivo anterior em `--reference`. A lista de entradas é derivada da referência para detectar uma eventual remoção de aplicativos. O arquivo de referência tem SHA-256 `2379527c8395c3f8e62963248d96af8637856eab9445cae66e806d7390747ce6`. O teste inclui variações de caixa, nomes com pontos, canais de atualização, nomes desconhecidos e as 16 combinações dos quatro modificadores. O comando `node tests/test_application_menus.cjs` também testa o índice e os atalhos em sequência sem precisar da referência.

O índice separa nomes completos de prefixos. O perfil do VS Code usa o catálogo compartilhado, agora com suporte a submenus e sequências de teclas. A lista de identificadores e os dados dos menus continuam derivados dos perfis anteriores. A mudança de implementação preserva as atribuições.

A referência de `MenuReview` tem manifesto SHA-256 `fca13969f90c235bb92465945f1a2c85682f8aa397d9aea273650e00ad6ece7c`. A cena adicional `EditorReview` abre os oito grupos do editor e mostra os itens de Preferências no mesmo painel. Seu manifesto de referência tem SHA-256 `c6a5e2c4d40f308e86518ecf2bc969836bade36b7faf55b8c68147ab9657b527`. A tentativa inicial de consolidar a medição e a exibição de atalhos alterou pixels em 125 e 150%. O componente de exibição original foi restaurado.

O pacote corrigido reproduziu as 1.846 classificações, as combinações de modificadores e os 39 catálogos de ações em inglês, português brasileiro e espanhol. Com afinidade de CPU fixa e quatro rodadas alternadas por versão, a mediana para classificar o conjunto inteiro passou de 1.043 para 95,5 ms. O teste inclui a primeira consulta no processo. O tempo de abertura de janelas não faz parte dessa medição. Os 64 testes no ambiente isolado, a instalação limpa, a atualização e a restauração passaram. Os 44 shaders permaneceram idênticos.

As duas cenas corrigidas reproduziram os 136 quadros dos menus gerais e os 104 quadros do editor, sem diferenças de pixels nas quatro escalas e nos dois temas.

## Papel de parede e prévia de vídeos

A cena `BackdropReview` usa imagens de cores sólidas e um vídeo MPEG-4 sintético sem áudio. A referência de `dd75815e` tem manifesto SHA-256 `f7b3538f706a4a4840f5adbdec08444ad59305cf9a69b45d10215975467b32d0`. A cena usa 400 ms para dividir a animação em quatro intervalos iguais. A duração padrão da shell continua em 350 ms. A comparação inclui ida, volta e substituição da imagem no meio da transição. O fundo preto e a imagem da camada de entrada recebem a mesma opacidade.

Os 120 quadros do pacote coincidiram nos dois temas e nas quatro escalas. Os 44 shaders permaneceram idênticos. A instalação limpa, a atualização e a restauração passaram em diretórios isolados. A prévia foi verificada com um vídeo local de cor constante. O ambiente recorreu à decodificação por software para esse perfil MPEG-4. A comparação não mede a latência de outros codecs nem garante o mesmo instante de pausa em um vídeo com movimento.

A suíte passou em 67 testes. Em `tests/test_preview_lifecycle.py`, um carregador reutilizado seleciona dois arquivos de durações diferentes, incluindo espaços e os caracteres `#`, `%` e `?`. O teste confirma a duração de cada arquivo, a pausa antes do final e a ausência de saída de áudio. O teste de imagem simula uma resposta tardia, cancela uma troca durante a animação e verifica a liberação da camada anterior.

## Páginas de manutenção do instalador

A referência de `8192bdc4` para `InstallerReview` tem manifesto SHA-256 `150ece77b6b6f26e3fbe9a734a6c4e5c03813e97e8e8a800c8b2feb1a3e47c69`. A cena substitui o serviço de instalação por um objeto local que registra as ações. Ela verifica os destinos de projeto, backups e diário, além do bloqueio das ações durante uma execução. Nenhum botão inicia processos reais.

As 104 capturas do pacote coincidiram pixel a pixel nos temas claro e escuro, a 100%, 125%, 150% e 200%. A amostra inclui Sobre, diagnóstico vazio, atualização com instalação detectada e cinco pontos de cada barra de progresso em ciclos de 1.100 ms. O diário contém 45 linhas com cinco estilos e quebra de texto.

Passaram 179 testes isolados e a verificação de instalação limpa, atualização e restauração do pacote. Os 44 shaders permaneceram idênticos. Essa comparação cobre o fluxo simulado das páginas e não mede o tempo de uma atualização real do sistema.

## Expressões do Spotlight

O analisador por precedência substitui as funções separadas por nível de operação. A interface continua usando o valor numérico e a mesma formatação local. O teste `node tests/test_spotlight_expressions.cjs` verifica 4.833 entradas, valores, textos de exibição e erros contra o SHA-256 de referência de `8192bdc4`. A referência também foi reproduzida com o pacote de `f47bd6c7`. O resumo usa a serialização JSON do Node, que converte valores infinitos em null. A verificação em Quickshell confere o texto exibido para infinito, entre outros casos.

Outras 20 mil combinações de tokens, incluindo entradas incompletas, produziram as mesmas respostas no Node. Em nove rodadas medidas, alternando os pacotes com afinidade de CPU fixa após um aquecimento, a mediana das 4.833 consultas foi de 33,61 ms antes e 30,38 ms depois. A variação entre rodadas foi alta. Essa medição cobre o cálculo no Node, sem medir a abertura do Spotlight.

Passaram o teste de consultas do Spotlight, 180 testes isolados, a instalação limpa, a atualização e a restauração. Os 44 shaders permaneceram idênticos. Nenhum componente visual foi alterado nesta etapa.

## Histórico do assistente

A cena `ChatReview` abre uma conversa local de duas mensagens no painel real, com uma superfície de captura temporária. A referência de `b994707d` tem manifesto SHA-256 `6c67345e897ae5a48ff1320cbba47eb0d5abdf30eb58d56eb0c0ec3adbb94bcb`. Os 40 quadros do pacote coincidiram pixel a pixel em 0%, 25%, 50%, 75% e 100% da abertura de 300 ms, nos dois temas e nas quatro escalas.

Os 18 cenários de `tests/test_ai_conversation_ui.py` rodaram em três grupos isolados com provedores locais simulados. As requisições, mensagens, estados dos controles e arquivos normalizados reproduziram `tests/fixtures/ai-conversation.json` nas duas versões (SHA-256 `ac806722146e4719a8c41e392984562c7c4b232d0ba4ca59c778ffae5d326ced`). Os registros de cancelamento ainda contêm avisos do provedor ao receber dados após o fechamento da janela, também presentes na referência.

O teste de armazenamento cobre leitura de histórico anterior, 20 atualizações seguidas, reinício, título, espaços e apóstrofo no caminho, Unicode, mensagem de 150 mil caracteres e exclusão. A pasta legada permanece para leitura e gravação. Em seis rodadas alternadas por versão, o tempo mediano entre salvar e recuperar uma mensagem de 7.500 caracteres foi de 28,5 ms antes e 2 ms depois. A medição usa uma pasta temporária em memória e repete a leitura quando o arquivo ainda não está disponível. Não mede persistência em disco físico.

Passaram 181 testes isolados, a instalação limpa, a atualização e a restauração. Os 44 shaders permaneceram idênticos.

Nas capturas adicionais do desktop, os caminhos aleatórios dos arquivos de teste apareciam no texto. Repetindo com caminhos iguais e 650 ms extras para estabilizar a edição, 10 das 16 imagens estáticas foram idênticas. As seis restantes variaram na faixa de dois pixels em y=34–35, acima do painel. Duas delas também variaram em uma coluna de 1 × 18 pixels no campo de entrada após reabrir a janela. As quatro imagens durante o recebimento de texto variaram no indicador animado de 18 × 18 pixels e, em alguns casos, na faixa superior. Essas capturas não usam o relógio controlado da cena de abertura.

## Painel do notch

A cena `DashboardReview` usa dados locais para os indicadores, tarefas, eventos e ciclos de foco. Ela fixa a data em 31 de janeiro de 2026 para incluir a passagem de mês e usa o tema de ícones do pacote em um diretório temporário. A referência de `5e586637` tem manifesto SHA-256 `aa2651067264da527646ddeb402deed3ccaf9a328a5112906dba762a21723bb3`.

As 128 capturas do pacote final coincidiram pixel a pixel nas quatro escalas e nos dois temas. A cena cobre os cinco pontos das transições de 300 ms nas abas e indicadores, modo de jogo com movimento reduzido, estados vazio e preenchido, tarefas compactas e expandidas e a pausa do temporizador. Também verifica os comandos do temporizador e simula cliques nas abas, calendário, tarefas, botão desativado e fechamento do indicador de jogo.

Uma versão intermediária usou as dimensões intrínsecas dos arquivos e aumentou alguns ícones. O componente final usa o carregador compartilhado com tamanho explícito. Uma execução com os fontes sobrepostos ao pacote apresentou diferenças de um nível de cor no tema claro a 150%. A repetição nessa escala e a comparação integral do pacote final reproduziram a referência sem tolerância nem máscaras.

Em seis rodadas alternadas por versão, a mediana de criação de 50 conjuntos de abas, indicadores, calendário, tarefas compactas e temporizador em Quickshell passou de 1.669,5 para 1.065 ms. O ensaio inclui a criação dos objetos após um aquecimento e exclui o desenho dos quadros. Passaram 181 testes isolados, a instalação limpa, a atualização e a restauração. Os 44 shaders permaneceram idênticos.

## Transparência, desfoque e contorno do Spotlight

A referência de `2548e774` para `GlassReview` tem manifesto SHA-256 `47d7e62e9059bdaf29c8655047ab44527c7c0a8b6e65e15a9635f03cd4afb6cb`. A cena usa um degradê, faixas de contraste e texto para exercitar a transparência por luminância e as passagens horizontal e vertical do desfoque. A barra usa o componente real `SplitGlass` com e sem uma textura local de fundo. As duas direções variam o raio dos cantos, a luz e a suavização das junções.

Uma versão intermediária mudou um nível em um canal de um pixel em nove quadros. Depois de ajustar a ordem das operações no contorno, o pacote reproduziu os 80 quadros sem tolerância em 0%, 25%, 50%, 75% e 100% das duas sequências, nas quatro escalas e nos dois temas. Em quatro rodadas alternadas por versão, a mediana de 40 capturas a 200% após dez quadros de aquecimento passou de 4.572 para 4.568,5 ms. Os tempos incluem a sincronização e a leitura dos pixels da GPU. A diferença é pequena frente à variação entre rodadas.

`tools/visual/check_glass_passes.py` confere os formatos compilados, as entradas, as texturas e o layout dos parâmetros das quatro variantes alteradas contra o pacote anterior. Os outros 40 programas QSB ficaram idênticos byte a byte. O teste de imagem usa OpenGL. Os demais formatos foram verificados no pacote, sem execução em outros drivers. Também passaram os 181 testes isolados e a verificação de instalação limpa, atualização e restauração.

O novo `shell/shaders/capture.frag` calcula os pesos do desfoque a partir da linha 16 do triângulo de Pascal. As variantes de `shell/shaders/spotlight.frag` compartilham um único contorno. Foram mantidos os avisos do OverShifted e do MacTahoeLiquidKDE. A revisão de `b169663a` com o inventário ampliado para toda a pasta `shell` encontrou seis arquivos idênticos à primeira revisão externa da tabela e nenhum à segunda. A ampliação mantém os shaders compartilhados no escopo da auditoria.

## Transições dos controles de reprodução

As cenas de referência de `af914a01` têm manifestos SHA-256 `6576e9739fd6cd408aa9494bd0a8746aa0ac159ecea851940078866303e91612` para `TransportReview` e `4b45384b27b1d87fd210d635fb23ef81f841910dd99b9ee60a3f287e2c81c684` para `TitleReview`. A cena de controles usa os desenhos existentes, sem abrir um reprodutor ou bloquear a sessão. Ela alterna reprodução e pausa com uma inversão no meio da terceira sequência. As amostras são espaçadas em 90 ms, incluindo início e fim da janela de 360 ms.

Os 120 quadros de texto foram idênticos. Na primeira comparação do pacote com os 120 quadros de controles, 104 coincidiram. No tema escuro a 200%, 13 a 17 pixels por quadro variaram um nível de cor. A própria versão anterior reproduziu todos esses quadros da candidata byte a byte em outra execução. A 100%, um pixel em um quadro variou um nível. A repetição lado a lado dos dois pacotes nas escalas de 100% e 200% produziu 60 pares idênticos, sem máscaras ou tolerâncias. A captura original a 200% não é determinística entre execuções.

O teste `test_transport_motion.py` verifica a troca instantânea, seis interrupções sucessivas e a desativação das camadas de efeito em repouso. Em cinco rodadas alternadas, a mediana de 2.000 mudanças de estado sem desenho de quadros passou de 41 para 33 ms. Esse ensaio mede apenas o custo de iniciar e interromper as transições. Passaram 182 testes, a instalação limpa, a atualização e a restauração isoladas. Os 44 programas QSB permaneceram idênticos.

## Busca de emojis no Spotlight

Em `c4dcd7b7`, o manifesto SHA-256 das respostas e capturas de referência é `6b153e616fef52547be9b550e445552c27184fb21c8a1cf8799ca076ee2d0b67`. O índice usa o catálogo Unicode do seletor para 269 dos 372 títulos. Mantém os outros 103 títulos, os termos em francês, a ordem e as variantes de apresentação da lista de Kelian. Esses dados continuam cobertos pela atribuição em `THIRD_PARTY.md`.

No Node, todas as substrings não vazias dos títulos e termos originais, mais a consulta vazia, `zzz`, `💛` e `é`, deram 29.763 consultas distintas. A sequência de respostas de `emojis()`, em JSON com uma linha por consulta e tradução identidade, teve o mesmo SHA-256 antes e depois, `6de931a80f49f7e4d632a13a80943197f8345c89e0e1d7df371a1efc2e80053e`. A execução local passou de 2,62 s para 1,14 s em uma rodada. Essa medição inclui serialização e não mede o tempo de abertura da janela.

No compositor privado, os 51 casos de `test_answers` produziram arquivos idênticos. A primeira busca com o catálogo frio também passou nos dois pacotes. Na captura de `>:cat` a 1920 × 1080, todos os pixels abaixo do campo de busca coincidiram. Comparando o pacote novo com a repetição do anterior, 36 pixels diferiram na coluna do cursor piscante e outros três variaram um nível de cor no campo. A versão anterior também apresentou variação de um nível entre execuções. A captura da tela inteira não foi idêntica. Não houve alteração em QML, arte ou animações nesta etapa.

Passaram os três testes do Spotlight no compositor, os 182 testes da suíte de regressão e as verificações isoladas de instalação, atualização e restauração. Os 44 shaders compilados permaneceram idênticos.

## Carregamento das capas na tela de bloqueio

A referência de `c0bdb06b` para `AlbumReview` tem manifesto SHA-256 `8e10dec32e123a0e80057de08d850d36506f3ab830eac46842aaa97f9e259ff9`. A cena usa o painel completo em uma sessão privada, duas fotografias locais e um reprodutor simulado. Na cópia de teste, as consultas externas ficam desligadas e a semente do shader é fixa. O fundo claro permanece estático e o escuro acompanha a arte. Os instantes 0, 163, 275, 325, 488, 550, 650, 825 e 1.100 ms cobrem os quartos das duas animações com arredondamento para o milissegundo mais próximo.

O novo componente `AlbumTransition` mantém duas superfícies, cancela a troca pendente ao retornar à faixa atual e descarta ambas quando a URL fica vazia. A seleção do monitor primário dispara a carga mesmo se a URL não mudar. O teste `test_album_transition.py` cobre esses casos e a substituição de uma imagem ausente. O shader de transição continua sendo uma adaptação creditada a Rickky.

Os 72 quadros do pacote final coincidiram pixel a pixel nas escalas de 100%, 125%, 150% e 200%. O primeiro pacote omitiu o registro em `qmldir`. O teste agora importa o módulo e reproduziu a falha nesse pacote. Com o registro corrigido, passaram os 183 testes, a instalação limpa, a atualização e a restauração isoladas. Os 44 shaders compilados permaneceram idênticos.

## Posição e comandos do reprodutor na tela de bloqueio

O manifesto de referência de `PlaybackReview` em `e3bb299b` tem SHA-256 `6c3d47f6e00d9135c3c9d2bf5c999fe8743b7d6906f2c77be39d28165097425b`. A cena usa um reprodutor local simulado de 65 minutos e começa em 1 min 12 s. Ela envia cliques à barra e aos três botões do painel. As capturas acompanham o avanço de 480 ms e as duas trocas de símbolo de 360 ms em 0%, 25%, 50%, 75% e 100%. O teste também tenta avançar, trocar de faixa e iniciar a reprodução com as ações desativadas.

O componente `PlaybackTimeline` separa a consulta de posição a cada 500 ms da estimativa entre amostras. A estimativa usa um temporizador de 50 ms apenas durante a reprodução com o texto sincronizado aberto ou em transição. A busca binária preserva o adiantamento de 250 ms e seleciona a última marcação em caso de empate. O teste exige no máximo 13 leituras para localizar uma marcação em 4.096 entradas sintéticas. Verifica também a troca de reprodutor, a ausência de consultas com o painel oculto, a duração desconhecida e a retomada da leitura. Os desenhos dos botões permanecem os existentes.

Os 120 quadros dos controles e os 72 quadros da troca de capas foram idênticos às respectivas referências nos dois fundos e nas quatro escalas. Passaram os 184 testes, a instalação limpa, a atualização e a restauração em ambiente isolado. Os 44 shaders compilados continuaram idênticos.

## Símbolos em uso e botões de mídia

Antes da limpeza, a revisão de `e903b01d` registrou os seguintes manifestos SHA-256 em sessão isolada.

| Cena | Manifesto |
| --- | --- |
| `WidgetSymbolsReview` | `86739e5897ffc997aa296801d38729a9e3dd734ce81ddb1c7204e02b1047bf05` |
| `ClockReview` | `affbfb3fac05666721be46ce6d8062580b40aedb3cd3f3629521b671ec19e863` |
| `MediaButtonsReview` | `d7085da09bcd7bd21ca698868d112ebe4ba9770182bab7c47dffef4ad5d811fd` |

A tela de bloqueio usa somente `prev`, `play`, `pause`, `next` e `note` dos 50 nomes atendidos pelo antigo componente. Foram excluídas as outras 45 opções, além de `moon` do conjunto de dispositivos, `alarm` dos relógios e `waves` do reprodutor. A revisão dos consumidores incluiu as opções selecionadas dinamicamente por tipo de dispositivo e estado de reprodução. Os nove estados do clima têm uso e foram mantidos. A retirada de código sem uso reduz a contagem de arquivos idênticos, mas os desenhos ativos ainda são adaptações e os créditos permanecem.

A cena de símbolos verifica três tamanhos e cinco níveis de opacidade. A cena dos botões testa cinco tamanhos, controles bloqueados, ausência de reprodutor, cliques, pausa, retomada e inversão durante a animação. As amostras incluem os quartos de 340 e 410 ms arredondados para milissegundos inteiros. O teste `test_media_button.py` verifica que o botão oculto desativa ambas as camadas, o botão parado mantém uma e uma troca em andamento usa as duas. O teste inclui movimento reduzido.

Os 40 quadros de símbolos, 96 dos widgets de tempo e 240 dos botões coincidiram pixel a pixel nos fundos claro e escuro a 100%, 125%, 150% e 200%. Passaram os 185 testes, a instalação limpa, a atualização e a restauração isoladas. Os 44 shaders compilados permaneceram idênticos.

## Previsão no widget de clima

A cena `WeatherReview` usa a classificação de condições do pacote e dados locais. O manifesto da referência de `1762d33d` tem SHA-256 `d0d7886727a74afebd8953514864b3480f3ebbc58107a7f51839ca97e7ed5a5b`. A cena cobre os três tamanhos do widget, ausência de dados, noite, temperaturas iguais, localização oculta e previsões em inglês, espanhol e português. A chuva é amostrada em cinco instantes igualmente espaçados, de 8 a 13 no relógio do shader.

Os tamanhos médio e grande compartilham a mesma linha de horas. O tamanho pequeno não cria colunas de horas e somente o grande cria as linhas diárias. `Forecast.js` calcula as proporções a partir dos cinco dias visíveis. O teste `node tests/test_forecast.cjs` cobre o ciclo de 24 horas nos três idiomas, a virada da semana, temperaturas negativas, extremos fora dos cinco dias, dados vazios e intervalo nulo. As imagens PNG de outros painéis têm proporções diferentes. O componente de ícones existente e sua atribuição foram preservados.

Os 80 quadros do pacote coincidiram pixel a pixel nos dois temas a 100%, 125%, 150% e 200%. O teste `test_weather_atmosphere_ui.py` passou nos 78 casos de clima e apresentação e em dois estados sem dados. Verificou nove condições animadas, suspensão dos efeitos e recuperação após falha do shader. Passaram os 185 testes de regressão, a instalação limpa, a atualização e a restauração isoladas. Os 44 shaders compilados permaneceram idênticos.

## Encaixe do painel de mídia

A cena `PlacementReview` em `2a3f31fc` gerou o manifesto SHA-256 `d89880abbecac07068d5de5f4fbe47f6ebaeebd2b05eb612b6f01a145605c130`. O teste simula arrastos além dos limites superior e inferior do painel, solta o ponteiro e verifica o retorno ao ponto de encaixe. Também expande e recolhe a capa. Os quatro movimentos de 650 ms são capturados a 0, 163, 325, 488 e 650 ms. A cena utiliza uma fotografia local e um reprodutor simulado, sem bloquear a sessão.

O componente `MediaPlacement` separa a posição determinada pelo relógio e pela área de login do deslocamento durante o gesto. A capa e o texto usam estados independentes, e o relógio continua recebendo o maior dos dois fatores de expansão. O teste `test_media_placement.py` cobre a resistência nas bordas, o empate entre os dois encaixes, a interrupção do retorno, a alteração do limite inferior durante o movimento e a ocultação em monitor secundário.

Os 160 quadros coincidiram pixel a pixel nos dois temas e nas quatro escalas. Os registros de posição vertical, escala e redução do relógio também coincidiram nas 160 amostras. Passaram os 186 testes, a instalação limpa, a atualização e a restauração isoladas. Os 44 shaders compilados permaneceram idênticos.

O ensaio de integração MPRIS mediu o tempo entre clicar na Central de Controle e observar o novo estado do botão. Em 48 eventos por pacote, a mediana passou de 138,62 para 133,79 ms e o máximo passou de 187,18 para 235,49 ms. Todos ficaram abaixo do limite de 600 ms do teste. Essa medição inclui a comunicação com o processo de teste e não mede o custo de desenho do painel.
