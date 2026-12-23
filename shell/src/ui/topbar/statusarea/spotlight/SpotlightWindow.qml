import qs.startup as Startup
import "Library.js" as Library
import QtQuick.Controls.impl as Impl
import qs as PadUI
import qs.services as PadServices
import "ApplicationSearch.js" as ApplicationSearch
import "Search.js" as FileSearch
import Quickshell.Services.UPower
import QtQuick
import Quickshell.Services.UPower
import QtQuick.Controls
import Quickshell.Services.UPower
import QtQuick.Layouts
import Quickshell.Services.UPower
import QtQuick.VectorImage
import Quickshell.Services.UPower
import QtQuick.Effects
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland
import qs.components.glass
import qs.services
import "SpotlightEmojiData.js" as EmojiData
import "SpotlightCalc.js" as Calc

Scope {
    id: root

    property bool opened: false
    signal closeRequested()
    signal openRequested()
    signal askAssistant(string draft, bool voice)
    property bool askMode: false

    Connections {
        target: LauncherState
        function onRequested() {
            if(LauncherState.pendingAction==='emoji'){LauncherState.pendingAction='';root.closeRequested();EmojiState.toggle();return}
            if (!root.opened) root.openRequested()
            else {if(spotlightLoader.item)spotlightLoader.item.reopen();root.applyPending()}
        }
    }

    Timer{id:appsWarmup;interval:250;onTriggered:{if(!root.opened && spotlightLoader.item)spotlightLoader.item.prepareApps()}}
    function applyPending() {
        if (LauncherState.pendingAction === "" || !spotlightLoader.item) return
        var a = LauncherState.pendingAction
        root.askMode = a === "ask" && ShellConfig.options.spotlight.searchOrAsk
        if (a === "ask") a = "spotlight"
        LauncherState.pendingAction = ""
        spotlightLoader.item.clickAction(a)
    }

    GlobalShortcut {
        name: "spotlight"
        description: I18n.tr("Toggle Spotlight")
        onPressed: {
            if (root.opened) {
                if (spotlightLoader.item) spotlightLoader.item.closeGracefully()
            } else {
                root.askMode = WindowManager.macKeys && ShellConfig.options.spotlight.searchOrAsk
                root.openRequested()
            }
        }
    }

    readonly property color glassColor: Theme.pick("#c0f2f2f2", "#c01e1e1e")
    readonly property color textColor:  Theme.textPrimary

    property var fileIndex:  []
    property string completedQuery:""
    property var fileMatches:[]
    onFileIndexChanged:fileSearchWorker.invalidate()
    function queueFileSearch(query) {
        const allowed = ShellConfig.options.spotlight.sources.files
        fileSearchWorker.extensions = allowed ? spotlightLoader.item?.fileTypes || [] : []
        fileSearchWorker.excludes = Array.from(ShellConfig.options.spotlight.indexing.excludePaths)
        root.completedQuery = ""
        root.fileMatches = []
        fileSearchWorker.queue(allowed ? query : "")
    }
    SpotlightSearch {
        id:fileSearchWorker
        onResults:(query,paths)=>{
            root.completedQuery=query
            root.fileMatches=paths
            const win=spotlightLoader.item
            if(win && win.selectedAction==="files" && win.query === query)win.refreshFiles(query)
        }
    }
    property bool indexReady: false

    function _safeShellPath(p) {
        var s = String(p)
        var home = Quickshell.env("HOME") || ""
        if (home !== "") {
            if (s === "~") s = home
            else if (s.indexOf("~/") === 0) s = home + s.slice(1)
        }
        return "'" + s.replace(/'/g, "'\\''") + "'"
    }

    readonly property string findExcludes: {
        var parts = ["-name '.*'"]
        var excludes = ShellConfig.options.spotlight.indexing.excludePaths
        for (var i = 0; i < excludes.length; i++) {
            var safe = String(excludes[i]).replace(/'/g, "")
            if (safe.length > 0) parts.push("-name '" + safe + "'")
        }
        return "\\( " + parts.join(" -o ") + " \\) -prune -o"
    }
    readonly property string fileIndexCache: "~/.cache/quickintosh/spotlight_file_index.txt"

    readonly property int fileIndexHead: 300
    function applyIndexOutput(text) {
        var lines = text.trim().split("\n")
        var out = []
        for (var i = 0; i < lines.length; i++) { if (lines[i]) out.push(lines[i]) }
        root.fileIndex  = out
        root.indexReady = true
    }

    function mergeIncrementalOutput(text) {
        if (!root.indexReady) return
        var lines = text.trim().split("\n")
        var fresh = []
        var seen = {}
        for (var i = 0; i < lines.length; i++) {
            var p = lines[i]
            if (p && !seen[p]) { seen[p] = true; fresh.push(p) }
        }
        if (fresh.length === 0) return
        var kept = root.fileIndex.filter(function(path) { return !seen[path] })
        root.fileIndex = fresh.concat(kept).slice(0, root.fileIndexHead)
    }

    Process {
        id: indexLoadProc
        running: true
        command: ["bash", "-c", "idx=" + root.fileIndexCache + "; [ -s \"$idx\" ] && head -n " + root.fileIndexHead + " \"$idx\" || echo __EMPTY__"]
        stdout: StdioCollector { id: indexLoadOut }
        onExited: {
            var text = indexLoadOut.text.trim()
            if (text === "" || text === "__EMPTY__") {
                indexProc.running = true
            } else {
                root.applyIndexOutput(text)
            }
        }
    }

    Process {
        id: indexProc
        command: ["bash", "-c",
            "idx=" + root.fileIndexCache + "; mkdir -p ~/.cache/quickintosh; " +
            "find ~ " + root.findExcludes + " -type f -printf '%T@ %p\\n' 2>/dev/null | sort -rn | cut -d' ' -f2- > \"$idx\"; head -n " + root.fileIndexHead + " \"$idx\""
        ]
        stdout: StdioCollector { id: indexOut }
        onExited: root.applyIndexOutput(indexOut.text)
    }

    Process {
        id: incrementalIndexProc
        command: ["bash", "-c",
            "idx=" + root.fileIndexCache + "; mkdir -p ~/.cache/quickintosh; touch \"$idx\"; " +
            "new=$(find ~ " + root.findExcludes + " -type f -mmin -6 -printf '%T@ %p\\n' 2>/dev/null | sort -rn | cut -d' ' -f2-); " +
            "if [ -n \"$new\" ]; then " +
            "tmp=$(mktemp); printf '%s\\n' \"$new\" > \"$tmp\"; " +
            "grep -vFxf <(printf '%s\\n' \"$new\") \"$idx\" >> \"$tmp\"; " +
            "mv \"$tmp\" \"$idx\"; " +
            "head -n " + root.fileIndexHead + " \"$idx\"; " +
            "fi"
        ]
        stdout: StdioCollector { id: incrementalIndexOut }
        onExited: root.mergeIncrementalOutput(incrementalIndexOut.text)
    }

    function startReindex() { indexProc.running = true }

    readonly property var wallpaperList:WallpaperLibrary.personal.map(item=>({title:item.name,description:I18n.tr("Wallpaper"),path:item.path,thumb:(WallpaperLibrary.thumbnails[item.path] || "").replace(/^file:\/\//,""),isWallpaper:true,isVideo:item.video}))
    function refreshWallpaperList(){WallpaperLibrary.refresh()}

    Timer {
        interval: ShellConfig.options.spotlight.indexing.incrementalMinutes * 60 * 1000
        running: true
        repeat: true
        onTriggered: incrementalIndexProc.running = true
    }

    Timer {
        interval: ShellConfig.options.spotlight.indexing.fullReindexHours * 60 * 60 * 1000
        running: true
        repeat: true
        onTriggered: indexProc.running = true
    }

    function searchIndex(query, limit) {
        return query===root.completedQuery ? root.fileMatches.slice(0,limit || 30):[]
    }

    property bool _spotlightLoaded: false
    Timer { interval: 650; running: true; onTriggered: root._spotlightLoaded = true }
    property double lastMetadataRefresh: 0
    Timer {
        id: metadataRefresh
        interval: 180
        onTriggered: {
            if (!root.opened || Date.now() - root.lastMetadataRefresh < 10000) return
            root.lastMetadataRefresh = Date.now()
            RecentFiles.refresh()
            root.refreshUserActions()
            if (root.wallpaperList.length === 0) root.refreshWallpaperList()
        }
    }

    onOpenedChanged: {
        if (root.opened) {
            const wasLoaded = spotlightLoader.item !== null
            root._spotlightLoaded = true
            if (wasLoaded) { spotlightLoader.item.reopen(); root.applyPending() }
            metadataRefresh.restart()
        } else if (spotlightLoader.item) {
            spotlightLoader.item.closeGracefully()
        } else {
            root._spotlightLoaded = false
        }
    }


    ClipboardHistory {
        id: clipboardStore
        launcherOpen: root.opened
        presented: root.opened && spotlightLoader.item?.clipboardMode === true
        onCloseForPaste: spotlightLoader.item?.closeGracefully()
    }

    Component.onCompleted: {
        if (ShellConfig.ready) root.refreshWallpaperList()
        var lensScript =
            "#!/usr/bin/env bash\n" +
            "exec > \"$HOME/.cache/quickshell/spotlight_lens_debug.log\" 2>&1\n" +
            "echo \"=== $(date) ===\"\n" +
            "sleep 0.5\n" +
            "echo \"lancement de slurp...\"\n" +
            "geom=$(slurp)\n" +
            "echo \"resultat slurp: [$geom]\"\n" +
            "if [ -z \"$geom\" ]; then echo \"slurp annule ou echoue\"; exit 1; fi\n" +
            "grim -g \"$geom\" /tmp/lens.png\n" +
            "echo \"code retour grim: $?\"\n" +
            "if [ ! -s /tmp/lens.png ]; then echo \"capture manquante ou vide\"; exit 1; fi\n" +
            "echo \"upload vers uguu.se...\"\n" +
            "response=$(curl -sS --max-time 20 -F \"files[]=@/tmp/lens.png\" https://uguu.se/upload)\n" +
            "echo \"code retour curl: $?\"\n" +
            "echo \"reponse upload: $response\"\n" +
            "imageLink=$(echo \"$response\" | grep -o '\"url\"[[:space:]]*:[[:space:]]*\"[^\"]*\"' | head -1 | sed -e 's/.*\"url\"[[:space:]]*:[[:space:]]*\"//' -e 's/\"$//' -e 's#\\\\/#/#g')\n" +
            "echo \"lien extrait: $imageLink\"\n" +
            "if [ -z \"$imageLink\" ] || [ \"$imageLink\" = \"null\" ]; then echo \"upload echoue, abandon\"; exit 1; fi\n" +
            "xdg-open \"https://lens.google.com/uploadbyurl?url=${imageLink}\"\n" +
            "echo \"code retour xdg-open: $?\"\n" +
            "rm -f /tmp/lens.png\n" +
            "echo \"termine\"\n"


        clipScriptWriteProc.command = ["bash", "-c",
            "mkdir -p ~/.cache/quickshell && echo " + root.toBase64(lensScript) +
            " | base64 -d > ~/.cache/quickshell/spotlight_lens.sh && chmod +x ~/.cache/quickshell/spotlight_lens.sh"]
        clipScriptWriteProc.running = true
    }
    Process { id: clipScriptWriteProc }

    readonly property var systemActions: [
        {title:"QuickGaming",description:I18n.tr("Game library"),icon:"game",controllerPage:"library",keywords:["gaming","game","jogos","juegos","games","quickgaming","quick gaming","modo de jogos","modo de juegos","gaming mode"]},
        {title:I18n.tr("Game Controllers"),description:I18n.tr("Set up controller"),icon:"game",controllerPage:"controllers",keywords:["gamepad","joystick","controle","mando","controller"]},
        {title:I18n.tr("Gaming Overlay"),description:I18n.tr("Game options"),icon:"game",controllerPage:"overlay",keywords:["overlay","gaming"]},

        { title: I18n.tr("Screenshot région"),    description: I18n.tr("Prefix: > | Capture zone"),             group:"capture", cmd: "sleep 0.5 && grim -g \"$(slurp)\" ~/Pictures/Screenshots/$(date +%Y%m%d_%H%M%S).png", icon: "screenshot/region.svg",  keywords: ["screenshot", "capture", "zone", "region"], instantClose: true },
        { title: I18n.tr("Screenshot écran"),     description: I18n.tr("Prefix: > | Capture totale"),           group:"capture", cmd: "sleep 0.5 && grim ~/Pictures/Screenshots/$(date +%Y%m%d_%H%M%S).png", icon: "screenshot/monitor.svg", keywords: ["screenshot", "capture", "ecran", "screen", "full"], instantClose: true },
        { title: I18n.tr("Screenshot fenêtre"),   description: I18n.tr("Prefix: > | Capture fenêtre active"),   group:"capture", cmd: "sleep 0.5 && geom=$(hyprctl activewindow -j | jq -r '\"\\(.at[0]),\\(.at[1]) \\(.size[0])x\\(.size[1])\"'); grim -g \"$geom\" ~/Pictures/Screenshots/$(date +%Y%m%d_%H%M%S).png", icon: "screenshot/monitor.svg", keywords: ["screenshot", "capture", "fenetre", "window", "active"], instantClose: true },
        { title: I18n.tr("Sélecteur de couleur"), description: I18n.tr("Prefix: > | Copier une couleur (hex)"), group:"capture", cmd: "sleep 0.5 && hyprpicker -a", icon: "color-picker", keywords: ["color", "couleur", "picker", "hex", "pipette"], instantClose: true },
        { title: I18n.tr("Google Lens"),          description: I18n.tr("Prefix: > | Recherche visuelle"),       group:"search", cmd: "~/.cache/quickshell/spotlight_lens.sh", icon: "search.svg", keywords: ["lens", "image", "visuelle"], instantClose: true },
        { title: I18n.tr("Lock"),                 description: I18n.tr("Prefix: > | Verrouiller"),              group:"power", cmd: "hyprlock", icon: "lock.svg", keywords: ["lock", "verrouiller", "verrou"] },
        { title: I18n.tr("Sleep"),                description: I18n.tr("Prefix: > | Veille"),                   group:"power", cmd: "systemctl suspend", icon: "indicator.svg", keywords: ["sleep", "veille", "suspend"] },
        { title: I18n.tr("Hibernate"),            description: I18n.tr("Prefix: > | Veille prolongée"),         group:"power", cmd: "systemctl hibernate", icon: "system-suspend-hibernate", keywords: ["hibernate", "hiberner", "veille prolongee"] },
        { title: I18n.tr("Reboot"),               description: I18n.tr("Prefix: > | Redémarrer (fermeture propre des apps)"), group:"power", cmd: I18n.tr("hyprshutdown -t 'Redémarrage...' --post-cmd 'systemctl reboot'"), icon: "arrow-counterclockwise.svg", keywords: ["reboot", "redemarrer", "restart"], powerAction: "reboot" },
        { title: I18n.tr("Redémarrer vers le BIOS"), description: I18n.tr("Prefix: > | Reboot vers le firmware/UEFI (fermeture propre des apps)"), group:"power", cmd: I18n.tr("hyprshutdown -t 'Redémarrage vers le BIOS...' --post-cmd 'systemctl reboot --firmware-setup'"), icon: "system-reboot", keywords: ["bios", "uefi", "firmware", "reboot"], powerAction: "bios" },
        { title: I18n.tr("Shutdown"),             description: I18n.tr("Prefix: > | Éteindre (fermeture propre des apps)"),   group:"power", cmd: "hyprshutdown -t 'Extinction...' --post-cmd 'systemctl poweroff'", icon: "system-shutdown", keywords: ["shutdown", "eteindre", "poweroff", "arret"], powerAction: "poweroff" },
        { title: I18n.tr("Déconnexion"),          description: I18n.tr("Prefix: > | Quitter la session (fermeture propre des apps)"), group:"power", cmd: I18n.tr("hyprshutdown -t 'Déconnexion...'"), icon: "system-log-out", keywords: ["logout", "deconnexion", "exit", "session"], powerAction: "logout" },
        { title: I18n.tr("Vider le presse-papier"), description: I18n.tr("Prefix: > | Efface tout l'historique"), group:"productivity", clearClipboard: true, icon: "edit-clear-all", keywords: ["wipe", "vider", "clipboard", "presse-papier", "clear"] },
        { title: I18n.tr("Fond d'écran aléatoire"), description: I18n.tr("Prefix: > | Change le fond d'écran au hasard"), icon: "media-playlist-shuffle", group:"appearance", randomWallpaper: true, keywords: ["random", "aleatoire", "wallpaper", "hasard", "wall"] },
        { title: I18n.tr("Réindexer les fichiers"), description: I18n.tr("Prefix: > | Actualiser l'index de recherche"), icon: "view-refresh", reindex: true, keywords: ["reindex", "index", "actualiser", "refresh"] }
    ]

    property var userActions: []

    Process {
        id: userActionsProc
        running: true
        command: ["bash", "-c", "dir=~/.config/quickintosh/spotlight/actions; mkdir -p \"$dir\"; find \"$dir\" -maxdepth 1 -type f -executable -printf '%f\\n' 2>/dev/null | sort"]
        stdout: StdioCollector { id: userActionsOut }
        onExited: {
            var lines = userActionsOut.text.trim().split("\n")
            var out = []
            for (var i = 0; i < lines.length; i++) {
                var fname = lines[i]
                if (!fname) continue
                var name = fname.replace(/\.[^.]+$/, "")
                out.push({ title: name, description: I18n.tr("Action perso: >") + name.toLowerCase(), group:"custom", icon: "system-run", cmd: "~/.config/quickintosh/spotlight/actions/" + fname, keywords: [name.toLowerCase()] })
            }
            root.userActions = out
        }
    }

    function refreshUserActions() { userActionsProc.running = true }

    readonly property var allActions: root.systemActions.concat(root.userActions).filter(function(a) {
        return ShellConfig.options.spotlight.disabledActions.indexOf(a.title) === -1
    })

    function emojiCdnUrl(emoji) {
        var codes = []
        var arr = Array.from(emoji)
        for (var i = 0; i < arr.length; i++) {
            var cp = arr[i].codePointAt(0)
            if (cp === 0xFE0F) continue
            codes.push(cp.toString(16))
        }
        return "https://cdn.jsdelivr.net/npm/emoji-datasource-apple@15.1.2/img/apple/64/" + codes.join("-") + ".png"
    }

    readonly property var calcAliases:   [ShellConfig.options.spotlight.aliases.calc,   "calc "]
    readonly property var searchAliases: [ShellConfig.options.spotlight.aliases.search, "search "]
    readonly property var wallAliases:   [ShellConfig.options.spotlight.aliases.wall,   "wall"]
    readonly property var emojiAliases:  [ShellConfig.options.spotlight.aliases.emoji,  "emoji "]
    readonly property var shellAliases:  [ShellConfig.options.spotlight.aliases.sh,     "sh "]
    readonly property var todoAliases:   [ShellConfig.options.spotlight.aliases.todo,   "todo "]
    readonly property var prefixWords:   ["calc ", "search ", "wall", "emoji ", "sh ", "todo "]

    function extractRest(sub, aliases) {
        var lower = sub.toLowerCase()
        for (var i = 0; i < aliases.length; i++) {
            if (lower.indexOf(aliases[i]) === 0) return sub.substring(aliases[i].length)
        }
        return null
    }

    function computeTabHint(sub) {
        var lower = sub.toLowerCase()
        if (lower === "") return ""
        for (var i = 0; i < root.prefixWords.length; i++) {
            var w = root.prefixWords[i]
            if (w.indexOf(lower) === 0 && lower.length < w.length) return w.substring(lower.length)
        }
        return ""
    }

    readonly property var appCategoryOrder: [
        I18n.tr("Réseaux sociaux"), "Internet", "Bureautique", "Finance", I18n.tr("Développement"),
        "Graphisme", "Audio", I18n.tr("Vidéo"), "Jeux", I18n.tr("Éducation"), "Science",
        I18n.tr("Système"), "Utilitaires", I18n.tr("Accessibilité"), I18n.tr("Autres")
    ]

    function categoryForApp(entry) {
        var cats = (entry.categories || []).map(function(c) { return c.toLowerCase() })
        function has(list) { for (var i = 0; i < list.length; i++) if (cats.indexOf(list[i]) !== -1) return true; return false }
        if (has(["chat", "instantmessaging"])) return I18n.tr("Réseaux sociaux")
        if (has(["network", "webbrowser", "email", "filetransfer", "videoconference"])) return "Internet"
        if (has(["finance"])) return "Finance"
        if (has(["office"])) return "Bureautique"
        if (has(["development"])) return I18n.tr("Développement")
        if (has(["graphics", "photography"])) return "Graphisme"
        if (has(["audio"])) return "Audio"
        if (has(["video", "audiovideo"])) return I18n.tr("Vidéo")
        if (has(["game"])) return "Jeux"
        if (has(["education"])) return I18n.tr("Éducation")
        if (has(["science"])) return "Science"
        if (has(["settings", "system"])) return I18n.tr("Système")
        if (has(["accessibility"])) return I18n.tr("Accessibilité")
        if (has(["utility"])) return "Utilitaires"
        return I18n.tr("Autres")
    }

    readonly property var fileCategoryOrder: [
        "PDF", "Word", "Tableurs", I18n.tr("Présentations"), "Texte", "Markdown",
        "Web", "Code", "Scripts", "Configuration", I18n.tr("Données"), I18n.tr("Bases de données"),
        "Images", "Images RAW", I18n.tr("Vidéos"), "Audio", "Polices",
        "Archives", I18n.tr("Exécutables"), "Disques & ISO", I18n.tr("Livres numériques"),
        I18n.tr("Modèles 3D"), "CAO", "SIG & Cartes", I18n.tr("Certificats & Clés"),
        "Jeux & ROM", "IA & Machine Learning", "Torrents", I18n.tr("Autres")
    ]

    readonly property var fileCategoryMap: ({
        pdf: "PDF", xps: "PDF", oxps: "PDF",
        doc: "Word", docx: "Word", docm: "Word", odt: "Word", ott: "Word", rtf: "Word", wpd: "Word", pages: "Word",
        xls: "Tableurs", xlsx: "Tableurs", xlsm: "Tableurs", xlsb: "Tableurs", ods: "Tableurs", ots: "Tableurs", csv: "Tableurs", tsv: "Tableurs", numbers: "Tableurs", gnumeric: "Tableurs",
        ppt: I18n.tr("Présentations"), pptx: I18n.tr("Présentations"), pptm: I18n.tr("Présentations"), odp: I18n.tr("Présentations"), key: I18n.tr("Présentations"), gslides: I18n.tr("Présentations"),
        txt: "Texte", log: "Texte", nfo: "Texte", readme: "Texte",
        md: "Markdown", markdown: "Markdown", mkd: "Markdown", rst: "Markdown", adoc: "Markdown", asciidoc: "Markdown", org: "Markdown",
        html: "Web", htm: "Web", xhtml: "Web", css: "Web", scss: "Web", sass: "Web", less: "Web", vue: "Web", svelte: "Web", astro: "Web",
        js: "Code", mjs: "Code", cjs: "Code", jsx: "Code", ts: "Code", tsx: "Code",
        c: "Code", h: "Code", cpp: "Code", hpp: "Code", cc: "Code", cs: "Code",
        java: "Code", kt: "Code", kts: "Code", swift: "Code", qml: "Code", lua: "Code",
        dart: "Code", scala: "Code", clj: "Code", ex: "Code", exs: "Code", erl: "Code", hrl: "Code",
        hs: "Code", ml: "Code", mli: "Code", rkt: "Code", lisp: "Code", jl: "Code", nim: "Code",
        fs: "Code", fsx: "Code", vb: "Code", pas: "Code", asm: "Code", s: "Code", f90: "Code", f95: "Code", cob: "Code", cbl: "Code", r: "Code",
        sh: "Scripts", bash: "Scripts", zsh: "Scripts", fish: "Scripts", csh: "Scripts", ksh: "Scripts",
        py: "Scripts", pyw: "Scripts", pl: "Scripts", pm: "Scripts", rb: "Scripts", rake: "Scripts",
        ps1: "Scripts", psm1: "Scripts", bat: "Scripts", cmd: "Scripts", vbs: "Scripts", awk: "Scripts", tcl: "Scripts",
        json: "Configuration", jsonc: "Configuration", json5: "Configuration", yaml: "Configuration", yml: "Configuration",
        toml: "Configuration", ini: "Configuration", conf: "Configuration", cfg: "Configuration", config: "Configuration",
        nix: "Configuration", env: "Configuration", properties: "Configuration", plist: "Configuration",
        gitignore: "Configuration", gitattributes: "Configuration", dockerignore: "Configuration", editorconfig: "Configuration",
        xml: I18n.tr("Données"), jsonl: I18n.tr("Données"), ndjson: I18n.tr("Données"), parquet: I18n.tr("Données"), orc: I18n.tr("Données"), avro: I18n.tr("Données"),
        arrow: I18n.tr("Données"), feather: I18n.tr("Données"), xsd: I18n.tr("Données"), dtd: I18n.tr("Données"), rdf: I18n.tr("Données"), ttl: I18n.tr("Données"),
        db: I18n.tr("Bases de données"), sqlite: I18n.tr("Bases de données"), sqlite3: I18n.tr("Bases de données"), mdb: I18n.tr("Bases de données"),
        accdb: I18n.tr("Bases de données"), mdf: I18n.tr("Bases de données"), ldf: I18n.tr("Bases de données"), bak: I18n.tr("Bases de données"),
        dbf: I18n.tr("Bases de données"), dump: I18n.tr("Bases de données"), rdb: I18n.tr("Bases de données"), sql: I18n.tr("Bases de données"),
        png: "Images", jpg: "Images", jpeg: "Images", jfif: "Images", gif: "Images", bmp: "Images",
        webp: "Images", avif: "Images", heic: "Images", heif: "Images", tiff: "Images", tif: "Images",
        ico: "Images", svg: "Images", svgz: "Images", psd: "Images", xcf: "Images", kra: "Images", ora: "Images",
        raw: "Images RAW", cr2: "Images RAW", cr3: "Images RAW", nef: "Images RAW", arw: "Images RAW",
        dng: "Images RAW", orf: "Images RAW", rw2: "Images RAW", raf: "Images RAW", pef: "Images RAW", srw: "Images RAW",
        mp4: I18n.tr("Vidéos"), m4v: I18n.tr("Vidéos"), mkv: I18n.tr("Vidéos"), webm: I18n.tr("Vidéos"), avi: I18n.tr("Vidéos"), mov: I18n.tr("Vidéos"), qt: I18n.tr("Vidéos"),
        wmv: I18n.tr("Vidéos"), asf: I18n.tr("Vidéos"), mpg: I18n.tr("Vidéos"), mpeg: I18n.tr("Vidéos"), mts: I18n.tr("Vidéos"), m2ts: I18n.tr("Vidéos"), mxf: I18n.tr("Vidéos"),
        vob: I18n.tr("Vidéos"), ogv: I18n.tr("Vidéos"), flv: I18n.tr("Vidéos"), f4v: I18n.tr("Vidéos"), "3gp": I18n.tr("Vidéos"), "3g2": I18n.tr("Vidéos"), rm: I18n.tr("Vidéos"), rmvb: I18n.tr("Vidéos"), divx: I18n.tr("Vidéos"),
        mp3: "Audio", wav: "Audio", wave: "Audio", aiff: "Audio", aif: "Audio", flac: "Audio", alac: "Audio",
        m4a: "Audio", aac: "Audio", ac3: "Audio", ogg: "Audio", oga: "Audio", opus: "Audio", wma: "Audio",
        amr: "Audio", ape: "Audio", mid: "Audio", midi: "Audio",
        ttf: "Polices", otf: "Polices", ttc: "Polices", woff: "Polices", woff2: "Polices", eot: "Polices",
        pfb: "Polices", pfm: "Polices", fon: "Polices",
        zip: "Archives", zipx: "Archives", rar: "Archives", "7z": "Archives", tar: "Archives", gz: "Archives",
        tgz: "Archives", bz2: "Archives", xz: "Archives", zst: "Archives", lz4: "Archives", cab: "Archives",
        arj: "Archives", ace: "Archives", lzh: "Archives", lha: "Archives",
        exe: I18n.tr("Exécutables"), msi: I18n.tr("Exécutables"), msix: I18n.tr("Exécutables"), appx: I18n.tr("Exécutables"), deb: I18n.tr("Exécutables"),
        rpm: I18n.tr("Exécutables"), appimage: I18n.tr("Exécutables"), pkg: I18n.tr("Exécutables"), apk: I18n.tr("Exécutables"), aab: I18n.tr("Exécutables"),
        ipa: I18n.tr("Exécutables"), bin: I18n.tr("Exécutables"), run: I18n.tr("Exécutables"), com: I18n.tr("Exécutables"),
        iso: "Disques & ISO", dmg: "Disques & ISO", vhd: "Disques & ISO", vhdx: "Disques & ISO", vdi: "Disques & ISO",
        vmdk: "Disques & ISO", qcow: "Disques & ISO", qcow2: "Disques & ISO", cue: "Disques & ISO", nrg: "Disques & ISO", toast: "Disques & ISO",
        epub: I18n.tr("Livres numériques"), mobi: I18n.tr("Livres numériques"), azw: I18n.tr("Livres numériques"), azw3: I18n.tr("Livres numériques"),
        fb2: I18n.tr("Livres numériques"), cbz: I18n.tr("Livres numériques"), cbr: I18n.tr("Livres numériques"), cb7: I18n.tr("Livres numériques"),
        cbt: I18n.tr("Livres numériques"), chm: I18n.tr("Livres numériques"), djvu: I18n.tr("Livres numériques"), djv: I18n.tr("Livres numériques"),
        obj: I18n.tr("Modèles 3D"), fbx: I18n.tr("Modèles 3D"), gltf: I18n.tr("Modèles 3D"), glb: I18n.tr("Modèles 3D"), dae: I18n.tr("Modèles 3D"),
        blend: I18n.tr("Modèles 3D"), "3ds": I18n.tr("Modèles 3D"), "3dm": I18n.tr("Modèles 3D"), stl: I18n.tr("Modèles 3D"), ply: I18n.tr("Modèles 3D"),
        usd: I18n.tr("Modèles 3D"), usdz: I18n.tr("Modèles 3D"), max: I18n.tr("Modèles 3D"), c4d: I18n.tr("Modèles 3D"),
        dwg: "CAO", dxf: "CAO", dwf: "CAO", dgn: "CAO", step: "CAO", stp: "CAO", iges: "CAO", igs: "CAO",
        sldprt: "CAO", sldasm: "CAO", ipt: "CAO", iam: "CAO",
        shp: "SIG & Cartes", shx: "SIG & Cartes", gpx: "SIG & Cartes", kml: "SIG & Cartes", kmz: "SIG & Cartes",
        geojson: "SIG & Cartes", gpkg: "SIG & Cartes", mbtiles: "SIG & Cartes",
        pem: I18n.tr("Certificats & Clés"), crt: I18n.tr("Certificats & Clés"), cer: I18n.tr("Certificats & Clés"), der: I18n.tr("Certificats & Clés"),
        gpg: I18n.tr("Certificats & Clés"), asc: I18n.tr("Certificats & Clés"), pfx: I18n.tr("Certificats & Clés"), p12: I18n.tr("Certificats & Clés"),
        csr: I18n.tr("Certificats & Clés"), jks: I18n.tr("Certificats & Clés"), ppk: I18n.tr("Certificats & Clés"),
        nes: "Jeux & ROM", sfc: "Jeux & ROM", smc: "Jeux & ROM", gba: "Jeux & ROM", gbc: "Jeux & ROM", gb: "Jeux & ROM",
        nds: "Jeux & ROM", n64: "Jeux & ROM", z64: "Jeux & ROM", unity: "Jeux & ROM", unitypackage: "Jeux & ROM",
        uasset: "Jeux & ROM", umap: "Jeux & ROM", godot: "Jeux & ROM", pck: "Jeux & ROM",
        onnx: "IA & Machine Learning", pt: "IA & Machine Learning", pth: "IA & Machine Learning", ckpt: "IA & Machine Learning",
        safetensors: "IA & Machine Learning", gguf: "IA & Machine Learning", ggml: "IA & Machine Learning",
        tflite: "IA & Machine Learning", h5: "IA & Machine Learning", keras: "IA & Machine Learning",
        pkl: "IA & Machine Learning", pickle: "IA & Machine Learning", npy: "IA & Machine Learning", npz: "IA & Machine Learning",
        torrent: "Torrents"
    })

    function categoryForFile(path) {
        var name = path.split("/").pop()
        var ext  = name.indexOf(".") > 0 ? name.split(".").pop().toLowerCase() : ""
        return root.fileCategoryMap[ext] || I18n.tr("Autres")
    }

    property var appUsage: ({})

    function cloneMap(m) { var o = {}
 for (var k in m) o[k] = m[k]; return o }

    function toBase64(str) {
        var encoded = encodeURIComponent(str)
        var bytes = []
        for (var i = 0; i < encoded.length; i++) {
            if (encoded[i] === '%') {
                bytes.push(parseInt(encoded.substr(i + 1, 2), 16))
                i += 2
            } else {
                bytes.push(encoded.charCodeAt(i))
            }
        }
        return Qt.btoa(bytes)
    }

    readonly property var todos: TasksState.tasks

    function addTodo(text)  { TasksState.addTask(text) }
    function toggleTodo(id) { TasksState.toggleTask(id) }
    function removeTodo(id) { TasksState.removeTask(id) }

    Process { id: shellExecProc; command: ["true"] }

    function runShellCommand(cmd) {
        var script = "#!/usr/bin/env bash\n" + cmd + "\nstatus=$?\necho\nif [ $status -eq 0 ]; then echo '[terminé]'; else echo \"[erreur, code $status]\"; fi\nread -p 'Appuyez sur Entrée pour fermer'\n"
        var scriptB64 = root.toBase64(script)
        shellExecProc.command = ["bash", "-c",
            "mkdir -p ~/.cache/quickintosh && echo " + scriptB64 + " | base64 -d > ~/.cache/quickshell/spotlight_shell_run.sh && chmod +x ~/.cache/quickshell/spotlight_shell_run.sh && " +
            "term=$(command -v foot || command -v kitty || command -v alacritty || command -v wezterm || command -v xterm); " +
            "\"$term\" -e ~/.cache/quickshell/spotlight_shell_run.sh"
        ]
        shellExecProc.running = true
    }

    function recordAppUsage(data) {
        if (!data || typeof data.execute !== "function") return
        var key = data.name
        if (!key) return
        const prefs = ShellConfig.options.spotlight
        if (data.id) prefs.recentIds = [data.id].concat(Array.from(prefs.recentIds).filter(id=>id!==data.id)).slice(0,24)
        var counts = root.cloneMap(root.appUsage)
        counts[key] = (counts[key] || 0) + 1
        root.appUsage = counts
        var b64 = root.toBase64(JSON.stringify(counts))
        usageSaveProc.command = ["sh", "-c", "mkdir -p ~/.cache/quickshell && echo " + b64 + " | base64 -d > ~/.cache/quickshell/spotlight_app_usage.json"]
        usageSaveProc.running = true
    }

    Connections {
        target: ShellConfig.options.spotlight
        function onUsageResetChanged() {
            if (!ShellConfig.ready) return
            root.appUsage = {}
            Quickshell.execDetached(["rm","-f",Quickshell.env("HOME")+"/.cache/quickshell/spotlight_app_usage.json"])
        }
    }
    function sortAppsByUsage(apps) {
        var usage = root.appUsage
        return apps.slice().sort(function(a, b) {
            var ca = usage[a.name] || 0
            var cb = usage[b.name] || 0
            if (ca !== cb) return cb - ca
            return a.name.localeCompare(b.name)
        })
    }

    readonly property var alphabeticalApps: DesktopEntries.applications.values.slice().sort(function(a, b) { return a.name.localeCompare(b.name) })
    readonly property var cachedAppItems: {
        var sorted = root.sortAppsByUsage(root.alphabeticalApps)
        var out = []
        for (var i = 0; i < sorted.length; i++) out.push(root.wrapApp(sorted[i], root.categoryForApp(sorted[i])))
        return out
    }

    function wrapApp(entry, cat) {
        return { id: entry.id, name: entry.name, icon: entry.icon, _category: cat, execute: function() { entry.execute() } }
    }

    Process {
        id: usageLoadProc
        running: true
        command: ["sh", "-c", "cat ~/.cache/quickshell/spotlight_app_usage.json 2>/dev/null || echo '{}'"]
        stdout: StdioCollector { id: usageLoadOut }
        onExited: {
            try { root.appUsage = JSON.parse(usageLoadOut.text.trim() || "{}") } catch(e) { root.appUsage = {} }
        }
    }

    Process { id: usageSaveProc; command: ["sh", "-c", "true"] }

    property string previewWallpaper: ""
    property string nextRandom: ""

    function pickNextRandom() {
        var pool = root.wallpaperList.filter(function(w) { return w.path !== root.currentWallpaper })
        root.nextRandom = pool.length > 0 ? pool[Math.floor(Math.random() * pool.length)].path : ""
    }

    onWallpaperListChanged: if (root.nextRandom === "") root.pickNextRandom()

    Binding {
        target: GlassWallpaper
        property: "preview"
        value: root.previewWallpaper
    }

    readonly property string currentWallpaper: root.previewWallpaper !== ""
        ? root.previewWallpaper
        : (GlassWallpaper.videoActive ? "" : GlassWallpaper.stillPath)

    function isVideoPath(path) {
        return /\.(mp4|webm|mkv|mov)$/i.test(path)
    }

    function setWallpaper(path, persist) {
        var video = root.isVideoPath(path)
        if (persist) {
            if (video) {
                ShellConfig.options.wallpaper.videoPath = path
            } else {
                ShellConfig.options.wallpaper.videoPath = ""
                ShellConfig.options.wallpaper.path = path
            }
            root.previewWallpaper = ""
            root.pickNextRandom()
        } else if (!video) {
            root.previewWallpaper = path
        }
    }

    Variants {
        model: Quickshell.screens
        PanelWindow {
    Binding on visible { when: Startup.Gate.pending; value: false }

            id: bgWin
            WallpaperEngine { id: enginePlayer; output: bgWin.modelData.name }
            property string failedPath: ""
            onFailedPathChanged:GlassWallpaper.videoError(modelData.name,failedPath)
            onScreenVideoChanged:failedPath=""
            readonly property bool liveBackground: enginePlayer.showing && !GlassWallpaper.preview
            mask: Region {}
            required property var modelData
            screen: modelData
            WlrLayershell.layer:     WlrLayer.Background
            WlrLayershell.namespace: "quickshell:wallpaper"
            exclusiveZone: -1
            anchors { top: true; left: true; right: true; bottom: true }
            color: liveBackground ? "transparent" : ShellConfig.options.wallpaper.backgroundColor

            property string source: ""
            readonly property string candidate: GlassWallpaper.preview || WallpaperSettings.pathFor(screen.name) ||
                (bgWin.screenVideo && !bgWin.failedPath ? "" : GlassWallpaper.originalPath)
            Binding {
                target: bgWin
                property: "source"
                value: bgWin.candidate
                when: !enginePlayer.waiting || !!GlassWallpaper.preview
                restoreMode: Binding.RestoreNone
            }
            readonly property string screenVideo:!WallpaperSettings.options.videoEnabled || GlassWallpaper.preview ? '' : WallpaperSettings.videoFor(screen.name) || (!WallpaperSettings.independent(screen.name) && GlassWallpaper.videoActive ? ShellConfig.options.wallpaper.videoPath:'')
            property var currentImg: null

            onSourceChanged: {
                if (source === "") {
                    currentImg = null
                    for (var i = bgContent.children.length - 1; i >= 0; i--) bgContent.children[i].destroy()
                    return
                }
                currentImg = imgComp.createObject(bgContent, { path: source })
                if (currentImg.status === Image.Ready) GlassWallpaper.settle(currentImg.path)
            }

            Component.onCompleted: {
                if (source !== "") {
                    currentImg = imgComp.createObject(bgContent, { path: source })
                    if (currentImg.status === Image.Ready) GlassWallpaper.settle(currentImg.path)
                }
            }

            Item {
                id: bgContent
                visible:!videoLayer.active || !!GlassWallpaper.preview || bgWin.failedPath===bgWin.screenVideo
                opacity: bgWin.liveBackground ? 0 : 1
                Behavior on opacity { NumberAnimation { duration: ShellConfig.options.wallpaper.transitionMs } }
                anchors.fill: parent
            }

            Loader {
                id: videoLayer
                anchors.fill: parent
                active: bgWin.screenVideo!==""
                source: "../../../../components/VideoWallpaper.qml"
                onLoaded: {
                    GlassWallpaper.videoError(bgWin.modelData.name,"")
                    item.decodeFailed.connect(function(file) {
                        if(file===bgWin.screenVideo)bgWin.failedPath=file
                        if (file && file === WallpaperSettings.sharedVideos[bgWin.modelData.name])
                            enginePlayer.failedVideo=enginePlayer.selectedPath
                    })
                    item.source = Qt.binding(function() { return bgWin.screenVideo })
                    item.paused = Qt.binding(function() { return WallpaperVideo.pauseReason(bgWin.screen.name)!=='' })
                }
            }

            Rectangle{anchors.fill:parent;color:"black";opacity:ShellConfig.options.wallpaper.dim;z:2}
            Column {
                anchors.centerIn: parent
                spacing: 8
                visible: !bgWin.liveBackground && ShellConfig.ready && I18n.ready && bgWin.source === "" && !GlassWallpaper.videoActive

                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: I18n.tr("Aucun fond d'écran")
                    color: "#ffffff"
                    opacity: 0.9
                    font.pixelSize: 24
                    font.weight: Font.Medium
                }

                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: I18n.tr("Choisis une image dans Réglages › Fond d'écran, ou ajoute-en dans") + " " + ShellConfig.options.spotlight.indexing.wallpaperDir
                    color: "#ffffff"
                    opacity: 0.55
                    font.pixelSize: 14
                }
            }

            Image {
                visible: false
                width: 1
                height: 1
                source: root.nextRandom !== "" ? "file://" + root.nextRandom : ""
                asynchronous: true
                cache: true
                sourceSize: Qt.size(bgWin.width * (bgWin.screen?.devicePixelRatio ?? 1),
                                     bgWin.height * (bgWin.screen?.devicePixelRatio ?? 1))
            }

            Component {
                id: imgComp
                Image {
                    id: img
                    property string path
                    anchors.fill: parent
                    source: path !== "" ? "file://" + path : ""
                    fillMode: ShellConfig.options.wallpaper.fit==='fit' ? Image.PreserveAspectFit:ShellConfig.options.wallpaper.fit==='stretch' ? Image.Stretch:ShellConfig.options.wallpaper.fit==='center' ? Image.Pad:Image.PreserveAspectCrop
                    asynchronous: true

                    cache: true
                    sourceSize: Qt.size(bgWin.width * (bgWin.screen?.devicePixelRatio ?? 1),
                                         bgWin.height * (bgWin.screen?.devicePixelRatio ?? 1))
                    opacity: 0

                    onStatusChanged: if (status === Image.Ready) { fadeAnim.start(); if (bgWin.currentImg === img) GlassWallpaper.settle(path) }

                    NumberAnimation on opacity {
                        id: fadeAnim
                        running: false
                        from: 0
                        to: 1
                        duration: ShellConfig.options.wallpaper.transitionMs
                    }

                    Timer {
                        running: bgWin.currentImg !== img && bgWin.currentImg !== null && bgWin.currentImg.status === Image.Ready
                        interval: ShellConfig.options.wallpaper.transitionMs+10
                        onTriggered: img.destroy()
                    }
                }
            }
        }
    }

    Loader {
        id: spotlightLoader
        active: !Startup.Gate.pending && (root._spotlightLoaded)
        asynchronous: !root.opened
        sourceComponent: Component {
            PanelWindow {
    Binding on visible { when: Startup.Gate.pending; value: false }

                id: win

                PadUI.ControllerScope {
                    id:spotlightPad
                    area:"spotlight"
                    scope:win.contentItem
                    active:root.opened && !win.closing && win.visible
                    priority:65
                    autoSelect:false
                    onDismissed:win.closeGracefully()
                    handler: button=>{
                        if(button===3) {spotlightPad.edit(searchField);return true}
                        if(button===1) {win.closeGracefully();return true}
                        if(win.gridMode && !win.showingShellOutput) {grid.navigatePad(button);return true}
                        if(button===11 || button===12 || button===101 || button===102)
                            win.currentIdx=Math.max(0,Math.min(win.answers.length-1,win.currentIdx+(button===11?-1:button===12?1:button===101?-5:5)))
                        if(button===0 && win.answers[win.currentIdx]) {
                            const item=win.answers[win.currentIdx]
                            if(item.dummy && item.targetPrefix) searchField.applyPrefix(item.targetPrefix)
                            else results.activateIndex(win.currentIdx)
                        }
                        return true
                    }
                }
                visible: root.opened || hideAnim.running
                mask: Region {x:0;y:32;width:win.width;height:root.opened && !win.closing ? Math.max(0,win.height-32):0}

                screen: {
                    var focused = Hyprland.focusedMonitor
                    if (focused) {
                        var s = Quickshell.screens.find(function(sc) { return sc.name === focused.name })
                        if (s) return s
                    }
                    return Quickshell.screens[0]
                }

                WlrLayershell.layer:         WlrLayer.Overlay
                WlrLayershell.namespace:     "quickshell:spotlight"
                WlrLayershell.keyboardFocus: root.opened && !win.closing ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
                color:         "transparent"
                exclusiveZone: -1
                anchors { top: true; left: true; right: true; bottom: true }

                property bool   actionsShown:   false
                property bool   closing:        false
                readonly property bool splitTarget: actionsShown && !closing
                property real   splitProgress:  splitTarget ? 1 : 0
                Behavior on splitProgress { NumberAnimation { duration: win.splitTarget ? splitGlass.totalDuration : splitGlass.totalDuration * 0.7; easing.type: Easing.Linear } }
                property string selectedAction: "applications"
                property string preparedGrid:"applications"
                onSelectedActionChanged:if(selectedAction==="applications" || selectedAction==="files")preparedGrid=selectedAction
                property string hoveredAction:  ""
                property int    currentIdx:     0
                property var    fileAnswers:    []
                readonly property bool clipboardMode: selectedAction === "clipboard"

                readonly property bool gridMode: nav.gridMode
                readonly property var fileTypes: nav.formats
                readonly property string query: searchField.text
                readonly property var browser: nav
                readonly property bool wallpaperMode: win.answers.length > 0 && win.answers[0].isWallpaper === true

                onAnswersChanged: {
                    if (win.currentIdx >= win.answers.length) win.currentIdx = Math.max(0, win.answers.length - 1)
                }

                onWallpaperModeChanged: {
                    if (win.wallpaperMode) {
                        if (win.answers.length > 0) wallPreviewDebounce.trigger(win.answers[win.currentIdx].path)
                    } else {
                        wallPreviewDebounce.stop()
                        root.previewWallpaper = ""
                    }
                }
                onCurrentIdxChanged: {
                    if (win.wallpaperMode && win.answers[win.currentIdx]) wallPreviewDebounce.trigger(win.answers[win.currentIdx].path)
                }

                Timer {
                    id: wallPreviewDebounce
                    interval: 120
                    repeat: false
                    property string pendingPath: ""
                    function trigger(path) { pendingPath = path; restart() }
                    onTriggered: root.setWallpaper(pendingPath, false)
                }

                property var unifiedSections: {
                    if (win.selectedAction !== "search") return []
                    var t = searchField.text
                    if (t === "") return []
                    var tl = t.toLowerCase()
                    var sections = []

                    var apps = ShellConfig.options.spotlight.sources.applications
                        ? ApplicationSearch.matches(DesktopEntries.applications.values, tl, root.appUsage, 5)
                        : []
                    if (apps.length > 0) sections.push({ title: I18n.tr("Applications"), items: apps })

                    var filePaths = ShellConfig.options.spotlight.sources.files ? root.searchIndex(t, 6) : []
                    if (filePaths.length > 0) {
                        var fileEntries = []
                        for (var fi = 0; fi < filePaths.length; fi++) fileEntries.push(win.makeFileEntry(filePaths[fi]))
                        sections.push({ title: I18n.tr("Fichiers"), items: fileEntries })
                    }

                    var sys = ShellConfig.options.spotlight.sources.actions
                        ? root.allActions.filter(function(a) {
                            if (a.controllerPage === "library" && apps.some(ApplicationSearch.isQuickGaming)) return false

                            if (a.title.toLowerCase().indexOf(tl) !== -1) return true
                            if (a.keywords) {
                                for (var ki = 0; ki < a.keywords.length; ki++) {
                                    if (a.keywords[ki].indexOf(tl) !== -1) return true
                                }
                            }
                            return false
                        }).slice(0, 4)
                        : []
                    if (sys.length > 0) sections.push({ title: I18n.tr("Actions"), items: sys })

                    var mathStripped = t.trim().replace(/\b(pi|tau|e|phi)\b/gi, "").replace(/\b(sqrt|cbrt|abs|sin|cos|tan|asin|acos|atan|sinh|cosh|tanh|ln|log2|log|exp|floor|ceil|round|sign|min|max|pow|atan2|hypot)\b/gi, "")
                    if (/[0-9]/.test(t) && /^[0-9+\-*/^%!().,\s]*$/.test(mathStripped)) {
                        var calcRes = Calc.evaluate(t)
                        if (calcRes.ok) {
                            sections.push({ title: I18n.tr("Calculatrice"), items: [{ title: Library.formatNumber(calcRes.value, I18n.localeName ? Qt.locale(I18n.localeName) : Qt.locale()), description: I18n.tr("Entrée pour copier"), icon: "accessories-calculator", isCalc: true, value: Library.formatNumber(calcRes.value, I18n.localeName ? Qt.locale(I18n.localeName) : Qt.locale()) }] })
                        } else {
                            sections.push({ title: I18n.tr("Calculatrice"), items: [{ title: calcRes.error, description: I18n.tr("Expression invalide"), icon: "dialog-error", isCalcError: true }] })
                        }
                    }

                    if (ShellConfig.options.spotlight.sources.webSearch) {
                        sections.push({ title: I18n.tr("Web"), items: [{ title: I18n.tr("Rechercher '") + t + "'", description: I18n.tr("Recherche"), icon: "internet-web-browser", isWeb: true, query: t }] })
                    }

                    return sections
                }

                readonly property var answers: {
                    if (nav.apps) return nav.filterApps()
                    if (nav.actions && nav.filter) return rawAnswers.filter(row => Library.actionGroup(row) === nav.filter)
                    return rawAnswers
                }
                readonly property var rawAnswers: {
                    var t = searchField.text
                    var action = win.selectedAction

                    if (t.startsWith(">")) {
                        var sub = t.substring(1)
                        var out = []

                        var calcRest = root.extractRest(sub, root.calcAliases)
                        if (calcRest !== null) {
                            var expr = calcRest.trim()
                            if (expr !== "") {
                                var calcRes2 = Calc.evaluate(expr)
                                if (calcRes2.ok) {
                                    out.push({ title: Library.formatNumber(calcRes2.value, Qt.locale(I18n.localeName)), description: I18n.tr("Calculatrice (Entrée pour copier)"), icon: "accessories-calculator", isCalc: true, value: Library.formatNumber(calcRes2.value, Qt.locale(I18n.localeName)) })
                                } else {
                                    out.push({ title: calcRes2.error, description: I18n.tr("Expression invalide"), icon: "dialog-error", isCalcError: true })
                                }
                            }
                        }
                        else {
                            var searchRest = root.extractRest(sub, root.searchAliases)
                            if (searchRest !== null) {
                                var q = searchRest.trim()
                                if (q !== "") {
                                    out.push({ title: I18n.tr("Rechercher '") + q + "'", description: I18n.tr("Recherche"), icon: "internet-web-browser", isWeb: true, query: q })
                                }
                            }
                            else {
                                var wallRest = root.extractRest(sub, root.wallAliases)
                                if (wallRest !== null) {
                                    var wq = wallRest.trim().toLowerCase()
                                    for (var i = 0; i < root.wallpaperList.length; i++) {
                                        if (wq === "" || root.wallpaperList[i].title.toLowerCase().indexOf(wq) !== -1) {
                                            out.push(root.wallpaperList[i])
                                        }
                                    }
                                }
                                else {
                                    var emojiRest = root.extractRest(sub, root.emojiAliases)
                                    if (emojiRest !== null) {
                                        var eq = emojiRest.trim().toLowerCase()
                                        var edata = EmojiData.list()
                                        for (var ei = 0; ei < edata.length && out.length < 40; ei++) {
                                            var erow = edata[ei]
                                            if (eq === "" || erow[1].indexOf(eq) !== -1 || erow[2].indexOf(eq) !== -1) {
                                                out.push({ title: erow[1], description: I18n.tr("Emoji · Entrée pour copier"), isEmoji: true, value: erow[0], emojiUrl: root.emojiCdnUrl(erow[0]) })
                                            }
                                        }
                                    }
                                    else {
                                        var shellRest = root.extractRest(sub, root.shellAliases)
                                        if (shellRest !== null) {
                                            var scmd = shellRest.trim()
                                            if (scmd !== "") {
                                                out.push({ title: scmd, description: I18n.tr("Commande shell · Entrée pour exécuter dans un terminal"), icon: "utilities-terminal", isShellCmd: true, value: scmd })
                                            }
                                        }
                                        else {
                                            var todoRest = root.extractRest(sub, root.todoAliases)
                                            if (todoRest !== null) {
                                                var task = todoRest.trim()
                                                if (task !== "") {
                                                    out.push({ title: I18n.tr("Ajouter : '") + task + "'", description: I18n.tr("Entrée pour enregistrer"), icon: "notch/plus-circle.svg", isTodoAdd: true, value: task })
                                                } else if (root.todos.length === 0) {
                                                    out.push({ title: I18n.tr("Aucune tâche"), description: I18n.tr("Tape du texte après >todo pour en ajouter"), icon: "notch/list.svg", dummy: true, targetPrefix: ">todo " })
                                                } else {
                                                    for (var ti = 0; ti < root.todos.length; ti++) {
                                                        var td = root.todos[ti]
                                                        out.push({
                                                            title: td.text,
                                                            description: td.done ? I18n.tr("Terminé · Entrée pour supprimer") : I18n.tr("Entrée pour marquer comme terminé"),
                                                            icon: td.done ? "notch/check-circle.svg" : "notch/circle.svg",
                                                            isTodoItem: true,
                                                            todoId: td.id,
                                                            todoDone: td.done
                                                        })
                                                    }
                                                }
                                            }
                                            else {
                                                var filter = sub.trim().toLowerCase()
                                                if (filter === "") {
                                                    out.push({ title: I18n.tr("Calculatrice"),    description: I18n.tr("Prefix: >= ou >calc — pi, e, sin, sqrt, log, ^, !, %..."), icon: "accessories-calculator", dummy: true, targetPrefix: ">calc " })
                                                    out.push({ title: I18n.tr("Recherche"), description: I18n.tr("Prefix: >? ou >search"),  icon: "internet-web-browser",   dummy: true, targetPrefix: ">search " })
                                                    out.push({ title: I18n.tr("Fonds d'écran"),   description: I18n.tr("Prefix: >~ ou >wall"),    icon: "image-x-generic",        dummy: true, targetPrefix: ">wall " })
                                                    out.push({ title: I18n.tr("Emoji"),           description: I18n.tr("Prefix: >: ou >emoji"),   icon: "face-smile",             dummy: true, targetPrefix: ">emoji " })
                                                    out.push({ title: I18n.tr("Commande shell"),  description: I18n.tr("Prefix: >$ ou >sh"),      icon: "utilities-terminal",     dummy: true, targetPrefix: ">sh " })
                                                    out.push({ title: I18n.tr("Todo"),            description: I18n.tr("Prefix: >+ ou >todo — vide pour voir la liste"),    icon: "notch/check-circle.svg",               dummy: true, targetPrefix: ">todo " })
                                                }
                                                var sys2 = root.allActions.filter(function(a) {
                                                    if (filter === "") return true
                                                    if (a.title.toLowerCase().indexOf(filter) !== -1) return true
                                                    if (a.keywords) {
                                                        for (var ki = 0; ki < a.keywords.length; ki++) {
                                                            if (a.keywords[ki].indexOf(filter) !== -1) return true
                                                        }
                                                    }
                                                    return false
                                                })
                                                for (var j = 0; j < sys2.length; j++) out.push(sys2[j])
                                            }
                                        }
                                    }
                                }
                            }
                        }
                        return out
                    }

                    if (action === "search") {
                        if (t === "") return []
                        var flat = []
                        for (var s = 0; s < win.unifiedSections.length; s++) {
                            var sec = win.unifiedSections[s]
                            for (var it = 0; it < sec.items.length; it++) {
                                var item = sec.items[it]
                                if (typeof item.execute === "function") {
                                    flat.push(Object.assign(root.wrapApp(item,""), {_section:sec.title}))
                                    continue
                                }
                                var tagged = { _section: sec.title }
                                for (var key in item) tagged[key] = item[key]
                                flat.push(tagged)
                            }
                        }
                        return flat
                    }

                    if (action === "files")     return win.fileAnswers
                    if (action === "clipboard") return []
                    return []
                }

                readonly property string topHitLabel: {
                    if (searchField.text === "" || win.answers.length === 0) return ""
                    var a = win.answers[win.currentIdx] || win.answers[0]
                    if (!a || a.dummy) return ""
                    if (typeof a.execute === "function") return I18n.tr("Ouvrir")
                    if (a.isWallpaper) return "Appliquer"
                    if (a.isCalc) return I18n.tr("Copier")
                    if (a.isWeb) return I18n.tr("Rechercher")
                    if (a.clipFile) return I18n.tr("Copier")
                    if (a.clipImage) return I18n.tr("Copier")
                    if (a.isEmoji) return I18n.tr("Copier")
                    if (a.isShellCmd) return I18n.tr("Exécuter")
                    if (a.isTodoAdd) return I18n.tr("Enregistrer")
                    if (a.isTodoItem) return a.todoDone ? I18n.tr("Supprimer") : "Marquer fait"
                    if (a.randomWallpaper) return "Changer"
                    if (a.reindex) return I18n.tr("Actualiser")
                    if (a.cmd) return I18n.tr("Exécuter")
                    if (a.path) return I18n.tr("Ouvrir")
                    return ""
                }

                readonly property var appItems: root.cachedAppItems
                property var fileItems: {
                    if (win.selectedAction !== "files" || searchField.text !== "") return []
                    return win.fileAnswers
                }

                function makeFileEntry(p) {
                    var parts = p.split("/")
                    var name  = parts[parts.length - 1]
                    var cat   = root.categoryForFile(p)
                    return {
                        name: name, title: name, description: p,
                        icon: IconResolver.fileIconName(name),
                        path: p,
                        isImage: Library.matchesType(p, Library.extensions.images),
                        isVideo: Library.matchesType(p, Library.extensions.videos),
                        _category: cat
                    }
                }


                function refreshFiles(query) {
                    const prefs = ShellConfig.options.spotlight
                    const indexed = query || nav.formats.length ? root.searchIndex(query,40) : root.fileIndex
                    const paths = Library.filePaths(RecentFiles.files,indexed,query,nav.formats,prefs.indexing.excludePaths)
                    win.fileAnswers = paths.map((path,i) => {
                        const row = win.makeFileEntry(path)
                        if (!query) row._section = prefs.suggestFiles && i < 6 ? I18n.tr("Suggestions") : I18n.tr("Recents")
                        return row
                    })
                    win.currentIdx = 0
                }
                Connections {
                    target: RecentFiles
                    function onFilesChanged() { if (nav.files && !searchField.text) win.refreshFiles("") }
                }

                function clickAction(action) {
                    if (action === "favorites") {
                        win.clickAction("applications")
                        if (nav.apps) nav.filter = "favorites"
                        return
                    }
                     if(action==="emoji"){root.closeRequested();EmojiState.toggle();return}  if (action === "spotlight" || action === "applications") { searchField.text = ""; if (action === "spotlight") action = "" } if (action === "emoji") { searchField.text = ">emoji "; action = "actions" } else if (action === "command") { searchField.text = ">sh "; action = "actions" }
                    if (action === "applications" && !ShellConfig.options.spotlight.sources.applications) return
                    if (action === "files" && !ShellConfig.options.spotlight.sources.files) return
                    if (action === "actions" && !ShellConfig.options.spotlight.sources.actions) return
                    hoveredAction  = ""
                    selectedAction = action
                    actionsShown   = false
                    currentIdx     = 0
                    if (action === "clipboard") {
                        searchField.text = ""
                        clipboardPanel.begin()
                    } else searchField.forceActiveFocus()
                    if (action === "files") win.refreshFiles(searchField.text)
                    if (action === "actions") {
                        if (!searchField.text.startsWith(">")) searchField.text = ">"
                    }
                    if (action === "wallpapers") {
                        searchField.text = ">wall "
                    }
                }

                function prepareApps(){if(!root.opened)selectedAction="applications"}
                function doClose() {
                    root.askMode = false
                    nav.reset()
                    win.closing      = true
                    searchField.text = ""
                    actionsShown     = false
                    hoveredAction    = ""
                    // Preserve the prepared grid while the window is unmapped.
                    currentIdx       = 0
                    fileAnswers      = []
                    root.closeRequested()
                    appsWarmup.restart()
                    // Retain the compiled popup; visible=false unmaps the window.
                }

                function closeGracefully() {
                    if (win.closing) return
                    win.closing = true
                    showAnim.stop()
                    hideAnim.start()
                }

                function reopen() {
                    win.closing = false
                    hideAnim.stop()
                    nav.reset()
                    if (LauncherState.pendingAction === "") selectedAction = ""
                    root.applyPending()
                    win.focusInput()
                    showAnim.start()
                    Qt.callLater(function(){if(root.opened && !win.closing)win.focusInput()})
                }

                Shortcut { sequence:"Escape";context:Qt.WindowShortcut;enabled:root.opened && !win.closing && !win.clipboardMode && !nav.previewing && !nav.menuOpen && !searchField.hasPreedit;onActivated:nav.back() }

                function focusInput() {
                    if (win.clipboardMode) clipboardPanel.focusSearch()
                    else searchField.forceActiveFocus()
                }

                property string shellOutput:    ""
                property string shellOutputCmd: ""
                property bool   showingShellOutput: false

                function runInlineShell(cmd) {
                    win.shellOutputCmd = cmd
                    shellCaptureProc.command = ["bash", "-c", cmd]
                    shellCaptureProc.running = true
                }

                Process {
                    id: shellCaptureProc
                    stdout: StdioCollector { id: shellCaptureOut }
                    stderr: StdioCollector { id: shellCaptureErr }
                    onExited: {
                        var out = shellCaptureOut.text
                        var err = shellCaptureErr.text
                        var combined = out
                        if (err.trim() !== "") combined += (combined.trim() !== "" ? "\n\n--- erreurs ---\n" : "") + err
                        if (combined.trim() === "") combined = "(aucune sortie)"
                        win.shellOutput = combined
                        win.showingShellOutput = true
                    }
                }

                Component.onCompleted: {
                    if (root.opened) {
                        win.reopen()
                    }
                    if (LauncherState.pendingAction !== "") {
                        var pa = LauncherState.pendingAction
                        LauncherState.pendingAction = ""
                        win.clickAction(pa)
                    }
                }

                SequentialAnimation {
                    id: showAnim
                    PropertyAnimation { target: bgPanel; property: "opacity"; from: 0; to: 1; duration: Math.min(160, ShellMotion.enter()); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve }
                }
                SequentialAnimation {
                    id: hideAnim
                    PauseAnimation { duration: win.splitProgress > 0.02 ? splitGlass.totalDuration * 0.4 : 0 }
                    PropertyAnimation { target: bgPanel; property: "opacity"; to: 0; duration: Math.min(120, ShellMotion.exit(1.5)); easing.type: Easing.InOutCubic }
                    ScriptAction { script: win.doClose() }
                }

                MouseArea { anchors.fill: parent; onClicked: win.closeGracefully() }

                SplitGlass {
                    id: splitGlass
                    visible: win.splitProgress > 0
                    progress: win.splitProgress
                    bar: Qt.rect(bgPanel.x, bgPanel.y, bgPanel.width, bgPanel.height)
                    barRadius: bgPanel.radius
                    bubbleCenterY: bgPanel.y + 32
                    rightEdge: win.width / 2 + 442
                    baseColor: registered?.nativeOverride && !Theme.plainSurfaces
                        ? Qt.alpha(Theme.window, Math.max(.01,Theme.glassValue("spotlight","tintAlpha")))
                        : Theme.plainSurfaces ? root.glassColor : Theme.glassTintFor("spotlight")
                    rimColor: "transparent"
                    opacity: bgPanel.opacity
                }

                Item {
                    id: bgPanel
                    readonly property bool compactAsk: root.askMode && !win.selectedAction && !searchField.text
                    z: 1; opacity: 0
                    anchors.top:              parent.top
                    anchors.topMargin: Math.max(36, Math.min(200, win.height - height - 16))
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: Math.min(win.width - 24, bgPanel.compactAsk ? 320 : nav.previewing ? 760 : win.clipboardMode ? 540 :
                        (win.gridMode || win.showingShellOutput || nav.files || nav.apps) ? (nav.apps && !win.showingShellOutput ? nav.panelWidth : 680) : (win.actionsShown ? 340 : 540))
                    Behavior on width { enabled:root.opened && !win.gridMode && !win.clipboardMode; NumberAnimation { duration: Math.min(180, ShellMotion.split(1.5)); easing.type: Easing.InOutCubic } }
                    implicitHeight: nav.previewing ? Math.min(win.height - 64,600) : win.clipboardMode ? clipboardPanel.implicitHeight :
                        !root.askMode && !win.selectedAction && !searchField.text && !nav.browsing && !win.showingShellOutput
                        ? 64 : panelCol.implicitHeight + 8
                    readonly property real radius: Math.min(30, height/2)
                    BoxGlass {
                        objectName: "spotlight-control-glass"
                        anchors.fill: parent
                        radius: bgPanel.radius
                        color: "transparent"
                        light: "transparent"
                        visible: !splitGlass.visible
                    }

                    Loader {
                        id: quickPreview
                        anchors.fill: parent; z: 5
                        active: nav.previewing
                        sourceComponent: SpotlightPreview {
                            anchors.fill: parent
                            path: nav.previewPath
                            onStep: direction => nav.step(direction)
                            onBack: nav.back()
                            onLaunch: reveal => nav.openPath(path,reveal)
                        }
                    }
                    ClipboardPanel {
                        id: clipboardPanel
                        visible: win.clipboardMode
                        anchors.fill: parent
                        store: clipboardStore
                        onDismiss: nav.back()
                        onCategory: name => win.clickAction(name)
                    }
                    MouseArea {
                        visible: !win.clipboardMode && !nav.previewing
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked:    mouse.accepted = true
                        onPositionChanged: {
                            if (root.askMode || win.selectedAction !== "" || nav.menuOpen) return
                            win.actionsShown  = true
                            win.hoveredAction = ""
                        }

                        ColumnLayout {
                            id:              panelCol
                            anchors.left:    parent.left
                            anchors.right:   parent.right
                            anchors.top:     parent.top
                            anchors.margins: 4
                            spacing:         0

                            Item {
                                Layout.fillWidth:       true
                                Layout.preferredHeight: bgPanel.compactAsk ? 44 : 56

                                Impl.IconImage {
                                    id: searchIcon
                                    objectName: "spotlight-search-icon"
                                    readonly property string category: searchField.text.startsWith(">") ? "actions" : win.selectedAction
                                    readonly property bool apps: category === "applications"
                                    anchors.verticalCenter: parent.verticalCenter
                                    anchors.left: parent.left
                                    anchors.leftMargin: 26 - width / 2
                                    width: (apps || bgPanel.compactAsk) ? 18 : 24
                                    height: width
                                    source: {
                                        const review = Quickshell.shellDir + "/island-shelf/icons/review/"
                                        switch (category) {
                                        case "applications": return LayeredIcons.customApps ? LayeredIcons.appsSymbol : Qt.resolvedUrl("icons/apps.png")
                                        case "files": return Qt.resolvedUrl("icons/folder.png")
                                        case "actions": return Qt.resolvedUrl("icons/actions.png")
                                        case "clipboard": return Qt.resolvedUrl("icons/files.png")
                                        default: return Qt.resolvedUrl("icons/search.png")
                                        }
                                    }
                                    fillMode: Image.PreserveAspectFit
                                    smooth: true
                                    mipmap: true
                                    sourceSize: apps ? Qt.size(192,192) : Qt.size(0,0)
                                    color: Library.symbolTint(root.textColor, apps, LayeredIcons.customApps)
                                }

                                Text {
                                    anchors.verticalCenter: parent.verticalCenter
                                    anchors.left:           parent.left
                                    anchors.leftMargin:     52
                                    anchors.right:          parent.right
                                    anchors.rightMargin:    nav.visible ? nav.width + 10 : 8
                                    font.family:    "SF Pro Text"
                                    font.pixelSize: bgPanel.compactAsk ? 14 : 26
                                    font.weight:    Font.Medium
                                    color:          root.textColor
                                    opacity:        0.5
                                    renderType:     Text.NativeRendering
                                    id: searchPlaceholder
                                    visible: searchField.text === "" && !searchField.hasPreedit
                                    elide:          Text.ElideRight
                                    text: {
                                        if (win.hoveredAction === "" && win.selectedAction === "") return root.askMode ? nav.askLabel : I18n.tr("Spotlight Search")
                                        var act = win.hoveredAction !== "" ? win.hoveredAction : win.selectedAction
                                        if (act === "applications") return I18n.tr("Applications")
                                        if (act === "files")        return I18n.tr("Fichiers")
                                        if (act === "actions")      return I18n.tr("Actions")
                                        if (act === "clipboard")    return I18n.tr("Presse-papier")
                                        return root.askMode ? nav.askLabel : I18n.tr("Spotlight Search")
                                    }
                                }

                                Text {
                                    anchors.verticalCenter: searchField.verticalCenter
                                    id: completionHint
                                    x: searchField.textEnd + 2
                                    text: searchField.text.startsWith(">") ? root.computeTabHint(searchField.text.substring(1)) : ""
                                    visible: text !== "" && searchField.fitsAnnotation(x, implicitWidth)
                                    color:   root.textColor
                                    opacity: 0.35
                                    font.family:    "SF Pro Text"
                                    font.pixelSize: bgPanel.compactAsk ? 14 : 26
                                    font.weight:    Font.Medium
                                    renderType:     Text.NativeRendering
                                }

                                Rectangle {
                                    id: topHitBadge
                                    visible: !nav.calculation && !searchField.text.startsWith(">") && win.topHitLabel !== "" && searchField.fitsAnnotation(x, width)
                                    anchors.verticalCenter: searchField.verticalCenter
                                    x: searchField.textEnd + 10
                                    width: badgeLabel.implicitWidth + 16
                                    height: 24
                                    radius: 12
                                    color: Theme.fillControl
                                    Text {
                                        id: badgeLabel
                                        anchors.centerIn: parent
                                        text: I18n.tr("—  ") + win.topHitLabel
                                        color: root.textColor
                                        opacity: 0.7
                                        font.family:    "SF Pro Text"
                                        font.pixelSize: 13
                                        font.weight:    Font.Medium
                                        renderType:     Text.NativeRendering
                                    }
                                }

                                Text {
                                    anchors.right: nav.left; anchors.rightMargin: 6
                                    anchors.verticalCenter: parent.verticalCenter
                                    font.family: "SF Pro Text"; font.pixelSize: 23; font.weight: Font.Medium
                                    color: Theme.textPrimary
                                    visible: !!nav.calculation && searchField.fitsAnnotation(searchField.textEnd, implicitWidth)
                                    text: nav.calculation ? "= " + nav.calculation.title : ""
                                }
                                SpotlightBrowser {
                                    id: nav
                                    anchors.right: parent.right; anchors.rightMargin: 9
                                    height: parent.height
                                    visible: (root.askMode || !!win.selectedAction) && !win.clipboardMode
                                    win: win; host: root; field: searchField; grid: grid; results: results
                                    z: 3
                                }
                                TextField {
                                    id: searchField
                                    objectName:'launcher-search-field'
                                    SearchEditMenu{id:searchEditMenu;field:searchField;parent:Overlay.overlay}
                                    MouseArea{anchors.fill:parent;acceptedButtons:Qt.RightButton;onPressed:event=>searchEditMenu.openAt(searchField,event.x,event.y)}
                                    readonly property bool hasPreedit: inputMethodComposing || preeditText.length > 0
                                    readonly property real textEnd: x + leftPadding + Math.ceil(contentWidth)
                                    function fitsAnnotation(start, extent) {
                                        return activeFocus && !hasPreedit && start + Math.ceil(extent) <= x + width - rightPadding
                                    }
                                    leftPadding:0;rightPadding:0
                                    anchors.fill:        parent
                                    anchors.leftMargin:  50
                                    anchors.rightMargin: 14 + (nav.visible ? nav.width : 0)
                                    font.family:         "SF Pro Text"
                                    font.pixelSize:      bgPanel.compactAsk ? 14 : 26
                                    font.weight:         Font.Medium
                                    color:               root.textColor
                                    renderType:          Text.NativeRendering
                                    background:          Item {}
                                    focus: root.opened && !win.closing

                                    function applyPrefix(p) {
                                        text = p
                                        cursorPosition = p.length
                                    }

                                    cursorVisible: root.opened && !win.closing && activeFocus
                                    onTextChanged: {
                                        nav.expanded = false
                                        nav.explicitSelection = false
                                        win.currentIdx = 0
                                        root.queueFileSearch(text.startsWith(">") || nav.apps ? "" : text)
                                        var t = text
                                        if (win.showingShellOutput) win.showingShellOutput = false
                                        if (t.startsWith(">")) {
                                            if (win.selectedAction !== "actions") {
                                                win.hoveredAction = ""; win.selectedAction = "actions"; win.actionsShown = false; win.currentIdx = 0
                                            }
                                            return
                                        }
                                        if (t === "") {
                                            if (win.selectedAction === "files") { win.refreshFiles(""); return }
                                            if (win.selectedAction === "applications") { return }
                                            if (win.clipboardMode) return
                                            win.clickAction("")
                                            win.fileAnswers = []
                                            return
                                        }
                                        if (win.selectedAction === "" || win.selectedAction === "actions") {
                                            if (t.length > 0) win.clickAction("search")
                                        }
                                        if (win.selectedAction === "files") win.refreshFiles(t)
                                        if (win.clipboardMode) return
                                    }

                                    Keys.onPressed: function(event) {
                                        if (searchField.hasPreedit) { event.accepted = false; return }
                                        if (nav.key(event)) { event.accepted = true; return }
                                        if (event.key === Qt.Key_Tab) {
                                            var t = searchField.text
                                            if (t.startsWith(">")) {
                                                var hint = root.computeTabHint(t.substring(1))
                                                if (hint !== "") searchField.applyPrefix(t + hint)
                                            } else if (win.topHitLabel !== "") {
                                                var top = win.answers[win.currentIdx] || win.answers[0]
                                                var full = top && (top.name || top.title)
                                                if (full) searchField.applyPrefix(full)
                                            }
                                            event.accepted = true; return
                                        }
                                    }
                                }
                            }

                            Rectangle {
                                Layout.fillWidth:   true
                                Layout.leftMargin:  12
                                Layout.rightMargin: 12
                                height: 1; radius: 1; color: Theme.separator
                                objectName: "results-divider"
                                visible: nav.browsing || win.answers.length > 0
                            }
                            SpotlightFilters {
                                nav: win.browser
                                visible: win.browser.browsing && !win.showingShellOutput
                                Layout.fillWidth: true; Layout.leftMargin: 11; Layout.rightMargin: 11
                                Layout.topMargin: 7; Layout.preferredHeight: 30
                            }
                            SpotlightButton {
                                Layout.alignment: Qt.AlignHCenter
                                objectName: "show-results"
                                Layout.topMargin: 9
                                Layout.bottomMargin: 6
                                visible: !!nav.calculation
                                text: I18n.tr("Show Results"); caption: text; symbol: "list"
                                onClicked: { nav.expanded = true; searchField.forceActiveFocus() }
                            }

                            Item {
                                id: resultsContainer
                                Layout.fillWidth: true
                                Layout.preferredHeight: Math.max(0,Math.min(win.height - 164,
                                    win.showingShellOutput ? 320 : nav.calculation ? 0 :
                                    win.gridMode ? Math.min(nav.apps ? nav.visibleRows * 100 + 20 : nav.files ? 399 : 319, Math.max(70,Math.ceil(win.answers.length / grid.columns) * 100 + (nav.files ? 76 : 20))) :
                                    win.answers.length ? Math.min(nav.apps ? nav.visibleRows * (44 + results.spacing) - results.spacing : nav.actions ? 319 : 400,results.implicitHeight + 16) : nav.browsing ? 70 : 0))
                                Text {
                                    visible: nav.browsing && !win.answers.length
                                    anchors.centerIn: parent; text: I18n.tr("No matching items")
                                    color: Theme.textSecondary; font.pixelSize: 13
                                }
                                Behavior on Layout.preferredHeight { enabled: root.opened && !win.gridMode && (searchField.text.length > 0 || nav.browsing); NumberAnimation { duration: ShellMotion.spatial(0.8); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve } }
                                clip: true

                                SpotlightCategoryGrid {
                                    id: grid
                                    x: 10
                                    y: 10
                                    readonly property bool trackSize: win.gridMode && !win.showingShellOutput
                                    function updateGridSize() {
                                        if (!trackSize) return
                                        width = Math.max(0, resultsContainer.width - 20)
                                        height = Math.max(0, resultsContainer.height - 20)
                                    }
                                    onTrackSizeChanged: updateGridSize()
                                    Component.onCompleted: updateGridSize()
                                    Connections {
                                        target: resultsContainer
                                        enabled: grid.trackSize
                                        function onWidthChanged() { grid.updateGridSize() }
                                        function onHeightChanged() { grid.updateGridSize() }
                                    }
                                    visible: win.gridMode && !win.showingShellOutput
                                    items: win.gridMode ? win.answers : []
                                    browser: win.browser
                                    categoryOrder: []
                                    sectioned: nav.files && !searchField.text && nav.prefs.suggestFiles
                                    mode: nav.apps ? "apps" : nav.files ? "files" : "actions"
                                    fontFamily:       "SF Pro Text"
                                    fontFamilyMedium: "SF Pro Text"
                                    onItemClicked: function(data) { root.recordAppUsage(data); win.closeGracefully() }
                                }

                                SpotlightResults {
                                    id: results
                                    anchors.fill: parent
                                    visible: !win.gridMode && !win.showingShellOutput
                                    searchText:       searchField.text
                                    answers: win.gridMode || nav.calculation ? [] : win.answers
                                    fontFamily:       "SF Pro Text"
                                    fontFamilyMedium: "SF Pro Text"
                                    currentIdx:       win.currentIdx
                                    showWhenEmpty: nav.browsing
                                    browser: win.browser
                                    sectioned: win.selectedAction === "search" || (nav.files && !searchField.text)
                                    onHoveredIdx:     function(idx) { win.currentIdx = idx }
                                    onItemClicked:    function(data) {
                                        if (data.clearClipboard) {
                                            win.clickAction("clipboard")
                                            clipboardPanel.request("clear")
                                            return
                                        }
                                        if (data.isWallpaper) { root.setWallpaper(data.path, true) } else { root.recordAppUsage(data) }
                                        if (data.instantClose) { win.doClose() } else { win.closeGracefully() }
                                    }
                                    onReindexRequested: root.startReindex()
                                    onShellCmdRequested: function(cmd) {
                                        if (/^\s*sudo\b/.test(cmd)) {
                                            root.runShellCommand(cmd)
                                            win.closeGracefully()
                                        } else {
                                            win.runInlineShell(cmd)
                                        }
                                    }
                                    onTodoAddRequested: function(text) { root.addTodo(text); win.closeGracefully() }
                                    onTodoItemActivated: function(id, done) {
                                        if (done) root.removeTodo(id); else root.toggleTodo(id)
                                    }
                                    onRandomWallpaperRequested: {
                                        if (root.nextRandom === "")
                                            root.pickNextRandom()
                                        if (root.nextRandom !== "")
                                            root.setWallpaper(root.nextRandom, true)
                                    }
                                }

                                ColumnLayout {
                                    anchors.fill: parent
                                    anchors.margins: 10
                                    spacing: 6
                                    visible: win.showingShellOutput

                                    RowLayout {
                                        Layout.fillWidth: true
                                        spacing: 8

                                        Text {
                                            Layout.fillWidth: true
                                            text: I18n.tr("$ ") + win.shellOutputCmd
                                            color: Theme.textPrimary
                                            font.family: "SF Pro Text"
                                            font.pixelSize: 13
                                            font.weight: Font.DemiBold
                                            elide: Text.ElideRight
                                        }

                                        Rectangle {
                                            width: copyLabel.implicitWidth + 16
                                            height: 24
                                            radius: 12
                                            color: Theme.fillControl
                                            Text {
                                                id: copyLabel
                                                anchors.centerIn: parent
                                                text: I18n.tr("Copier")
                                                color: Theme.textPrimary
                                                opacity: 0.75
                                                font.pixelSize: 11
                                            }
                                            MouseArea {
                                                anchors.fill: parent
                                                cursorShape: Qt.PointingHandCursor
                                                onClicked: Quickshell.execDetached(["bash", "-c", "printf '%s' " + results.shQuote(win.shellOutput) + " | wl-copy"])
                                            }
                                        }

                                        Rectangle {
                                            width: closeLabel.implicitWidth + 16
                                            height: 24
                                            radius: 12
                                            color: Theme.fillControl
                                            Text {
                                                id: closeLabel
                                                anchors.centerIn: parent
                                                text: I18n.tr("Fermer (Échap)")
                                                color: Theme.textPrimary
                                                opacity: 0.75
                                                font.pixelSize: 11
                                            }
                                            MouseArea {
                                                anchors.fill: parent
                                                cursorShape: Qt.PointingHandCursor
                                                onClicked: win.showingShellOutput = false
                                            }
                                        }
                                    }

                                    Rectangle {
                                        Layout.fillWidth: true
                                        Layout.fillHeight: true
                                        radius: 12
                                        color: "#20000000"
                                        clip: true

                                        Flickable {
                                            anchors.fill: parent
                                            anchors.margins: 10
                                            contentWidth: width
                                            contentHeight: outputText.implicitHeight
                                            boundsBehavior: Flickable.StopAtBounds
                                            clip: true

                                            Text {
                                                id: outputText
                                                width: parent.width
                                                text: win.shellOutput
                                                color: Theme.textPrimary
                                                font.family: "SF Mono"
                                                font.pixelSize: 12
                                                wrapMode: Text.Wrap
                                                textFormat: Text.PlainText
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

                Item {
                    anchors.fill: parent
                    opacity: bgPanel.opacity
                    SpotlightActionBtn { bud:splitGlass.buds[0];action:"applications";iconSrc:"";textColor:root.textColor;onHovered:function(a){win.hoveredAction=a}
onSelected:function(a){win.clickAction(a)} }
                    SpotlightActionBtn { bud:splitGlass.buds[1];action:"files";iconSrc:"";textColor:root.textColor;onHovered:function(a){win.hoveredAction=a}
onSelected:function(a){win.clickAction(a)} }
                    SpotlightActionBtn { bud:splitGlass.buds[2];action:"actions";iconSrc:"";textColor:root.textColor;onHovered:function(a){win.hoveredAction=a}
onSelected:function(a){win.clickAction(a)} }
                    SpotlightActionBtn { bud:splitGlass.buds[3];action:"clipboard";iconSrc:"";iconSize:36;textColor:root.textColor;onHovered:function(a){win.hoveredAction=a}
onSelected:function(a){win.clickAction(a)} }
                }

                GlassBackdrop {
                    element: "spotlight"
                    preload:true;hostWindow:win;warmItem:bgPanel;preparationRegion:Qt.rect((screenSize.width-bgPanel.width)/2,Math.max(0,bgPanel.y),bgPanel.width,Math.max(520,bgPanel.height));presentationActive:root.opened || hideAnim.running
                    ready: !nativeOverride && !Theme.plainSurfaces && (root.opened || hideAnim.running || prewarming)
                }
            }
        }
    }

    component SpotlightActionBtn: Item {
        id: btn
        required property string action
        required property url    iconSrc
        required property var    bud
        required property color  textColor
        readonly property bool   active: btn.bud.t > 0.9
        property int iconSize: 30
        signal hovered(string action)
        signal selected(string action)
        width: 58; height: 58
        x: btn.bud.x - btn.width / 2
        y: btn.bud.y - btn.height / 2
        Impl.IconImage {
            anchors.centerIn: parent
            // Account for the transparent margins of each PNG inside the 58 px buttons.
            width: ({applications:22, files:27, actions:24, clipboard:30})[btn.action] || 24
            height: width
            source: btn.action === "applications" && LayeredIcons.customApps ? LayeredIcons.appsSymbol :
                "icons/" + ({applications:"apps",files:"folder",actions:"actions",clipboard:"files"})[btn.action] + ".png"
            mipmap: true
            opacity: Math.max(0, Math.min(1, (btn.bud.r / 29 - 0.7) / 0.3))
            color: Library.symbolTint(btn.textColor, btn.action === "applications", LayeredIcons.customApps)
        }
        MouseArea { anchors.fill:parent;enabled:btn.active;hoverEnabled:true;cursorShape:Qt.PointingHandCursor;onEntered:btn.hovered(btn.active?btn.action:"");onExited:btn.hovered("");onClicked:btn.selected(btn.action) }
    }
}
