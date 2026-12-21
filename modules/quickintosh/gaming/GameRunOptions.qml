pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import qs.services

Scope {
    id: options
    required property var host
    readonly property var info: host.runtimeInfo
    readonly property var tools: info.tools || ({})
    readonly property bool manual: host.manual && !host.managingLibrary
    readonly property bool compatibility: host.section===3
    readonly property bool windows: manual && runtime!=="native"
    readonly property bool usesProton: windows && runtime==="proton"
    readonly property bool usesWine: windows && runtime==="wine"
    readonly property bool usesSteam: host.game?.source==="steam"
    readonly property var runtimeKeys: ["native","wine","proton"]
    readonly property var scaleKeys: ["","fit","integer","fsr","nis"]
    readonly property var stores: info.stores || [""]
    readonly property var resolutions: info.resolutions || [""]
    readonly property var limits: info.fps || [0]
    readonly property bool missingVersion: !!versionId && !host.versions.some(v=>v.id===versionId)
    readonly property var versions: [{id:"",name:I18n.tr("Automatic")+" · UMU"}]
        .concat(missingVersion ? [{id:versionId,name:I18n.tr("Version unavailable")}] : [],host.versions)
    readonly property var missing: {
        if (!host.editableLaunch)return []
        const list=[]
        if(usesWine && !wineBinary.text.trim() && !tools.wine)list.push("Wine")
        if(usesProton && !tools["umu-run"])list.push("umu-run")
        if(usesProton && missingVersion)list.push("Proton")
        if(gamescope && !tools.gamescope)list.push("Gamescope")
        if(hud && !tools[gamescope ? "mangoapp" : "mangohud"])list.push(gamescope ? "MangoApp" : "MangoHud")
        if(performance && !tools.gamemoderun)list.push("gamemoderun")
        return list
    }
    property alias manager: installer
    property string runtime: "native"
    property string versionId: ""
    property string storeKey: ""
    property string scaleKey: ""
    property string dimensions: ""
    property int limit: 0
    function load(data) {
        const v=data.launch || ({})
        runtime=v.runtime || "native"
        versionId=v.versionId || ""
        storeKey=v.store || ""
        scaleKey=v.scale || ""
        dimensions=v.resolution || ""
        limit=v.fps || 0
        gameId.text=v.gameId || ""
        folder.text=v.prefix || ""
        wineBinary.text=v.wineBinary || ""
        logging=!!v.protonLog
        d3d=!!v.wineD3D
        fsync=!!v.noFsync
        gamescope=!!(v.gamescope || data.gamescope)
        fullscreen=!!v.fullscreen
        hud=!!v.hud
        performance=!!v.gameMode
        installer.reset(usesSteam ? (host.origin.package==="flatpak" ? "flatpak" : "steam") : "umu")
    }
    function save() {
        if(!host.editableLaunch)return {}
        const launch={gamescope:gamescope,hud:hud,gameMode:performance}
        if(gamescope)Object.assign(launch,{resolution:dimensions,scale:scaleKey,fps:limit,fullscreen:fullscreen})
        if(windows)Object.assign(launch,{runtime:runtime,prefix:folder.text.trim()})
        if(usesWine)launch.wineBinary=wineBinary.text.trim()
        if(usesProton)Object.assign(launch,{versionId:versionId,gameId:gameId.text.trim(),store:storeKey,protonLog:logging,
            wineD3D:d3d,noFsync:fsync})
        return launch
    }
    function chooseWindowsRuntime() {
        if(manual && runtime==="native")runtime=tools["umu-run"] && !tools.wine ? "proton" : "wine"
    }
    property bool logging:false
    property bool d3d:false
    property bool fsync:false
    property bool gamescope:false
    property bool fullscreen:false
    property bool hud:false
    property bool performance:false
    GameProton {id:installer;host:options.host}
    GameField {id:folder;name:"prefix";label:I18n.tr("Wine prefix");picker:"folder";glyph:"folder";hint:I18n.tr("Separate for each game")}
    GameField {id:wineBinary;name:"wine";label:I18n.tr("Wine executable");picker:"wine";glyph:"terminal";hint:I18n.tr("System default")}
    GameField {id:gameId;name:"umu";label:"UMU ID";hint:"umu-default";maximumLength:120}
    readonly property var launchers:({egs:"Epic Games Store",gog:"GOG",itchio:"itch.io",amazon:"Amazon Games",
        ea:"EA app",ubisoft:"Ubisoft Connect",battlenet:"Battle.net",humble:"Humble"})
    readonly property var engineRows:{
        if(!manual)return []
        const rows=[{id:"engine",label:I18n.tr("Run with"),icon:"play",stepper:true,value:host.runtimeName}]
        if(usesProton)rows.push({id:"version",label:I18n.tr("Proton version"),icon:"package",stepper:true,
            value:(versions.find(v=>v.id===versionId) || versions[0]).name})
        if(windows)rows.push({id:"prefix",label:folder.label,icon:"folder",value:folder.display})
        if(usesWine)rows.push({id:"wine",label:wineBinary.label,icon:"terminal",value:wineBinary.display})
        if(usesProton)rows.push({id:"store",label:I18n.tr("Store"),icon:"grid",stepper:true,value:launchers[storeKey] || I18n.tr("Automatic")},
            gameId.row(),{id:"advanced",label:I18n.tr("Advanced options"),icon:"sliders"})
        return rows
    }
    readonly property var headings:({
        runners:I18n.tr("Run with"),protonVersions:I18n.tr("Proton versions"),advanced:I18n.tr("Advanced Proton settings"),
        prefix:folder.label,wine:wineBinary.label,scope:"Gamescope"
    })
    readonly property bool subpage:!!headings[host.page]
    readonly property bool performancePage:host.section===4 && ["section","scope"].includes(host.page)
    readonly property bool coverPage:["proton","protonVersions","advanced"].includes(host.page)
    readonly property string help:{
        if(host.page==="runners")return I18n.tr("Choose how to run this game.")
        if(host.page==="protonVersions")return I18n.tr("Choose an installed version or let UMU manage Proton.")
        if(host.page==="prefix")return folder.text || I18n.tr("Each game has its own Windows data folder by default.")
        if(host.page==="wine")return wineBinary.text || I18n.tr("Choose the Wine program used by this game.")
        if(host.page==="advanced")return I18n.tr("Use these options to troubleshoot compatibility issues.")
        if(performancePage && !missing.length)return I18n.tr("Applied when this game starts.")
        return ""
    }
    function selectedRow(id,label,icon,selected,value="") {
        return {id,label,icon:selected?"check":icon,value:selected?I18n.tr("In use"):value,terminal:true}
    }
    function restore(id) {
        return {id,label:I18n.tr("Restore defaults"),icon:"rotate-ccw",terminal:true}
    }
    function subRows() {
        if(host.page==="runners") {
            const wine=wineBinary.text.trim()?wineBinary.display:I18n.tr(tools.wine?"Installed":"Unavailable")
            return [
                selectedRow("run:native",I18n.tr("Native"),"terminal",runtime==="native","Linux"),
                selectedRow("run:wine","Wine","package",usesWine,wine),
                selectedRow("run:proton","Proton · UMU","package",usesProton,I18n.tr(tools["umu-run"]?"Installed":"Unavailable"))]
        }
        if(host.page==="prefix" || host.page==="wine") {
            const prefix=host.page==="prefix"
            const field=prefix?folder:wineBinary
            const choose=field.row()
            choose.id=field.name
            choose.label=I18n.tr(prefix?"Choose folder":"Choose executable")
            choose.value=field.text?field.display:""
            return [selectedRow("defaultPath",field.hint,"rotate-ccw",!field.text),choose]
        }
        if(host.page==="protonVersions") {
            const origins={umu:"UMU",steam:"Steam",flatpak:"Steam · Flatpak",heroic:"Heroic",lutris:"Lutris"}
            const rows=versions.map(v=>{
                const entry=selectedRow("version:"+v.id,v.name,"package",versionId===v.id)
                if(v.source)entry.detail=origins[v.source] || v.source
                if(v.id && !v.source) {
                    entry.disabled=true
                    entry.icon="package"
                    entry.value=""
                }
                return entry
            })
            rows.push({id:"proton",label:I18n.tr("Download GE-Proton"),icon:"download"})
            return rows
        }
        if(host.page==="scope")return scopeRows
        return [
            {id:"logging",label:I18n.tr("Create a Proton log"),icon:"file",toggle:logging},
            {id:"d3d",label:I18n.tr("Use WineD3D instead of DXVK"),icon:"monitor",toggle:d3d},
            {id:"fsync",label:I18n.tr("Disable fsync"),icon:"cpu",toggle:fsync},
            restore("resetProton")]
    }
    readonly property var limitRow:({id:"fps",label:I18n.tr("Frame rate limit"),icon:"chart",stepper:true,
        value:limit?limit+" FPS":I18n.tr("Off")})
    readonly property var overlayRow:({id:"hud",label:I18n.tr("Performance overlay")+" · "+(gamescope?"MangoApp":"MangoHud"),icon:"chart",toggle:hud})
    readonly property var scopeRows:{
        const rows=[{id:"gamescope",label:I18n.tr("Use Gamescope"),icon:"monitor",toggle:gamescope}]
        if(gamescope)rows.push(
            {id:"resolution",label:I18n.tr("Game resolution"),icon:"layout",stepper:true,value:dimensions.replace("x"," × ") || I18n.tr("Automatic")},
            {id:"scale",label:I18n.tr("Scaling"),icon:"grid",stepper:true,
                value:[I18n.tr("Automatic"),I18n.tr("Fit"),I18n.tr("Integer scaling"),"AMD FSR","NVIDIA NIS"][Math.max(0,scaleKeys.indexOf(scaleKey))]},
            limitRow,{id:"fullscreen",label:I18n.tr("Full screen"),icon:"monitor",toggle:fullscreen},overlayRow)
        return rows
    }
    readonly property var perfRows:{
        if(!host.editableLaunch)return []
        const rows=[{id:"performance",label:"Feral GameMode",icon:"cpu",toggle:performance},
                    {id:"scope",label:"Gamescope",icon:"monitor",value:I18n.tr(gamescope?"On":"Off"),stepper:true},
                    overlayRow]
        if(gamescope)rows.push(limitRow)
        rows.push(restore("resetPerf"))
        return rows
    }
    function choose(key,delta) {
        if(key==="engine" && !delta)host.open("runners",runtimeKeys.indexOf(runtime))
        else if(key==="version" && !delta)host.open("protonVersions",versions.findIndex(v=>v.id===versionId))
        else if(key==="scope" && !delta)host.open("scope")
        else if(key==="scope")gamescope=!gamescope
        else if(key==="prefix" || key==="wine") {
            const field=key==="prefix"?folder:wineBinary
            host.open(key,field.text?1:0)
        } else if(key==="defaultPath") {
            const field=host.page==="prefix"?folder:wineBinary
            field.text=""
            host.back()
        } else if(key.startsWith("run:")){
            runtime=key.slice(4)
            host.back()
        } else if(key.startsWith("version:")){
            versionId=key.slice(8)
            host.back()
        } else if(key==="resetProton"){
            logging=d3d=fsync=false
            host.focusById("logging")
        } else if(key==="resetPerf") {
            performance=gamescope=fullscreen=hud=false
            dimensions=scaleKey=""
            limit=0
            host.focusById("performance")
        } else return false
        return true
    }
    function adjust(key,step) {
        function next(list,value){return list[(Math.max(0,list.indexOf(value))+list.length+step)%list.length]}
        if(key==="engine")runtime=next(runtimeKeys,runtime)
        else if(key==="version")versionId=next(versions.map(v=>v.id),versionId)
        else if(key==="store")storeKey=next(stores,storeKey)
        else if(key==="resolution")dimensions=next(resolutions,dimensions)
        else if(key==="fps")limit=next(limits,limit)
        else if(key==="scale")scaleKey=next(scaleKeys,scaleKey)
        else if(["gamescope","hud","fullscreen","logging","d3d","fsync","performance"].includes(key))options[key]=!options[key]
    }
}
