# Validação da apresentação

## Revisão complementar de controles, integrações e bloqueio — 13/12/2026

Após a revisão do usuário, telefone, captura de região e captura de monitor usam seus PNGs existentes em branco nos dois temas. As seis formas de ícones dos previews de Editar Controles usam branco, e os preenchimentos Display/Sound e seus previews usam `#f5f5f7`, igual ao tema escuro. O padrão de cor dos sliders das Settings e os acentos de estado permanecem próprios de cada componente. Dez testes do adaptador/runtime passaram, assim como a compilação Nix da correção. A [revisão visual](renewal-white-controls-review.json) conferiu as oito categorias do editor nos dois temas, sem defeito concreto nas amostras. A revisão local passou em 417 verificações aplicáveis (420 no total, três não aplicáveis à galeria histórica), incluindo os dois vídeos junto às explicações, a nota contida e a imagem integral do bloqueio.

As explicações de Discord e Spotify agora têm suas respectivas gravações visíveis no mesmo bloco; a nota de simulação fica alinhada e contida nessa seção. A imagem de bloqueio foi regravada e publicada inteira em 1920×1080, com perfil fictício Alex e avatar PNG da identidade do projeto. O material anterior e as matrizes originais continuam preservados localmente.

## Renovação na sessão real — 13/12/2026

As capturas atuais usam a sessão gráfica real autorizada, GPU Screen Recorder, resolução nativa 1920×1080, 60 FPS, sem áudio e sem cursor. O cursor por software do compositor foi ocultado durante as gravações, além de `-cursor no`. Tomadas rejeitadas e originais permanecem locais até aprovação.

Os MP4 são H.264 yuv420p, CRF 16 e faststart, com recorte direto e sem interpolação. Os cinco GIFs usam paleta individual e 50 FPS diretamente dos originais. As imagens partem de frames originais estabilizados em PNG e são publicadas em WebP lossless. Os dois cartões sociais usam uma matriz PNG original no layout existente. Metadados, hashes e recortes: [inventário](assets-manifest.json), [proveniência](renewal-media.json) e [cadência](renewal-loop-timing.json).

A navegação local passou em 420 verificações (três testes de setas da galeria antiga não se aplicam ao diálogo restaurado em `71c7fc7d`). Foram exercitados 36 diálogos, dez atividades, tabs e teclado, busca, categorias, comparação de temas, autoplay, movimento reduzido e as larguras 320, 390, 768 e 1440 px nos três idiomas. O tour de preferências inclui o editor nativo da Central de Controle.

A revisão dos takes de tela inteira verifica um único Ajustes, com a versão PNG escura no tema escuro e clara no tema claro. A onda roxa fornecida é principal; a outra onda fornecida acompanha o tema claro. A janela do player flutuante é classificada como utilitário da shell para não gerar outro Ajustes na Dock. Foram corrigidos também o conflito de nome `transform` com a propriedade nativa do Qt e o contexto da atividade expandida de download.

As demonstrações de Discord usam participantes fictícios e exercitam mute/unmute, deafen/undeafen e sair pela ponte local. A fila Playing Next usa faixas fictícias e reordenação pela ponte local. Não foram feitas chamadas externas nem acessadas contas pessoais. O seletor de nuvem mostra provedores, sem autenticar um servidor ou conta. Atividade, notas, arquivos e eventos são dados de apresentação. A VPN mostra o estado desconectado; esta mídia não estabelece uma conexão de rede real.

Testes da identidade da Dock em Node e do catálogo de utilitários em Python passaram. O backend de arquivos passou em 17 testes com o ambiente de dependências do projeto. A compilação Nix da shell passou. A validação de navegação, mídia, idiomas e tamanhos de tela fica nos relatórios [local](renewal-browser-validation.json) e [público](renewal-public-validation.json).

60 FPS descreve a captura e os MP4. Os wallpapers fornecidos têm cadências próprias (60, 30 e 29,97 FPS); não foram interpolados. Revisão de frames e medições de timestamps complementam os metadados e não garantem desempenho em todo hardware. Os relatórios abaixo preservam resultados das versões anteriores e não são medições destas novas capturas.

## Publicação e restauração verificadas — 13/12/2026

A produção pública passou nas mesmas 417 verificações aplicáveis (420 no total, três não aplicáveis à galeria Friday), nos três idiomas e nas quatro larguras, com 33 vídeos decodificados. O navegador encerrou na primeira tentativa de espanhol, que foi refeita integralmente em uma instância nova; o relatório registra a agregação das três rodadas e seus limites de coleta. Os [88 arquivos públicos](renewal-public-assets.json) retornaram HTTP 200 e SHA-256 idêntico ao build validado. GitHub Pages publicou `1881c247fe6a79fc4a491a7de999ec14e83c2fb3` a partir da `main` oficial, sem Cloudflare.

