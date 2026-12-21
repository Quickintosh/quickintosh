# Calibração e testes

Em **Ajustes → Controles de jogos**, selecione o aparelho. Para um gamepad mapeado, abra **Analógicos e gatilhos**. Os gráficos comparam a leitura que o SDL entrega com o resultado processado pelo Quickintosh. Jogos com entrada direta usam os ajustes do próprio jogo, do driver ou do Steam Input.

## Medir o centro e a amplitude

1. Inicie **Calibração guiada**. Pressione os botões para verificar quais chegam à shell. Use Menu para avançar. Para sair durante este teste, segure o botão da direita por cerca de um segundo, use Esc ou selecione Cancelar com o mouse.
2. Solte os analógicos e os gatilhos. Deixe o controle em repouso até a indicação de que o centro está pronto. A medição exige 20 amostras estáveis, a cada 33 ms. Em cada eixo disponível, um desvio absoluto acima de 0,30 ou uma variação maior que 0,04 em relação à média reinicia a coleta.
3. Gire cada analógico até a borda e aperte os dois gatilhos até o fim. Para cada eixo do analógico, percorra pelo menos 0,45 em cada sentido a partir do centro. Quando o controle oferece os dois eixos, eles são salvos juntos. Um gatilho precisa alcançar 0,45 no sentido positivo. O alcance máximo gravado é 1,30.
4. Revise e salve. Somente as entradas com curso suficiente substituem o centro e o alcance anteriores deste controle. A calibração guiada requer pelo menos uma entrada completa. No assistente inicial, é possível pular a medição e manter todos os valores existentes. **Cancelar** descarta a medição em curso. Ao trocar de aparelho, recomece a medição.

Para um joystick sem mapa, abra a calibração de eixos. Selecione o eixo físico, escolha pedal ou eixo centrado, deixe-o em repouso e inicie a leitura. Percorra os extremos e salve. Um eixo centrado precisa passar pelos dois lados do repouso. Inverta a leitura quando necessário. Os valores brutos e ajustados permitem conferir se um pedal em repouso corresponde a zero. A restauração é individual por eixo.

## Ajustar a resposta

Escolha o analógico esquerdo, o direito ou um dos gatilhos em **Sensibilidade**. As opções seguem as entradas disponíveis. Experimente um ajuste por vez.

| Sintoma | Ajuste e verificação |
| --- | --- |
| O foco anda sozinho | Solte o analógico e faça o teste de desvio. Aumente a zona morta interna entre 0 e 40% até que o centro fique estável. |
| A saída não chega ao máximo | Verifique o alcance e ajuste a zona morta externa de 0 a 30%. |
| Pequenos movimentos pulam | Reduza a sensibilidade, de 50 a 200%, ou teste a curva exponencial. O filtro de ruído vai de 0 a 10%. |
| A diagonal muda perto do centro | Compare a zona radial com o tratamento por eixo. Confira se X e Y estão invertidos como deseja. |
| O início de curso está muito rápido | Edite a curva em 25%, 50% e 75%. Os pontos precisam permanecer em ordem crescente ou igual. |

O processamento considera centro, amplitude, zonas mortas, curva e ganho, limitando o valor final. A curva linear preserva a proporção. A exponencial eleva a magnitude ao quadrado. A personalizada interpola os pontos. **Restaurar padrões** na seção de sensibilidade propõe a restauração da calibração completa. É possível cancelar ou aguardar a reversão em 15 segundos.

O teste de desvio observa a maior distância ao centro em 60 amostras da interface, com intervalo nominal de 33 ms. Na circularidade, percorra toda a borda. A leitura mostra quantos dos 32 setores foram visitados e a média da diferença absoluta entre o maior raio de cada setor visitado e 1. Leituras abaixo de meio raio são ignoradas. Compare voltas completas nas mesmas condições. Estes números não medem a frequência física do controle.

## Vibração, iluminação e sensores

- Em **Vibração e resposta**, comece com intensidade baixa. A intensidade global e a do perfil se combinam. Teste motores e gatilhos disponíveis individualmente ou em pares. Cada pulso de teste dura até 350 ms e há um intervalo mínimo de 550 ms entre os inícios. **Parar** interrompe o efeito. O silenciamento é global. A resistência de gatilhos adaptativos permanece indisponível. Volantes não recebem teste de torque.
- Em **Iluminação**, a leitura do estado anterior é necessária para alterar a luz. O tipo de LED determina as opções de cor, destaque da shell, nível de carga, jogador e brilho. **Sistema** devolve o controle da luz. Confira a confirmação do driver e a cor aplicada, quando fornecida. Um resultado visual precisa ser conferido no aparelho.
- Em **Movimento e touchpad**, habilite a leitura de sensores e apoie o controle para calibrar. A estimativa usa 40 amostras distintas de telemetria. A tela descarta a série se não houver amostras suficientes em seis segundos. No QuickGaming, a confirmação exige que o gerenciador devolva o ajuste salvo para o mesmo controle. Se a velocidade angular passar de 0,5 rad/s em qualquer eixo ou se afastar da média por mais de 0,12 rad/s, repita em repouso. O acelerômetro é apresentado em m/s². Ajuste a sensibilidade do giroscópio, de 1 a 400%, a inversão e o botão de ativação. Ele pode mover o cursor interno ou atuar como analógico direito na navegação.
- O touchpad compatível exibe os contatos. No modo cursor, mova um dedo para apontar. Um toque breve confirma. No modo gestos, deslize um dedo para navegar. Dois dedos rolam o conteúdo. O clique físico, quando exposto, pode ter uma atribuição no [editor de botões](MAPPING.md).

### No QuickGaming

Em **Analógicos e gatilhos**, escolha um analógico ou os gatilhos. Use os gráficos para conferir as zonas mortas, a curva e os valores brutos e processados. A medição guiada verifica 20 leituras estáveis do centro. Mova o analógico para os dois extremos de cada eixo ou aperte os gatilhos até o fim. É preciso percorrer ao menos 45% do alcance em cada direção esperada. A tela de circularidade divide o curso em 32 setores. Um setor sem leitura não indica defeito.

Em **Movimento e touchpad**, o gráfico acompanha o sensor selecionado enquanto a leitura está habilitada. Sair da página encerra o monitoramento. Os gestos são ajustados por perfil. Toque, toque com dois dedos e os quatro sentidos de deslizamento têm opções próprias. Atribuir um deslizamento ativa o modo de gestos. No modo cursor, a velocidade vai de 10% a 300%. Cada superfície acompanha os próprios contatos.

Em **Iluminação**, confirme uma amostra para aplicar a cor ao perfil. **Voltar** cancela a escolha. Uma cor importada fora da paleta fica disponível com o valor hexadecimal original. Com suporte do dispositivo, o indicador de jogador pode ficar ligado mesmo com outra cor. O alerta de carga baixa prioriza vermelho a partir de 15% durante a descarga. **Sistema** preserva os ajustes para uso posterior. **Restaurar iluminação** limpa as preferências do perfil depois da confirmação.

Veja [como retomar o controle da interface](DESKTOP-NAVIGATION.md) ou [diagnosticar uma capacidade ausente](TROUBLESHOOTING.md).
