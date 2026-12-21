# Jogar por streaming no QuickGaming

## Conectar uma conta

1. Abra **Ajustes → Jogos por streaming** no QuickGaming. A busca dos Ajustes também encontra o nome de cada serviço.
2. Selecione **GeForce NOW** ou **Xbox Cloud Gaming** e escolha **Entrar**. Se aparecer uma lista de parceiros, selecione o provedor da sua conta GeForce NOW.
3. Leia o QR com outro dispositivo ou abra o endereço exibido e informe o código. Confirme o acesso no site do provedor. Não compartilhe o código. Use **Voltar** para cancelar.
4. Aguarde a sincronização. Para atualizar depois de comprar um jogo, mudar de plano ou vincular outra loja, volte à conta e escolha **Sincronizar jogos**.

O QuickGaming mantém uma conta por serviço. Ao entrar sem um chaveiro compatível, confira o aviso de acesso temporário. Nesse caso, a próxima sessão do desktop exige novo login. Para trocar de conta, encerre a transmissão desse serviço e use **Desconectar conta**. Os jogos instalados continuam disponíveis.

## Escolher onde jogar

Use **Jogar** na tela inicial ou na biblioteca. Se o título também aparecer na loja, **Jogar** abre a mesma seleção. A opção de download continua nas ações da edição. Uma oferta externa sem correspondência segura com a biblioteca não ganha um atalho de streaming. Se houver uma única forma de abrir o jogo, ele inicia diretamente. Com mais de uma opção, **Onde jogar** mostra primeiro a instalação local e depois as edições das contas conectadas. No GeForce NOW, confira a loja da edição selecionada.

- O GeForce NOW precisa encontrar o jogo na biblioteca da conta, com a edição selecionada e a loja vinculada quando necessário. A verificação de acesso é repetida ao abrir. [Perguntas frequentes da NVIDIA](https://www.nvidia.com/en-us/geforce-now/faq/).
- O Xbox informa quais produtos a conta pode transmitir, inclusive títulos gratuitos elegíveis. A oferta varia conforme região, plano e catálogo. [Xbox Cloud Gaming](https://www.xbox.com/pt-BR/cloud-gaming).

O catálogo local permite navegar sem login a cada abertura. A rede é necessária para sincronizar e jogar. Uma capa, um nome semelhante ou uma cópia instalada não concedem acesso remoto. Edições ambíguas podem aparecer separadas. Desative **Exibir jogos na biblioteca** para ocultar as opções de streaming sem desconectar as contas.

## Ajustes compartilhados

| Onde | Preferências | Limite |
| --- | --- | --- |
| Qualidade do streaming | Limite de taxa de bits | O limite solicitado pode diferir da taxa entregue. |
| Estatísticas do streaming | Mostrar, posição, tamanho e opacidade do fundo | Válidas para os dois players. |
| Qualidade do streaming | Resolução, quadros por segundo, codec e HDR | GeForce NOW. Dependem do plano, da tela, do decodificador e do servidor. |
| Qualidade do streaming | Perfil H.264 e ajuste à tela | Xbox. A resolução e a taxa de quadros são negociadas pelo serviço. |
| Vídeo avançado | Decodificação, formato de cor, AMD FSR 1, nitidez e redução de ruído | GeForce NOW. H.264 e decodificação por software usam 8 bits e 4:2:0. AV1 usa 4:2:0. Nitidez e redução de ruído dependem do FSR. |
| Rede de streaming | Economia de dados, L4S, teste antes de jogar e região | GeForce NOW. Dependem da rede e do provedor da conta. O Xbox escolhe a região automaticamente. |
| Controles e áudio | Idioma, vibração, zona morta por analógico, troca de A e B no jogo, áudio em segundo plano e microfone | Valem na próxima abertura. O microfone começa desativado. O controle e o jogo precisam oferecer o recurso. |
| Controles e áudio | Teclado | No Xbox, permite usar teclas como botões. No GeForce NOW, define o layout do teclado. |
| Controles e áudio | Inicializador para controle | Solicita uma interface compatível, como Big Picture, se o inicializador remoto aceitar. |
| Jogos por streaming | Imagens dos jogos | Busca capa e fundo do título selecionado quando faltam na biblioteca. |

Para mudar de região, encerre a transmissão GeForce NOW e abra **Rede de streaming → Região do servidor**. A lista vem do provedor conectado. Use **Testar conexão** para medir o tempo de resposta HTTPS. Um traço indica que a medição não retornou um valor. O resultado ajuda a comparar regiões e pode diferir da latência durante a partida. Selecione **Automática** para devolver a escolha ao provedor.

## Durante a partida

Abra o painel pelo botão central e escolha **Biblioteca** para sair da tela do jogo. Use o indicador de jogos abertos para voltar. O QuickGaming aguarda a liberação dos controles pelo player antes de navegar. Ao retomar, solte os botões e centralize os analógicos. Para terminar, use a ação de fechar o jogo e confirme.

No painel, abra **Qualidade da conexão** para consultar os valores que o player consegue medir, como resolução, quadros por segundo, taxa de bits e latência de rede. Os números descrevem a transmissão. Os quadros por segundo do jogo no servidor e a latência completa até a tela não são medidos aqui. Valores antigos desaparecem quando o player deixa de enviar amostras.

Voltar à biblioteca mantém o player conectado enquanto o provedor permitir. O jogo remoto pode continuar em tempo real. Pause no próprio jogo quando possível. Um limite de sessão, queda de rede, inatividade ou uma decisão do serviço pode encerrar a partida. O QuickGaming não simula atividade nem garante que seja possível recuperar uma sessão encerrada.

A fila de conexão fica fora do tempo de jogo. O contador local considera a transmissão com vídeo em primeiro plano. O QuickGaming não recebe histórico de partidas, arquivos salvos, conquistas ou processos do computador remoto. As opções de Wine, Proton e cópia de dados locais pertencem à instalação local.

## Dados e solução de problemas

- Se uma edição desaparecer, sincronize a conta. Confira no serviço a região, a assinatura, a loja, os termos pendentes e a disponibilidade do jogo.
- Se o acesso expirar, desconecte a conta no QuickGaming e entre novamente. A conta do cliente independente é separada.
- Se o player estiver ocupado, retome ou encerre a transmissão desse provedor. Troca de conta e sincronização aguardam o encerramento.
- O índice de títulos e os ajustes ficam em `$XDG_STATE_HOME/quickintosh/streaming`. As imagens ficam em `$XDG_CACHE_HOME/quickintosh/stream-art`. O material temporário usa `$XDG_RUNTIME_DIR/quickgaming-streaming`. Os padrões XDG se aplicam quando os diretórios de estado e cache não são definidos.
- A interface usa os players e bibliotecas descritos em [Licenças](LICENSES.md). São integrações de terceiros. A seção de [testes](TESTING.md) separa os cenários privados da validação em contas reais.
