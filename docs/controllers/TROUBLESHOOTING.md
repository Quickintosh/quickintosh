# Diagnóstico

Comece em **Ajustes → Controles de jogos → Diagnóstico**. Confira a origem dos dados, conexão, perfil, jogador, permissões, rota, monitor de sessão e capacidades. Para conferir uma ação, habilite o registro de entradas por alguns segundos e depois desligue. O histórico de eventos é limitado e fica em memória.

| Sintoma | O que verificar |
| --- | --- |
| O controle não aparece | Experimente outro cabo de dados ou porta. Confira o pareamento Bluetooth ou o receptor. Se houver permissões bloqueadas, reconecte na sessão local ativa. |
| A lista mostra um controle genérico ou sem mapa | Teste os botões brutos e crie um [mapa manual](MAPPING.md). O nome apresentado pode depender do protocolo escolhido no aparelho. |
| Uma ação ocorre duas vezes | Confira dispositivos virtuais, o Steam Input e o [responsável pela rota](BACKENDS.md). Evite remapeadores concorrentes. |
| O botão central não abre o QuickGaming | Verifique **Configurações → Sistema**, o perfil, a rota e os conflitos. Segure o botão até o atalho disparar e solte. A busca de aplicativos é uma entrada independente. |
| Os botões ainda chegam ao jogo com o painel aberto | O jogo está na rota direta. Use teclado ou mouse e consulte a [entrada gerenciada](BACKENDS.md). Foco de teclado não implica exclusividade do gamepad. |
| Não há foto ou percentual | Instale as fotos por opção e verifique a conexão. Um recurso indisponível ou uma carga desconhecida depende da fonte. A imagem não habilita uma capacidade. |
| O perfil não persiste | Confira se o armazenamento está gravável. Preserve o arquivo atual antes de recuperar uma versão anterior. O gerenciador evita substituir um arquivo inválido. |
| O modo protegido não inicia | Verifique se a sessão usa a mesma revisão da shell e do Hyprland. Se outra janela ganhou foco durante a entrada, tente novamente com o jogo em primeiro plano. |
| O jogo abre o cliente e não chega à partida | Confira o método de inicialização e a instalação. Se precisar autenticar no launcher, volte à mesa. Se o seletor aparecer, escolha só a janela do jogo. |
| A loja não mostra uma licença | Confira a lista importada e o cache do cliente. Atualize os dados. Um ID usado para arte não demonstra posse. |
| Download interrompido | Confira espaço, destino gravável, rede, limite de velocidade e disponibilidade da origem. Use Retomar. Se o arquivo mudou, confira a origem antes de tentar de novo. |
| Não aparecem cópias ou conquistas | Abra **Atividade local**. A seção depende de uma pasta ou arquivo selecionado. Uma alteração durante a cópia invalida o resultado. |
| Faltam controles de música | Confira qual player está ativo e se ele fornece uma lista ou permite edição. Letras e reprodução por link dependem da disponibilidade de cada fonte. |
| Falha ao salvar vídeo | Confira o espaço nos diretórios de cache e vídeos. Verifique **Capturas → Clipes de jogos** para gravações inacabadas. |

## Diagnóstico no QuickGaming

Em **Controles → seu controle → Diagnóstico**, confira a origem em **Hardware**, as capacidades e os dados em **Entradas ao vivo**. Os identificadores do modelo são exibidos localmente. A tela de **Roteamento e conflitos** indica o perfil e quem controla os menus. Use **Serviços** para verificar a disponibilidade do gerenciador e consultar o serviço opcional de entrada. A consulta não instala drivers nem muda permissões.

O **Histórico temporário** conserva até 64 eventos em memória. O registro de botões exige ativação nessa página. Para testar um botão, pressione e solte uma vez e confira o horário. Ao sair da página, mudar de controle ou liberar a sessão, o registro detalhado é desligado e as entradas de botões são removidas. Os eventos gerais de conexão podem permanecer. Com um gerenciador compatível, **Limpar histórico** remove também os eventos gerais.

## Exportar um relatório

Use **Exportar diagnóstico** e escolha um destino. A ferramenta [controller_report.py](../../tools/controller_report.py) aceita uma lista restrita de campos. Inclui família, contagens, transporte, flags de capacidade e estado da rota. Exclui nomes, seriais, caminhos, endereços Bluetooth, IDs persistentes, mensagens e sequência de botões. O relatório não muda o proprietário da entrada.

Para registrar uma falha, indique a revisão da sessão, o tipo de conexão, o passo executado e o resultado observado. Revise o relatório antes de compartilhá-lo. Dados de perfis, conversas, catálogos e arquivos do jogo devem ficar no dispositivo.
