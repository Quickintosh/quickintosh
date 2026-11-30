# Validação da apresentação — 29/11/2026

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
