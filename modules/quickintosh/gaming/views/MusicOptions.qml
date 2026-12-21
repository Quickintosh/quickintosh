pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: settings
    readonly property var lib:parent.context
    readonly property var ui:lib.ui
    readonly property string page:lib.page
    readonly property var panels:({
        songActions:["Opções da faixa",[
            ["list-start","Tocar a seguir"],["list-end","Adicionar ao fim da fila"],["list-plus","Adicionar à playlist"],
            ["heart","Curtir"],["disc-3","Ver álbum"],["user-round","Ver artista"],["radio","Iniciar rádio"],["sliders-horizontal","Reprodução"]]],
        trackSettings:["Reprodução",[
            ["shuffle","Aleatório","-"],["repeat","Repetir","Fila"],["volume-2","Normalizar volume","+"],
            ["audio-lines","Transição entre faixas","4 s"],["gauge","Velocidade","1×"],["sliders-vertical","Equalizador","Pessoal"],
            ["moon","Temporizador","Desativado"],["folder","Serviços e arquivos",""]]],
        musicImports:["Importar música",[
            ["folder","Escolher pasta","","MP3, FLAC, AAC, Ogg e WAV"],["file-music","Importar playlist","","Arquivos M3U, M3U8 ou PLS"],
            ["link","Vincular serviço"],["rotate-cw","Atualizar biblioteca"],["folder-down","Gerenciar pastas","2 pastas"]]],
        musicSources:["Serviços e arquivos",[
            ["hard-drive","Músicas locais","64 faixas"],["headphones","Player do sistema","Ativo"],
            ["circle-plus","Conectar outro serviço"],["image","Buscar capas","+"],["user-round","Fotos de artistas","+"],
            ["captions","Letras sincronizadas","+"],["wifi","Buscar apenas no Wi-Fi","+"],["trash-2","Limpar cache","86 MB"]]],
        addToPlaylist:["Adicionar à playlist",[
            ["plus","Criar playlist"],["list-music","Noite na estrada","Já adicionada"],["list-music","Última volta","13 faixas"],
            ["list-music","Calma","24 faixas"],["list-music","Para explorar","9 faixas"],["list-music","Foco","12 faixas"]]],
        sleep:["Temporizador",[
            ["moon","Desativado"],["clock-3","15 minutos"],["clock-3","30 minutos"],["clock-3","1 hora"],
            ["list-end","Ao fim da faixa"],["list-music","Ao fim da fila"]]]
    })
    readonly property var model:panels[page]||panels.songActions
    MusicHeader {library:settings.lib;nowPlaying:false}
    Item {
        x:settings.lib.margin+40;y:215
        Cover {file:settings.lib.artwork;width:371;corner:23}
        ConsoleText {text:settings.lib.song[0];px:41;y:403;weight:Font.DemiBold}
        ConsoleText {text:settings.lib.song[1];color:"#d1d3e0";px:23;y:463}
    }
    Item {
        x:settings.lib.margin+622;y:139
        width:settings.lib.span-682
        ConsoleText {text:settings.model[0];px:46;weight:Font.DemiBold}
        StreamList {
            y:103;width:parent.width;compact:true;textSize:22;lineHeight:settings.model[1].length>6?61:78;gap:10
            rows:settings.model[1];selected:settings.ui.itemIndex
            onChosen:index=>settings.ui.command("row",index)
        }
    }
    ConsoleFooter {ui:settings.ui}
}