O [teste dos GIFs no GitHub](renewal-github-gifs.json) confirmou 12 ocorrências renderizadas e animadas no README e nas três páginas Markdown. Os cinco GIFs canônicos têm 200 frames a 50 FPS, hashes corretos e HTTP 200. O inventário atual contém 33 MP4, 47 WebP, cinco GIFs e três PNG; 86 mídias foram renovadas e dois arquivos de identidade visual preservados. A auditoria decodificou 14.727 frames de MP4 e 1.000 de GIF; cadência e repetições estão no relatório, sem tratar FPS nominal como garantia universal.

A [restauração](renewal-restoration.json) conferiu preferências, idioma, workspace, tema, cursor visível, volume e mute, bloqueio liberado e ausência de capturadores/simuladores próprios. A onda roxa permanece por escolha explícita do usuário. ZapZap e Discord permaneceram fechados e a lixeira vazia conforme solicitado. Entradas originais do histórico de notificações foram preservadas junto com notificações reais recebidas depois das gravações; movimentos posteriores do mouse não foram sobrescritos. Originais, matrizes PNG e mídias anteriores ficam locais até aprovação.

## Recaptura do desktop e dos ajustes — 12/12/2026

O [teste local de navegação](tour-browser.json) em Chromium headless cobriu
português, inglês e espanhol a 320, 390, 768 e 1440 px, com busca, filtros,
32 diálogos, troca por teclado, comparação de temas e movimento reduzido.
O [teste de reprodução](tour-motion.json) verificou a decodificação das
demonstrações, a reprodução sem controles e o limite de dois vídeos ativos.

A [auditoria dos arquivos](loop-timing.json) mede os intervalos entre timestamps
e compara quadros consecutivos em tons de cinza a 192×108. A comparação na resolução original dos candidatos encontrou zero repetições
exatas. Foram 8.974 quadros em 29 MP4 a 60 fps e 975 quadros em cinco GIFs
a 50 fps. O Chromium registrou 120 intervalos de renderização da página, com média de 16.6 ms e máximo de 33.5 ms.
Em uma medição separada de cinco segundos no vídeo de abertura a 1440 × 810, o contador de reprodução registrou 7 quadros descartados em 301. Esses valores dependem do hardware e da carga local.
O wallpaper pode
continuar em movimento mesmo que um componente fique parado. Os resultados
não garantem fluidez em todo dispositivo ou conexão.

## Versão anterior — 30/11/2026

Implementação refeita em Astro/TypeScript/GSAP. Sem controles individuais de vídeo.
Testes em Chromium headless: português, inglês e espanhol; larguras 320, 390,
768 e 1440 px; imagens decodificadas, sem overflow, tabs e teclado, dez estados,
28 diálogos, pesquisa/categorias, comparação de temas e autoplay. Sequência de
scroll reversível 0 → 1 → 2 → 0, remoção de pinning ao reduzir movimento e
limite de duas reproduções simultâneas. Capturas nativas existentes preservadas.

Relatórios atuais: [navegação](story-browser-validation.json),
[mídia/animação](story-motion-validation.json).
A mesma suíte passou no [site publicado](story-public-validation.json), após
o deploy da revisão `5e57df08`.
Arquitetura, versões e limites em [WEBSITE.md](WEBSITE.md).

Os relatórios e descrições seguintes registram versões anteriores da produção;
os controles próprios mencionados no histórico foram removidos no novo site.

## Histórico de produção — 29/11/2026

## Captura real

Hyprland modificado do projeto, plugin Hyprglass com ABI compatível, shader pronto e compositor privado 1920×1080 a 120 Hz. Gravação H.264 de 60 FPS; não se afirma que o arquivo tenha 120 frames únicos por segundo. Material nativo, sem reconstrução da interface ou interpolação de frames. A shell do desktop do usuário foi temporariamente parada com autorização para liberar GPU e reiniciada após as gravações.

A primeira tentativa sem compositor nativo foi descartada. Também foram descartadas tomadas com terminal, prévias de documentos, arquivo acidental na mesa e travamentos no retorno do vídeo de wallpaper. O material publicado não contém essas tomadas.

## Fluidez medida

O wallpaper foi decodificado por VAAPI, com frames NV12 em textura GPU. O componente real VideoWallpaper rodou em processo privado independente, sem a segunda superfície de wallpaper da shell. Os vídeos locais foram prolongados para dois minutos por remux, sem reencodar, evitando seek do decoder durante cada tomada. Não alteramos a velocidade das animações da interface.

- Vídeo principal: wallpaper entre **59,94 e 60,01 FPS**, intervalo máximo entre frames de **19 ms**, **zero pausas superiores a 100 ms** nas dez cenas medidas.
- Estados da ilha: wallpaper em **60 FPS**, intervalo máximo de **24 ms**, **zero pausas superiores a 100 ms** nas dez cenas medidas.
- Resolução final: **1920×1080**; GIFs são apenas prévias reduzidas de 15 FPS. Use MP4 para avaliar movimento.

Dados por cena: [capture-measurements.json](capture-measurements.json). Auditoria dos frames decodificados do filme: [overview-frames.json](overview-frames.json). Metadata e hashes de todos os assets: [assets-manifest.json](assets-manifest.json).

