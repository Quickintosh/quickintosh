# Produzir a apresentação

## Escopo e autorização

O procedimento principal deste pedido é capturar a interface real na sessão
gráfica do usuário com GPU Screen Recorder. Esta renovação recebeu autorização explícita do responsável pela sessão.
Produções futuras devem obter sua própria autorização antes de interagir com
a sessão ou aplicar configurações visuais.
Essa autorização não dispensa preservar dados e restaurar o ambiente.

Este documento é um procedimento, não um registro de execução ou de conclusão.
As etapas abaixo se destinam à produção e publicação quando essas ações
estiverem autorizadas pelo responsável pela sessão e pelos repositórios.

## Preparação e restauração

1. Fixe a revisão da fonte e use a árvore preparada pelo build do projeto, com
   módulos QML e dependências resolvidos. Não use a árvore upstream sem os módulos
   atuais. O Hyprland e o plugin Hyprglass devem pertencer à mesma revisão ABI;
   confira a compatibilidade e o resultado visual antes de gravar.
2. Salve os originais e as configurações que serão temporariamente alterados,
   incluindo preferências visuais, wallpaper, tema, idioma e estado do cursor.
   Preserve a Dock salva e resolva os caminhos dos ícones. Guarde backups e
   informações privadas fora do repositório e das mídias públicas.
3. Prepare a restauração antes de qualquer alteração: use limpeza garantida na
   saída normal, em erros e em interrupções; mantenha também um procedimento de
   recuperação a partir dos backups se o processo for encerrado sem executar a
   limpeza. Restaure e confira o estado original em todos esses casos.
4. Filme a interface nativa em funcionamento. Não desenhe ou reconstrua UI para
   as tomadas, não substitua painéis por imagens e não altere o funcionamento da
   shell, seus scripts ou a velocidade das animações para produzir a apresentação.
5. Use conteúdo fictício e identificado como demonstração. Não exponha contas,
   notificações, documentos, caminhos privados, tokens ou sessões autenticadas.
   Prepare o idioma inglês (EN) na interface antes das tomadas.

## Wallpapers fornecidos

Os três wallpapers são vídeos, não imagens estáticas:

- Principal: `1760340810.mp4`, onda roxa.
- Tema claro: `RNoevT8mKsCD0Bd_ope_2_prob4.mp4`, onda rosa e azul.
- Complementar: `xhL2wTbacS-project-hail-mary-planet-adrian-live-wallpaper.mp4`.

Use esses nomes sem publicar caminhos privados do diretório pessoal. Verifique
resolução, decodificação, movimento e estabilidade antes de cada tomada. Preserve
proporção e cadência original; não redistribua os vídeos de wallpaper separadamente.
Relógio e frame do wallpaper variam naturalmente entre tomadas.

## Captura atual: sessão real autorizada

Use GPU Screen Recorder, sem áudio. A referência observada na sessão é resolução
nativa de 1920×1080 a 60 FPS; confirme a saída e a cadência efetiva em cada nova
produção. Não anuncie uma frequência maior com base apenas na configuração nominal.
Não adicione trilha, microfone ou áudio de aplicações à captura ou à exportação.

A opção `-cursor no` é insuficiente neste compositor, que usa cursor por software:
o ponteiro pode já estar composto nos pixels gravados. Salve o estado original e
oculte temporariamente o cursor no compositor com:

```sh
hyprctl eval 'hl.config({cursor={invisible=true}})'
```

Faça uma gravação curta de teste e inspecione seus frames antes das capturas
finais. Confirme que o cursor desapareceu de fato; não aceite somente o retorno
do comando ou a opção do gravador como prova. Restaure o valor original ao terminar,
inclusive após erro ou interrupção, e verifique a restauração.

Grave desktop, controles, ilha, arquivos, catálogo, Quick Look, ajustes e atividades
conforme o roteiro aprovado. Deixe cada estado estabilizar antes de extrair imagens.
Inspecione frames de cada transição e descarte tomadas com conteúdo vazio, cursor,
dados pessoais, janelas ampliadas acidentalmente ou defeitos de decodificação.
Correções funcionais encontradas durante a revisão devem ser permanentes,
testadas e versionadas; não aplique modificações exclusivas para maquiar a captura.
Não execute exportação pesada ou auditoria simultaneamente à gravação. Não use
interpolação ou mudanças de velocidade para esconder travamentos.

## Dados de demonstração

As demonstrações de Discord e Spotify Queue usam metadados locais fictícios,
claramente identificados como `Demo`. O transporte deve ficar em loopback, sem
chamada externa e sem acesso autenticado. Não use tokens, perfis privados ou dados
de contas reais, nem apresente os metadados fictícios como prova de uma integração
autenticada ou de reprodução real nesses serviços.

