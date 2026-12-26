# Créditos e licenças

A shell em [`shell/src/`](shell/src/) é uma adaptação do [Lickintosh](https://github.com/kelian-4/lickintosh), mantido por Kelian (kelian-4). O Quickintosh incorporou a [revisão `6e8f51b8`](https://github.com/kelian-4/lickintosh/tree/6e8f51b87f66ad33b295694a042e50410bc06263). Os [créditos originais](https://github.com/kelian-4/lickintosh/blob/6e8f51b87f66ad33b295694a042e50410bc06263/README.md) identificam também os projetos que deram origem aos componentes abaixo.

Os [créditos de controles e do QuickGaming](docs/controllers/LICENSES.md) detalham as dependências, o banco de mapeamentos e o tratamento das imagens opcionais.

| Componente | Origem | Licença / avisos |
| --- | --- | --- |
| Shell | [Lickintosh de Kelian](https://github.com/kelian-4/lickintosh) · [Registro da importação](upstream/SOURCES.json) | [GPL-3.0-or-later](shell/src/LICENSE) |
| Widget de música e instalador gráfico | [MacShell de Rickky](https://github.com/0-ss/MacShell), adaptado pelo Lickintosh | [MIT](THIRD_PARTY_LICENSES/Rickky-MIT.txt) |
| Navegação dos Ajustes e efeito de contorno da tela de bloqueio | Adaptações de trabalho de Rickky, incluindo a [referência de navegação](docs/SETTINGS.md#navigation-credits) e [ContourGlow](shell/src/ui/lockscreen/mac/ContourGlow.qml) | [MIT](THIRD_PARTY_LICENSES/Rickky-MIT.txt) |
| Desfoque e materiais Liquid Glass adaptados pelo Lickintosh | [OverShifted/LiquidGlass](https://github.com/OverShifted/LiquidGlass) | [MIT](THIRD_PARTY_LICENSES/LiquidGlass-MIT.txt) |
| Ícones dos Ajustes | [Apple Developer](https://developer.apple.com/documentation/uikit/supporting-dark-mode-in-your-interface) e [capturas do macOS Tahoe de Stephen Hackett](https://512pixels.net/projects/aqua-screenshot-library/macos-26-tahoe/) | A arte da Apple pertence à Apple. [Recortes e adaptações](artwork/settings-icons/README.md#sources-and-scope) |
| Ícones herdados do Lickintosh | [MacTahoe-icon-theme de vinceliuice](https://github.com/vinceliuice/MacTahoe-icon-theme), variante bold | [GPL v3](upstream/quickintosh/assets/icons_desktop/MacTahoe/COPYING) e [autores do tema](upstream/quickintosh/assets/icons_desktop/MacTahoe/AUTHORS) |
| Fontes San Francisco, cursor e papéis de parede | [Recursos do Lickintosh](shell/src/assets/) | As fontes San Francisco pertencem à Apple. Os demais recursos conservam os direitos dos respectivos autores. |
| Dynamic Island base | https://github.com/fedyaqq34356/rosa | GPL-3.0; licença copiada à derivação |
| Hyprland | https://github.com/hyprwm/Hyprland | BSD-3-Clause; patches locais em modules/ |
| Noctalia | https://github.com/noctalia-dev/noctalia | Licença do checkout fixado; não é re-licenciado aqui |
| Caelestia | https://github.com/caelestia-dots/shell | Licença do input fixado |
| eqSh | https://github.com/eq-desktop/eqsh | Licença do input fixado |
| Darling | https://github.com/darlinghq/darling/releases/tag/v0.1.20260608 | GPL-3.0-or-later e licenças de cada componente Darwin; avisos dos pacotes oficiais preservados na derivação |
| App Store | [Bazaar 0.10.1](https://gitlab.gnome.org/World/bazaar), com nome, ícone e preferência de instalação alterados em `modules/quickintosh/app-store` | GPL-3.0-or-later |
| Ícone da App Store | Arte da Apple, do mesmo conjunto Tahoe dos demais ícones do sistema | Marca e arte da Apple, sem vínculo com este projeto |
| Localizador do cursor | [hypr-dynamic-cursors de Virt](https://github.com/VirtCode/hypr-dynamic-cursors/tree/2a8d0b735328d874a78ca93b2f201649f712a74a) com ajuste local de resolução | [MIT](THIRD_PARTY_LICENSES/hypr-dynamic-cursors-LICENSE.md) |
| Sons de notificação e chamadas | [Sons](shell/src/notification-sounds/assets/SOURCES.json) e [toques](shell/src/rosa/ringtones/SOURCES.json) com origem e hashes | Verificar os direitos de redistribuição das gravações separadamente |
| Emoji e ícones de aplicativos | [Apple Color Emoji](shell/src/emoji/SOURCES.md) e [origem da arte](modules/quickintosh/layered-icons/artwork/SOURCES.md) | A licença do conversor não cobre a arte da Apple |
| GTK Tahoe | https://github.com/vinceliuice/MacTahoe-gtk-theme | GPL-3.0; baixado pela receita Nix |
| Logotipos opcionais (Claude Code, ChatGPT, Gemini) | Desenhos em `artwork/logo`; o do ChatGPT vem do ícone `openai.svg` do MacTahoe-icon-theme | Marcas de Anthropic, OpenAI e Google, sem vínculo com este projeto |
| Ícones adicionais | https://github.com/MiaowCham/macOS_Tahoe_Themes_for_MDF e https://github.com/Scrimas/MacOS-Like | Consulte licenças/avisos das fontes; assets não são re-licenciados pelo GPL do código |
| Quickshell, Nautilus, Matugen, Equicord e demais dependências | Inputs/Nixpkgs fixados em flake.lock | Cada dependência conserva sua licença |
| Símbolos de ações dos menus | Google Material Design Icons, variantes outlined em PNG | [Apache 2.0](shell/src/menu-actions-LICENSE) e [aviso](shell/src/menu-actions-NOTICE) |
| Ícones Lucide do Quickshot | shell/src/capture/assets | Lucide-LICENSE incluída |
| Cápsula da bateria e ícones da Central de Controle, assistente IA e brilho/tela na barra superior | [macos-tahoe-liquid-kde](https://github.com/lestercorderomurillo/macos-tahoe-liquid-kde) / [macos-golden-gate-liquid-kde](https://github.com/lestercorderomurillo/macos-golden-gate-liquid-kde) de Lester Cordero Murillo (`BatteryGlyph.qml`, `controlcenter.svg`, `ai-assistance.svg` e `display-sun.svg`, adaptados em 26/12/2026 sem dependências KDE) | GPL-3.0-or-later (`ai-assistance.svg` usa referência da Siri; `display-sun.svg` usa contorno da fonte SF Pro Display da Apple, fora da licença GPL) |
| Ícone monocromático do Docker | Silhueta branca original em `shell/src/ui/topbar/statusarea/systemtray/docker.svg`, inspirada no ícone da bandeja do Docker Desktop mostrado na referência | Marca e símbolo da baleia pertencem à Docker Inc. |

A aparência do Quickshot foi inspirada em https://github.com/simmzl/quickshot. Quick Look segue o fluxo visual do macOS; não contém binários do QuickLook da Apple. Os assets/fonts herdados do upstream conservam os direitos e condições dos respectivos titulares; a licença deste código não concede direitos adicionais sobre marcas, fontes ou artes de terceiros.

As revisões exatas dos inputs estão em flake.lock; a base da shell está identificada em upstream/SOURCES.json.

Os [clientes de streaming do QuickGaming](docs/controllers/LICENSES.md#players-de-streaming) adaptam o [OpenNOW](modules/quickintosh/gaming/cloud/OpenNOW.LICENSE) e o [Greenlight](modules/quickintosh/gaming/cloud/Greenlight.LICENSE), ambos sob MIT.

## Fontes dos widgets

O diretório de [fontes dos widgets](shell/src/assets/fonts/creative/) contém dez famílias do Google Fonts sob a SIL Open Font License. Cada família conserva seu `OFL.txt`. O [manifesto](shell/src/assets/fonts/creative/SOURCES.json) registra a revisão e o SHA-256 de cada fonte.

## Procedência do vidro e distribuição

Em 20 de dezembro de 2026 o Quickintosh substituiu os materiais de painéis e da busca pelo [Prism](shell/src/assets/shaders/prism/). As duas variantes usam o mesmo código de fragmento e o estágio de vértices do Qt Quick. O sistema de captura da base, o desfoque compartilhado e a animação de separação da busca mantêm suas respectivas origens. Os avisos de componentes retirados ficam arquivados em `THIRD_PARTY_LICENSES/history/` para consulta de versões anteriores.

A distribuição da shell inclui `LICENSE`, `THIRD_PARTY.md`, o registro da base em `SOURCES.json` e os avisos em `THIRD_PARTY_LICENSES/`. Os links relativos deste documento apontam para a árvore do [repositório](https://github.com/Quickintosh/quickintosh). Para reproduzir uma distribuição, use a revisão publicada com ela e seu `flake.lock`. Os avisos não substituem a disponibilização do código correspondente.

A inclusão de recursos de terceiros no repositório não comprova autorização para redistribuí-los. Antes de publicar novos pacotes, confira os termos das fontes San Francisco, da arte da App Store, dos temas de ícones, dos cursores, dos sons e dos papéis de parede. Na ausência de autorização aplicável, exclua ou substitua esses recursos na distribuição.