Essas medições comprovam a entrega do wallpaper nas tomadas desta máquina. Não garantem ausência universal de lag em todo hardware, nem medem isoladamente cada widget. Um wallpaper em movimento também pode mascarar um widget parado na análise do frame inteiro. Não interpretamos FPS nominal como prova suficiente.

## Revisão visual e privacidade

Conferidos desktop, Central de Controle, Home, arquivos, catálogo, Quick Look, player flutuante e Appearance. A pasta Downloads aparece pelo próprio ícone, sem prévias pessoais. Desktop vazio; bandeja com logo e texto de demonstração. Música real Snowfall, Scott Buckley. Estados de sistema são demonstrações, não eventos reais de dispositivos do usuário.

O raio dos cantos do player foi alinhado ao componente QML. Centralização dos ícones laterais e do botão de cor personalizada foi medida no ambiente privado; 450 combinações da política de ícones passaram no teste existente. Scripts Python de captura e exportação passam em py_compile.

## Publicação e reprodução

Site e README disponíveis em inglês, português e espanhol. Os arquivos e links locais são conferidos por `tools/presentation/validate.py`. O roteiro, perfil sanitizado, configuração do estúdio e scripts de geração ficam em `tools/presentation/`; instruções em [PRODUCTION.md](PRODUCTION.md).

Esta entrega cobre a apresentação visual. Não constitui validação de instalador universal, pacotes pré-compilados para todas as distribuições ou novo sistema de atualização. A página informa essa disponibilidade sem anunciar downloads inexistentes.

## Navegador

Playwright/Chromium headless: inglês, português e espanhol a 1440 e 390 pixels. Sem overflow horizontal; todas as imagens decodificadas. Cinco vídeos por idioma reproduzidos com frames decodificados, resolução 1920×1080 e sem erro de mídia. Sem autoplay. Movimento reduzido desativa scroll suave. Resultado detalhado: [browser-validation.json](browser-validation.json). A auditoria final do filme principal encontrou 2.788 frames e **zero frames idênticos consecutivos** na amostra reduzida. Isso complementa, sem substituir, a medição direta do wallpaper.

A captura de Appearance foi renovada após integrar os refinamentos das Settings recebidos da main. O botão de cor personalizada continuou centralizado em (13,5; 13,5), com material nativo pronto. O restante do filme registra a revisão da interface usada durante esta produção; os scripts permitem atualizá-lo após novas mudanças.

## Apresentação interativa ampliada

A revisão ampliada substitui os controles nativos por controles próprios e usa loops silenciosos em viewport. Movimento reduzido e economia de dados impedem autoplay por padrão; o visitante pode iniciar a reprodução. Abas selecionam gravações/fotos reais. Busca e categorias filtram a biblioteca. Pausa global interrompe todas as demonstrações; vídeos fora da área visível ou em abas ocultas são pausados.

Capturadas 16 cenas adicionais, dez estados individuais da ilha, tela de bloqueio real, cinco páginas das Settings, Spotlight, aplicativos, galeria de widgets e Central de Notificações. As cenas incluem edição de widgets, clima, foco, notas de demonstração, clipboard preenchido, áudio com reprodução real privada, bandeja, ações de arrastar e Transform.

Amostras de wallpaper das 16 tomadas finais: 59,94–60,01 FPS, intervalo máximo de 33 ms, nenhuma pausa superior a 100 ms. Uma tomada anterior de fundo escuro com seek interrompido foi descartada e refeita. [Medições por cena](showcase-measurements.json). [Teste do site interativo](showcase-browser-validation.json). [Auditoria dos loops](showcase-frame-summary.json).

Encontradas e corrigidas duas falhas durante a produção: blocos totalmente transparentes não forneciam máscara ao vidro nativo; o painel de áudio usava o sentido de stream invertido. As correções foram testadas na cópia isolada; não foram ativadas na sessão de produção do usuário.

Os números não estabelecem equivalência de todas as funcionalidades com macOS ou Droppy, nem garantem desempenho universal. Eventos da ilha, clipboard e notas usam dados de apresentação; o site não executa essas ações no computador do visitante.

A biblioteca publicada nesta revisão contém **27 MP4, 38 WebP, três GIFs e a logo PNG**. Foram auditados os 26 loops focados de recurso/estado: o maior intervalo de frames idênticos consecutivos na amostra reduzida foi de **50 ms**. Não foi aplicada interpolação. Os arquivos antigos rejeitados da primeira apresentação foram retirados do site; o relatório do filme anterior permanece apenas como evidência histórica daquela revisão.

O teste final inclui também reproduzir/pausar individualmente e repetir o vídeo pelo controle personalizado. Não há atributo `controls` nativo em nenhum vídeo da página. A verificação de autoplay aguarda a mudança efetiva da preferência de movimento e a presença do vídeo no viewport, evitando confundir carregamento com falha.

O mesmo roteiro passou também no site publicado em GitHub Pages, nos três idiomas, em desktop/mobile, com reprodução automática em viewport, repetição e pausa individual/global. [Resultado público](showcase-public-validation.json).
