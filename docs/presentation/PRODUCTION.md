# Produzir a apresentação

1. Use compositor e D-Bus privados, HOME/config/cache temporários. Nunca grave a sessão real nem exponha janelas de teste no monitor do usuário.
2. Copie somente as preferências visuais aprovadas. Não copie notificações, sessões autenticadas ou documentos. Carregue a Dock salva, não apenas a lista padrão do shell-config.
3. Fixe a revisão da fonte, o compositor, a resolução e a taxa de atualização. Resolva os caminhos dos ícones. Verifique a decodificação do wallpaper antes de gravar.
4. Use arquivos de demonstração e faixa licenciada. O MPRIS deve refletir a reprodução real; não simule título ou progresso para afirmar funcionamento.
5. Grave o desktop, controles, ilha, arquivos, catálogo e Quick Look. Configure janelas flutuantes no compositor privado antes da captura. Não monte a interface com imagens estáticas.
6. Inspecione capturas e frames de cada transição. Descarte tomadas com janelas ampliadas acidentalmente, conteúdo vazio, defeitos de decodificação ou dados pessoais.
7. Exporte MP4 H.264/yuv420p com faststart em até 1080p/60 FPS. Só anuncie 120 FPS quando os frames originais comprovarem essa frequência, sem interpolação. Limite a edição principal a cerca de um minuto.
8. Exporte GIFs de 3–6 segundos em 50 FPS para o Markdown; eles não substituem o vídeo. Gere WebP das capturas originais, preservando proporção e enquadramento.
9. Atualize MEDIA.md, créditos, manifesto com hashes e relatório de validação. Verifique todos os links locais e formatos.
10. Abra as três páginas em navegador headless em desktop e mobile. Verifique carregamento de imagens/vídeos, ausência de overflow, teclado e movimento reduzido. Só então faça commit e publique.

Os scripts auxiliares em tools/presentation validam os arquivos e os links. Os caminhos de gravação locais são privados e não devem ser incorporados ao site ou ao README.

## Roteiro versionado

`tools/presentation/manifest.json` fixa os enquadramentos, wallpapers, estados e resolução. `studio/profile/` guarda somente o perfil visual sanitizado usado nas tomadas finais. Não contém notificações nem arquivos pessoais. O ícone Downloads usa `folder`, nunca prévias de documentos. `prepare_profile.py` recria esse perfil em um HOME novo sob `/tmp`; informe o diretório do tema e o PNG do Ardia que já possui.

```sh
python3 tools/presentation/prepare_profile.py \
  --home /tmp/qi-recording/home \
  --theme upstream/quickintosh/assets/icons_desktop/MacTahoe/apps/scalable \
  --ardia-icon /caminho/ardia.png
python3 tools/presentation/prepare_source.py \
  --source /caminho/quickintosh-built-source --destination /tmp/qi-recording/source
```

A fonte precisa ser a árvore **já preparada pelo build do projeto**, com seus módulos QML e dependências resolvidos. Não use a árvore upstream sem aplicar os módulos atuais. Os scripts de preparação recusam sobrescrever diretórios existentes.

## Compositor real, saída privada

A composição usa o Hyprland modificado do projeto e o plugin Hyprglass da **mesma revisão ABI**. `studio/hyprland.lua` e `studio/sway.conf` preservam a configuração da tomada. Primeiro inicie Sway com backend headless GLES, runtime privado `0700`, sem `WAYLAND_DISPLAY`, sem autostart e sem acesso ao D-Bus da sessão. Ele é apenas o backend GPU privado para o Hyprland aninhado; a imagem publicada vem do Hyprland.

Inicie um D-Bus privado e o Hyprland com `AQ_BACKEND=wayland`, apontando `WAYLAND_DISPLAY` para o socket desse Sway. No Hyprland privado crie uma saída headless `PRESENT`, 1920×1080@120, remova a saída aninhada `WAYLAND-1` e só então inicie a shell. Carregue o Hyprglass pelo `hyprctl plugin load` privado; confirme `hyprctl -j hyprglass status`: `versionCheck=match`, `active=true`, `shaders=ready`. Uma versão incompatível deve impedir a gravação.

