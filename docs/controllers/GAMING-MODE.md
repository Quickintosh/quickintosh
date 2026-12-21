# QuickGaming

Busque **QuickGaming** nos aplicativos. Com o botão central compatível e o atalho habilitado, segure **Xbox**, **PS** ou **Home** por 750 ms. Para usar outro atalho, abra as configurações de atalhos da shell. Também há uma chamada local para a sessão em execução.

```bash
quickintosh ipc call rice gaming
```

**Modo de jogo** na Central de Controle e **Super + Alt + G** reduzem os efeitos do desktop. O QuickGaming tem sua própria tela cheia, biblioteca, painel e otimizações temporárias. Ao sair em **Configurações → Sair do QuickGaming**, a sessão recupera o modo de desempenho anterior.

## Controle remoto e reprodução pela rede local

Em **Ajustes → Geral → Compartilhamento**, o **Servidor remoto** vem desligado. Ative para iniciar agora e nos próximos logins gráficos. A tela de login em terminal não é capturada. Desative para parar e cancelar o início automático. Use **Controle remoto → Opções** para escolher entradas, controle virtual, áudio, codificador e limite de taxa. As alterações reiniciam transmissões ativas.

No NixOS com firewall iptables, se a conexão estiver bloqueada, abra **Compartilhamento → Portas do Moonlight → Permitir** com o servidor ativo. A autorização administrativa libera apenas os fluxos de IPv4 privado até revogar ou reiniciar. A porta administrativa 47990 fica de fora.

No celular, emparelhe pelo PIN do Moonlight e abra **Desktop** ou **QuickGaming**. Escolha **Somente teclado**, **Somente mouse** ou **Somente controles** para restringir a entrada. Esses perfis ainda transmitem vídeo. O teclado, o touchpad e os botões virtuais são fornecidos pelo cliente. Para multiplayer, conecte vários controles ao mesmo cliente compatível e habilite a detecção de controles nele. O jogo também precisa aceitar multiplayer local. A emulação DualSense depende de acesso a `/dev/uhid`.


