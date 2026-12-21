# Steam Input

O jogo pode receber o dispositivo físico, um dispositivo virtual do Steam Input ou os dois. O Quickintosh usa os dados de origem que o SDL e o sistema conseguem fornecer. Um nome Xbox, por si só, não identifica o responsável pela entrada.

## Usar a Steam como responsável

1. Confira **Ajustes → Controles de jogos → Diagnóstico** e a origem dos dispositivos conectados.
2. Deixe a entrada do jogo em modo direto. Configure o layout no cliente Steam se o jogo precisar dele.
3. Se a Steam já tiver uma ação associada ao botão central, desabilite **Segurar Guia para abrir o QuickGaming** em **Configurações → Sistema**. Também é possível mudar a ação no perfil do controle.
4. Durante o jogo, confira se um único toque produz uma única ação. Teste as duas interfaces em momentos separados.

O gerenciador identifica o handle oferecido pelo SDL e o nome de dispositivo virtual da Steam. Quando identifica uma fonte compartilhada, evita usá-la para navegação e efeitos. Um controle físico e um virtual podem coexistir na lista. O Quickintosh não altera a configuração da Steam, não mata processos e não esconde dispositivos físicos do jogo por conta própria.

## Resolver ações duplicadas

Verifique Steam Input, serviço de emulação, outro software de remapeamento e o suporte nativo do jogo. Escolha uma rota por vez. Desabilite a navegação de mesa e o atalho do Guide durante a investigação. O [modo gerenciado](BACKENDS.md) exige uma origem inequívoca. Se o teste falhar, use a entrada direta e os controles do próprio launcher.

Os testes com descritores simulados verificam as proteções de software. A [validação com cliente e hardware reais](HARDWARE-TESTS.md) é separada.
