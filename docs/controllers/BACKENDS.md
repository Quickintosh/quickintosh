# Serviços e rotas de entrada

A opção padrão é SDL3 em um processo do usuário. Os mapas, as curvas e o cursor da shell afetam as superfícies do Quickintosh. A entrada gerenciada é um recurso opcional para um executável local ou emulador.

| Rota | Quando ocorre | Resultado |
| --- | --- | --- |
| Observação | Mesa sem navegação | Estado e conexão. O atalho opcional de segurar Guide tem uma autorização separada. |
| Atalhos | Navegação de mesa ligada, sem superfície ativa | Ações de sistema do perfil elegível. |
| Navegação | Interface da shell ou biblioteca em foco | Eventos semânticos, repetição e cursor interno. |
| Teste | Inspeção do controle em Ajustes | Telemetria do controle escolhido, sensores sob demanda. |
| Direta | Jogo detectado ou em lançamento | A entrada permanece com o jogo ou o software responsável. |
| Gerenciada | Jogo configurado com uma rota exclusiva verificada | O serviço externo aplica o mapa do jogo. O painel pode solicitar a interceptação dos comandos. |
| Suspensa | Bloqueio ou perda de sessão | Ações indisponíveis. A retomada verifica novamente o estado. |

## Entrada gerenciada com InputPlumber

1. Em um sistema com InputPlumber já configurado, verifique a origem dos dispositivos em Diagnóstico. Use um único controle composto elegível para a operação.
2. Na ficha de um jogo local, abra **Entrada gerenciada**. Selecione o botão ou eixo de origem e o destino. As opções dependem da origem. Há botões, eixos, direções, gatilhos, teclas e modificadores, botões do mouse, cursor e rolagem. Guide fica reservado ao painel.
3. Salve e abra o jogo. Se a verificação falhar, revise a mensagem. É possível cancelar ou iniciar em modo direto. Nesse caso, as saídas configuradas no mapa externo não são aplicadas.

O adaptador consulta o serviço `org.shadowblip.InputPlumber` pelo barramento de sistema. Verifica dispositivo composto, identidade persistente, origens de joystick ocultas pelo serviço, destinos, exclusividade, capacidades e perfil anterior. As origens físicas precisam estar indisponíveis para leitura pelo usuário. O Quickintosh não altera permissões nem move dispositivos.

A entrada no painel exige confirmação do modo de interceptação. Ao fechar, o serviço volta à rota do jogo. Ao liberar a integração, o assistente tenta recuperar o perfil anterior e encerrar a interceptação. Se outro programa tiver mudado o responsável ou substituído o perfil, o Quickintosh evita sobrescrever o novo estado e avisa sobre a falha.

No painel de uma partida com exclusividade confirmada, os atalhos de toque simples podem controlar música, captura e outras funções do QuickGaming. A personalização exige uma única origem identificada com segurança. Se houver dúvida sobre a origem, prevalecem os comandos padrão. Confirmar, voltar, abrir o painel, direcionais e gatilhos mantêm suas funções de navegação. Uma combinação que compartilha um botão impede que o mesmo toque seja reaproveitado.

A integração exige a interface esperada pelo [adaptador](../../modules/quickintosh/controllers/backends/plumber.py). Foi exercitada em D-Bus de teste. O caminho com daemon e hardware físicos requer [validação separada](HARDWARE-TESTS.md). HHD, joycond, Steam Input e outras fontes virtuais podem restringir a operação. Consulte [Steam Input](STEAM-INPUT.md).