Na máquina original, Sway anuncia xdg_wm_base 5 e o backend aninhado pede 6. `studio/parent-compat.c` registra o pequeno adaptador de protocolo usado **somente no processo do compositor de gravação**. Ele não pertence à sessão instalada, não altera pixels e não deve ser pré-carregado na shell. Compile-o apenas se esse conflito existir, com GCC e `-shared -fPIC -ldl`; em outros backends compatíveis não é necessário. A criação desse estúdio depende do compositor e driver disponíveis; não é um instalador universal.

Salve o ambiente da shell privada em JSON `0600`: HOME, XDG_CONFIG_HOME/CACHE_HOME/DATA_HOME/STATE_HOME, XDG_RUNTIME_DIR, WAYLAND_DISPLAY, HYPRLAND_INSTANCE_SIGNATURE, DBUS_SESSION_BUS_ADDRESS e caminhos QML/Qt/PATH do build. Nunca publique esse arquivo nem reutilize o endereço do D-Bus do usuário. Não exporte LD_PRELOAD para os processos filhos.

```sh
python3 tools/presentation/capture.py \
  --env-file /tmp/qi-recording/env.json --source /tmp/qi-recording/source \
  --output /tmp/qi-recording/takes --wallpapers /caminho/favorites \
  --qs /caminho/qs
# Repita com --states-only e --player-only.
python3 tools/presentation/capture_settings.py --help
python3 tools/presentation/export.py --input /tmp/qi-recording/takes \
  --assets website/assets --music /caminho/Snowfall.mp3
python3 tools/presentation/build_site.py
python3 tools/presentation/validate.py
```

Os arquivos locais dos favoritos recebem os aliases `hero.mp4`, `color.mp4`, `blue.mp4` conforme o manifesto. Preserve proporção e 60 FPS ao preparar cópias de gravação. Não redistribua os vídeos de wallpaper separadamente. O relógio, posição de música e frame do wallpaper naturalmente variam; os scripts repetem o enquadramento e o fluxo, não prometem identidade de cada pixel temporal.

## Reprodução real

Inicie mpv no D-Bus privado com `--ao=null --no-video --loop-file=inf --input-ipc-server=/tmp/qi-recording/mpv.sock`, tocando Snowfall. Execute `music_bridge.py --socket /tmp/qi-recording/mpv.sock --art /caminho/song-art.jpg` com Python que contenha PyGObject/Gio. Ele lê a posição real do mpv; o título e a atribuição da faixa estão fixados para este roteiro. A edição principal recebe um trecho da mesma música, com fades.

A captura de screenshots é feita **depois** da gravação, a partir dos frames do próprio MP4. Assim não há cópia de tela concorrente com as transições. Não execute exportação CPU, auditoria e gravação simultaneamente. A exportação limita threads e prioridade; não altere a velocidade das animações nem use interpolação para esconder travamentos.

### Configuração final para gravação contínua

O estúdio final utiliza `QT_FFMPEG_DECODING_HW_DEVICE_TYPES=vaapi` e **um único** processo de wallpaper. `prepare_source.py` desativa apenas a segunda superfície de wallpaper da cópia de gravação e cria `presentation-wallpaper.qml`, usando o componente VideoWallpaper do projeto. Inicie esse arquivo com o mesmo ambiente privado antes de `capture.py`; o roteiro troca seus vídeos por IPC. Não basta iniciar apenas a shell principal.

```sh
python3 tools/presentation/prepare_wallpapers.py \
  --hero /caminho/1772610608.mp4 \
  --color /caminho/kETDRev9wM-Ggg2Prob4.mp4 \
  --blue /caminho/1760340810.mp4 --output /tmp/qi-recording/favorites
# Inicie sob o ambiente JSON privado, não no desktop normal:
# qs -p /tmp/qi-recording/source/presentation-wallpaper.qml
```

