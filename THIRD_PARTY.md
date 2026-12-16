# Créditos e licenças

A shell em [`upstream/quickintosh/`](upstream/quickintosh/) é uma adaptação do [Lickintosh](https://github.com/kelian-4/lickintosh), mantido por Kelian (kelian-4). O Quickintosh incorporou a [revisão `6e8f51b8`](https://github.com/kelian-4/lickintosh/tree/6e8f51b87f66ad33b295694a042e50410bc06263). Os [créditos originais](https://github.com/kelian-4/lickintosh/blob/6e8f51b87f66ad33b295694a042e50410bc06263/README.md) identificam também os projetos que deram origem aos componentes abaixo.

| Componente | Origem | Licença / avisos |
| --- | --- | --- |
| Shell | [Lickintosh de Kelian](https://github.com/kelian-4/lickintosh) · [Registro da importação](upstream/SOURCES.json) | [GPL-3.0-or-later](upstream/quickintosh/LICENSE) |
| Widget de música e instalador gráfico | [MacShell de Rickky](https://github.com/0-ss/MacShell), adaptado pelo Lickintosh | [MIT](upstream/quickintosh/THIRD_PARTY_LICENSES/Rickky-MIT.txt) |
| Referências para o efeito Liquid Glass do Lickintosh | [OverShifted/LiquidGlass](https://github.com/OverShifted/LiquidGlass) e MacTahoe Liquid KDE | [MIT](upstream/quickintosh/THIRD_PARTY_LICENSES/LiquidGlass-MIT.txt) e [GPL-3.0](upstream/quickintosh/THIRD_PARTY_LICENSES/MacTahoeLiquidKDE-GPL-3.0.txt), respectivamente |
| Ícones herdados do Lickintosh | [MacTahoe-icon-theme de vinceliuice](https://github.com/vinceliuice/MacTahoe-icon-theme), variante bold | Consulte a licença do tema original |
| Fontes San Francisco, cursor e papéis de parede | [Recursos do Lickintosh](upstream/quickintosh/assets/) | As fontes San Francisco pertencem à Apple. Os demais recursos conservam os direitos dos respectivos autores. |
| Dynamic Island base | https://github.com/fedyaqq34356/rosa | GPL-3.0; licença copiada à derivação |
| Hyprland | https://github.com/hyprwm/Hyprland | BSD-3-Clause; patches locais em modules/ |
| Noctalia | https://github.com/noctalia-dev/noctalia | Licença do checkout fixado; não é re-licenciado aqui |
| Caelestia | https://github.com/caelestia-dots/shell | Licença do input fixado |
| eqSh | https://github.com/eq-desktop/eqsh | Licença do input fixado |
| Darling | https://github.com/darlinghq/darling/releases/tag/v0.1.20260608 | GPL-3.0-or-later e licenças de cada componente Darwin; avisos dos pacotes oficiais preservados na derivação |
| App Store | [Bazaar 0.10.1](https://gitlab.gnome.org/World/bazaar), com nome, ícone e preferência de instalação alterados em `modules/quickintosh/app-store` | GPL-3.0-or-later |
| Ícone da App Store | Arte da Apple, do mesmo conjunto Tahoe dos demais ícones do sistema | Marca e arte da Apple, sem vínculo com este projeto |
| GTK Tahoe | https://github.com/vinceliuice/MacTahoe-gtk-theme | GPL-3.0; baixado pela receita Nix |
| Logotipos opcionais (Claude Code, ChatGPT, Gemini) | Desenhos em `modules/quickintosh/logo/artwork`; o do ChatGPT vem do ícone `openai.svg` do MacTahoe-icon-theme | Marcas de Anthropic, OpenAI e Google, sem vínculo com este projeto |
| Ícones adicionais | https://github.com/MiaowCham/macOS_Tahoe_Themes_for_MDF e https://github.com/Scrimas/MacOS-Like | Consulte licenças/avisos das fontes; assets não são re-licenciados pelo GPL do código |
| Quickshell, Nautilus, Matugen, Equicord e demais dependências | Inputs/Nixpkgs fixados em flake.lock | Cada dependência conserva sua licença |
| Ícones Lucide do Quickshot | modules/quickintosh/capture/assets | Lucide-LICENSE incluída |

A aparência do Quickshot foi inspirada em https://github.com/simmzl/quickshot. Quick Look segue o fluxo visual do macOS; não contém binários do QuickLook da Apple. Os assets/fonts herdados do upstream conservam os direitos e condições dos respectivos titulares; a licença deste código não concede direitos adicionais sobre marcas, fontes ou artes de terceiros.

As revisões exatas dos inputs estão em flake.lock; a shell vendorizada está identificada em upstream/SOURCES.json.

## Additional widget fonts

Ten Google Fonts families under the SIL Open Font License are included in `modules/quickintosh/widget-review/fonts/`. Each family retains its `OFL.txt`; `SOURCES.json` pins the upstream commit and SHA-256 for each unmodified font. These are open alternatives for expressive typography, not the proprietary Instagram font files.
