# Navegar pelo Quickintosh

A biblioteca responde ao controle assim que você abre o **QuickGaming**. Para navegar também na mesa, ative **Navegar no Quickintosh com controle** em **Controles de jogos**. Essa opção começa desligada. Ela também está no módulo de controles da Central de Controle.

## Chegar às superfícies

Abra **Botões**, escolha um botão livre e associe **Menu radial** ou **Menu virtual**. Confirme a atribuição e saia dos Ajustes. Também é possível atribuir um destino direto, por exemplo Spotlight. O editor tem [combinações, duas camadas e gestos](MAPPING.md). Evite usar o botão central quando outro programa já depende dele.

- Abra o menu com o botão escolhido. Use o direcional e confirme o ícone desejado. Os botões superiores trocam o grupo. **Mais** mostra os outros destinos da roda. O segundo menu pode ser usado em lista.
- Os destinos incluem QuickGaming, Central de Controle, Spotlight, notificações, Dock, Controles de jogos, Launchpad, seletores de aplicativos e de janelas, Dynamic Island, menus de aplicativos, widgets, galeria de widgets, menu do sistema e Ajustes.
- Use a ação de contexto em um item compatível para abrir seu menu. Volte um nível de cada vez nos submenus, diálogos e painéis. O foco anterior é recuperado enquanto o item continuar disponível.
- Na mesa sem uma superfície ativa, somente o botão central e as ações de sistema configuradas podem abrir destinos. Em um jogo com entrada direta, a navegação comum da shell fica suspensa. Se o atalho estiver habilitado, segurar o botão central em um controle elegível ativa o QuickGaming. Durante o bloqueio, as ações ficam suspensas.

## Comandos

| Entrada de fábrica | Ação |
| --- | --- |
| Cruzeta ou analógico esquerdo | Escolher o item na direção indicada |
| Analógico direito | Rolar pelo conteúdo ou mover o cursor interno quando habilitado |
| Posição inferior e posição direita | Confirmar e voltar, respectivamente. Podem ser trocadas. |
| Posição esquerda ou Menu | Abrir uma ação contextual, quando disponível |
| Posição superior | Buscar ou executar a ação alternativa da tela |
| Botões superiores | Alternar abas, áreas ou itens conforme a tela |
| Gatilhos | Avançar ou recuar em blocos ou trocar categoria |
| Guide, Home ou PS | Abrir o [Painel de jogos](OVERLAY.md) se a rota permitir |
| Manter Guide, Home ou PS por 750 ms | Abrir o QuickGaming, inclusive com a navegação da mesa desativada. Depende do [responsável pela entrada](STEAM-INPUT.md) e do perfil. |

Em seletores e barras, esquerda e direita ajustam o valor. Quando confirmar inicia um ajuste, voltar encerra o ajuste antes de fechar a tela. Se habilitar o cursor, o foco segue o alvo indicado ao confirmar. Ele fica restrito à superfície do Quickintosh. Para voltar ao foco direcional, mova a cruzeta.

A biblioteca associa os símbolos à posição da entrada e às regras de toque do perfil. O desenho e os rótulos físicos podem mudar conforme fabricante e layout. Usar o teclado físico ou clicar com o ponteiro muda as indicações. Solte os botões, volte os analógicos ao centro e aguarde a nova tela antes de retomar a navegação.

## Escrever

O teclado da shell atende à busca da biblioteca, ao editor de jogos, ao Spotlight e aos campos compatíveis dos Ajustes e dos painéis. Escolha um campo editável e confirme. A caixa de busca também pode ser aberta pela ação de pesquisa.

| Entrada | Edição |
| --- | --- |
| Direcional e confirmar | Escolher e digitar uma tecla |
| Posição esquerda | Apagar seleção ou caractere anterior |
| Posição superior ou Shift | Alternar caixa. Na tela de símbolos, o botão superior retorna às letras. |
| Select ou tecla 123 | Alternar letras e números ou símbolos |
| Botões superiores | Trocar entre português brasileiro, inglês e espanhol |
| Cliques dos analógicos | Mover o cursor de texto |
| Gatilhos | Esquerdo insere espaço. Direito cria uma linha em campo multilinha ou conclui. |
| Voltar, Menu ou Concluído | Fechar o teclado |

O teclado edita campos Qt da própria shell. A pesquisa local filtra conforme você digita. Não há envio de texto para uma conta ou serviço de sugestões. Para mapear teclas num jogo compatível, consulte [saídas gerenciadas](BACKENDS.md).

## Acessibilidade e recuperação

Em **Navegação**, escolha o jogador que navega, ajuste o limiar do analógico e a opção de cursor. Em **Acessibilidade**, ajuste confirmar e voltar, modificador persistente, atraso e intervalo da repetição, apagar ao segurar, movimento, contraste e transparência. O tamanho de texto vem dos Ajustes de acessibilidade da shell. O intervalo de repetição diminui após 1,5 s de pressão contínua e respeita o mínimo de 40 ms.

No editor, o botão físico da direita mantido por aproximadamente 850 ms fornece uma saída independente da ação configurada. Durante a identificação do botão, o próximo toque é uma amostra. A identificação termina após dez segundos sem entrada. Esc, o mouse e outro controle apto continuam disponíveis. Uma proposta de mudança crítica volta ao estado anterior se não for confirmada em 15 segundos.
