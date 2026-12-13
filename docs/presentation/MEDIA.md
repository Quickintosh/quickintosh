# Quickintosh — demonstrações

As capturas anteriores foram feitas em uma cópia isolada da shell, com o perfil visual do criador, seu wallpaper animado e sua organização. A Dock foi ampliada para a apresentação a pedido do criador: os cinco atalhos extras são de cenário e não indicam aplicativos incluídos no instalador.

## Renovação oficial atual

As novas demonstrações são capturadas em uma sessão gráfica real, em resolução nativa de 1920×1080 a 60 FPS, com GPU Screen Recorder, sem áudio e sem cursor. Os eventos de música, chamadas do Discord e fila do Spotify usam metadados fictícios locais; nenhuma chamada externa é realizada para encenar essas demonstrações. Isso descreve os dados da apresentação, não uma validação de chamadas ou reprodução em serviços externos.

Os arquivos atuais e seus hashes SHA-256 estão em [assets-manifest.json](assets-manifest.json); a origem, os recortes nativos e os tempos selecionados estão em [renewal-media.json](renewal-media.json). As matrizes PNG e as gravações originais permanecem locais, preservadas até aprovação.

## Demonstrações anteriores — recaptura de 12 de dezembro

A recaptura de 12 de dezembro usa o Quickintosh de `e74dc964`, com a galeria de widgets atualizada em `5866a41b`. Os eventos da ilha, a previsão de Lisboa e o fluxo silencioso do painel de áudio são dados de demonstração. O compositor, as animações e os painéis são os da shell.

## Inventário público atual

- [Uso de apps](../../website/assets/usage.mp4) e [tour pelos ajustes e editor nativo da Central de Controle](../../website/assets/preferences.mp4), com [barra de menus](../../website/assets/menu-bar.webp?v=ac9bc40021f9) e [drives em nuvem](../../website/assets/drives.webp?v=f5dc88e324b6). A conta Alex e os períodos de uso são dados de demonstração. A tela de conexão mostra os provedores disponíveis sem vincular uma conta real.

[Explore a apresentação interativa](https://quickintosh.github.io/pt.html). A página agrupa loops por função, com autoplay silencioso em viewport, seletores acessíveis, diálogos e preferência de movimento reduzido.

- Ilha: [música](../../website/assets/music-expanded.mp4), [personalização](../../website/assets/widget-editor.mp4), [catálogo](../../website/assets/widget-catalog.mp4), [clima](../../website/assets/weather.mp4), [foco](../../website/assets/focus.mp4), [notas](../../website/assets/notes.mp4), [áudio](../../website/assets/audio.mp4), [clipboard](../../website/assets/clipboard.mp4).
- Integrações: [chamada Discord](../../website/assets/discord-call.mp4), [Playing Next do Spotify](../../website/assets/spotify-queue.mp4). Participantes, faixas e eventos são fictícios; a reordenação demonstrada passa pela ponte local e nenhuma chamada externa é feita.
- Desktop: [Finder](../../website/assets/finder.mp4), [Dock](../../website/assets/dock-demo.mp4). Os takes de tela inteira usam um único Ajustes com o PNG existente correspondente ao tema.
- Arquivos: [bandeja](../../website/assets/file-tray.mp4), [ações de arrastar](../../website/assets/drop-actions.mp4), [Transform](../../website/assets/transform.mp4), [Quick Look](../../website/assets/quick-look-demo.mp4).
- Vidro: [fundo claro](../../website/assets/control-glass.mp4), [fundo escuro](../../website/assets/control-dark.mp4), [notificação](../../website/assets/notifications.mp4).
- Temas: [claro](../../website/assets/desktop-light.mp4), [escuro](../../website/assets/desktop-dark.mp4).
- Dez estados independentes da ilha: bateria, timer, foco, volume, download em andamento/concluído, Bluetooth, VPN, mensagem e música. O seletor do site alterna os loops reais.
- Fotos: tela de bloqueio, Appearance, Wallpapers, Desktop & Dock, Dynamic Island, Control Center, Spotlight, aplicativos, widgets da mesa, Central de Notificações e player flutuante.

[GIF de música](../../website/assets/music-expanded.gif?v=28f0bc9d3aa8) · [GIF de edição](../../website/assets/widget-editor.gif?v=6495039caffd) · [GIF de vidro](../../website/assets/control-glass.gif?v=945852921611). Os cinco GIFs atuais, incluindo [atividade](../../website/assets/usage.gif?v=50056a8c30f2) e [preferências](../../website/assets/preferences.gif?v=777b30f1b62a), usam 50 FPS e paleta individual diretamente do original; os 33 MP4 preservam 60 FPS, H.264 yuv420p, CRF 16 e faststart.

## Música e material visual

Crédito histórico das demonstrações anteriores: “Snowfall”, de Scott Buckley — disponibilizada sob [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Página oficial da faixa](https://www.scottbuckley.com.au/library/snowfall/) · [Scott Buckley](https://www.scottbuckley.com.au/). As gravações oficiais atuais são silenciosas e não incluem essa trilha. Nas demonstrações anteriores, houve reprodução real em mpv privado, com posição transmitida via MPRIS; a saída de áudio da sessão de demonstração era nula para não tocar no desktop do usuário. A apresentação anterior mostrava a faixa tocando no player; não iniciava áudio automaticamente no navegador.

Arte do álbum nas demonstrações anteriores: capa de Library Songs 4 exibida pelo player, obtida na [página do artista](https://scottbuckley.bandcamp.com/track/snowfall), com atribuição a Scott Buckley. Não é asset de interface do Quickintosh nem está licenciada como parte do código do projeto.

Wallpapers: seleção da biblioteca pessoal fornecida pelo criador para esta apresentação. São mostrados nas capturas; os arquivos de wallpaper não são distribuídos separadamente nem incluídos como assets licenciados do Quickintosh. A autorização do criador para usá-los não transforma direitos de terceiros em licença do projeto. Para reutilizar os wallpapers, obtenha-os dos respectivos autores.

Logo: identidade visual fornecida pelo criador. Ícones de apps: tema já presente no projeto; consultar [avisos de terceiros](../../THIRD_PARTY.md). Quickintosh é um projeto Linux independente e não é afiliado à Apple, Discord ou Spotify.

## Como foram produzidas

As demonstrações anteriores foram capturadas em compositor privado, sem alterar a sessão do usuário. A renovação atual usa a sessão gráfica real descrita acima. Os arquivos da bandeja são um PNG da logo e um Markdown de demonstração. Nenhum histórico de notificações, token, conversa, perfil de navegador ou documento pessoal é publicado.

A edição preserva o tempo real das animações capturadas. GIFs têm duração selecionada e recorte direto do original, sem redimensionamento espacial nesta renovação; use os MP4 para a sequência completa. Consulte [a validação](VALIDATION.md) para medições e limitações, e [o guia de produção](PRODUCTION.md) para atualizar o material.
