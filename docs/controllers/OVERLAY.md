# Painel de jogos

Com a janela do jogo aberta no QuickGaming, use o atalho configurado para abrir o **Painel de jogos**. Na tela inicial, na biblioteca sem partida ativa e durante a preparação do jogo, o atalho não abre o painel. Também é possível chamar `quickintosh ipc call rice gamingOverlay` na sessão. O painel se abre sobre o jogo, com fundo escurecido para manter os comandos legíveis. Na mesa, há uma versão compacta.

Em **Social → Meu perfil**, consulte o tempo total e a atividade por jogo. O QuickGaming mede o tempo em que a janela esteve em primeiro plano. Menus dentro do jogo podem entrar na contagem. O catálogo mostra o tempo registrado quando há dados recentes para aquela edição. Em **Amigos → Ver perfil**, os tempos dependem do que o amigo compartilhou. Versões anteriores podem enviar apenas os nomes dos jogos.

## Quem recebe a entrada

A navegação integral por controle durante uma partida exige exclusividade comprovada. Com [entrada gerenciada](BACKENDS.md), **Guide** pede a troca de rota. Espere a confirmação antes de navegar. Em entrada direta, use teclado ou mouse no painel. O processo do jogo pode continuar recebendo botões físicos. Com [Steam Input](STEAM-INPUT.md), mantenha os atalhos sob responsabilidade de um único programa.

**Retomar** fecha o painel e devolve o foco ao jogo selecionado. Para sair do console, escolha **Sair do QuickGaming** e confirme. Para encerrar o jogo, escolha **Jogo atual → Encerrar jogo**. Se aparecer um pedido de confirmação do próprio jogo, resolva-o na janela dele.

## Capturas

1. Abra **Capturas**. O replay começa desligado. **Salvar replay** pede que você o habilite e escolha a duração. Ajuste o tempo de 5 segundos a 15 minutos. Use os botões superiores para saltar entre durações comuns. Escolha **Segundos** ou **Minutos** e use esquerda ou direita para o ajuste fino. Voltar descarta o ajuste pendente.
2. Volte ao jogo. O buffer começa vazio e acumula material enquanto a janela está em foco. Para salvar, volte ao painel e selecione **Salvar replay**. O aviso aparece depois que o QuickGaming salva e verifica o arquivo.
3. Para uma gravação contínua, escolha **Iniciar gravação**. Use **Pausar** e **Retomar** quando necessário. Em **Parar e salvar**, confirme o destino. Há também confirmação antes de descartar.
4. Acesse **Clipes de jogos** em **Mídia**, no painel de capturas ou pelo aviso de gravação. A galeria mostra os 250 clipes mais recentes disponíveis. Após uma interrupção, uma gravação manual com segmentos completos pode ser recuperada ou descartada. O replay temporário não vira arquivo permanente sem uma solicitação.
5. Na galeria, use o direcional para selecionar um clipe e confirme para assistir. Pause e avance ou recue cinco segundos. Em **Opções do clipe**, mude o nome de exibição, marque como favorito ou mova para a lixeira. A exclusão começa em **Cancelar**. Se o volume não aceitar a lixeira, o clipe permanece na pasta.
6. Em **Recortar clipe**, mude de uma extremidade à outra com os botões superiores. Use esquerda e direita para mover o ponto ativo. O ajuste fino usa décimos de segundo. Confira a prévia e confirme para salvar um novo vídeo. O intervalo mínimo é meio segundo. **Salvar uma cópia** exporta o arquivo inteiro para outra pasta e recusa substituir um arquivo existente.

Os nomes de exibição e favoritos são dados locais de cada vídeo. O arquivo original continua intacto durante edições. A faixa de prévia lê dez pontos do vídeo selecionado ao entrar no recorte. A faixa fica em memória e é liberada ao sair do recorte.

Em **Ajustes de captura → Salvar em**, escolha uma pasta com o controle. Use **Y** para confirmar a pasta atual. A galeria acompanha o local selecionado. **Usar pasta padrão** volta a Vídeos / QuickGaming. Os clipes existentes permanecem onde foram salvos. Encerre a gravação e desative o replay antes de mudar de pasta. Se uma unidade sair ou a pasta mudar, selecione o local novamente. O gravador preserva os trechos disponíveis de uma gravação manual interrompida.

