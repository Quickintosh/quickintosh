// This catalog describes the review screens. Values are examples, never host settings.
// Each field lists icon, label, initial value, target or local choices, and help text.
const categories=[
    ["gamepad-2","Controles e jogadores","controllers","Conecte controles, mude a ordem dos jogadores e personalize os botões."],
    ["monitor","Tela e som","display","Ajuste a tela da sala, a saída de áudio e os volumes de cada aplicativo."],
    ["palette","Personalização","appearance","Escolha o visual do Início, as animações e os atalhos da central."],
    ["accessibility","Acessibilidade","accessibility","Ajuste a leitura, o movimento, a vibração e a navegação com uma mão."],
    ["wifi","Rede e dispositivos","connectivity","Gerencie redes, fones, controles e dispositivos próximos."],
    ["library-big","Biblioteca e downloads","librarySettings","Conecte lojas e gerencie instalações e downloads em segundo plano."],
    ["bell","Capturas e notificações","events","Escolha o que aparece durante o jogo e configure os clipes da partida."],
    ["user-round","Perfil e privacidade","people","Escolha quem pode ver suas atividades, mandar mensagens e convidar você."],
    ["settings-2","Sistema","system","Configure o modo de jogos, a energia, o idioma e os recursos de desempenho."]
]
const pages={
    display:["Tela e som","monitor","Confira a imagem no televisor antes de confirmar a alteração.",[
        ["monitor","Tela principal","TV da sala","monitors"],["maximize","Resolução","3840 × 2160","resolution"],
        ["gauge","Taxa de atualização","120 Hz",["60 Hz","120 Hz"]],["scan","Ajustar à TV","100%","safeArea"],
        ["sun","Brilho e cor","68%","color"],["volume-2","Som","Fones USB","systemAudio"],
        ["mic","Microfone","Desligado","microphone"]]],
    monitors:["Escolher tela","monitor","A interface e o próximo jogo serão abertos na tela selecionada.",[
        ["tv","TV da sala","Em uso","display","HDMI 1  ·  3840 × 2160  ·  120 Hz"],
        ["monitor","Monitor de mesa","","display","DisplayPort 1  ·  2560 × 1440  ·  144 Hz"],
        ["monitor-off","Ocultar outras telas","+"],["refresh-cw","Detectar novamente","","monitors"]]],
    resolution:["Resolução","maximize","Se a imagem desaparecer, a resolução anterior volta em 15 segundos.",[
        ["tv","3840 × 2160","Nativa","keepDisplay"],["monitor","2560 × 1440","","keepDisplay"],
        ["monitor","1920 × 1080","","keepDisplay"],["monitor","1280 × 720","","keepDisplay"]]],
    color:["Brilho e cor","sun","O brilho depende do controle de luz da tela. Em monitores externos, use os botões do aparelho se necessário.",[
        ["sun","Brilho","68%",["25%","50%","68%","75%","100%"]],["sunset","Luz noturna","-"],
        ["contrast","Alto contraste","-"],["monitor","HDR","Indisponível",null,"Verifique a tela e o compositor"]]],
    systemAudio:["Som","volume-2","Defina o dispositivo padrão e equilibre jogo, música e conversa de voz.",[
        ["headphones","Saída de áudio","Fones USB","audioOutputs"],["volume-2","Volume geral","72%","mix"],
        ["sliders-vertical","Mixer por aplicativo","","mix"],["audio-lines","Equalizador","Pessoal","customEq"],
        ["mouse-pointer-click","Som da interface","+"],["volume-1","Reduzir música ao conversar","-"]]],
    microphone:["Microfone","mic","Use o medidor para conferir o volume da sua voz. O teste não cria um arquivo.",[
        ["mic-off","Silenciar microfone","+"],["headset","Entrada","Fones USB",["Fones USB","Microfone interno"]],
        ["audio-lines","Nível de entrada","72%",["50%","60%","72%","80%","90%"]],["mic","Modo de voz","Apertar para falar",["Apertar para falar","Detecção de voz"]],
        ["audio-waveform","Testar microfone","","micTest"],["video","Áudio nas gravações","","captureAudio"]]],
    appearance:["Personalização","palette","A prévia mostra como ficará o Início com o jogo selecionado.",[
        ["image","Fundo","Arte do jogo",["Arte do jogo","Gradiente","Fundo estático"]],["video","Vídeos de prévia","+"],
        ["volume-x","Silenciar prévias","+"],["gallery-horizontal","Layout da biblioteca","","libraryView"],
        ["panel-bottom","Personalizar central","","customStrip"],["sparkles","Movimento e efeitos","","motion"],
        ["gamepad-2","Botões na tela","Automático","buttonStyle"]]],
    accessibility:["Acessibilidade","accessibility","Personalize o foco e as formas de confirmar uma ação. As opções podem ser combinadas.",[
        ["type","Texto e contraste","","reading"],["sparkles","Movimento e efeitos","","motion"],
        ["hand","Usar com uma mão","","oneHand"],["move","Navegação e repetição","","repeatKeys"],
        ["vibrate","Reduzir vibração","-"],["captions","Texto para avisos sonoros","+"],["keyboard","Teclado virtual","","keyboardOptions"]]],
    reading:["Texto e contraste","type","Aumente o texto e reforce o contorno do item selecionado.",[
        ["type","Tamanho do texto","Grande",["Padrão","Grande","Muito grande"]],["contrast","Alto contraste","+"],
        ["focus","Foco reforçado","+"],["blend","Reduzir transparência","+"],["circle-dashed","Distinguir estados sem cor","+"]]],
    motion:["Movimento e efeitos","sparkles","Com movimento reduzido, as transições de página usam uma troca direta e o vídeo de fundo fica parado.",[
        ["move","Reduzir movimento","-"],["blend","Reduzir transparência","-"],["zoom-in","Aproximar o foco","+"],
        ["image","Animar fundos","+"],["zap-off","Evitar flashes","+"]]],
    oneHand:["Usar com uma mão","hand","Troque combinações simultâneas por uma sequência e escolha alternativas para segurar botões.",[
        ["hand","Modo com uma mão","+"],["sticky-note","Modificador persistente","+"],["list-ordered","Combinações em sequência","+"],
        ["timer","Segurar para confirmar","Dois toques",["Dois toques","Pressionar","Segurar"]],["repeat-2","Trocar confirmar e voltar","-"],
        ["gamepad-2","Remapear botões","","padSense"]]],
    repeatKeys:["Navegação e repetição","move","Ajuste a resposta nos menus. A sensibilidade do jogo fica no perfil de cada controle.",[
        ["timer","Atraso inicial","350 ms",["250 ms","350 ms","500 ms","750 ms"]],["repeat-2","Intervalo","90 ms",["65 ms","90 ms","125 ms","180 ms"]],
        ["move","Navegar com analógico","+"],["gauge","Sensibilidade","Média",["Baixa","Média","Alta"]],
        ["target","Teste de navegação","","focusTest"]]],
    buttonStyle:["Botões na tela","gamepad-2","A indicação acompanha o último controle usado. Você também pode fixar um estilo.",[
        ["sparkles","Automático","Em uso","appearance"],["gamepad-2","Xbox","","appearance"],["gamepad-2","PlayStation","","appearance"],
        ["gamepad-2","Nintendo","","appearance"],["move","Posição dos botões","","appearance"],["keyboard","Teclado","","appearance"]]],
    keyboardOptions:["Teclado virtual","keyboard","Digite com o direcional ou o analógico. Campos de senha ocultam o texto e desativam sugestões.",[
        ["globe","Idioma","Português (Brasil)","language"],["keyboard","Layout","QWERTY",["QWERTY","ABNT2","AZERTY"]],
        ["case-sensitive","Maiúscula automática","+"],["spell-check","Sugestões","+"],["vibrate","Resposta tátil","-"],
        ["text-cursor","Testar teclado","","typeText"]]],
    connectivity:["Rede e dispositivos","wifi","Verifique a conexão antes de iniciar um download ou uma partida em rede.",[
        ["wifi","Wi-Fi","Casa","wifi"],["ethernet-port","Rede cabeada","Desconectada",null],
        ["bluetooth","Bluetooth","2 conectados","bluetooth"],["gamepad-2","Parear controle","","pairPad"],
        ["activity","Testar conexão","","networkTest"],["download","Uso de dados","","limits"]]],
    wifi:["Wi-Fi","wifi","Escolha uma rede. Para uma rede oculta, use a opção Outra rede.",[
        ["wifi","Wi-Fi","+"],["shield-check","Casa","Conectada","wifiDetails","5 GHz  ·  Sinal excelente"],
        ["lock-keyhole","Sala","Salva","wifiJoining"],["lock-keyhole","Visitantes","","wifiPassword"],["plus","Outra rede","","wifiName"],
        ["refresh-cw","Procurar redes","","wifi"]]],
    wifiDetails:["Casa","wifi","Somente este dispositivo usa as preferências abaixo.",[
        ["wifi","Estado","Conectada"],["radio","Frequência","5 GHz"],["shield-check","Segurança","WPA3"],
        ["rotate-cw","Conectar automaticamente","+"],["gauge","Rede limitada","-"],["activity","Testar conexão","","networkTest"],
        ["trash-2","Esquecer rede","","forgetNetwork"]]],
    bluetooth:["Bluetooth","bluetooth","Conecte um acessório para ver as opções disponíveis.",[
        ["bluetooth","Bluetooth","+"],["gamepad-2","DualSense","84%","padDetail"],["headphones","Fones de Pedro","45%","btDevice"],
        ["gamepad-2","Controle Xbox","Salvo","btPair"],["plus","Parear dispositivo","","pairPad"]]],
    btDevice:["Fones de Pedro","headphones","Conectados por Bluetooth. O nível de bateria é fornecido pelo dispositivo.",[
        ["battery-medium","Bateria","45%"],["volume-2","Usar para áudio","+"],["mic","Usar para voz","-"],
        ["bluetooth-off","Desconectar","","bluetooth"],["trash-2","Esquecer acessório","","forgetDevice"]]],
    librarySettings:["Biblioteca e downloads","library-big","Dê preferência às lojas das suas contas. Você sempre pode escolher outra origem disponível.",[
        ["shopping-bag","Contas e lojas","","storeAccount"],["list-filter","Ordem das origens","","originPriority"],
        ["link","Fontes de download","","sources"],["hard-drive","Armazenamento","128 GB livres","storage"],
        ["download","Rede e horários","","network"],["layers","Wine e Proton","","protonVersions"],["folders","Buscar jogos instalados","","refresh"]]],
    originPriority:["Ordem das origens","list-ordered","A loja que já contém o jogo aparece primeiro. Use X para mudar a ordem das demais origens.",[
        ["library-big","Priorizar minha biblioteca","+"],["grip-vertical","Steam","1"],["grip-vertical","Epic Games","2"],
        ["grip-vertical","GOG","3"],["grip-vertical","Outras fontes","4"],["circle-help","Perguntar antes de baixar","+"]]],
    events:["Capturas e notificações","bell","Os avisos podem ficar só na central durante a partida. Os controles de gravação ficam em Capturas.",[
        ["history","Replay","Desativado","captureOptions"],["video","Vídeo e imagem","","captureVideo"],
        ["mic","Áudio de captura","","captureAudio"],["images","Galeria","","captureGallery"],
        ["bell","Avisos em jogo","","eventTypes"],["moon","Não Perturbe","-"],["clock","Silenciar por horário","","quietHours"]]],
    eventTypes:["Avisos em jogo","bell","Escolha os avisos que podem aparecer por cima do jogo. O restante vai para a central.",[
        ["trophy","Conquistas","+"],["messages-square","Mensagens","+"],["eye-off","Mostrar texto das mensagens","-"],
        ["users-round","Amigos e convites","+"],["download","Downloads","+"],["music","Troca de música","-"],["battery-low","Bateria fraca","+"]]],
    quietHours:["Não Perturbe","moon","Silencie avisos no horário escolhido ou ao iniciar um jogo. A confirmação de captura continua visível.",[
        ["moon","Ativar ao jogar","-"],["calendar","Agendar","+"],["clock","Das","22:00",["21:00","22:00","23:00"]],
        ["sunrise","Até","07:00",["06:00","07:00","08:00"]],["users-round","Permitir convites de amigos","-"]]],
    people:["Perfil e privacidade","user-round","Você controla quem vê sua atividade, o tempo jogado e suas conquistas.",[
        ["user-round","Editar perfil","Pedro","profileEdit"],["users-round","Trocar perfil","","selectProfile"],
        ["lock-keyhole","Privacidade","","privacy"],["user-round-x","Contatos bloqueados","","blockedContacts"],
        ["shield-check","Segurança da sessão","","sessionSafety"],["file-lock-2","Dados locais","","dataPolicy"]]],
    sessionSafety:["Segurança da sessão","shield-check","A tela de bloqueio do sistema sempre tem prioridade. O controle deixa de enviar ações enquanto a sessão estiver bloqueada.",[
        ["shield","Restringir janelas externas","+"],["app-window","Aplicativos em segundo plano","","backgroundApps"],
        ["lock-keyhole","Bloquear ao suspender","+"],["eye-off","Ocultar mensagens","+"],["power","Ações de energia","","power"]]],
    dataPolicy:["Dados locais","file-lock-2","Os dados deste perfil ficam neste dispositivo. O relatório de diagnóstico omite nomes, caminhos e identificadores pessoais.",[
        ["history","Guardar histórico de jogos","+"],["clock","Contar tempo de jogo","+"],["database","Gerenciar dados salvos","","saveGame"],
        ["image","Cache de imagens","426 MB","clearArt"],["trash-2","Apagar histórico","","clearHistory"],
        ["file-down","Revisar diagnóstico","","report"]]],
    system:["Sistema","settings-2","Ajuste a sessão do QuickGaming e confira a integridade dos serviços locais.",[
        ["gauge","Desempenho","Equilibrado","performanceMode"],["power","Energia e sessão","","energy"],
        ["globe","Idioma e região","Português (Brasil)","language"],["keyboard","Atalhos e inicialização","","shortcuts"],
        ["plug","Serviços","","services"],["refresh-cw","Atualizações","","updates"],["info","Sobre o QuickGaming","","about"]]],
    performanceMode:["Desempenho","gauge","Durante a partida, o modo leve suspende efeitos da área de trabalho e reduz o trabalho da interface em segundo plano.",[
        ["gauge","Perfil","Equilibrado",["Econômico","Equilibrado","Desempenho"]],["gamepad-2","GameMode","Automático",["Automático","Desativado"]],
        ["monitor","Compositor leve","+"],["pause","Pausar efeitos da área de trabalho","+"],["chart-line","Indicadores em jogo","","metrics"],
        ["download","Permitir downloads ao jogar","+"],["cpu","Atividade em segundo plano","","backgroundApps"]]],
    backgroundApps:["Em segundo plano","layers","Somente o jogo em foco e o QuickGaming ficam visíveis. Volte ao Início para alternar entre jogos.",[
        ["gamepad-2","Forza Horizon 5","Em jogo","openGames"],["download","Downloads","26,4 MB/s","downloads"],
        ["music","Música","Reproduzindo","player"],["panels-top-left","Área de trabalho","Oculta"],
        ["monitor","Outras janelas","2 ocultas"],["settings","Opções de desempenho","","performanceMode"]]],
    energy:["Energia e sessão","power","Antes de encerrar uma sessão, confira os jogos que ainda estão abertos.",[
        ["moon","Suspender após","30 min",["15 min","30 min","1 h","Nunca"]],["monitor-off","Desligar tela após","10 min",["5 min","10 min","30 min","Nunca"]],
        ["gamepad-2","Manter ativo durante o jogo","+"],["lock-keyhole","Bloquear ao suspender","+"],["power","Abrir menu de energia","","power"]]],
    language:["Idioma e região","globe","Escolha o idioma da interface. Os jogos podem usar configurações próprias.",[
        ["check","Português (Brasil)","Em uso","system"],["languages","English","","system"],["languages","Español","","system"],
        ["clock","Relógio","24 horas",["12 horas","24 horas"]],["keyboard","Teclado","","keyboardOptions"]]],
    shortcuts:["Atalhos e inicialização","keyboard","Evite combinações que o jogo já utiliza. Atalhos globais são opcionais.",[
        ["play","Ao entrar no QuickGaming","Início",["Início","Biblioteca","Recentes"]],["gamepad-2","Abrir com o controle","Guide","gesture"],
        ["camera","Salvar replay","Guide + X","combo"],["keyboard","Atalho de teclado","Super + G","keyBinding"],
        ["monitor","Voltar à última tela","+"],["navigation","Navegação no desktop","-"]]],
    services:["Serviços","plug","Confira a disponibilidade de recursos locais. Alguns recursos dependem de componentes opcionais.",[
        ["gamepad-2","Gerenciador de controles","Ativo","padDiagnostic"],["gauge","GameMode","Disponível"],
        ["layers","Gamescope","Disponível"],["plug","InputPlumber","Não instalado","inputMissing"],
        ["bluetooth","Bluetooth","Ativo","bluetooth"],["file-down","Exportar diagnóstico","","report"]]],
    updates:["Atualizações","refresh-cw","Verifique o catálogo de mapeamentos e as versões locais de compatibilidade.",[
        ["gamepad-2","Mapeamentos de controles","Local","mappingUpdate"],["layers","Versões do Proton","","protonVersions"],
        ["refresh-cw","Atualizar catálogo de jogos","","refresh"],["shield-check","Revisar permissões","","padPermissions"]]],
    about:["QuickGaming","leaf","Uma interface do Quickintosh para jogar com controle.",[
        ["monitor","Plataforma","Linux  ·  Wayland"],["cpu","Arquitetura","x86_64"],["file-text","Créditos e licenças","","credits"],
        ["folder","Guias locais","","localGuides"],["bug","Diagnóstico","","report"]]],
    credits:["Créditos e licenças","file-text","Consulte a origem e os termos dos componentes usados pelo QuickGaming.",[
        ["gamepad-2","SDL","zlib"],["database","SDL GameControllerDB","zlib"],["image","Artes da biblioteca","Origem de cada jogo"],
        ["camera","Fotografias de controles","Cache opcional"],["music","Capas de álbuns","Fonte da faixa"]]],
    localGuides:["Guias","book-open","Entre na seção correspondente para ajustar cada recurso.",[
        ["gamepad-2","Conectar um controle","","pairPad"],["move","Calibrar analógicos","","padSticks"],
        ["layers","Escolher um perfil","","padProfiles"],["history","Salvar os últimos segundos","","replayEnable"],
        ["download","Gerenciar downloads","","downloads"],["music","Ouvir durante a partida","","player"]]]
}
const actions={
    keepDisplay:["monitor-check","Manter esta imagem?","Se a resolução não for confirmada em 15 segundos, a tela voltará à configuração anterior.","Manter","display","Reverter","resolution"],
    networkTest:["activity","Conexão estável","Casa   ·   5 GHz\nDownload de 284 Mb/s   ·   Envio de 62 Mb/s\nLatência de 18 ms","Concluir","connectivity","Testar de novo","networkTest"],
    wifiJoining:["wifi","Conectando a Sala…","Verificando a conexão com a rede salva.","Cancelar","wifi"],
    wifiFailed:["wifi-off","Não foi possível conectar","Confira a senha de Visitantes ou tente outra rede.","Digitar senha","wifiPassword","Ver redes","wifi"],
    forgetNetwork:["wifi-off","Esquecer Casa?","Você precisará da senha para se conectar novamente.","Cancelar","wifiDetails","Esquecer","wifi"],
    btPair:["bluetooth","Conectar controle?","Confira se o controle Xbox está em modo de pareamento.","Conectar","bluetooth","Cancelar","bluetooth"],
    forgetDevice:["bluetooth-off","Esquecer os fones?","Para usar este acessório novamente, faça o pareamento.","Cancelar","btDevice","Esquecer","bluetooth"],
    micTest:["mic","Teste de microfone","Fale no seu volume habitual e ajuste o nível de entrada se necessário.","Ajustar nível","microphone","Concluir","systemAudio"],
    keyBinding:["keyboard","Pressione as teclas","Escolha o novo atalho para abrir o QuickGaming. Esc cancela a alteração.","Cancelar","shortcuts"],
    clearArt:["image","Limpar imagens em cache?","As imagens de cada jogo poderão ser baixadas novamente. Suas capturas serão preservadas.","Cancelar","dataPolicy","Limpar","dataPolicy"],
    clearHistory:["history","Apagar histórico?","A lista de jogos recentes deste perfil será apagada. Os jogos instalados e as conquistas serão mantidos.","Cancelar","dataPolicy","Apagar","dataPolicy"],
    report:["file-check-2","Revisar diagnóstico","O relatório inclui versões, recursos e erros recentes. Seu nome, o nome do computador e os caminhos pessoais ficam de fora.","Ver conteúdo","padReport","Cancelar","services"],
    inputMissing:["unplug","Saída virtual indisponível","O serviço opcional de entrada não está instalado. A navegação e os perfis locais continuam disponíveis.","Ver serviços","services","Voltar","padOutput"],
    mappingUpdate:["database","Mapeamentos locais","A atualização usa o catálogo incluído na instalação do Quickintosh. Suas personalizações têm prioridade.","Ver controles","controllers","Voltar","updates"],
    enterGaming:["leaf","Iniciar o QuickGaming?","A área de trabalho ficará oculta. Seus aplicativos continuarão abertos para quando você voltar.","Entrar","quickHome","Cancelar","settings"],
    leaveGaming:["monitor","Voltar ao desktop?","Há dois jogos abertos. Você pode mantê-los em segundo plano ou voltar ao QuickGaming para encerrá-los.","Ver jogos","openGames","Voltar ao desktop","returnDesktop"],
    suspendGames:["moon","Suspender a sessão?","Salve sua partida primeiro. A conexão com jogos em rede pode cair ao suspender.","Cancelar","power","Suspender","locked"],
    locked:["lock-keyhole","Sessão bloqueada","Desbloqueie a sessão pelo sistema para continuar. Os comandos do controle estão suspensos."],
    resumeDevice:["gamepad-2","Reconecte o controle","Pressione o botão central do controle para retomar ou continue com o teclado.","Procurar controles","pairPad","Continuar","quickHome"]
}
const entry={
    wifiPassword:["Senha de Visitantes","••••••••","Conectar","wifiJoining"],
    wifiName:["Nome da rede","Casa","Avançar","wifiPassword"],
    typeText:["Teclado virtual","Aventura","Concluído","keyboardOptions"],
    typeNumber:["Números e símbolos","12","Concluído","keyboardOptions"],
    typeAccent:["Acentos","Coração","Concluído","keyboardOptions"]
}
function has(page) {return page==="settings"||page==="safeArea"||page==="focusTest"||!!(pages[page]||actions[page]||entry[page])}
