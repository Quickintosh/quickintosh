// Fields follow GameEditor, GameRunOptions and GameArtwork. Values are fixtures.
const pages={
    gameOptions:["Ajustes do jogo","Somente para este jogo",[
        ["info","Informações e origem","Steam","gameInfo"],["play","Inicialização","Padrão","launchOptions"],
        ["gamepad-2","Controle","Exploração","gameControls"],["layers","Compatibilidade","Proton","compatibility"],
        ["gauge","Desempenho","Equilibrado","gamePerformance"],["image","Identidade visual","","artwork"],
        ["database","Arquivos e dados salvos","","gameFiles"]]],
    gameInfo:["Informações e origem","Dados da instalação selecionada",[
        ["type","Título","Firewatch","editTitle"],["tag","Categoria","Aventura","pickCollection"],
        ["library-big","Biblioteca","Steam","steamOptions"],["fingerprint","ID da loja","383870"],
        ["package","Instalação","Local · Linux"],["calendar","Última abertura","Hoje, 18:42"],["layers","Agrupar instalações","","mergeGames"]]],
    launchOptions:["Inicialização","Atalho local · Firewatch para Windows",[
        ["play","Método","Executável","method"],["file","Programa","Firewatch.exe","pickFile"],
        ["folder","Pasta de trabalho","Jogos / Firewatch","pickDirectory"],["terminal","Argumentos","2","arguments"],
        ["braces","Variáveis de ambiente","1","environment"],["panels-top-left","Janela do jogo","Automática","windowRules"],
        ["monitor","Tela de abertura","+"]]],
    steamOptions:["Iniciar pela Steam","Preferências de uma instalação da loja",[
        ["library-big","Instalação","Steam · Local"],["play","Método","Pela biblioteca","method"],
        ["layers","Compatibilidade","Gerenciada pela Steam"],["download","Instalar GE-Proton","","protonVersions"],
        ["external-link","Propriedades na Steam","","externalOptions"]]],
    method:["Como abrir","Escolha o que inicia este jogo",[
        ["file","Executável","Em uso","launchOptions"],["library-big","Steam","","steamOptions"],
        ["shopping-bag","Epic Games","","epicOptions"],["app-window","Outro inicializador","","launcherOptions"],
        ["disc-3","Emulador","","emulator"]]],
    epicOptions:["Epic Games","Vinculado à sua conta",[
        ["shopping-bag","Loja","Epic Games"],["app-window","Inicializador","Heroic","launcherOptions"],
        ["package","Formato","Flatpak"],["layers","Compatibilidade","Gerenciada pelo Heroic"],
        ["folder","Arquivos instalados","","gameFiles"],["external-link","Abrir propriedades","","externalOptions"]]],
    launcherOptions:["Inicializador","Selecione uma instalação existente",[
        ["monitor","Heroic","Em uso","epicOptions"],["app-window","Lutris","Sistema"],["wine","Bottles","Flatpak"],
        ["library-big","Steam","Local","steamOptions"],["plus","Adicionar atalho","","newGame"]]],
    arguments:["Argumentos","Cada item ocupa uma posição no comando",[
        ["text-cursor-input","Argumento 1","-screen-fullscreen","editArgument"],
        ["text-cursor-input","Argumento 2","1","editArgument"],["plus","Adicionar argumento","","editArgument"],
        ["list-ordered","Alterar ordem"],["rotate-ccw","Restaurar padrão","","resetOptions"]]],
    environment:["Ambiente","Variáveis aplicadas apenas a este processo",[
        ["braces","MANGOHUD","1","editEnvironment"],["plus","Adicionar variável","","editEnvironment"],
        ["rotate-ccw","Limpar substituições","","resetOptions"]]],
    windowRules:["Janela da partida","Use a janela principal do jogo",[
        ["scan","Identificação","Automática"],["app-window","Aplicativo","firewatch.exe"],
        ["monitor","Monitor","Principal","displays"],["maximize","Tela cheia","+"],
        ["panels-top-left","Escolher janela aberta","","gameSwitch"]]],
    gameControls:["Controle","Perfil aplicado ao iniciar a partida",[
        ["gamepad-2","Perfil","Exploração","padProfiles"],["shuffle","Roteamento","Direto","routing"],
        ["layers","Steam Input","Padrão da loja","steamInput"],["sliders-horizontal","Editar mapeamento","","mapButtons"],
        ["vibrate","Vibração do perfil","70%","vibration"],["rotate-ccw","Usar perfil global","","resetOptions"]]],
    compatibility:["Compatibilidade","Versão local para Windows",[
        ["layers","Executar com","Proton · UMU","runnerChoice"],["package","Versão do Proton","Automática","protonVersions"],
        ["folder","Prefixo","Separado por jogo","winePrefix"],["shopping-bag","Loja de origem","GOG"],
        ["fingerprint","ID do UMU","Automático"],["settings-2","Opções avançadas","","protonAdvanced"],
        ["download","Baixar GE-Proton","","protonDownload"]]],
    runnerChoice:["Executar com","Escolha o ambiente para este jogo",[
        ["monitor","Nativo","Linux","launchOptions"],["wine","Wine","Instalado","wineOptions"],
        ["layers","Proton · UMU","Em uso","compatibility"],["app-window","Usar a loja","","method"]]],
    wineOptions:["Wine","Este atalho usa uma instalação local",[
        ["file","Executável do Wine","Sistema","pickFile"],["folder","Prefixo do Wine","Automático","winePrefix"],
        ["sliders-horizontal","Configurar o Wine","","externalOptions"],["terminal","Argumentos","","arguments"],
        ["braces","Variáveis de ambiente","","environment"]]],
    winePrefix:["Prefixo do Wine","Onde os dados da versão Windows ficam guardados",[
        ["folder-lock","Isolado por jogo","Em uso"],["folder","Escolher pasta existente","","pickDirectory"],
        ["folder-plus","Usar uma pasta nova","","pickDirectory"],["archive","Criar cópia antes da troca","","backup"]]],
    protonVersions:["Versões do Proton","As versões instaladas ficam disponíveis por jogo",[
        ["sparkles","Automática","Em uso"],["package-check","GE-Proton10-8","Instalada"],
        ["package-check","GE-Proton9-27","Instalada"],["download","Baixar outra versão","","protonDownload"],
        ["folder","Pasta de ferramentas","UMU"]]],
    protonAdvanced:["Proton avançado","Para resolver problemas de compatibilidade",[
        ["file-text","Gerar registro do Proton","-"],["monitor","Usar WineD3D em vez de DXVK","-"],
        ["timer-off","Desativar fsync","-"],["rotate-ccw","Restaurar padrões","","resetOptions"]]],
    protonDownload:["Baixar GE-Proton","Selecione uma versão e o destino",[
        ["package","Versão","GE-Proton10-9"],["hard-drive","Instalar para","UMU"],
        ["database","Tamanho do pacote","463 MB"],["shield-check","Verificação","SHA-512"],
        ["download","Baixar e verificar","","protonInstalling"]]],
    gamePerformance:["Desempenho","Aplicado enquanto este jogo estiver aberto",[
        ["zap","GameMode","+"],["monitor","Gamescope","Ativo","gamescope"],
        ["chart-no-axes-combined","Painel de desempenho","MangoApp","metrics"],
        ["gauge","Limite de quadros","60 FPS","gamescope"],["download","Downloads durante o jogo","30 MB/s","limits"],
        ["rotate-ccw","Restaurar padrões","","resetOptions"]]],
    gamescope:["Gamescope","Tela virtual do jogo",[
        ["monitor","Usar Gamescope","+"],["expand","Resolução de saída","1920 × 1080"],
        ["scaling","Redimensionamento","FSR"],["gauge","Limite de quadros","60 FPS"],
        ["maximize","Tela cheia","+"],["chart-no-axes-combined","MangoApp","-"]]],
    metrics:["Monitoramento","Escolha quais dados mostrar na partida",[
        ["activity","Contador de FPS","+"],["chart-spline","Tempo de quadro","+"],["cpu","CPU e GPU","-"],
        ["thermometer","Temperatura","-"],["memory-stick","Memória","-"],["panel-top","Posição","Superior esquerda"],
        ["timer","Taxa de atualização","1 segundo"]]],
    artwork:["Identidade visual","Arquivos locais têm prioridade",[
        ["image","Pôster","Personalizado","artPicker"],["gallery-horizontal","Capa horizontal","Automática","artPicker"],
        ["panels-top-left","Fundo","Captura do jogo","artPicker"],["type","Logotipo","Original","artPicker"],
        ["video","Vídeo de prévia","Automático","artPicker"],["search","Procurar arte online","","artSearch"],
        ["rotate-ccw","Restaurar arte automática","","resetOptions"]]],
    gameFiles:["Arquivos e dados","SSD interno · 218 GB livres",[
        ["hard-drive","Tamanho instalado","4,1 GB"],["folder","Local","Jogos / Firewatch","pickDirectory"],
        ["archive","Dados salvos","90 MB","saveGame"],["folder-symlink","Mover instalação","","moveGame"],
        ["shield-check","Verificar arquivos","","verifyFiles"],["trash-2","Desinstalar","","uninstallGame"]]],
    sourceInstall:["Concluir instalação","Arquivo baixado · 3,7 GB",[
        ["folder","Destino","Jogos / Firewatch","pickDirectory"],["archive","Extrair para uma nova pasta","+"],
        ["file","Programa de instalação","Escolher arquivo","pickFile"],["layers","Compatibilidade","Wine","wineOptions"],
        ["plus","Adicionar atalho depois de instalar","+"],["shield-check","Revisar arquivos","","installReview"]]]
}
const actions={
    externalOptions:["external-link","Abrir no desktop?","O QuickGaming vai sair do modo de tela cheia e abrir as propriedades no aplicativo responsável.","Voltar","Ir para o desktop"],
    resetOptions:["rotate-ccw","Restaurar os padrões?","As personalizações desta seção serão removidas apenas para este jogo.","Voltar","Restaurar"],
    optionsDirty:["sliders-horizontal","Salvar alterações?","As alterações vão valer na próxima vez que você abrir este jogo.","Salvar e sair","Descartar"],
    protonInstalling:["download","Baixando GE-Proton","GE-Proton10-9   ·   285 de 463 MB","Ver downloads","Cancelar download",.616],
    protonReady:["circle-check","GE-Proton instalado","O pacote foi verificado e está disponível para os jogos que usam UMU.","Usar neste jogo","Concluir"],
    protonFailed:["shield-alert","O pacote não confere","A verificação falhou. A instalação anterior continua disponível.","Tentar novamente","Voltar"],
    runnerUnavailable:["package-x","Proton indisponível","A versão escolhida não está instalada. Selecione uma versão disponível ou baixe outra.","Escolher versão","Baixar GE-Proton"],
    verifyFiles:["shield-check","Verificando arquivos","Steam   ·   3,2 de 4,1 GB","Ver fila","Voltar",.78],
    uninstallGame:["trash-2","Desinstalar Firewatch?","A Steam vai gerenciar a remoção dos 4,1 GB instalados. Confira seus dados salvos antes de continuar.","Cancelar","Continuar na Steam"],
    installReview:["file-search","Revisar instalação","Este programa veio de uma fonte pessoal. Confira o arquivo e o destino antes de executar o instalador.","Ver arquivos","Executar instalador"]
}
const edit={
    editTitle:["Título do jogo","Firewatch","type"],editArgument:["Editar argumento","-screen-fullscreen","terminal"],
    editEnvironment:["Valor de MANGOHUD","1","braces"],artSearch:["Buscar arte na Steam","Firewatch","search"]
}
function has(page) {return !!(pages[page]||actions[page]||edit[page]||page==="artPicker")}
