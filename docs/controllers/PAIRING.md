# Conexão e jogadores

Abra **Ajustes → Controles de jogos**. Sem um controle conectado, use **Ajuda para conectar**. Se já houver um controle, escolha **Conectar um controle**. O aplicativo não liga o Bluetooth nem emparelha dispositivos em segundo plano.

| Conexão | Como conectar | O que conferir |
| --- | --- | --- |
| USB | Conecte um cabo de dados diretamente ao computador. | Nome, jogador e resposta no desenho. Se apenas carregar, teste outro cabo de dados ou outra porta. |
| Bluetooth | Ative o modo de emparelhamento indicado pelo fabricante. Abra **Bluetooth**, escolha o nome do controle e confirme. | Volte à lista. O percentual aparece se o dispositivo ou o serviço de energia informá-lo. |
| Receptor | Conecte o receptor e use os controles de emparelhamento do receptor e do gamepad. | Confira o modo do aparelho e o driver. Uma indicação genérica de conexão sem fio pode ser a única informação fornecida. |

## Primeira configuração

Escolha **Configurar controle** para abrir o assistente. Ele permite rever a identificação e o desenho, testar ou atribuir botões, medir o centro e o alcance dos eixos, testar a vibração disponível, selecionar o perfil e decidir sobre a navegação da mesa. Avance pelos itens desejados ou pule uma etapa. Revise antes de salvar.

Se o joystick não possuir mapa, siga a ordem indicada e solte cada botão após pressioná-lo. O assistente pede pelo menos as posições inferior e direita para testar um novo mapa. Um conjunto incompleto pode ser limpo. Durante o teste, confirme com o método anterior ou use o mouse ou teclado. A proposta expira após 15 segundos. Reabra o assistente a qualquer momento a partir da página do aparelho.

## Modelos e conexão no QuickGaming

Em **Controles e jogadores**, abra o controle e escolha **Geral**. Selecione o nome para editar o apelido com o teclado virtual. **Voltar** cancela a edição. Salvar o nome em branco restaura o nome informado pelo dispositivo.

Em **Disposição dos botões**, navegue pelas fotos com o direcional. Os botões de ombro trocam de página. Use **Automática** para voltar à detecção ou **Genérico** para indicar apenas a posição dos analógicos. No assistente, **Escolha o modelo** abre a mesma grade. A escolha só passa a valer depois de salvar o assistente.

Para adicionar um controle, escolha **Parear**. A tela mostra dispositivos que anunciam nome ou tipo de controle. **Abrir Bluetooth** inclui os demais. A entrada **Como conectar** traz exemplos de botões para [DualSense](https://www.playstation.com/pt-br/support/hardware/accessories/), [DualShock 4](https://www.playstation.com/en-us/support/hardware/accessories/), [Xbox com Bluetooth](https://support.apple.com/pt-br/111101) e [Switch Pro](https://www.nintendo.com/au/support/articles/how-to-pair-the-nintendo-switch-pro-controller/). Consulte o manual da sua revisão para outras combinações. A identificação do modelo pelo nome serve apenas para sugerir uma foto. O acesso à configuração exige a entrada detectada pelo gerenciador.

A ação **Desconectar** aparece quando há uma única correspondência entre o controle Bluetooth e um dispositivo conectado e pareado. A ação pede confirmação, mantém o pareamento e não apaga as preferências. Em caso de dúvida, confira os aparelhos no menu Bluetooth.

## Joy-Cons

Em **Ajuda para conectar → Controles Joy-Con**, escolha um responsável pela combinação.

| Opção | Comportamento solicitado |
| --- | --- |
| Separados | O SDL recebe a instrução de manter os lados individuais. É o padrão. |
| Combinar pelo SDL | O backend HIDAPI do SDL pode combinar um lado esquerdo e um direito compatíveis. |
| Serviço externo | Use quando joycond ou InputPlumber já cuidar da combinação. O gerenciador desativa a combinação e o driver HIDAPI de Joy-Cons na própria instância. |

A escolha vale na próxima inicialização do gerenciador. Salve seu trabalho e faça a transição em uma próxima sessão conveniente. Verifique o resultado nos dados do controle. O formato do desenho não comprova que o driver tenha unido os lados. Quando uma fonte composta externa torna a propriedade ambígua, o Quickintosh bloqueia navegação e feedback sobre as fontes Joy-Con envolvidas. A troca foi exercitada com descritores virtuais. A combinação física continua em [validação](HARDWARE-TESTS.md).

## Partida local

No QuickGaming, use **Trocar ordem** e indique a nova posição. Se outro jogador a ocupar, confira os dois controles antes de confirmar a troca. **Navegação** muda quem controla os menus, preservando a ordem. Se um participante sair durante a confirmação, escolha de novo.

Em **Geral → Número do jogador**, escolha a posição. Se estiver ocupada, os dois jogadores trocam de lugar. Isso organiza os dispositivos do Quickintosh. Cada jogo ou serviço externo pode fazer sua própria atribuição.

Em **Navegação → Assumir controle**, transfira o foco para outro jogador elegível. A escolha de um controle para inspeção é independente da posse da navegação. Solte botões e centralize os analógicos ao trocar de jogador. O primeiro controle a navegar assume a rota quando ela ainda está livre.

A posição é reaproveitada na reconexão quando a identidade e a disponibilidade permitirem. Para controles idênticos sem identidade persistente, confira o jogador e o perfil depois de reconectar. Se disponível, use **Identificar** na Central de Controle para localizar o aparelho por um pulso breve. O Quickintosh não aplica torque a volantes.
