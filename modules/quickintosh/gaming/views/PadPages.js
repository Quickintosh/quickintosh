// The console presentation mirrors the controller settings and capability gates.
// Fields use the same shape as SystemPages. Read-only values have no target.
const players=[
    ["dualsense","DualSense","Bluetooth","84%","Corrida","padSense"],
    ["xbox","Xbox Wireless Controller","USB","Carregando","Padrão","padXbox"],
    ["switchPro","Switch Pro Controller","Bluetooth","15%","Exploração","padSwitch"],
    ["xbox360","Xbox 360","USB","","Padrão","pad360"]
]
const tabs=["Botões","Analógicos e gatilhos","Feedback","Perfis"]
const sections=["padSense","padSticks","padVibration","padProfiles"]
const steps=[
    ["Conheça seu controle","Confira o dispositivo conectado. As alterações só serão mantidas depois da confirmação.","Controle USB  ·  Jogador 1"],
    ["Qual é o formato?","Escolha a posição dos analógicos que corresponde ao seu controle.","Assimétrico"],
    ["Identifique os botões","Pressione o botão de baixo do grupo à direita. Você também pode escolher uma entrada manualmente.","1 de 4  ·  Botão inferior"],
    ["Teste os analógicos","Gire os dois analógicos até a borda e depois solte. As marcas indicam a posição atual.","Esquerdo  ·  Direito"],
    ["Calibre os gatilhos","Aperte cada gatilho até o fim e solte devagar.","LT  ·  RT"],
    ["Teste a vibração","Segure X para sentir um pulso curto. Solte para interromper. Este teste é opcional.","Intensidade em 30%"],
    ["Escolha um perfil","Use o padrão seguro ou selecione outro perfil para este controle.","Padrão"],
    ["Navegar no desktop?","Você pode usar o controle só no QuickGaming e ativar a navegação na mesa depois.","Somente no QuickGaming"],
    ["Tudo pronto","Confira as escolhas antes de salvar. Você pode refazer o assistente nos ajustes do controle.","Jogador 1  ·  Padrão  ·  Somente no QuickGaming"]
]
const pages={
    padDetail:["DualSense","Bluetooth  ·  84%  ·  Jogador 1","product",[
        ["info","Geral","","padGeneral"],["gamepad-2","Botões","Padrão","padSense"],["move","Analógicos e gatilhos","","padSticks"],
        ["vibrate","Vibração e iluminação","","padVibration"],["orbit","Movimento e toque","","padMotion"],["layers","Perfis","Corrida","padProfiles"],
        ["navigation","Navegação e acessibilidade","","padNavigation"],["route","Entrada e Steam Input","","padRouting"],["activity","Diagnóstico","","padDiagnostic"]]],
    padGeneral:["Geral","As preferências pertencem a este controle. Para trocar a navegação entre pessoas, use Jogadores.","product",[
        ["pencil","Nome","DualSense","padRename"],["user-round","Jogador","1","padOrder"],["bluetooth","Conexão","Bluetooth","bluetooth"],
        ["battery-full","Bateria","84%"],["zap","Identificar controle","","padIdentify"],["play","Assistente de configuração","","padSetup1"],
        ["unplug","Desconectar","","padDisconnect"]]],
    padSticks:["Analógicos e gatilhos","Selecione uma entrada para testar a leitura bruta e a resposta do perfil.","axes",[
        ["move","Analógico esquerdo","8%","leftAxis"],["move","Analógico direito","6%","rightAxis"],
        ["sliders-horizontal","Gatilhos","L2 e R2","padTriggers"],["repeat-2","Trocar analógicos","-"],
        ["target","Calibrar centro e alcance","","calibCenter"],["activity","Verificar desvio e circularidade","","drift"],
        ["rotate-ccw","Restaurar ajustes","","padReset"]]],
    leftAxis:["Analógico esquerdo","Compare a entrada bruta e a resposta aplicada antes de confirmar.","axes",[]],
    rightAxis:["Analógico direito","Estas mudanças afetam apenas a câmera do perfil selecionado.","axes",[]],
    deadzones:["Zonas mortas","A região central elimina movimentos em repouso. O anel externo define o alcance máximo.","zones",[
        ["circle","Formato","Radial",["Radial","Por eixo"]],["shrink","Interna","8%",["4%","6%","8%","10%","12%"]],
        ["expand","Externa","96%",["90%","94%","96%","98%","100%"]],["activity","Testar desvio","","drift"],["rotate-ccw","Restaurar","","padReset"]]],
    axisCurve:["Curva de resposta","A linha compara o deslocamento físico à intensidade que chega ao jogo.","curve",[
        ["chart-spline","Curva","Personalizada",["Linear","Exponencial","Personalizada"]],
        ["circle-small","A 25% do curso","12%",["8%","12%","16%","20%"]],
        ["circle-small","A 50% do curso","34%",["26%","30%","34%","40%"]],
        ["circle-small","A 75% do curso","67%",["55%","60%","67%","72%"]],["rotate-ccw","Restaurar curva","","leftAxis"]]],
    padTriggers:["Gatilhos","Pressione e solte cada gatilho. Ajuste o início da resposta sem perder o alcance total.","triggers",[
        ["sliders-horizontal","Gatilho esquerdo","L2","triggerLeft"],["sliders-horizontal","Gatilho direito","R2","triggerRight"],
        ["target","Calibrar os dois","","calibTrigger"],["lock-keyhole","Resistência adaptativa","Indisponível",null,"Restauração segura ainda não confirmada"]]],
    triggerLeft:["Gatilho esquerdo","L2  ·  Perfil Corrida","triggers",[]],
    triggerRight:["Gatilho direito","R2  ·  Perfil Corrida","triggers",[]],
    drift:["Desvio em repouso","Solte os analógicos. Uma pequena oscilação dentro da zona morta não move o cursor.","zones",[
        ["target","Desvio esquerdo","2,1%"],["target","Desvio direito","1,4%"],["circle-check","Resposta em repouso","Estável"],
        ["sliders-horizontal","Ajustar zonas mortas","","deadzones"],["circle-dashed","Medir circularidade","","circularity"]]],
    circularity:["Circularidade","Gire os analógicos até preencher as marcas. Observe se há regiões sem alcance.","circles",[
        ["move","Alcance esquerdo","98%"],["move","Alcance direito","97%"],["activity","Comparar leituras","","axisCompare"],
        ["target","Calibrar novamente","","calibCenter"]]],
    axisCompare:["Bruto e processado","Compare as duas leituras da mesma posição do analógico esquerdo.","compare",[
        ["move","Leitura bruta","X +0,53   Y −0,44"],["sliders-horizontal","Após ajustes","X +0,45   Y −0,38"],
        ["circle","Zona morta","8%"],["chart-spline","Resposta","Personalizada","axisCurve"]]],
    padVibration:["Vibração e feedback","Os testes usam pulsos de até 350 ms. Solte o botão para interromper.","product",[
        ["vibrate","Permitir vibração","+"],["sliders-horizontal","Intensidade geral","70%",["25%","50%","70%","100%"]],
        ["layers","Perfil Corrida","60%",["30%","40%","60%","80%","100%"]],["navigation","Resposta nos menus","-"],
        ["gamepad-2","Testar motores","","rumbleTest"],["lightbulb","Iluminação","","padLight"]]],
    rumbleTest:["Testar motores","Mantenha o botão pressionado para um pulso curto. O intervalo entre testes protege o dispositivo.","motors",[
        ["vibrate","Motor esquerdo","Grave"],["vibrate","Motor direito","Agudo"],["sliders-horizontal","Gatilho esquerdo","Sem suporte",null,"",null,true],
        ["sliders-horizontal","Gatilho direito","Sem suporte",null,"",null,true],["square","Interromper teste","","padVibration"]]],
    padLight:["Iluminação","O controle volta à iluminação anterior quando o perfil deixa de atuar.","light",[
        ["lightbulb","Ativar iluminação","+"],["palette","Cor do perfil","Azul","padColor"],["sun","Brilho","70%",["20%","40%","70%","100%"]],
        ["circle-dot","Indicador do jogador","+"],["battery-low","Avisar bateria baixa","+"],["blend","Usar cor de destaque","-"],
        ["rotate-ccw","Restaurar iluminação","","padDetail"]]],
    padMotion:["Movimento e toque","Os sensores só permanecem ativos quando um recurso precisa deles.","sensor",[
        ["orbit","Giroscópio","Sob demanda","padGyro"],["activity","Acelerômetro","Sob demanda","padSensors"],
        ["target","Calibrar em repouso","","gyroCalibrate"],["touchpad","Touchpad","","padTouch"],["hand","Gestos","","touchGestures"]]],
    padGyro:["Giroscópio","Ajuste o movimento do cursor e quando ele deve acompanhar a inclinação.","sensor",[
        ["orbit","Modo","Cursor",["Desativado","Cursor","Eixo virtual"]],["circle-dot","Ativar enquanto","L2 pressionado",["Sempre","L2 pressionado","R2 pressionado"]],
        ["gauge","Sensibilidade","45%",["20%","35%","45%","60%"]],["flip-horizontal","Inverter X","-"],["flip-vertical","Inverter Y","-"],
        ["target","Calibrar","","gyroCalibrate"]]],
    padSensors:["Sensores","Teste temporário. Ao sair, o sensor volta ao estado anterior.","sensor",[
        ["rotate-3d","Giro em X","0,02 rad/s"],["rotate-3d","Giro em Y","−0,01 rad/s"],["rotate-3d","Giro em Z","0,00 rad/s"],
        ["activity","Aceleração em X","0,16 m/s²"],["activity","Aceleração em Y","9,80 m/s²"],["activity","Aceleração em Z","0,04 m/s²"]]],
    padTouch:["Touchpad","Teste o movimento do dedo na área de toque do DualSense.","touch",[
        ["mouse-pointer-2","Usar como cursor","+"],["gauge","Velocidade","50%",["25%","50%","75%"]],
        ["mouse-pointer-click","Toque","Confirmar","padAction"],["circle-dot","Clique","Opções","padAction"],
        ["arrow-down-up","Rolagem com dois dedos","+"],["hand","Deslizar e tocar","","touchGestures"]]],
    touchGestures:["Gestos do touchpad","Cada direção pode chamar uma ação diferente do QuickGaming.","touch",[
        ["arrow-up","Para cima","Central","padAction"],["arrow-down","Para baixo","Voltar","padAction"],
        ["arrow-left","Para a esquerda","Faixa anterior","padAction"],["arrow-right","Para a direita","Próxima faixa","padAction"],
        ["hand","Dois dedos","Pausar música","padAction"]]],
    padNavigation:["Navegação","Escolha onde o controle pode mover o foco. Durante um jogo direto, as entradas são do jogo.","product",[
        ["monitor","Navegar no desktop","-"],["mouse-pointer","Cursor com analógico","-"],["keyboard","Teclado virtual","","keyboardOptions"],
        ["move","Velocidade e repetição","","repeatKeys"],["gamepad-2","Aparência dos botões","","buttonStyle"],
        ["accessibility","Acessibilidade","","accessibility"],["shield-check","Atalhos de recuperação","","padRecovery"]]],
    remap:["Configurar botão","Perfil Corrida  ·  Ações do QuickGaming","button",[
        ["circle-dot","Entrada física","Cruz","detectKey"],["hand","Gesto","Pressionar","gesture"],
        ["zap","Tipo de ação","QuickGaming","bindingType"],["check","Ação","Confirmar","padAction"],
        ["layers","Camada","Principal","layerSettings"],["timer","Testar mudança","15 s","remapTest"],
        ["rotate-ccw","Restaurar botão","","padReset"]]],
    gesture:["Gesto","Escolha como ativar a ação sem interferir nos outros gestos do botão.","button",[
        ["mouse-pointer-click","Pressionar","Em uso","remap"],["copy","Dois toques","","holdSettings"],
        ["timer","Manter pressionado","","holdSettings"],["plus","Combinação","","combo"],["repeat","Repetição","","repeatKeys"]]],
    holdSettings:["Tempo do gesto","Configure o intervalo para dois toques e o limiar para segurar.","button",[
        ["copy","Dois toques","260 ms",["200 ms","260 ms","320 ms","400 ms"]],
        ["timer","Manter pressionado","600 ms",["400 ms","600 ms","800 ms","1 s"]],
        ["hand","Alternativa com uma mão","","oneHand"]]],
    combo:["Combinação","Escolha dois botões. O segundo completa a ação, e soltar limpa a combinação.","combo",[
        ["circle-dot","Primeiro botão","Guide","detectKey"],["plus","Segundo botão","Quadrado","detectKey"],
        ["list-ordered","Permitir em sequência","-"],["history","Ação","Salvar replay","padAction"],
        ["timer","Testar combinação","","remapTest"]]],
    bindingType:["Tipo de ação","Teclas, mouse e saída para jogos dependem de um serviço autorizado. A navegação nativa continua independente.","button",[
        ["leaf","QuickGaming","","padAction"],["gamepad-2","Botão ou eixo","","axisBinding"],["keyboard","Tecla ou combinação","","keyBinding"],
        ["mouse","Mouse ou cursor","","mouseBinding"],["layers","Ativar camada","","layerSettings"],["repeat","Trocar perfil","","padProfiles"],
        ["circle-dashed","Menu radial","","radial"],["list","Menu virtual","","virtualList"],["ban","Desativar ação","","remap"]]],
    padAction:["Ações do QuickGaming","Escolha o que acontece ao pressionar este botão.","button",[
        ["check","Confirmar","Em uso","remap"],["chevron-left","Voltar","","remap"],["house","Início","","remap"],
        ["panel-bottom","Central da partida","","remap"],["history","Salvar replay","","remap"],["camera","Capturar tela","","remap"],
        ["play","Tocar ou pausar música","","remap"],["skip-forward","Próxima faixa","","remap"],["keyboard","Teclado virtual","","remap"]]],
    axisBinding:["Botão ou eixo","Esta saída requer um jogo com remapeamento externo autorizado.","axes",[
        ["gamepad-2","Tipo","Eixo",["Eixo","Botão","Direção"]],["move","Destino","Analógico direito",["Analógico esquerdo","Analógico direito","Gatilho esquerdo","Gatilho direito"]],
        ["arrow-right","Sentido","X positivo",["X positivo","X negativo","Y positivo","Y negativo"]],["shield","Revisar saída","","padOutput"]]],
    mouseBinding:["Mouse e cursor","O cursor interno funciona na interface. Para enviar cliques a um jogo, revise primeiro a saída.","touch",[
        ["mouse","Movimento","Cursor interno",["Cursor interno","Mouse relativo","Rolagem"]],["mouse-pointer-click","Clique","Esquerdo",["Esquerdo","Direito","Central"]],
        ["gauge","Velocidade","Média",["Baixa","Média","Alta"]],["shield","Revisar saída","","padOutput"]]],
    layerSettings:["Camadas","Mantenha L1 pressionado para usar as ações secundárias deste perfil.","combo",[
        ["layers","Camada","Exploração",["Principal","Exploração"]],["circle-dot","Modificador","L1","detectKey"],
        ["hand","Modo","Enquanto segura",["Enquanto segura","Alternar"]],["gamepad-2","Editar ações","","padSense"]]],
    virtualList:["Menu virtual","Use o direcional para escolher uma das ações do perfil.","product",[
        ["camera","Capturar tela","","capture"],["history","Salvar replay","","replayEnable"],["music","Música","","player"],["download","Downloads","","downloads"]]],
    padProfiles:["Perfis","As escolhas afetam apenas o controle e o contexto selecionados.","product",[
        ["flag","Corrida","Em uso","padProfile"],["compass","Exploração","","padProfile"],["hand","Uma mão","","padProfile"],
        ["shield-check","Padrão seguro","","padRecovery"],["plus","Novo perfil","","padCreate"],
        ["workflow","Perfis automáticos","","profileRules"],["file-input","Importar perfil","","padImport"]]],
    padProfile:["Corrida","Jogador 1  ·  DualSense  ·  Forza Horizon 5","game",[
        ["check","Usar até desconectar","","padProfiles"],["gamepad-2","Editar botões","","padSense"],["pencil","Renomear","","profileRename"],
        ["copy","Duplicar","","padCreate"],["file-output","Exportar","","padExport"],["undo-2","Restaurar padrão","","padReset"],
        ["trash-2","Excluir perfil","","padDelete"]]],
    profileRules:["Perfis automáticos","A primeira regra aplicável vence, de cima para baixo. A seleção temporária dura até a desconexão.","game",[
        ["hand","Substituição manual","Nenhuma","padProfiles"],["gamepad-2","Jogo","Corrida","profileRule"],
        ["app-window","Aplicativo","Padrão","profileRule"],["usb","Controle neste modo","DualSense","profileRule"],
        ["monitor","Desktop ou QuickGaming","Padrão","profileRule"],["globe","Global","Padrão","profileRule"],
        ["shield-check","Recuperação","Padrão seguro","padRecovery"]]],
    profileRule:["Regra por jogo","Quando a partida termina, o perfil anterior volta automaticamente.","game",[
        ["gamepad-2","Jogo","Forza Horizon 5","library"],["layers","Perfil","Corrida","padProfiles"],
        ["usb","Controle","DualSense","controllers"],["check","Aplicar regra","","profileRules"],["minus","Remover regra","","profileRules"]]],
    padRouting:["Entrada e Steam Input","No modo direto o jogo recebe o controle. Uma saída externa só é criada com autorização por jogo.","product",[
        ["route","Modo","Jogo direto","routingModes"],["gamepad-2","Controle físico","DualSense","padDiagnostic"],
        ["gamepad-2","Dispositivo virtual","Steam Input","padConflict"],["repeat-2","Evitar entrada duplicada","+"],
        ["shield","Saída gerenciada","","padOutput"],["lock-keyhole","Exclusividade do painel","Indisponível","gameBlocked"]]],
    routingModes:["Roteamento","O modo muda de acordo com o aplicativo em foco e as permissões disponíveis.","product",[
        ["eye","Observação","Identificação"],["move","Navegação","Interface"],["gamepad-2","Jogo direto","Ativo"],
        ["route","Jogo gerenciado","Por título","padOutput"],["panel-bottom","Painel","Exige exclusividade","gameBlocked"],
        ["target","Calibração","Isolada","calibCenter"],["lock-keyhole","Suspenso","Ao bloquear"]]],
    padOutput:["Saída gerenciada","A saída virtual exige um serviço compatível, acesso exclusivo e permissão para cada título.","game",[
        ["gamepad-2","Título","Forza Horizon 5","gameOptions"],["plug","InputPlumber","Indisponível","inputMissing"],
        ["shield","Acesso exclusivo","Sem autorização","padPermissions"],["route","Ao falhar","Voltar ao modo direto"],["check","Manter jogo direto","","padRouting"]]],
    padDiagnostic:["Diagnóstico","DualSense  ·  USB  ·  SDL3","product",[
        ["fingerprint","Identificação e driver","","padHardware"],["list-checks","Capacidades","","padCapabilities"],["activity","Entradas ao vivo","","padLive"],
        ["route","Roteamento e conflitos","","padRouting"],["shield-check","Permissões","","padPermissions"],
        ["history","Histórico temporário","","padEvents"],["file-down","Relatório","","report"]]],
    padHardware:["Hardware","Os identificadores descrevem o modelo. O relatório omite números de série.","product",[
        ["factory","Fabricante","Sony"],["fingerprint","VID / PID","054C / 0CE6"],["hash","GUID","Oculto na prévia"],
        ["usb","Conexão","USB"],["plug","Driver","hid-playstation"],["cpu","Origem","SDL3"],["layers","Tipo","Físico"]]],
    padCapabilities:["Capacidades","Somente recursos informados pelo dispositivo devem aparecer como disponíveis.","product",[
        ["gamepad-2","Botões e eixos","Disponíveis","padLive"],["vibrate","Vibração","Disponível","padVibration"],
        ["lightbulb","Cor e jogador","Disponíveis","padLight"],["orbit","Movimento","Sob demanda","padSensors"],
        ["touchpad","Touchpad","Disponível","padTouch"],["lock","Resistência adaptativa","Indisponível"]]],
    padPermissions:["Permissões","O QuickGaming usa a sessão do usuário. Acesso a todos os dispositivos de entrada não é necessário.","lock",[
        ["gamepad-2","Ler este controle","Permitido"],["vibrate","Testar motores","Permitido"],["lock-keyhole","Captura exclusiva","Não solicitada"],
        ["keyboard","Teclado e mouse externos","Desativados"],["file-down","Revisar diagnóstico","","report"]]],
    padLive:["Entradas ao vivo","O teste é isolado da navegação normal. Use Voltar para sair ou aguarde o fim do teste.","axes",[
        ["circle-dot","Botão","Cruz  ·  Pressionado"],["move","Analógico esquerdo","X 0,53   Y −0,44"],
        ["move","Analógico direito","X 0,01   Y 0,02"],["sliders-horizontal","Gatilhos","L2 68%   R2 35%"],
        ["touchpad","Contatos","1"],["orbit","Sensores","","padSensors"]]],
    padEvents:["Histórico temporário","O registro fica em memória apenas durante o diagnóstico e pode ser limpo a qualquer momento.","history",[
        ["history","Registrar eventos","+"],["check","Controle identificado","21:48:12"],["route","Perfil Corrida aplicado","21:48:12"],
        ["gamepad-2","Navegação liberada","21:48:14"],["trash-2","Limpar histórico","","padDiagnostic"]]],
    padReport:["Relatório sanitizado","Revise os dados antes de exportar. O arquivo fica salvo localmente.","report",[
        ["check","Modelo e conexão","Incluídos"],["check","Versões dos serviços","Incluídas"],["check","Estado das permissões","Incluído"],
        ["eye-off","Nome e números de série","Omitidos"],["eye-off","Caminhos locais","Omitidos"],["file-down","Exportar localmente","","reportSaved"]]],
    rawPad:["Controle genérico","Nenhum mapa foi encontrado para este modelo. Identifique os botões com o assistente.","generic",[
        ["play","Iniciar configuração","","padSetup1"],["gamepad-2","Botões físicos","12","detectKey"],
        ["move","Eixos","4","leftAxis"],["layout-grid","Escolher família","","padLayouts"],["activity","Diagnóstico","","padDiagnostic"]]],
    padLayouts:["Formato do controle","A escolha define as legendas e a posição das entradas no desenho do controle.","product",[
        ["gamepad-2","Assimétrico","Xbox","padXbox"],["gamepad-2","Simétrico","PlayStation","padSense"],
        ["gamepad-2","Nintendo","Switch","padSwitch"],["gamepad-2","Joy-Con","Dupla","padJoy"],
        ["gamepad-2","Especializado","Volante","padWheel"],["plus","Outros modelos","","padModels"]]]
}
for(const name of ["leftAxis","rightAxis"])pages[name][3]=[
    ["circle","Zonas mortas",name==="leftAxis"?"8% – 96%":"6% – 96%","deadzones"],
    ["gauge","Sensibilidade","100%",["50%","75%","100%","125%","150%"]],["chart-spline","Curva","Linear","axisCurve"],
    ["flip-horizontal","Inverter X","-"],["flip-vertical","Inverter Y","-"],["audio-waveform","Filtro de ruído","Leve",["Desativado","Leve","Médio","Forte"]],
    ["activity","Comparar resposta","","axisCompare"]]