Os segmentos de wallpaper precisam ter resolução/FPS adequados antes desse remux: as tomadas finais usaram 1920×1080, 60 FPS (59,94 no wallpaper colorido). O remux não transforma uma fonte de baixa taxa em high refresh rate. O método não publica os arquivos de wallpaper e não promete loop sem seek fora do período de gravação. O setter reinicia cada tomada antes de medir e há aquecimento de dois segundos. Os relatórios finais incluem estatísticas dos frames do wallpaper por cena; não ignore um resultado ruim nem o substitua por FPS nominal.

`qa_browser.js` pode ser executado por `playwright-cli run-code` com servidor local em 127.0.0.1:8765. Ele confere os três idiomas em 1440 e 390 pixels, imagens, decodificação/reprodução dos cinco vídeos e movimento reduzido. Aborts de requisições MP4 causados por navegação e recarga explícita são esperados; falhas de reprodução continuam sendo erros.

## Apresentação interativa ampliada

Os scripts de captura abaixo continuam sendo usados pelo site Astro. O README e as três páginas Markdown são gerados por `build_readme.py`. O site atual usa `build_site.py`, conforme a seção Astro ao final.

`capture_showcase.py` grava 16 cenas separadas; `export_showcase.py` gera loops de 60 FPS e recortes da imagem real para mostrar o recurso em tamanho legível. Não há recriação dos painéis em HTML. O mesmo exportador recorta os dez estados de `states-source.mp4`. `capture_photos.py` fotografa cinco páginas das Settings e quatro ferramentas de desktop; passe `--wallpaper /caminho/color.mp4`. Sem `--no-lock`, ele também bloqueia **apenas a sessão privada**, fotografa a tela real e deixa esse compositor bloqueado. Encerre o compositor privado depois da captura; não use credenciais do usuário nem tente desbloquear a sessão real.

Antes da gravação, publique `native-glass-runtime.json` na pasta privada de state com `instance` igual ao HYPRLAND_INSTANCE_SIGNATURE privado e targets `cc`, `notifications`, `banners`, `spotlight`, `menus`, `island`, `dock`. A configuração Lua versionada registra as camadas correspondentes. Sem a configuração e o estado correspondentes, o material pode ficar ausente ou o caminho de captura QML pode ser selecionado por engano. Valide visualmente fundos claro e escuro.

Prepare clipboard com `prepare_samples.py --home /tmp/qi-recording/home --logo website/assets/quickintosh.png`. Para notas, crie duas notas de demonstração na sessão privada. Para mostrar áudio, use um PipeWire privado com uma saída nula e reprodução real; não use fluxos ou dispositivos do usuário como dados de apresentação. O filtro da aba de saída deve listar nós de stream com `isSink=true`; entrada usa `isSink=false`.

Execute capturas longas por serviço temporário `systemd-run --user --collect`, com ambiente explicitamente privado passado por `--env-file`. Não exporte o ambiente da sessão real para o compositor de captura. Isso permite que a gravação termine e feche corretamente o wf-recorder mesmo se o cliente do terminal encerrar. Aguarde o serviço antes de exportar, e não sobrescreva os assets enquanto os testa no navegador.

```sh
python3 tools/presentation/build_site.py
python3 tools/presentation/build_readme.py
python3 tools/presentation/audit_showcase.py
python3 tools/presentation/validate.py
```

`qa_story.js` e `qa_story_motion.js` verificam a interface atual no preview Astro da porta 4321. Os recortes e as ações ficam em código para repetir a apresentação após atualizações.

## Website atual: Astro

A implementação canônica foi refeita do zero em `site/src`. Apenas as mídias
nativas foram preservadas. Instale as dependências com `npm ci --prefix site`;
execute `npm --prefix site run check`, `python3 tools/presentation/build_site.py`
e `python3 tools/presentation/validate.py`. O primeiro build gera `site/dist`
e atualiza o espelho estático `website`, preservando os assets originais.