1. Em **Ajustes → Rede e dispositivos → Reprodução remota**, selecione **Iniciar transmissão**. Use uma rede confiável. A TV recebe a tela da sessão, o áudio e acesso aos comandos do PC, inclusive fora dos jogos.
2. Abra o [Moonlight](https://moonlight-stream.org/) na TV ou em um dispositivo compatível ligado a ela. Conecte o controle à TV. Se o PC não aparecer, adicione o endereço mostrado em **Computador**.
3. Selecione o PC no Moonlight. No QuickGaming, ajuste os quatro dígitos do PIN com esquerda e direita, confirme para avançar ou volte para corrigir e confirme **Emparelhar dispositivo**. Solicite o pareamento em uma TV por vez.
4. Selecione **QuickGaming** na TV. Comece com Ethernet, modo Jogo da TV e 1080p a 60 fps em H.264. Experimente HEVC se a TV decodificar por hardware.

O QuickGaming traz o Sunshine no pacote. O primeiro uso prepara um perfil próprio em `$XDG_CONFIG_HOME/quickintosh/tv` (por padrão `~/.config/quickintosh/tv`). Nenhuma edição de JSON é necessária. No modo temporário, sem conexão, fecha após cinco minutos. Depois que a última TV desconecta, há dois minutos para retomar. Enquanto houver uma transmissão ativa, não há limite de tempo. Para interromper antes, selecione **Encerrar transmissão**. As TVs continuam pareadas para a próxima vez. **Esquecer dispositivos** revoga os pareamentos e interrompe a transmissão. Desconectar o Moonlight não pausa nem fecha o jogo.

É preciso ter sessão gráfica ativa, monitor capturável, acesso a `/dev/uinput`, áudio funcional e rede sem isolamento entre clientes. O perfil solicita captura Wayland e permite seleção automática do codificador. O painel administrativo é local, o UPnP fica desativado e nenhum encaminhamento de porta no roteador é necessário. A configuração NixOS inclui regras para redes IPv4 privadas. Com firewall próprio, permita apenas na rede confiável TCP 47984, 47989, 48010 e UDP 47998–48000, 48002, 48010. Para descoberta, use mDNS ou informe o IP. No Arch, a preparação do host instala Avahi e a regra de acesso a controles virtuais. Verifique conflitos com outros servidores em `journalctl --user -u quickintosh-tv.service`.

## Navegação pelo controle

No Início e na Loja, pressione **↑** na primeira fileira para destacar a ação principal. **→** alcança as opções do jogo. Pressione **↑** novamente para chegar às abas. Na Biblioteca, **↑** passa pelo filtro antes de chegar ao topo.

Na barra superior, **←** e **→** movem o foco sem abrir uma página. Confirme para entrar, use **↓** para descer ou **Voltar** para retornar ao conteúdo. Os botões de ombro continuam trocando de seção diretamente. Na tela Social, **←** na lista de amigos acessa as ações do perfil.

## Entrada e retorno

Na primeira entrada pela biblioteca, escolha **Criar perfil local**, informe o nome e escolha uma imagem. A primeira configuração usa o registro local existente, preservando a atividade anterior. Em **Quem vai jogar?**, confirme seu perfil ou crie outro. A escolha volta a aparecer ao reabrir o QuickGaming. Se já houver um jogo reconhecido em primeiro plano, a entrada preserva a partida.

Durante a abertura, **B**, **Círculo** ou **Esc** permitem voltar à biblioteca. Antes do envio ao inicializador, o pedido pode ser cancelado. Após o envio, **Parar de esperar** libera a interface. A loja ainda pode concluir a abertura. O QuickGaming preserva os processos externos.

- Sem jogo em foco, a folha do Quickintosh acompanha a entrada na biblioteca. Em **Ajustes → Tela e som**, escolha a tela principal. Em **Ajustes → Sistema**, configure o atalho. O sistema respeita a preferência de movimento reduzido.
- Com um jogo identificável em foco, a entrada mantém a janela e mostra um aviso breve. A identificação usa o catálogo, a classe da janela e, quando disponíveis, o processo e o identificador da Steam. A shell não inicia uma segunda cópia.
- Jogos recém-abertos têm uma tela de carregamento com a arte disponível. Se a identificação automática falhar, selecione a janela que pertence ao jogo. Em **Opções do jogo → Inicialização** é possível configurar o ID da janela para a próxima abertura.
- O indicador superior informa o título atual e quantos outros jogos a sessão acompanha. Selecione-o para voltar ou solicitar o fechamento. Abrir um segundo jogo exige confirmação. O QuickGaming envia um pedido normal de fechar e respeita os diálogos do jogo.
- **Retomar** devolve o foco. Use a própria pausa do jogo antes de abrir o painel se quiser interromper a simulação. Uma sessão em segundo plano pode continuar recebendo entrada direta e usando recursos.
- O QuickGaming oculta janelas alheias e a interface normal da mesa, inclusive em outras telas. A tela de bloqueio mantém prioridade. A sessão libera o isolamento ao sair. A redução de efeitos e a suspensão de superfícies não encerram aplicativos pessoais.

Na tela de jogos em execução, selecione o título com o direcional. Com um jogo aberto, use a seta para baixo para acessar downloads, conquistas disponíveis, notificações e galeria. Ao confirmar o fechamento de uma janela em segundo plano, o QuickGaming restaura a janela e envia o pedido de fechamento para ela. Um diálogo do próprio jogo pode exigir uma resposta.

### Enquanto o jogo abre

A folha do QuickGaming acompanha a arte do título selecionado durante a inicialização. O QuickGaming solicita tela cheia e transfere o foco para a janela do jogo, inclusive quando ela substitui uma janela temporária da Steam. Jogos que já estavam abertos mantêm o modo de exibição anterior. Se a animação estiver desativada, a biblioteca permanece visível até a troca. Depois de 15 segundos, o seletor só aparece se houver janelas para identificar. Se o jogo não aparecer em 45 segundos, o QuickGaming oferece opções de recuperação. A animação respeita a redução de movimento. Um erro de abertura permite voltar à biblioteca ou revisar as opções do título quando a configuração está disponível. Um pedido de abertura não conta como tempo jogado.

## Ajustes com o controle

Abra a engrenagem. No mapa padrão do Xbox, **Y** busca opções pelo nome e **X** abre o perfil na primeira página. A busca ignora acentos e apenas posiciona o foco no resultado escolhido. Aplique a opção com um novo comando. **B** retorna à opção anterior. Para voltar à mesa, selecione **Sair do QuickGaming**.

Em **Rede e dispositivos**, há detalhes em [Painel de jogos](OVERLAY.md). Em **Tela e som**, ajuste saídas e entradas do sistema, volume por aplicativo e o equalizador do player integrado. Em **Capturas e notificações**, escolha o canto da tela, a duração dos avisos e os tipos permitidos durante o jogo.

### Tela e som

Escolha a tela usada na próxima entrada em **Tela principal**. **Ajustar à TV** reduz a área da interface até mostrar os quatro cantos. Use o direcional, **X** para restaurar 100% e **A** para confirmar. **B** descarta o teste. Essa margem também se aplica aos avisos e ao indicador de gravação. O jogo mantém sua resolução.

A resolução e a taxa de atualização são configurações da tela atualmente em uso no compositor. Altere-as com os jogos fechados. O QuickGaming oferece os modos anunciados pela tela e tenta preservar a frequência ao mudar de resolução. Há 15 segundos para escolher **Manter**. **Reverter** fica em foco por segurança. A reversão automática é responsabilidade de um processo independente. Manter a imagem também afeta a mesa. Uma mudança de configuração em andamento na mesa impede outra prévia simultânea.

### Botões e digitação

- Em **Personalização → Botões na tela**, deixe a seleção automática ou escolha uma família, posição dos botões ou teclado. A identificação e o teste de entradas continuam usando o dispositivo real.
- Em **Sistema → Idioma e região**, altere o idioma do Quickintosh e o relógio de 12 ou 24 horas do QuickGaming. Uma mudança de idioma também vale para a mesa.
- Em **Acessibilidade → Teclado virtual**, escolha o idioma de digitação e o layout QWERTY, QWERTZ ou AZERTY. O idioma das teclas pode ser diferente do idioma da interface. Teste o teclado sem salvar o texto. A capitalização automática ignora senhas e endereços marcados como minúsculos. A repetição do comando de apagar é compartilhada com a mesa.

## Biblioteca

Os botões de ombro percorrem **Início**, **Biblioteca**, **Loja**, **Mídia** e **Social**. A engrenagem abre os ajustes. A partir de Início, o botão de ombro esquerdo faz o mesmo. Os atalhos do rodapé acompanham a família e o perfil do controle.

- Em **Início**, use o direcional vertical para alternar entre jogos recentes e favoritos quando houver favoritos. **Opções do jogo** abre os ajustes do título selecionado.
- Em **Biblioteca**, a busca e os filtros aceitam o controle. Filtre por instalação, favoritos, origem, categoria, coleção e compatibilidade declarada com controle. Jogos sem informação de compatibilidade ficam fora desse último filtro. Redefina os filtros para recuperar a lista completa.
- Em **Organizar → Visualização**, escolha pôsteres ou capas horizontais, a densidade e as preferências de artes e vídeos. Os pôsteres são o padrão das novas configurações.
- Em **Organizar → Opções do jogo**, escolha **Ocultar da biblioteca**. O jogo sai das listas principais e continua instalado. Em **Organizar → Ocultos**, selecione o título e escolha **Restaurar na biblioteca** no menu. Para ocultar um jogo aberto, feche-o primeiro.
- Em **Organizar → Coleções**, crie uma coleção com o jogo selecionado. Em **Jogos na coleção**, altere a participação de cada jogo. A exclusão pede confirmação e mantém instalados os jogos e seus arquivos. Os membros temporariamente ausentes permanecem vinculados pelo identificador.
- Em **Organizar → Adicionar jogo**, use uma biblioteca de loja, um aplicativo instalado, um executável ou uma pasta. Para emuladores, informe também a pasta de jogos e as extensões. Cada arquivo compatível ganha uma entrada e o caminho segue como último argumento.
- Em **Mídia**, abra a [galeria de clipes](OVERLAY.md#capturas) ou escolha os aplicativos de entretenimento. O tempo desses aplicativos fica fora da atividade de jogos.

### GeForce NOW e Xbox Cloud Gaming

Em **Ajustes → Jogos por streaming**, conecte uma ou ambas as contas. **Jogar** oferece a instalação local e as edições sincronizadas em **Onde jogar**. O [guia de streaming](STREAMING.md) explica os limites de acesso, o que acontece ao voltar à biblioteca e quais opções cada serviço aceita.

### Ajustes por jogo

O botão de menu em **Início** ou **Organizar → Opções do jogo** na biblioteca abre o editor. Confira o provedor e os dados locais em **Informações e origem**. Em **Inicialização**, o seletor de arquivos aceita o controle. Use **Editar como texto** para informar o caminho diretamente. Cada linha de argumentos constitui um argumento. O editor mantém as alterações ao trocar de seção. **Salvar** exige confirmação. Se sair com mudanças, escolha entre continuar, salvar ou descartar.

Em **Argumentos**, adicione ou edite um item por vez. Em **Trocar ordem**, use cima e baixo, confirme para manter a nova posição ou volte para cancelar. Em **Variáveis de ambiente**, escolha uma sugestão ou digite um nome permitido e depois o valor. Para colar várias linhas, selecione **Editar como texto**. O programa recebe os argumentos individualmente, sem interpretação pelo shell.

Em **Controle**, pressione **A** no perfil para ver as opções ou use esquerda e direita para percorrê-las. **Automática** usa a seleção do gerenciador. Com um controle disponível, **Editar perfis** abre o painel do dispositivo. **B** devolve o foco ao editor com as alterações ainda em rascunho. A seleção é aplicada ao iniciar o jogo.

O roteamento **Direto** preserva as entradas originais. Para aplicar um mapa do jogo a um executável local, escolha **InputPlumber**. O QuickGaming verifica a exclusividade antes da abertura. **Redefinir mapeamento** exige confirmação e afeta somente o mapa daquele jogo. Os layouts do Steam Input continuam na Steam. A intensidade de resposta do QuickGaming controla os efeitos da interface. Cada jogo gerencia a própria vibração.

| Tipo | Opções |
| --- | --- |
| Executável local | Nativo, Wine ou Proton via UMU, prefixo, argumentos e ferramentas compatíveis instaladas. |
| Steam | Método disponível, instalação do GE-Proton no destino Steam e acesso às propriedades do cliente. Escolha a ferramenta de compatibilidade do jogo na Steam. |
| Outros launchers | O QuickGaming usa o identificador ou atalho reconhecido. Opções exclusivas do provedor permanecem no cliente. |
| Jogo com entrada gerenciada | Configure as saídas e confira a [exclusividade](BACKENDS.md) antes de iniciar. |

A instalação do GE-Proton exige solicitação, rede, espaço livre e soma de verificação da versão. O modo automático do UMU pode obter componentes na primeira execução. Uma versão ausente precisa ser corrigida para abrir aquele jogo.

### Imagens e prévias

Escolha capa, faixa, fundo, logotipo ou vídeo local. Para arte online, confira o App ID. O download automático de arte e as prévias em vídeo começam desligados. Em **Configurações**, altere a exibição dos fundos, o atraso, a repetição, o tamanho das capas e o modo de pôsteres. A limpeza do cache de arte mantém arquivos locais e jogos. A disponibilidade depende dos recursos publicados para cada título.

## Loja e downloads

1. Em **Loja → Opções da loja → Bibliotecas das lojas**, atualize a leitura local do Heroic ou importe a lista da Steam em JSON. A importação aceita a estrutura de [GetOwnedGames](https://partner.steamgames.com/doc/webapi/IPlayerService#GetOwnedGames) com `response.games`, `appid` e `name`. O QuickGaming dispensa credenciais de loja.
2. Em **Fontes de download**, escolha o JSON local ou forneça um endereço HTTPS. Confira origem, quantidade e exemplos antes de confirmar. Só use fontes em que confia e conteúdos que tem autorização para baixar.
3. Abra o título. A primeira opção pode ser **Jogar** quando ele já está instalado. Por padrão, as bibliotecas de contas precedem as fontes. Um atalho ou um ID de arte não comprova que a conta tem o jogo. Confira o provedor e o domínio.
4. A instalação pela loja abre o cliente correspondente na mesa, com confirmação. Essa saída fica indisponível enquanto há um jogo rodando. As transferências da fila interna podem continuar durante a partida.
5. Em **Downloads**, acompanhe fila, velocidade e destino. É possível priorizar, pausar, retomar ou cancelar. Ajuste pasta, paralelismo e limite durante jogos. Remover o registro da fila preserva arquivos baixados. A conclusão de uma transferência não instala nem executa o conteúdo.
6. Use os botões superiores para alternar as páginas da fila. Com dois ou mais itens aguardando, escolha o item e use o atalho de reordenação e o direcional. O gráfico mostra a velocidade observada no último minuto. O espaço livre corresponde ao sistema de arquivos da pasta escolhida. A estimativa de tempo depende do tamanho conhecido e da velocidade medida.
7. Em **Opções**, defina os horários em intervalos de 15 minutos. É possível escolher um intervalo que atravesse a meia-noite. A programação funciona enquanto o serviço da fila estiver rodando. O filtro da Steam usa os jogos da lista importada.
8. Confira os arquivos. Quando aplicável, extraia ZIP ou TAR e escolha o executável para adicionar à biblioteca. Instaladores e arquivos de terceiros exigem sua própria avaliação de procedência.

### Filtros, lista de desejos e prioridade

Em **Loja → Opções da loja → Filtros**, combine a disponibilidade com uma biblioteca ou fonte ativa, a lista de desejos e a ordem alfabética. **Nas minhas contas** consulta as listas importadas. **Para baixar** exige uma origem disponível e exclui os títulos já instalados. Aplique as alterações para ver o resultado ou volte para abandonar a edição. **Limpar filtros** também limpa a busca.

Na loja, use o atalho **Lista de desejos** para marcar ou desmarcar o jogo selecionado. Abra a lista pelas opções da loja. A confirmação sobre um pôster mostra as opções disponíveis para aquele jogo. Para remover um item da lista, use o mesmo atalho. Voltar leva ao catálogo completo.

Em **Ajustes → Biblioteca → Ordem das origens**, selecione a origem, use o direcional para mover e confirme. Voltar cancela a mudança. **Priorizar minhas bibliotecas** mantém as fontes abaixo das contas. Desative a preferência para mover as fontes acima de uma loja. A ordem afeta apenas a apresentação das alternativas disponíveis e cada transferência continua exigindo confirmação.

Na prévia da fonte, confira os links diretos, os links magnet e os itens ignorados. As capas usam a arte que já está no computador. Os detalhes da transferência indicam se a origem forneceu uma soma SHA-256, se a verificação é do BitTorrent ou se não foi informada. Uma soma fornecida pela própria fonte ajuda a detectar falhas na transferência. Escolha a procedência antes de executar o conteúdo.

Uma fonte contém `name` e uma lista `downloads`. Cada item tem `title` e `uris` com alternativas HTTPS ou magnet. Pode conter `steamId`, `fileSize`, `uploadDate` e `sha256`. Um exemplo de estrutura com endereço reservado para documentação segue abaixo.

```json
{
  "name": "Catálogo de demonstração",
  "downloads": [
    {"title": "Meu jogo", "uris": ["https://example.org/meu-jogo.zip"]}
  ]
}
```

A fila também aceita link direto HTTP, HTTPS ou magnet e arquivos locais de torrent e Metalink. A interface pede confirmação para uso de pares. A disponibilidade de pausa e retomada depende da origem. Não coloque senhas ou tokens nas fontes. O catálogo fica no perfil local.

## O que o QuickGaming consegue medir

**Última abertura** utiliza a janela observada de um jogo iniciado pelo QuickGaming ou um registro local do provedor. A simples entrada com um jogo já em andamento não altera a data local. **Tempo em foco** soma intervalos em que o QuickGaming viu o jogo em primeiro plano. Abrir a biblioteca, bloquear ou sair interrompe a contagem. Não há placares, histórico de partidas ou leitura automática de progresso.

- Para consultar conquistas, use **Atividade local → Fontes locais**. Selecione um arquivo compatível JSON ou XML. Uma contagem da Steam só é vinculada pelo App ID. O primeiro carregamento não dispara avisos antigos. O alerta de uma conquista requer uma mudança observada no mesmo arquivo, de bloqueada para desbloqueada.
- Para copiar dados, escolha explicitamente a pasta do jogo. Depois dessa escolha, **Cópias da pasta** permite criar uma cópia ou ativar a opção de copiar ao fechar. A opção começa desligada. Fechar o QuickGaming não equivale a fechar o jogo.
- Para restaurar, feche o jogo e confira a pasta de destino e a data. O sistema cria uma cópia do conteúdo anterior e verifica os arquivos. Desvincular a pasta mantém as cópias existentes. A operação trabalha com arquivos locais e não interpreta o formato de um save.

Consulte [Painel de jogos](OVERLAY.md) para captura, fila de música, amigos e privacidade e [Diagnóstico](TROUBLESHOOTING.md) para falhas de abertura.
