# Movimento do QuickGaming

O foco muda no primeiro comando. As artes podem levar mais tempo para assentar. O teste usa o mesmo percurso com e sem movimento e não controla as janelas da sessão pessoal.

## Sequência da revisão

| Elemento | Papel | Início | Duração | Movimento | Relação |
| --- | --- | --- | --- | --- | --- |
| Anel de foco | Principal | 0 ms | 280 ms | Segue o destino pelo caminho mais curto | O relevo do cartão acompanha a seleção |
| Ações | Apoio | 0 ms | 160 ms | Contraste e pressão | A ação selecionada responde imediatamente |
| Conteúdo de saída | Apoio | 0 ms | 280 ms | Recuo breve na direção de origem | Abre espaço para a decisão |
| Arte de fundo | Ambiente | 0 ms | 820 ms | Uma imagem cobre a outra sem quadro preto | Acompanha o cartão selecionado |
| Logotipo do jogo | Continuidade | 0 ms | 680 ms | Mantém a posição de partida e segue para o novo lugar | Acompanha a troca entre Início, aviso e abertura |
| Pergunta e explicação | Principal | 100 ms | 480 ms | Aproximação curta pela esquerda | Ocupam o espaço liberado pelas ações anteriores |
| Jogos abertos | Principal | 0 ms | 420 ms | A pilha lateral ocupa a fileira horizontal quando a lista abre | Cada capa mantém a identidade durante a viagem |
| Ações da nova página | Apoio | 170 ms | 420 ms | Sobem juntas | A decisão se torna visível junto da pergunta |
| Central da partida | Principal | 0 ms | 500 ms | Sobe da borda inferior | O degradê cresce por trás dos comandos |
| Painel lateral | Principal | 0 ms | 500 ms | Entra pela direita | A saída usa um caminho mais curto |
| Arte de abertura | Ambiente | 0 ms | 1 100 ms | Aproximação suave enquanto o jogo carrega | A identidade aparece antes do indicador de carregamento |

O movimento mais longo pertence à troca de cena em tela cheia. As ações não aguardam a animação. O encerramento não ganha um tempo mínimo artificial. A integração deve aguardar o evento da sessão.

## Referências que ficam paradas

- Os itens de uma mesma lista acompanham o painel inteiro para evitar uma entrada em cascata a cada visita.
- Relógio, bateria e avatar ficam no mesmo lugar durante a navegação lateral.
- O quadro do jogo fica parado quando o jogador abre a central.
- O texto da ação permanece legível ao mudar o foco.
- A preferência de movimento reduzido troca a posição diretamente e conserva a mudança de contraste.

### Abertura de um jogo

O fundo usa uma imagem do próprio título já disponível na biblioteca. A arte se aproxima durante 1.100 ms. O nome entra aos 87 ms e o indicador aos 300 ms. O tempo de animação não determina quando a janela do jogo recebe foco. Após 4,5 s aguardando uma janela, a mensagem muda. Ao revisar o resultado, confira também o fundo sem arte, a falha e o retorno ao mesmo título.

## Verificação

Para medir a passagem dos cartões sem gravar a sessão pessoal, use o [cenário de cartões e o comparador](TESTING.md#cartões-dos-jogos-em-execução). O estado de foco muda imediatamente. A mesma capa percorre a transição enquanto ainda pode receber comandos. O teste também percorre o caminho inverso.

Conferir na gravação a passagem de Início para o aviso e dos cartões verticais para a lista. A troca rápida de foco também precisa funcionar em sentido inverso. Conferir a volta ao jogo e a abertura da central sobre fundo branco. A leitura de tempo do vídeo da revisão depende do ambiente privado e não mede a latência de um controle físico.