for(const name of ["triggerLeft","triggerRight"])pages[name][3]=[
    ["shrink","Início do curso","4%",["0%","2%","4%","6%"]],["expand","Fim do curso","98%",["94%","96%","98%","100%"]],
    ["gauge","Sensibilidade","100%",["50%","75%","100%","125%"]],["flip-vertical","Inverter","-"],["target","Calibrar","","calibTrigger"]]

const actions={
    noPads:["Conecte um controle","Use um cabo USB ou inicie o pareamento por Bluetooth. Você também pode continuar com o teclado.","product","Parear por Bluetooth","pairPad","Usar teclado","settings"],
    pairPad:["Parear controle","Coloque o controle em modo de pareamento. Quando a luz começar a piscar, procure dispositivos próximos.","product","Procurar","searchPads","Como conectar","pairHelp"],
    pairHelp:["Conectar um DualSense","Com o controle desligado, segure Criar e PS até a luz piscar. Se preferir, use um cabo USB de dados.","product","Procurar","searchPads","Outros modelos","padLayouts"],
    searchPads:["Procurando controles…","Deixe o controle perto do computador e em modo de pareamento.","search","Ver dispositivos","foundPads","Cancelar","controllers"],
    pairFailed:["O controle não respondeu","Confira se há bateria e se outro aparelho está conectado. Você também pode usar um cabo USB.","unplug","Tentar de novo","searchPads","Usar USB","pairHelp"],
    padConnected:["Controle conectado","DualSense  ·  Jogador 1  ·  84%","product","Configurar","padDetail","Concluir","controllers"],
    padLost:["Controle desconectado","A vaga do Jogador 1 continua reservada. Reconecte o controle ou passe a navegação para outra pessoa.","product","Trocar controle","padDriver","Reconectar","pairPad"],
    padIdentify:["Identificar controle","O DualSense do Jogador 1 recebe um pulso de vibração e um sinal luminoso quando disponíveis.","light","Concluído","controllers","Repetir","padIdentify"],
    padDisconnect:["Desconectar o controle?","Se este for o único controle, use o teclado ou conecte outro para continuar.","product","Manter conectado","padGeneral","Desconectar","padLost"],
    padSwap:["Trocar os jogadores?","O DualSense passa para o Jogador 2 e o Xbox para o Jogador 1. As preferências individuais são preservadas.","pair","Trocar","controllers","Cancelar","padOrder"],
    padTransfer:["Passar a navegação?","O Jogador 2 poderá mover o foco e confirmar escolhas. O jogo continua recebendo os outros controles.","pair","Passar para P2","controllers","Cancelar","padDriver"],
    padRecovery:["Recuperar navegação","O padrão seguro restaura os comandos básicos. Os demais perfis ficam guardados para edição.","lock","Usar padrão seguro","padProfiles","Voltar","padNavigation"],
    padConflict:["Duas entradas para um controle","A Steam já gerencia este dispositivo. Use o modo direto para evitar ações e vibração em dobro.","product","Manter Steam Input","padRouting","Ver diagnóstico","padDiagnostic"],
    padDenied:["Sem acesso ao controle","Reconecte o controle na sessão ativa ou confira as permissões deste dispositivo.","lock","Ver permissões","padPermissions","Tentar de novo","padDiagnostic"],
    padReset:["Restaurar ajustes?","Os valores personalizados desta seção voltarão ao padrão. Os outros perfis continuam disponíveis.","undo","Cancelar","padDetail","Restaurar","padDetail"],
    detectKey:["Pressione um botão","O próximo comando identifica a entrada física. As ações do perfil ficam suspensas durante a leitura.","button","Escolher na foto","padSense","Cancelar","remap"],
    keyDetected:["Entrada identificada","Cruz  ·  Botão inferior do DualSense","button","Configurar","remap","Detectar outra","detectKey"],
    remapTest:["Manter os botões?","Teste Confirmar e Voltar. Se você não confirmar em 15 segundos, a configuração anterior voltará.","countdown","Manter","padDetail","Desfazer","remap"],
    remapReverted:["Configuração restaurada","O tempo de teste terminou. Seu mapeamento anterior voltou a funcionar.","undo","Editar de novo","remap","Concluir","padDetail"],
    remapConflict:["Combinação em uso","Guide + Quadrado já salva o replay. Escolha outra combinação ou revise o atalho existente.","combo","Trocar combinação","combo","Ver atalho","shortcuts"],
    remapLoop:["Atalho circular","Esta ação ativa a própria camada. Escolha outra ação para continuar.","undo","Editar ação","bindingType","Cancelar","remap"],
    calibCenter:["Solte os analógicos","Deixe o controle em uma superfície plana. O centro será medido com os analógicos em repouso.","axes","Medir centro","calibRange","Cancelar","padSticks"],
    calibRange:["Gire os analógicos","Faça uma volta completa com cada analógico, tocando a borda em todas as direções.","circles","Conferir","calibDone","Recomeçar","calibCenter"],
    calibTrigger:["Teste os gatilhos","Pressione os gatilhos até o fim e solte para medir as duas extremidades.","triggers","Conferir","calibDone","Cancelar","padTriggers"],
    calibDone:["Calibração concluída","O centro está estável e as entradas alcançam o fim do curso. Teste os valores antes de aplicar.","compare","Aplicar","padSticks","Refazer","calibCenter"],
    gyroCalibrate:["Deixe o controle parado","Apoie o controle em uma superfície estável e aguarde a leitura dos sensores.","sensor","Calibrar","padGyro","Cancelar","padMotion"],
    padImport:["Importar perfil?","Precisão  ·  12 botões  ·  2 analógicos. Os dados foram validados. O perfil atual será preservado.","report","Importar cópia","padProfiles","Cancelar","padProfiles"],
    padImportError:["Perfil incompatível","O arquivo contém uma ação desconhecida. Nenhuma mudança foi aplicada ao controle.","lock","Escolher outro","pickFile","Voltar","padProfiles"],
    padExport:["Exportar perfil","O arquivo Corrida.json inclui botões, curvas e ajustes de vibração. A associação ao dispositivo fica neste computador.","report","Salvar cópia","padProfiles","Mudar pasta","pickDirectory"],
    padDelete:["Excluir Corrida?","O perfil está associado a Forza Horizon 5. O jogo voltará ao perfil padrão.","game","Cancelar","padProfile","Excluir perfil","padProfiles"],
    reportSaved:["Relatório exportado","O diagnóstico foi salvo na pasta Documentos. Nada foi enviado a um serviço externo.","report","Concluído","padDiagnostic"],
    padSetupExit:["Sair da configuração?","Os ajustes em teste serão descartados. Você pode voltar ao assistente a qualquer momento.","product","Continuar","padSetup1","Descartar","controllers"]
}
const entry={padRename:["Nome do controle","DualSense da sala","Salvar","padGeneral"],
    padCreate:["Novo perfil","Exploração","Criar","padProfiles"],profileRename:["Renomear perfil","Corrida","Salvar","padProfile"]}
pages.foundPads=["Controles próximos","Escolha o dispositivo que está piscando para iniciar o pareamento.","product",[
    ["gamepad-2","DualSense","Disponível","padConnected"],["gamepad-2","Controle Xbox","Disponível","btPair"],
    ["refresh-cw","Procurar novamente","","searchPads"],["circle-help","Meu controle não aparece","","pairFailed"]]]
const rail=["controllers","padOrder","padDriver","padModels","padColor","radial"]
function setup(page) {return /^padSetup[1-9]$/.test(page)?Number(page.slice(-1)):0}
function has(page) {return rail.includes(page)||!!(pages[page]||entry[page]||actions[page]||setup(page))}
function visualHeight(type) {
    return ({product:249,game:201,axes:217,circles:217,compare:217,zones:217,motors:150,combo:104,button:125,
        sensor:158,triggers:159,curve:193,light:231,touch:197,pair:185,countdown:98})[type]||89
}