Sirva com `npm --prefix site run preview -- --port 4321`. As rotas são
`/quickintosh/pt.html`, `/quickintosh/en.html` e `/quickintosh/es.html`.
A publicação Pages usa o mesmo lockfile e build. Não edite o HTML gerado.
O roteiro atual de testes é `tools/presentation/qa_story.js`: navegador headless,
três idiomas, quatro larguras, tabs, teclado, dez atividades, 28 diálogos,
pesquisa, comparação, autoplay, capítulos reversíveis e movimento reduzido.
Os relatórios `showcase-*-validation.json` descrevem a versão anterior. O gerador antigo foi substituído por um encaminhamento para o build atual.

## Tour de ajustes e atividade

Use a árvore preparada do pacote e as variáveis do estúdio de testes de
`tools/reviews/intelligence/capture-native.py` para Sway, Hyprland, Hyprglass,
PySide, Qt e Quickshell. O ambiente gráfico e o HOME são privados, sem acesso
ao barramento de sessão. A captura usa a saída aninhada WAYLAND-1 a 1920×1080,
o gravador VAAPI e o favorito 1760340810.mp4. A conta Alex e os 32 dias de
atividade são dados locais de demonstração.

```sh
export QUICKINTOSH_REVIEW_PACKAGE="$package"
export QUICKINTOSH_REVIEW_SOURCE="$source/intelligence"
export QUICKINTOSH_STUDIO_VIDEO="$favorites/1760340810.mp4"
python3 tools/reviews/intelligence/capture-native.py
# Confira a pasta indicada por STUDIO e inspecione os frames antes de exportar.
python3 tools/presentation/export_workspace.py "$takes"
python3 tools/presentation/export_loops.py
python3 tools/presentation/audit_loops.py
magick website/assets/quickintosh.png -resize 320x320 -strip -quality 94 website/assets/leaf.webp
python3 tools/presentation/build_readme.py
python3 tools/presentation/build_site.py
python3 tools/presentation/validate.py
```

O recorte de 1280×880 preserva a janela de 1000×740. Os MP4 mantêm a
velocidade original. Os GIFs usam trechos de 3 a 6 segundos a 50 fps com intervalos fixos de 20 ms.

## Recaptura com Hyprland aninhado

Use o ambiente de teste de `tools/reviews/intelligence/capture-native.py`, com o HyprGlass da mesma compilação do compositor. Defina `QUICKINTOSH_REVIEW_PACKAGE` para o pacote e `QUICKINTOSH_REVIEW_SOURCE` para a pasta `intelligence` da árvore QML já montada. Aponte `QUICKINTOSH_TOUR` para um diretório temporário novo com `hero.mp4`, `color.mp4`, `blue.mp4` em 1920×1080 e `song.mp3` com a capa `song.jpg`. Defina `TOUR_VIDEO` para o vídeo inicial, `TOUR_ICON` para o ícone do navegador, `TOUR_FONTS` para a pasta de fontes e `TOUR_GIO` para o Python com PyGObject.

Execute o estúdio com essas variáveis. Aguarde a linha `READY` e use o diretório indicado como `R` em outro terminal com o mesmo ambiente. O bloqueio da sessão privada deve ser a última captura.

```bash
set -e
P=tools/presentation
D="${QUICKINTOSH_TOUR:?}"
studio=(--nested --env-file "${R:?}/env.json" --source "$R/source" --qs "${QUICKINTOSH_TEST_QS:?}")
python3 "$P/capture_showcase.py" "${studio[@]}" --output "$D/takes" --wallpapers "$D"
python3 "$P/capture_photos.py" "${studio[@]}" --output "$D/photos-out" --wallpaper "$D/color.mp4"
touch "$R/stop"
python3 "$P/export_tour.py" "$D/takes" website/assets
```

Revise as cenas e exporte também os ajustes com `export_workspace.py`. Em seguida rode `export_loops.py`, `audit_loops.py`, `build_site.py` e `validate.py`. O build recalcula as URLs a partir do conteúdo de cada arquivo. O corte final do temporizador em `export_tour.py` foi escolhido para esta tomada. Revise esse ponto ao regravar.
