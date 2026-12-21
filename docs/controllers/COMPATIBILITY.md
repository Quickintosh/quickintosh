# Compatibilidade de controles

Confira o nome, o tipo de entrada e os recursos em **Ajustes → Controles de jogos → Informações**. Uma imagem identifica a disposição dos botões. A lista de recursos vem do que o sistema detectou no dispositivo e na conexão atual.

| Família ou formato | Seleção de imagem e identificação | O que conferir |
| --- | --- | --- |
| Xbox | Xbox 360, Xbox One, Xbox Wireless, Elite Series 2 e Adaptive | Gatilhos separados, botão central, paddles e vibração de gatilhos dependem do modo e do driver. |
| PlayStation | DualShock 3 e 4, DualSense, DualSense Edge e Access | PS, posição dos símbolos, sensores, touchpad, indicadores e vibração conforme disponíveis. A resistência de gatilhos fica indisponível. |
| Nintendo | Switch Pro, Switch 2 Pro, GameCube, Joy-Con esquerdo, direito e par | Confira [como combinar Joy-Cons](PAIRING.md). Os rótulos A/B e X/Y podem estar nas posições opostas às do Xbox. |
| Steam | Steam Controller e detecção de entrada virtual do Steam Input | Um gamepad virtual pode aparecer como outro modelo. Confira a [origem e a rota](STEAM-INPUT.md) antes de testar. |
| 8BitDo | Pro 2, Ultimate 2 Wireless e Arcade Stick | Uma troca de protocolo pode alterar o identificador e o mapa entregue pelo SDL. |
| GameSir e Logitech | G7 SE, F310, G29 e Extreme 3D Pro | Confira direcional, pedais, chapéus e eixos, inclusive nos modos de joystick bruto. O teste não aplica torque em volante. |
| Flydigi, GuliKit, Razer, PowerA, HORI, Nacon e Turtle Beach | Layout correspondente ao modo informado ao SDL ou seleção manual | Confira se os botões adicionais são independentes e repita o teste para cada modo. |
| Portáteis e dispositivos virtuais | Controle embutido ou exposto pelo serviço do aparelho | Verifique [a rota de entrada](BACKENDS.md) e se os dois caminhos representam o mesmo dispositivo. |
| Outros modelos | Layout simétrico, assimétrico, arcade, volante e joystick | Escolha um layout aproximado e use o [mapa manual](MAPPING.md) quando faltar interpretação pelo SDL. |

O catálogo tem 23 imagens de origem e uma composição dos dois Joy-Cons. Um layout genérico pode usar uma foto de referência. A seleção manual altera a apresentação. Identificadores USB, nome e tipo real retornado pelo SDL ajudam na seleção automática. Nenhum deles habilita sozinho uma opção de hardware.

O [guia de streaming](STREAMING.md) descreve os limites dos controles nos players GeForce NOW e Xbox Cloud Gaming. Um controle reconhecido pelo desktop pode oferecer menos recursos na sessão remota.

## Suporte por recurso

A classificação descreve a implementação. A coluna de limites indica o que o sistema precisa expor. Todo resultado físico segue **não testado** até haver uma observação para o modelo e o transporte na [matriz de hardware](HARDWARE-TESTS.md).

| Recurso | Suporte | Condição ou limite |
| --- | --- | --- |
| Descoberta, remoção e reconexão | Nativo | O dispositivo precisa estar visível ao SDL e acessível ao usuário da sessão. |
| Botões, eixos, chapéus e identificação | Nativo | Usa os eventos disponíveis na rota atual, inclusive no editor de joystick bruto. |
| Posições de jogador, perfis, remapeamento e calibração | Nativo | Aplicados na shell. Dispositivos idênticos sem identificador estável podem exigir nova atribuição. |
| XInput, DirectInput e modos alternativos | Parcial | O Linux precisa expor uma entrada compatível. Cada modo pode ter um mapa próprio. |
| HOTAS, hitbox, volante e pedais | Parcial | Botões, chapéus e eixos acessíveis. Torque de direção indisponível. |
| Carga, estado de carregamento e bateria baixa | Parcial | Depende de leituras válidas de SDL, BlueZ ou UPower. |
| Vibração de motores e de gatilhos | Parcial | Exige a capacidade correspondente e acesso para saída. |
| Resistência de gatilhos adaptativos | Indisponível | A restauração do estado anterior ainda precisa de comprovação. |
| Cor e número do jogador | Parcial | Somente indicadores acessíveis com restauração do estado anterior. |
| Movimento, contato, clique e gestos | Parcial | São recursos independentes. Sensores ficam desligados fora da leitura solicitada. |
| Unir Joy-Cons | Parcial | O [pareamento](PAIRING.md) depende da forma de exposição dos dois lados ao SDL. |
| Switch 2 | Experimental | Verifique o modo detectado e os eventos individuais antes de salvar o perfil. |
| Encaminhar mapa para jogo e interceptar a entrada do painel | Dependência opcional | Exige rota gerenciada validada com InputPlumber. |
| Coexistência com Steam Input e serviços de portáteis | Parcial | Se a origem for compartilhada, o software responsável mantém a entrada. A equivalência entre fontes depende dos identificadores disponíveis. |

## Quando falta um mapa

O SDL reconhece gamepads e joysticks. O pacote inclui 754 entradas Linux validadas do banco suplementar. O mapa local do usuário é individual. Para um dispositivo bruto, teste botões, eixos e chapéus, faça a calibração e associe pelo menos confirmar e voltar. Durante a confirmação temporária ainda é possível usar teclado e mouse. O mapa interno não cria uma saída virtual para outro processo.

## O que significa cada resultado

- **Detectado** significa que o sistema relatou a entrada ou a capacidade. Aceitação de um comando pelo driver e resposta física são verificações separadas.
- **Sem leitura** significa que a fonte não informou um estado utilizável. O Quickintosh não calcula carga por tempo de uso nem atribui um percentual padrão.
- **Entrada compartilhada** restringe a navegação e os testes de efeitos quando há outro responsável pelo dispositivo.
- **Pendente** indica que falta observar o modelo e o transporte em hardware. Os modelos listados acima não constituem uma certificação USB, Bluetooth ou wireless.

A [matriz física](HARDWARE-TESTS.md) registra cada transporte. Os [testes virtuais](TESTING.md) exercitam a interface e o roteamento separadamente.