O **Contador de gravação** começa desligado. Ative-o para ver no canto superior esquerdo o tempo registrado e o estado da pausa. O indicador também aparece na gravação. **Ocultar avisos na gravação** vem ligado e mantém os avisos na central durante a gravação e o replay. Ao desligar essa opção, os avisos autorizados podem aparecer no vídeo.

Ajuste resolução máxima, 30 ou 60 quadros por segundo e som do sistema. O áudio começa desligado. A opção de áudio usa o monitor da saída, que pode incluir música ou outras fontes audíveis. A gravação acompanha a tela do jogo. Os menus, o bloqueio e a saída suspendem a captação. A codificação consome CPU e espaço. A duração real depende do tempo já capturado e dos segmentos válidos.

## Música e som

Abra **Música** para controlar a reprodução, escolher o player e consultar **A seguir**. A fila usa o mesmo serviço da Dynamic Island. Cada player informa quais ações aceita. Uma fila indisponível pode significar que o player só oferece reproduzir, pausar e pular.

Na aba **Mídia**, o destaque acompanha o player ativo. Se ele estiver parado ou ausente, também é possível navegar pelos álbuns da biblioteca local sem iniciar áudio. Os atalhos para a coleção, a busca e os aplicativos de mídia mudam conforme o conteúdo disponível. As sugestões usam faixas da própria coleção.

O player integrado permite importar arquivo, pasta ou lista M3U, M3U8 e PLS. Pesquise faixas, artistas e álbuns, marque favoritas e gerencie listas. Escolha **Reproduzir a seguir** ou adicione ao fim da fila. Para arquivos locais, a capa pode vir dos metadados ou da pasta do álbum. A letra pode vir de um arquivo LRC ou TXT ao lado da faixa. A busca online de letras depende da preferência do serviço de letras.

No player, alterne entre **Agora**, **Letra** e **Fila** pelos botões superiores. Em letras sincronizadas, use o direcional para ler outros trechos. A seleção volta a acompanhar a faixa depois de uma pausa na navegação. Nas listas pessoais, use a ação de reordenar, mova a faixa com o direcional e saia do ajuste para retomar a navegação. A fila de reprodução só oferece reordenação quando o serviço permite.

A busca online de música consulta YouTube e SoundCloud. Links suportados também incluem Bandcamp. Os serviços podem restringir resultados ou reprodução. Salvar um item online na biblioteca registra a referência. Os controles de equalização em dez bandas, normalização, velocidade e temporizador pertencem ao player integrado. Em **Som**, ajuste a saída e o volume do sistema.

Quando a fila ou a lista de notificações tiver mais de uma página, use os botões superiores indicados ao lado do contador. Em um controle Xbox com o mapa padrão, **LB** volta e **RB** avança. No teclado, use **Page Up** e **Page Down**. A troca pelo controle posiciona o foco no primeiro item da página escolhida.

Em **Som**, use esquerda e direita para mudar o volume em cinco pontos percentuais. Selecione um aplicativo com áudio ativo e confirme para silenciá-lo ou reativá-lo. O controle afeta as saídas do aplicativo identificadas pelo PipeWire. O ganho do microfone e o comando para silenciá-lo são independentes. Ajustar o ganho mantém um microfone silenciado. A gravação de clipes com áudio usa a saída do sistema.

## Rede e dispositivos

Abra **Wi-Fi** ou **Bluetooth** pelo painel ou pelos ajustes do QuickGaming. Revise qual dispositivo está selecionado antes de confirmar, especialmente se estiver usando um controle sem fio.

