# Validação em hardware

**Escopo da versão local em 20 de dezembro de 2026.** O usuário dispensou os testes físicos por não dispor do hardware. Esta limitação foi aceita para a entrega local. Nenhum dos resultados abaixo está marcado como aprovado. As combinações pendentes são uma referência para testes futuros com aparelhos reais.

Ainda não há resultados físicos registrados. A [matriz funcional](COMPATIBILITY.md) descreve os caminhos de identificação. Os [ensaios virtuais](TESTING.md) têm registro separado.

| Família a ensaiar | USB | Bluetooth | Receptor ou adaptador | Conferência específica |
| --- | --- | --- | --- | --- |
| Xbox 360 com cabo ou receptor | Pendente | — | Pendente | Direcional, gatilhos e jogador |
| Xbox One, Series, Elite e Adaptive | Pendente | Pendente | Pendente | Guide, periféricos, entradas extras e gatilhos |
| DualShock 3 e 4 | Pendente | Pendente | Conforme modelo | PS, superfície de toque e indicadores disponíveis |
| DualSense, Edge e Access | Pendente | Pendente | Conforme modelo | Sensores, eventos simultâneos, mapa alternativo e iluminação |
| Switch 2 Pro e Joy-Con 2 | Conforme modelo | Conforme modelo | Conforme modelo | Experimental. Registrar protocolo e capacidades observadas separadamente |
| Switch Pro e variantes | Pendente | Pendente | Conforme modelo | Posições, rótulos, luz de jogador e sensores |
| Joy-Con esquerdo, direito e par | Conforme adaptador | Pendente | Conforme modelo | Combinar, separar, desconectar um lado e refazer o par |
| GameCube | Conforme adaptador | — | Pendente | Identidade por porta, gatilhos e eixos |
| Steam Controller | Pendente | Conforme modelo | Pendente | Testar com e sem Steam Input |
| 8BitDo, GameSir, Flydigi e GuliKit | Pendente | Pendente | Pendente | Repetir após mudar o protocolo no aparelho |
| Logitech, Razer, PowerA, HORI, Nacon e Turtle Beach | Conforme modelo | Conforme modelo | Conforme modelo | Identidade por tipo de conexão e botões extras observáveis |
| Controles genéricos e modos XInput e DirectInput | Pendente | Pendente | Conforme modelo | Repetir calibração e conferir mapa em cada protocolo |
| Portáteis | Conforme modelo | Conforme modelo | Conforme modelo | Entrada interna pendente. Registrar o serviço de entrada e possíveis duplicatas |
| Arcade, hitbox, volante, pedais, joystick e HOTAS | Pendente | Conforme modelo | Conforme modelo | Entrada bruta, chapéus, calibração manual e limites |

“Pendente” indica uma combinação a testar se a revisão usada oferecer a conexão. “—” fica fora do roteiro padrão. Separe a revisão, o driver e o transporte em cada registro. O painel também aceita joysticks brutos com mapeamento manual. Use um dispositivo em cada rota antes de combiná-los.

## Roteiro físico

Registre a revisão do Quickintosh, a versão do SDL, o modelo e o tipo de conexão. Exclua números de série e endereços Bluetooth.

1. Verifique a ausência de controles e a resposta da biblioteca a teclado e mouse.
2. Conecte um controle sem pressionar botões. Confira o jogador, rótulos e evento de conexão. No Bluetooth, confira a ausência de avisos duplicados.
3. Compare os botões físicos, gatilhos e analógicos com as leituras brutas. Registre deriva, centro e extremos antes e depois da calibração.
4. Confira a leitura de bateria e carregamento quando disponíveis. Desconecte a alimentação e confirme a atualização. Bateria desconhecida precisa aparecer sem porcentagem inventada.
5. Com o controle apoiado, comece a vibração com intensidade baixa. Confira interrupção por tempo e ao sair da tela. Teste giroscópio e touchpad apenas se anunciados pelo dispositivo.
6. Abra a biblioteca, alterne favoritos, edite a pesquisa e volte. Repita com as opções de confirmação trocadas. Verifique recuperação por Esc.
7. Conecte um segundo aparelho idêntico e confira atribuição, troca de jogador selecionado e independência de eventos. Repita até quatro jogadores.
8. Desconecte e reconecte durante o teste, reinicie o gerenciador, suspenda e retome em uma máquina de teste. Verifique a queda dos sensores e a restauração do estado.
9. Em uma sessão de teste com Steam Input, confira entradas duplicadas e efeitos no jogo. A biblioteca deve liberar a navegação ao pedir a abertura. O overlay manual não fornece exclusividade. Não habilite roteamento gerenciado sem um backend capaz de restaurar a entrada física.

10. Se o dispositivo permitir iluminação reversível, registre o estado inicial e verifique a restauração ao cancelar, desconectar e encerrar o processo auxiliar em uma sessão de teste. Não aplique torque em volantes ou resistência adaptativa sem suporte de restauração.
11. Com um jogo real em primeiro plano, abra o QuickGaming pela busca ou pelo botão central. Confira a indicação curta, o foco, a identificação da janela e o retorno sem reiniciar o jogo. Compare uma abertura pela biblioteca e a tentativa de iniciar outro jogo.
12. Em máquina de teste, verifique uma partida com e sem captura e download. Anote a resolução, desempenho observado, interrupções, rota de som e a restauração das otimizações após sair.

## Como registrar

Para cada ensaio, anote data, revisão do Quickintosh, sistema, kernel, versão do SDL, modelo, transporte, intermediários ativos, etapa, resultado esperado, resultado observado e correção necessária. Marque **aprovado**, **falhou**, **não oferecido nessa conexão** ou **não testado**. Guarde evidências sem identificadores pessoais.

Anexe ao registro de cada caso o resultado observado e as falhas. Os testes internos do SDL não comprovam comunicação física, geração de dispositivos uinput ou comportamento do Steam Input.
