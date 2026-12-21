// Presentation fixtures and navigation targets for the library controller review.
const id = "383870"
const all = ["383870","1551360","1977170","638230","753640","1382070","683320","384190"]
const groups = {
    favorites:["Favoritos",["638230","383870","1977170","384190"],"4 jogos"],
    collection:["Exploração",["383870","753640","638230","384190"],"Coleção de Pedro"],
    recent:["Jogados recentemente",all.slice(0,5),"Esta semana"],
    hidden:["Jogos ocultos",["1382070","683320"],"2 jogos"],
    wishlist:["Lista de desejos",["753640","1382070","638230","384190"],"4 jogos"],
    recommended:["Descobrir",["1977170","383870","638230","683320","384190"],"Seleção de aventura"],
    editions:["Instalações",["1551360","1551360"],"Escolha uma instalação"],
    results:["Resultados para “Fi”",["383870","1382070"],"2 resultados"]
}
const menus = {
    organize:["Organizar biblioteca",[
        ["plus","Adicionar jogo","","","",false,true,"newGame"],
        ["folders","Coleções","3","","",false,true,"collections"],
        ["arrow-down-wide-narrow","Ordenar","Recentes","","",false,true,"sort"],
        ["layout-grid","Visualização","Pôsteres","","",false,true,"libraryView"],
        ["eye-off","Jogos ocultos","2","","",false,true,"hidden"],
        ["refresh-cw","Atualizar biblioteca","","","",false,true,"refresh"]]],
    filter:["Filtrar jogos",[
        ["hard-drive","Instalados","+"],["gamepad-2","Compatíveis com controle","-"],["heart","Favoritos","-"],
        ["library-big","Origem","Todas"],["shapes","Gênero","Todos"],["users-round","Jogadores","Qualquer número"],
        ["folder","Coleção","Todas"]]],
    sort:["Ordenar por",[
        ["history","Jogados recentemente","Em uso"],["arrow-down-a-z","Título"],["calendar-range","Data de instalação"],
        ["clock","Tempo de jogo"],["hard-drive","Tamanho"],["arrow-up-down","Ordem crescente","-"]]],
    libraryView:["Visual da biblioteca",[
        ["gallery-horizontal","Formato","Pôsteres"],["grid-3x3","Capas por linha","6"],["image","Fundo do jogo","+"],
        ["type","Logotipo do jogo","+"],["video","Vídeos de prévia","-"],["volume-x","Silenciar prévias","+"]]],
    gameMenu:["Opções do jogo",[
        ["info","Ver detalhes","","","",false,true,"detail"],["sliders-horizontal","Ajustes do jogo","","","",false,true,"gameOptions"],
        ["heart","Adicionar aos favoritos"],["folder-plus","Adicionar à coleção","","","",false,true,"pickCollection"],
        ["archive","Dados salvos","","","",false,true,"saveGame"],["eye-off","Ocultar da biblioteca","","","",false,true,"hideGame"],
        ["minus","Remover da biblioteca","","","#ffb5a5",false,true,"removeGame"]]],
    collections:["Coleções",[
        ["folder","Exploração","4 jogos","","",false,true,"collection"],["folder","Corridas","1 jogo"],
        ["folder","Para o fim de semana","3 jogos"],["folder-plus","Nova coleção","","","",false,true,"newCollection"]]],
    pickCollection:["Adicionar à coleção",[
        ["folder","Exploração","+"],["folder","Corridas","-"],["folder","Para o fim de semana","-"],
        ["folder-plus","Criar coleção","","","",false,true,"newCollection"]]],
    newGame:["Adicionar jogo",[
        ["library-big","Importar de uma loja","","Escolher uma conta","",false,true,"storeAccount"],
        ["gamepad-2","Aplicativo instalado","","Neste dispositivo","",false,true,"pickApp"],
        ["file","Executável","","Linux ou Windows","",false,true,"pickFile"],
        ["disc-3","Jogo de emulador","","Arquivo ou pasta de jogos","",false,true,"emulator"],
        ["folder-search","Procurar em uma pasta","","Escolha uma pasta para examinar","",false,true,"pickDirectory"]]],
    pickApp:["Aplicativos instalados",[
        ["gamepad-2","SuperTuxKart","Flatpak"],["gamepad-2","OpenTTD","Sistema"],["gamepad-2","Minetest","Sistema"],
        ["gamepad-2","0 A.D.","Flatpak"],["search","Pesquisar aplicativos"]]],
    pickFile:["Jogos  /  Firewatch",[
        ["folder-up","Voltar à pasta anterior"],["folder","Firewatch_Data"],["folder","MonoBleedingEdge"],
        ["file","Firewatch.exe","24 MB","","",false,true,"importReview"],["file","UnityPlayer.dll","32 MB","","",true]]],
    pickDirectory:["Pasta de jogos",[
        ["hard-drive","SSD interno","218 GB livres"],["hard-drive","Jogos SSD","457 GB livres"],["folder","Jogos","8 itens"],
        ["folder","Downloads","4 itens"],["folder-check","Usar esta pasta"]]],
    emulator:["Jogo de emulador",[
        ["disc-3","Emulador","RetroArch"],["cpu","Núcleo","Escolher"],["file","Arquivo de jogo","Escolher arquivo"],
        ["folder-open","Pasta de jogos","Jogos / Arcade"],["list-filter","Extensões","zip, 7z"],["play","Testar abertura"]]],
    importReview:["Revisar jogo",[
        ["type","Título","Firewatch"],["folder","Pasta","Jogos / Firewatch"],["file","Executável","Firewatch.exe"],
        ["layers","Compatibilidade","Proton · UMU"],["image","Arte","Escolher"],["plus","Adicionar à biblioteca"]]],
    storeFilters:["Explorar a loja",[
        ["library-big","Só jogos das minhas contas","-"],["gamepad-2","Controle completo","+"],["tags","Gênero","Aventura"],
        ["users-round","Multijogador local","-"],["list-filter","Lojas e fontes","Todas"],["arrow-down-wide-narrow","Ordem","Relevância"]]],
    stores:["Lojas e fontes",[
        ["library-big","Steam","+"],["library-big","Epic Games","+"],["library-big","GOG","+"],
        ["library-big","Amazon Games","-"],["download","Fontes pessoais","+"],["plus","Adicionar uma fonte"]]]
}
const notices={
    welcomeLibrary:["library-big","Sua biblioteca começa aqui","Encontre jogos instalados neste dispositivo ou conecte uma loja.","Procurar jogos","Conectar loja"],
    noFavorites:["heart","Seus favoritos","Pressione X na capa de um jogo para encontrá-lo aqui.","Explorar biblioteca"],
    noResults:["search","Nenhum jogo encontrado","Experimente outro título ou remova os filtros ativos.","Editar busca","Limpar filtros"],
    storeOffline:["wifi-off","A loja está offline","Você ainda pode abrir os jogos instalados e consultar os dados salvos neste dispositivo.","Ver biblioteca","Tentar novamente"],
    noArt:["image-off","Firewatch","Campo Santo   ·   Steam   ·   Instalado","Jogar","Escolher arte"],
    missingGame:["folder-search","Arquivo não encontrado","O atalho de Firewatch aponta para uma pasta que não está disponível. Confira se o disco está conectado.","Localizar arquivo","Cancelar"],
    hideGame:["eye-off","Ocultar Firewatch?","O jogo continuará instalado. Você poderá recuperá-lo em Organizar biblioteca, na seção Jogos ocultos.","Cancelar","Ocultar"],
    removeGame:["minus","Remover o atalho?","Firewatch sairá da Biblioteca. Os arquivos do jogo e o progresso salvo permanecerão no disco.","Manter na biblioteca","Remover atalho"],
    refresh:["refresh-cw","Atualizando a biblioteca","6 jogos encontrados em 2 bibliotecas. Você pode continuar navegando.","Voltar à biblioteca"],
    refreshed:["circle-check","Biblioteca atualizada","8 jogos encontrados. Dois estão disponíveis para adicionar.","Revisar jogos","Voltar"],
    mergeGames:["layers","Agrupar instalações?","As versões da Steam e da loja local vão usar uma só capa. Você poderá escolher a versão ao jogar.","Agrupar versões","Manter separadas"],
    libraryError:["triangle-alert","Biblioteca indisponível","O arquivo de configuração não pôde ser lido. As alterações estão bloqueadas para preservar seus dados.","Tentar novamente","Ver diagnóstico"]
}
const forms={searchGames:["Buscar jogos","Fi","Buscar"],newCollection:["Nova coleção","Para jogar em dupla","Criar"]}
function has(page) {
    return !!(groups[page]||menus[page]||notices[page]||forms[page])
}
