# Botões e remapeamento

Há três destinos para alterações de entrada. Confirme o destino antes de salvar.

| Onde configurar | O que muda |
| --- | --- |
| **Controles de jogos → Botões → Mapeamento manual** | Como o Quickintosh interpreta os botões, a cruzeta, os gatilhos e eixos desse dispositivo. |
| **Botões → Ações do Quickintosh** | Qual ação da interface o gesto executa no perfil ativo. |
| **Detalhes do jogo → Entrada gerenciada** | Saídas para um jogo específico, quando o serviço opcional consegue garantir a rota. |

Uma alteração nos Ajustes não grava na memória do controle nem reconfigura automaticamente um jogo direto.

## Descobrir uma entrada

Selecione a posição no desenho, use a lista ou escolha **Identificar ao pressionar → Detectar**. Pressione o botão e solte. A identificação consome a pressão e a soltura. Ela também termina quando você cancela ou fica dez segundos sem fornecer uma entrada.

As posições físicas são independentes dos nomes impressos. Se o desenho ou os símbolos não corresponderem ao controle, confira o layout em **Geral**. Alterar a ilustração não cria uma entrada que o driver não forneceu.

## Escolher uma ação

Em **Ações do Quickintosh**, selecione o gesto e depois a ação. Teste a alteração antes de confirmar. Use a ação de restaurar para remover só a regra daquele gesto. Um aviso de ação compartilhada pode indicar que dois botões farão a mesma coisa.

- **Pressionar** usa a ação normal. A ação curta aguarda a decisão quando o mesmo botão também tem uma ação longa ou dupla.
- **Manter pressionado** usa 560 ms por padrão. A janela de dois toques começa quando o primeiro é solto e dura 260 ms por padrão. Em **Acessibilidade → Tempo do gesto**, ajuste a pressão longa de 300 a 1.600 ms e o toque duplo de 150 a 650 ms. O atalho padrão para abrir o QuickGaming continua com 750 ms.
- Em **Combinação**, configure **Segurar primeiro** e escolha o segundo botão. Solte os dois antes de testar outra combinação.
- Para usar uma segunda camada, escolha **Modificador de camada** como ação curta de um botão. Em outro, configure a ação da segunda camada. **Modificador persistente** permite usar essa ação sem segurar o modificador.
- **Menu radial** e **Menu virtual** abrem atalhos para superfícies da shell. **Próximo perfil** troca a seleção temporária quando há perfis disponíveis.

### Usar com uma mão

Em **Navegação → Acessibilidade → Usar com uma mão**, ajuste cada alternativa ou use **Modo com uma mão** para testar as três juntas. Na alteração conjunta, confirme em até 15 segundos.

- Em **Combinações em sequência**, solte o primeiro botão e pressione o segundo dentro do intervalo de dois toques. Um botão diferente encerra a sequência. A forma simultânea continua funcionando.
- Em **Dois toques em vez de segurar**, pressione duas vezes um botão com uma ação longa configurada. Se houver uma atribuição explícita para dois toques, ela tem prioridade. O atalho padrão do botão Guia fica independente dessa opção.
- **Modificador persistente** mantém a segunda camada até a próxima ação dessa camada ou até um segundo toque no modificador.

### Recuperar navegação

Abra **Navegação → Atalhos de recuperação → Usar padrão seguro**. O ensaio restaura os botões básicos, remove as combinações que os reservam e recupera os tempos, o sentido e o limiar da navegação. A calibração, os ajustes de resposta, a vibração, a luz, os sensores e os demais perfis permanecem salvos. Confira o nome do perfil antes de confirmar, pois ele pode ser compartilhado entre controles. Voltar ou esperar 15 segundos descarta a mudança. Use **Perfis → Restaurar padrões** caso queira testar uma restauração completa do perfil ativo.

As saídas da interface terminam em ações semânticas. Uma ação não é reenviada como outra entrada física. O importador rejeita saídas desconhecidas e combinações que usam o mesmo botão como parceiro.

### Ações do QuickGaming

Quando o gerenciador anuncia suporte, a lista inclui início, captura de tela, salvar replay, reprodução ou pausa da música, faixa anterior, próxima faixa e teclado virtual. A disponibilidade depende da página e da atividade em curso. A primeira tentativa de salvar um replay com o recurso desligado abre a confirmação de ativação. Não existe conteúdo anterior à ativação do buffer.

Durante a prévia, use os comandos de confirmação indicados na tela. A prévia pode manter os botões anteriores para que uma troca incorreta não impeça o retorno. Se o prazo de 15 segundos se esgotar, escolha editar novamente ou concluir com a configuração restaurada.

## Corrigir o mapa físico

1. Abra **Mapeamento manual**. Em um joystick sem mapa, o editor já fica disponível.
2. Selecione a posição de destino. Detecte uma entrada pressionando um botão, acionando uma direção da cruzeta ou movendo um eixo. Para escolher manualmente, use **Entrada**.
3. A lista admite eixos completos, invertidos e metades positivas ou negativas. Atribuir a mesma entrada a outro destino desfaz o vínculo anterior. As duas metades independentes de um eixo podem servir a comandos distintos.
4. Atribua as posições inferior e direita. Use **Testar**, confirme com os botões anteriores ou use **Cancelar**. A alteração expira em 15 segundos. **Restaurar mapeamento** retorna à base disponível do SDL.

O mapa personalizado vale para a instância identificada. A base complementar usa apenas a entrada Linux do GUID exato. O mapa padrão do SDL continua como alternativa. Consulte [atualização da base](LICENSES.md).

## Teclado, mouse e saídas de jogo

Na ficha do jogo, a entrada gerenciada permite escolher botões, eixos, sinais direcionais, gatilhos, teclas com modificadores, botões do mouse, movimento, rolagem e cursor. O editor restringe as opções à origem selecionada e o serviço verifica as capacidades do destino. Guide é reservado para o painel. O caminho direto permanece disponível quando o [serviço opcional](BACKENDS.md) não pode assumir o controle com segurança.
