# Arquitetura dos controles e do QuickGaming

A montagem ocorre em [modules/rice.nix](../../modules/rice.nix). Primeiro o integrador de controles adapta as superfícies da shell. Depois o integrador de jogos registra as páginas QML, serviços e scripts e compõe os três catálogos de idioma. As alterações ficam em `modules/quickintosh`. O compositor recebe os patches de [nix/overlay.nix](../../nix/overlay.nix) na revisão selecionada por `flake.lock`.

## Entrada até a interface

1. A shell inicia [quickintosh-controllers](../../modules/quickintosh/controllers/native/main.cpp) como usuário comum. Um lock e um socket Unix em `$XDG_RUNTIME_DIR/qi-pads-<display>` separam displays. O processo confere diretório privado, credenciais do par, propriedade da rota, versão e campos da mensagem.
2. SDL3 fornece eventos, capacidades e identificadores de instância. Udev e libevdev complementam a leitura do dispositivo e as permissões. Logind acompanha a sessão quando disponível. O processo reavalia a posse e libera efeitos na perda da rota.
3. O mapa de entrada, a calibração, as ações e os perfis têm módulos separados. O identificador de sessão de um dispositivo difere do índice de jogador. A troca de jogador valida as alterações em conjunto. O gestor não presume que dois aparelhos iguais sejam o mesmo objeto.
4. [Controllers.qml](../../modules/quickintosh/controllers/Controllers.qml) compartilha estado e envia as solicitações. `ControllerScope` e `SpatialFocus` tratam foco e navegação interna. `ControllerPrompt` e `ControllerGlyph` representam a ação e a posição física. `GameKeys` edita os campos Qt.
5. A Ilha, a Central e os widgets consomem o mesmo estado. A correlação de bateria aproveita fontes SDL, BlueZ e UPower, quando disponíveis. Sensores e captura detalhada de entradas são sob demanda.

O [adaptador de entrada gerenciada](BACKENDS.md) é separado do processo SDL. Opera pelo D-Bus do sistema para a duração de um jogo configurado. O protocolo local de perfis não executa comandos.

## Ciclo da sessão

- `GameMode.qml` guarda a escolha de desempenho do desktop. [Gaming.qml](../../modules/quickintosh/gaming/Gaming.qml) coordena as janelas do console, a biblioteca e os serviços em segundo plano. `session_ui.py` descarrega as árvores da mesa ao entrar e volta a carregá-las ao sair.
- `GameActivation.qml` consulta `games.py identify` antes de construir a biblioteca. A identificação de uma janela já em foco usa um pedido separado de entrada. O compositor reconfere janela, PID, monitor e foco no momento da operação.
- [GameSession.qml](../../modules/quickintosh/gaming/GameSession.qml) mantém o assistente `gaming_session.py`. O [compositor](../../modules/quickintosh/gaming/compositor/QuickGaming.cpp) registra um único proprietário por sessão, acompanha a vida do processo por pidfd e captura a configuração anterior de desenho. A solicitação de desempenho via D-Bus é temporária e opcional.
- A política de apresentação filtra renderização e foco de janelas e layers. A superfície da shell precisa do namespace e do PID esperados. O sistema de bloqueio continua independente. É uma política de imersão local e não oferece isolamento de segurança contra programas maliciosos.
- `play.py` resolve de novo o ID e as opções antes de iniciar um programa. Argumentos são passados separadamente. Um jogo supervisionado recebe uma chave efêmera. Launchers compartilhados usam identidades específicas. Uma janela desconhecida aguarda escolha. O registro de recentes do QuickGaming começa com uma janela confirmada.
- `GameRunning.qml` mantém referências voláteis, valida a troca e pede fechamento normal. Após sair e voltar, apenas janelas ainda conhecidas e confirmadas pelo compositor podem ser recuperadas. O painel, o jogo e a navegação da biblioteca têm ciclos de vida separados.
- `GameCenter`, `GameShop`, `GameMusicHub` e `GameSocial` carregam páginas sob demanda. O player integrado publica MPRIS e compartilha a fila da Ilha. A fila de transferências, o player e a gravação têm processos próprios. A entrada e saída dos menus não equivale a encerrar o jogo.

## Transmissão

[GameCloud.qml](../../modules/quickintosh/gaming/GameCloud.qml) reúne configurações e destinos de execução. [cloud_catalog.py](../../modules/quickintosh/gaming/library/cloud_catalog.py) cruza títulos offline e reconstrói cada chave com provedor, conta, jogo e edição. O lançamento confere novamente a relação entre item e edição. Um bloqueio por provedor impede que uma troca de conta concorra com o player. A retomada reconhece a janela pelo PID do player e pelo instante em que o processo foi criado. O nome da janela sozinho não identifica uma transmissão.

[game_cloud.py](../../modules/quickintosh/gaming/library/game_cloud.py) processa os pedidos da interface. O cliente GeForce NOW usa o núcleo Rust e o player Qt do OpenNOW com dados próprios. O cliente Xbox usa o fluxo de dispositivo, consulta de títulos e negociação da sessão do Greenlight. O processo principal cuida do acesso e o renderizador isolado usa WebRTC com uma página local. A biblioteca e o renderizador não recebem credenciais da conta.

[GameStreamFocus.qml](../../modules/quickintosh/gaming/GameStreamFocus.qml) observa um socket local temporário por player. Ele separa a chegada de vídeo da liberação do controle. A camada de menu precisa do foco e da confirmação de estado neutro. Na desconexão, o roteamento volta ao estado protegido. As amostras de conexão chegam em mensagens independentes, só enquanto o player confirma vídeo com controle liberado. Cada amostra substitui a anterior. A interface descarta valores inválidos e limpa a medição se o estado mudar ou decorrerem 5,2 s sem atualização. Uma amostra nunca concede foco. Consulte [Jogar por streaming](STREAMING.md) para os limites da sessão.

## Dados

Os caminhos relativos abaixo ficam em uma subpasta `quickintosh/` da base XDG indicada. Os diretórios padrão são `~/.config`, `~/.local/state` e `~/.cache`.

| Base | Caminho | Conteúdo |
| --- | --- | --- |
| Configuração | `controllers-v3.json` | Perfis, regras, jogadores, ajustes por aparelho e mapas manuais. |
| Configuração | `games.json` | Atalhos, argumentos, metadados, perfis e opções por título. |
| Estado | `games.json` | Favoritos, itens ocultos e últimas aberturas. Usa `games-state.json` se a base coincidir com a configuração. |
| Estado | `downloads/catalog.sqlite` | Fontes, URLs, referências de bibliotecas importadas, fila e preferências de download. |
| Estado | `music/library.sqlite` | Índice musical, favoritos, listas e histórico local de áudio. |
| Estado | `players/` | Dados privados de perfil, identidade social, contatos, conversas, tempo em foco, fontes escolhidas e cópias. |
| Cache | `controller-photos/1`, `game-art/1`, `albums` | Imagens de produto, arte dos jogos, prévias e capas de álbum. |
| Cache | `game-capture/` | Segmentos temporários e gravações incompletas. Os vídeos salvos ficam em Vídeos/QuickGaming. |

Esses arquivos podem conter dados pessoais. Para diagnóstico, prefira o [relatório sanitizado](TROUBLESHOOTING.md). O catálogo de jogos é local. O uso de uma fonte, a conexão a amigos e a obtenção de mídia online exigem ações ou preferências próprias.
