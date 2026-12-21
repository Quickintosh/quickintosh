# Créditos de controles e QuickGaming

O código do projeto segue a [licença do repositório](../../LICENSE). A shell e seus recursos têm [créditos próprios](../../THIRD_PARTY.md). A revisão de cada dependência vem de [flake.lock](../../flake.lock), do pacote Nix correspondente ou da derivação indicada abaixo.

## Entrada, shell e compositor

| Componente | Uso e aviso |
| --- | --- |
| [Sunshine](https://github.com/LizardByte/Sunshine) | Servidor de transmissão para Moonlight, GPL-3.0-only. O pacote do QuickGaming aplica [o encerramento por inatividade](../../modules/quickintosh/gaming/sunshine-idle.patch) ao servidor RTSP. |
| [SDL3](https://raw.githubusercontent.com/libsdl-org/SDL/main/LICENSE.txt) | Descoberta, capacidades, eventos e testes virtuais. Licença zlib. |
| [SDL_GameControllerDB](https://raw.githubusercontent.com/mdqinc/SDL_GameControllerDB/f0e9ec465dd6b976c34ce20bde27a149a1815926/LICENSE) | Licença zlib. A [derivação do gerenciador](../../modules/quickintosh/controllers/native/default.nix) fixa a revisão e os dois hashes. Instala o aviso original em `share/licenses/SDL_GameControllerDB/LICENSE`. O [filtro](../../modules/quickintosh/controllers/native/mappings.py) identifica o subconjunto Linux no cabeçalho de `share/quickintosh/gamecontrollerdb.txt`. |
| [Qt 6](https://doc.qt.io/qt-6/licensing.html) | Qt Core, Network, Quick e QML. As condições LGPL ou GPL variam por módulo. |
| [libevdev](https://www.freedesktop.org/software/libevdev/doc/latest/index.html) e [systemd](https://raw.githubusercontent.com/systemd/systemd/main/LICENSE.LGPL2.1) | Leitura de informações do dispositivo e da sessão por libevdev, libudev e libsystemd. MIT e LGPL, respectivamente. |
| [Hyprland](https://raw.githubusercontent.com/hyprwm/Hyprland/11cbc6c577b84ffb1edf4df3fc5b6128c3ae6947/LICENSE) | O compositor modificado conserva a licença BSD de três cláusulas. A [sobreposição Nix](../../nix/overlay.nix) lista os patches locais. |

## Biblioteca e serviços

- O Python usa [PyYAML](https://raw.githubusercontent.com/yaml/pyyaml/main/LICENSE) e [Jeepney](https://pypi.org/project/jeepney/) sob MIT, [Pillow](https://raw.githubusercontent.com/python-pillow/Pillow/main/LICENSE) sob MIT-CMU, [PyGObject](https://pygobject.gnome.org/) sob LGPL 2.1 ou posterior e [Mutagen](https://github.com/quodlibet/mutagen/blob/main/pyproject.toml) sob GPL 2 ou posterior.
- O serviço de contatos carrega [c-toxcore](https://raw.githubusercontent.com/TokTok/c-toxcore/master/LICENSE), que inclui a GPL 3. A comunicação é opcional. Os dados do jogador são locais.
- A fila de downloads controla o executável [aria2](https://raw.githubusercontent.com/aria2/aria2/master/COPYING), que inclui a GPL 2. O player usa [mpv](https://raw.githubusercontent.com/mpv-player/mpv/master/Copyright), sob GPL 2 ou posterior na configuração padrão, e [yt-dlp](https://raw.githubusercontent.com/yt-dlp/yt-dlp/master/LICENSE), sob Unlicense. Os executáveis e as dependências empacotadas podem incluir avisos adicionais.
- A captura usa [wf-recorder](https://raw.githubusercontent.com/ammen99/wf-recorder/master/LICENSE), sob MIT. O licenciamento do [FFmpeg](https://ffmpeg.org/legal.html) varia com a seleção de componentes e codecs. Em uma redistribuição, confira os pacotes efetivos, os avisos e o código correspondente, incluindo patches.
- A integração com lojas, players externos, InputPlumber e ferramentas de compatibilidade usa formatos de arquivo, protocolos ou executáveis desses produtos. Consulte os termos de cada fornecedor antes de distribuir seus componentes.

## Players de streaming

- O [OpenNOW 1.0.8](https://github.com/OpenCloudGaming/OpenNOW/tree/6099270dca3e9b0f59b9f889c0666d3f0e9adca8) fornece o núcleo e a janela Qt adaptada. [Licença MIT](../../modules/quickintosh/gaming/cloud/OpenNOW.LICENSE). A biblioteca de mídia Linux vem do AppImage da mesma versão. O pacote preserva os avisos e as licenças incluídos no diretório de documentação do aplicativo, inclusive os de FFmpeg, OpenH264 e Opus.
- O player Xbox adapta a negociação de sessão e o catálogo do [Greenlight](https://github.com/unknownskl/greenlight/tree/92b072811a91f512c4f2434e90ce8507a7faa528). [Licença MIT](../../modules/quickintosh/gaming/cloud/Greenlight.LICENSE). Usa [xal-node](https://github.com/unknownskl/xal-node) 1.1.6-beta2 e [xbox-xcloud-player](https://github.com/unknownskl/xbox-xcloud-player) 0.2.11, ambos declarados MIT. O pacote preserva os metadados e os arquivos de licença entregues com esses módulos, uuid, jose e events.
- As versões e hashes estão na [definição dos players](../../modules/quickintosh/gaming/cloud/default.nix). Os nomes e imagens dos jogos pertencem aos respectivos titulares. As licenças dos clientes não concedem acesso aos serviços ou direitos sobre os jogos.

## Imagens e conteúdo

O [catálogo de fotos](../../modules/quickintosh/controllers/photos/catalog.json) registra modelo, página de origem, endereço e SHA-256. O [instalador](../../modules/quickintosh/controllers/photos/prepare.py) verifica os originais antes de recortar, dimensionar ou compor o par de Joy-Cons. A instalação é opcional e o resultado fica no cache do usuário em `quickintosh/controller-photos`. Fotos de produto e marcas pertencem a seus respectivos titulares. O hash verifica os bytes recebidos. A autorização para redistribuir uma foto precisa ser verificada com o titular.

As capas, marcas, vídeos e letras consultados nos serviços ou escolhidos pelo usuário conservam seus direitos de origem. As capturas de demonstração privadas ficam fora do pacote. Use apenas arquivos e fontes a que tenha direito de acesso. A disponibilidade de uma URL não determina a permissão de publicação.