- Escolha uma rede ou **Outra rede** para informar um nome oculto. O padrão para uma rede nova vale até a desconexão. Para guardar um perfil pessoal, ative a opção de lembrar a rede antes de conectar. A senha fica mascarada. Pressionar o analógico direito revela o texto por alguns segundos.
- O QuickGaming verifica a rede e o tipo de autenticação antes de trocar. Se a conexão anterior tiver mudado, selecione a rede novamente. Havendo uma conexão a preservar, a troca requer a proteção de reversão do [NetworkManager](https://networkmanager.dev/docs/api/latest/gdbus-org.freedesktop.NetworkManager.html). Se o serviço recusar a proteção, a troca é interrompida. Em caso de falha, o serviço tenta restaurar o estado anterior.
- Redes corporativas novas e perfis ambíguos exigem configuração na mesa. Um perfil já existente nunca é apagado ou regravado para tentar uma nova senha.
- Em Bluetooth, escolha um dispositivo pareado ou inicie a busca por acessórios próximos. Confira o nome antes de parear. O serviço do sistema pode exigir confirmação adicional. Ao fechar a página, o painel libera a descoberta que solicitou. Desconectar conserva o pareamento.

- A verificação de acesso à Internet consulta a conexão escolhida. Se a rede exigir autenticação em um portal, conclua-a pelo navegador na mesa. Uma conexão por cabo ativa pode ter conectividade diferente do Wi-Fi.
- Para esquecer uma rede, selecione o perfil pessoal correspondente e revise a confirmação. Para esquecer um acessório, confira o pareamento que será removido. Se o acessório for o único controle disponível, tenha outro método de entrada antes de confirmar. A seleção de saída e microfone depende da identificação da rota no PipeWire.

## Notificações, amigos e downloads

- Consulte **Notificações** mesmo com os avisos durante jogos desligados. **Não Perturbe**, a preferência de prévias e o silenciamento do contato limitam o que aparece durante uma partida. A opção **Ocultar avisos na gravação** também vale para avisos sociais.
- A caixa marca como lidos os avisos da página aberta. Abrir uma mensagem revela as ações disponíveis. Se chegar outro aviso, a seleção acompanha a mensagem e a ação escolhida. **Voltar** recolhe os detalhes.
- **Limpar tudo** pede confirmação. Os avisos recebidos depois do primeiro toque ficam na caixa. Para desistir, pressione **Voltar** ou aguarde a confirmação expirar. Ler o aviso de uma mensagem e abrir a conversa têm contadores independentes.
- Em **Amigos**, escolha um perfil local, nome e imagem. A rede é opcional. Para conectar, leia o aviso sobre a rede pública Tox. Outros participantes podem ver seu endereço IP. Compartilhe seu código somente com os contatos desejados. A conexão termina ao sair do QuickGaming.
- Uma foto de perfil ou contato cria uma cópia local de 384 × 384 pixels, com corte central e orientação corrigida. Sem foto, todos os perfis mostram a mesma silhueta monocromática. A foto não é enviada aos contatos. Apagar a foto da interface preserva o original. Em **Mensagens**, a lista só solicita trechos das conversas se a preferência de prévias permitir. Desligar as prévias mantém a leitura da conversa que você abriu.
- Em **Meu perfil**, personalize também o fundo com uma foto local ou arte da biblioteca. O QuickGaming prepara uma cópia de até 1920 × 1080 pixels. Os fundos e as respostas rápidas ficam neste dispositivo. Para trocar de perfil, feche os jogos. Remover um perfil exige confirmação e fica indisponível se houver jogos abertos ou cópias de segurança desse perfil.
- Em **Respostas rápidas**, use o atalho de edição para alterar o texto. Salve em branco para restaurar a sugestão original. Você pode revisar a resposta antes de enviá-la.
- Na tela inicial, desça além dos jogos recentes e dos favoritos para acessar a **Central de atividades**. Use esquerda e direita para escolher perfil, amigos, downloads ou música. Confirme para abrir.
- Nas opções de um amigo, escolha **Imagem de fundo** para personalizar o cartão de atividade e o perfil desse contato no dispositivo. A imagem fica no perfil local e pode ser removida. No seletor de arquivos, use esquerda para subir uma pasta e confirme para abrir a pasta ou escolher o arquivo.
- O perfil de um contato mostra os jogos e as conquistas que ele decidiu compartilhar. A capa vem da sua biblioteca quando o título é reconhecido. Um jogo listado em **Jogos recentes** não indica que a pessoa esteja jogando agora.
- Use pedidos de amizade, mensagens, respostas rápidas, silenciar, bloquear e remover conforme necessário. A entrega depende da conectividade entre os participantes. Em **Privacidade**, escolha se deseja compartilhar o jogo atual, o tempo de jogo total, a quantidade de jogos, os três títulos recentes com o tempo de cada um e as conquistas importadas. Os dados visíveis de um amigo vêm do perfil compartilhado por ele.
- **Downloads** dá acesso à fila durante o jogo. É possível mudar os limites, pausar e retomar sem voltar à loja. A [biblioteca](GAMING-MODE.md) explica as diferenças entre um download da fila e uma instalação pelo cliente de uma loja.

A tabela de compatibilidade e a validação em dispositivos reais ficam em [Hardware](HARDWARE-TESTS.md).