Eventos, arquivos e notas também devem ser fictícios e reconhecíveis como dados
de demonstração. O material deve mostrar a interface real consumindo esses dados,
sem desenhar UI ou alterar o funcionamento da shell. Confira nomes, prévias,
notificações e demais superfícies que possam revelar informações pessoais.

## Exportação das mídias

- PNG: extraia diretamente de um frame original estabilizado da gravação. Preserve
  resolução, proporção e nitidez; não reconstrua a imagem nem use um derivado
  comprimido como fonte.
- MP4: H.264, pixel format `yuv420p`, `faststart` e CRF entre 14 e 18. Preserve os
  FPS originais, preferencialmente 60 e no mínimo 30, sem interpolação. Se a fonte
  não atingir o mínimo, refaça a captura. Preserve a velocidade original e a
  ausência de áudio. Limite a edição principal a cerca de um minuto.
- GIF: derive da gravação original, com paleta individual para cada GIF. Use
  50 FPS (intervalos de 20 ms), com mínimo de 30 FPS e sem interpolação. Prefira
  trechos de 3–6 segundos, legíveis e com loop coerente; GIFs não substituem o MP4.

Compare cada mídia nova com a versão anterior: enquadramento, legibilidade,
nitidez, cores, cadência, transições e ausência de regressões. Revise privacidade,
cursor e idioma EN tanto nas imagens quanto nos vídeos e GIFs finais. Não aprove
um arquivo apenas por seus metadados nominais. Atualize, quando autorizado, os
créditos, `MEDIA.md`, o manifesto de hashes e o relatório com resultados efetivamente
verificados; não registre testes pendentes como concluídos.

## Website atual: Astro

A implementação canônica está em `site/src`. Preserve as mídias nativas e não
edite o HTML gerado. O build usa o lockfile do projeto, gera `site/dist` e atualiza
o espelho estático `website`, preservando os assets originais. Os comandos de
build e validação existentes são:

```sh
npm ci --prefix site
npm --prefix site run check
python3 tools/presentation/build_site.py
python3 tools/presentation/validate.py
python3 -m http.server 4321 --bind 127.0.0.1 --directory website
```

A publicação Pages deve usar o mesmo lockfile e build. As rotas são
`/pt.html`, `/en.html` e `/es.html`.
`tools/presentation/qa_story.js` é o roteiro existente de navegador headless para
os três idiomas e quatro larguras: tabs, teclado, dez atividades, 36 diálogos na biblioteca atual,
pesquisa, comparação, autoplay, capítulos reversíveis e movimento reduzido.
Confira também desktop e mobile, ausência de overflow, carregamento de imagens,
decodificação e reprodução dos vídeos e legibilidade dos GIFs.

Execute Astro check/build e a validação dos três idiomas em múltiplos viewports
quando a produção estiver autorizada. Depois da publicação, repita a revisão no
site de produção e nas páginas do GitHub, incluindo a renderização e animação dos
GIFs no README e nas três páginas Markdown. Verifique links e URLs dos assets;
preview local aprovado não comprova o resultado publicado.

## Publicação autorizada

O destino oficial é a branch `main` de `Quickintosh/quickintosh` e de
`Quickintosh/quickintosh.github.io`, com hospedagem em GitHub Pages, sem Cloudflare.
Revise o diff e os artefatos antes de publicar e preserve alterações alheias.
Nunca envie backups, configurações privadas, credenciais, caminhos pessoais ou
arquivos auxiliares locais privados. Registre revisão, validações e URLs somente
após verificar seus resultados. Este procedimento não afirma que esses passos
já foram executados.

## Histórico arquivado: estúdio privado e scripts antigos

O antigo fluxo usava HOME, runtime e D-Bus privados, Sway headless como backend
para Hyprland aninhado, saídas `PRESENT`/`WAYLAND-1`, wf-recorder, perfil sanitizado,
ponte mpv/MPRIS e exportadores específicos de tomadas. Essas instruções e seus
scripts são referências históricas, não o procedimento de captura atual.

O histórico inclui `studio/`, `manifest.json`, `prepare_profile.py`,
`prepare_source.py`, `prepare_wallpapers.py`, `capture.py`, `capture_settings.py`,
`capture_showcase.py`, `capture_photos.py`, `music_bridge.py`, os exportadores antigos
e `tools/reviews/intelligence/capture-native.py`. Não os execute como roteiro deste
pedido. Aliases e wallpapers de versões antigas, áudio Snowfall, adaptações de
protocolo, alterações da cópia QML e a saída nominal de 120 Hz não descrevem a
captura atual. Os relatórios `showcase-*-validation.json` descrevem a versão anterior.

Consulte o [histórico deste documento](https://github.com/Quickintosh/quickintosh/commits/main/docs/presentation/PRODUCTION.md)
para recuperar o roteiro arquivado completo. Os comandos do build Astro descritos
acima continuam documentados separadamente por serem úteis ao site atual. Nenhum
helper local privado é apresentado aqui como script atual versionado.
