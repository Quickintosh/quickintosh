.import qs.services as Services
.import "ApplicationSearch.js" as ApplicationSearch
.import "Library.js" as Library
.import "SpotlightCalc.js" as Calc
.import "SpotlightEmojiData.js" as EmojiData

const I18n = Services.I18n

// The rows that answer a query. `source` has what can be found: applications, appUsage, fileIndex,
// actions, wallpapers and tasks. Read from it only what the query needs: the binding that calls
// these functions runs again, with new rows, whenever something it read changes.

function searchRows(text, source) {
    if (text === "") return []
    const allowed = Services.ShellConfig.options.spotlight.sources
    const needle = text.toLowerCase()
    const rows = []
    function add(section, found) { for (const row of found) rows.push(Object.assign({}, row, {_section: section})) }

    const apps = allowed.applications ? ApplicationSearch.matches(source.applications, needle, source.appUsage, 5) : []
    add(I18n.tr("Applications"), apps.map(entry => appRow(entry, "")))
    if (allowed.files) add(I18n.tr("Fichiers"), source.fileIndex.matches(text).slice(0, 6).map(fileRow))
    if (allowed.actions) {
        const gameFound = apps.some(ApplicationSearch.isQuickGaming)
        add(I18n.tr("Actions"), matchingActions(source.actions, needle)
            .filter(action => !(gameFound && action.controllerPage === "library")).slice(0, 4))
    }
    if (isExpression(text)) add(I18n.tr("Calculatrice"), calculation(text, I18n.tr("Entrée pour copier")))
    if (allowed.webSearch) add(I18n.tr("Web"), webSearch(text))
    return rows
}

// `text` starts with ">". The first command whose alias from Settings, or whose own word, comes next answers it.
function commandRows(text, source) {
    const typed = text.slice(1), lower = typed.toLowerCase()
    const aliases = Services.ShellConfig.options.spotlight.aliases
    for (const name of Object.keys(commands)) {
        const prefix = [aliases[name], commands[name].word].find(start => lower.startsWith(start))
        if (prefix !== undefined) return commands[name].rows(typed.slice(prefix.length).trim(), source)
    }
    const needle = lower.trim()
    return (needle ? [] : help()).concat(matchingActions(source.actions, needle))
}

const commands = {
    calc: {word: "calc ", rows: expression => expression ? calculation(expression, I18n.tr("Calculatrice (Entrée pour copier)")) : []},
    search: {word: "search ", rows: query => query ? webSearch(query) : []},
    wall: {word: "wall", rows: (name, source) => source.wallpapers.filter(row => row.title.toLowerCase().includes(name.toLowerCase()))},
    emoji: {word: "emoji ", rows: name => emojis(name.toLowerCase())},
    sh: {word: "sh ", rows: command => command ? [{title: command,
        description: I18n.tr("Commande shell · Entrée pour exécuter dans un terminal"), icon: "utilities-terminal", isShellCmd: true, value: command}] : []},
    todo: {word: "todo ", rows: (task, source) => task ? [{title: I18n.tr("Ajouter : '") + task + "'",
        description: I18n.tr("Entrée pour enregistrer"), icon: "notch/plus-circle.svg", isTodoAdd: true, value: task}] : tasks(source.tasks)}
}

function help() {
    return [
        {title: I18n.tr("Calculatrice"), description: I18n.tr("Prefix: >= ou >calc — pi, e, sin, sqrt, log, ^, !, %..."), icon: "accessories-calculator", dummy: true, targetPrefix: ">calc "},
        {title: I18n.tr("Recherche"), description: I18n.tr("Prefix: >? ou >search"), icon: "internet-web-browser", dummy: true, targetPrefix: ">search "},
        {title: I18n.tr("Fonds d'écran"), description: I18n.tr("Prefix: >~ ou >wall"), icon: "image-x-generic", dummy: true, targetPrefix: ">wall "},
        {title: I18n.tr("Emoji"), description: I18n.tr("Prefix: >: ou >emoji"), icon: "face-smile", dummy: true, targetPrefix: ">emoji "},
        {title: I18n.tr("Commande shell"), description: I18n.tr("Prefix: >$ ou >sh"), icon: "utilities-terminal", dummy: true, targetPrefix: ">sh "},
        {title: I18n.tr("Todo"), description: I18n.tr("Prefix: >+ ou >todo — vide pour voir la liste"), icon: "notch/check-circle.svg", dummy: true, targetPrefix: ">todo "}
    ]
}

// What Tab would add to complete a command's word.
function completion(text) {
    const typed = text.slice(1).toLowerCase()
    if (!text.startsWith(">") || typed === "") return ""
    const command = Object.values(commands).find(({word}) => word.startsWith(typed) && typed.length < word.length)
    return command ? command.word.slice(typed.length) : ""
}

// What Enter does with a row, or "" when it does not act.
function verb(row) {
    if (!row || row.dummy) return ""
    if (row.isWallpaper) return "Appliquer"
    if (row.isCalc || row.isEmoji) return I18n.tr("Copier")
    if (row.isWeb) return I18n.tr("Rechercher")
    if (row.isTodoAdd) return I18n.tr("Enregistrer")
    if (row.isTodoItem) return row.todoDone ? I18n.tr("Supprimer") : "Marquer fait"
    if (row.randomWallpaper) return "Changer"
    if (row.reindex) return I18n.tr("Actualiser")
    if (row.isShellCmd || row.cmd) return I18n.tr("Exécuter")
    if (row.path || row.execute) return I18n.tr("Ouvrir")
    return ""
}

function appRow(entry, category) {
    return {id: entry.id, name: entry.name, icon: entry.icon, _category: category, execute: () => entry.execute()}
}
function fileRow(path) {
    const name = path.split("/").pop()
    return {name, title: name, description: path, icon: Services.IconResolver.fileIconName(name), path,
        isImage: Library.matchesType(path, Library.extensions.images), isVideo: Library.matchesType(path, Library.extensions.videos)}
}
function wallpaperRow(item, thumbnail) {
    return {title: item.name, description: I18n.tr("Wallpaper"), path: item.path, thumb: (thumbnail || "").replace(/^file:\/\//, ""),
        isWallpaper: true, isVideo: item.video}
}
function webSearch(query) {
    return [{title: I18n.tr("Rechercher '") + query + "'", description: I18n.tr("Recherche"), icon: "internet-web-browser", isWeb: true, query}]
}
function tasks(all) {
    if (!all.length) return [{title: I18n.tr("Aucune tâche"), description: I18n.tr("Tape du texte après >todo pour en ajouter"),
        icon: "notch/list.svg", dummy: true, targetPrefix: ">todo "}]
    return all.map(task => ({title: task.text, isTodoItem: true, todoId: task.id, todoDone: task.done,
        description: task.done ? I18n.tr("Terminé · Entrée pour supprimer") : I18n.tr("Entrée pour marquer comme terminé"),
        icon: task.done ? "notch/check-circle.svg" : "notch/circle.svg"}))
}

function isExpression(text) {
    const symbols = text.trim().replace(/\b(pi|tau|e|phi)\b/gi, "")
        .replace(/\b(sqrt|cbrt|abs|sin|cos|tan|asin|acos|atan|sinh|cosh|tanh|ln|log2|log|exp|floor|ceil|round|sign|min|max|pow|atan2|hypot)\b/gi, "")
    return /[0-9]/.test(text) && /^[0-9+\-*/^%!().,\s]*$/.test(symbols)
}
function calculation(expression, description) {
    const result = Calc.evaluate(expression)
    if (!result.ok) return [{title: result.error, description: I18n.tr("Expression invalide"), icon: "dialog-error", isCalcError: true}]
    const number = Library.formatNumber(result.value, Qt.locale(I18n.localeName))
    return [{title: number, description, icon: "accessories-calculator", isCalc: true, value: number}]
}

function emojis(needle) {
    return EmojiData.list().filter(([, name, keywords]) => name.includes(needle) || keywords.includes(needle)).slice(0, 40)
        .map(([emoji, name]) => ({title: name, description: I18n.tr("Emoji · Entrée pour copier"), isEmoji: true, value: emoji, emojiUrl: emojiUrl(emoji)}))
}
function emojiUrl(emoji) {
    const codes = Array.from(emoji, character => character.codePointAt(0)).filter(code => code !== 0xFE0F).map(code => code.toString(16))
    return "https://cdn.jsdelivr.net/npm/emoji-datasource-apple@15.1.2/img/apple/64/" + codes.join("-") + ".png"
}

function matchingActions(actions, needle) {
    return actions.filter(action => action.title.toLowerCase().includes(needle) || action.keywords.some(word => word.includes(needle)))
}
function systemActions() {
    return [
        {title: "QuickGaming", description: I18n.tr("Game library"), icon: "game", controllerPage: "library", keywords: ["gaming","game","jogos","juegos","games","quickgaming","quick gaming","modo de jogos","modo de juegos","gaming mode"]},
        {title: I18n.tr("Game Controllers"), description: I18n.tr("Set up controller"), icon: "game", controllerPage: "controllers", keywords: ["gamepad","joystick","controle","mando","controller"]},
        {title: I18n.tr("Gaming Overlay"), description: I18n.tr("Game options"), icon: "game", controllerPage: "overlay", keywords: ["overlay","gaming"]},
        {title: I18n.tr("Screenshot région"), description: I18n.tr("Prefix: > | Capture zone"), group: "capture", cmd: "sleep 0.5 && grim -g \"$(slurp)\" ~/Pictures/Screenshots/$(date +%Y%m%d_%H%M%S).png", icon: "screenshot/region.svg", keywords: ["screenshot", "capture", "zone", "region"], instantClose: true},
        {title: I18n.tr("Screenshot écran"), description: I18n.tr("Prefix: > | Capture totale"), group: "capture", cmd: "sleep 0.5 && grim ~/Pictures/Screenshots/$(date +%Y%m%d_%H%M%S).png", icon: "screenshot/monitor.svg", keywords: ["screenshot", "capture", "ecran", "screen", "full"], instantClose: true},
        {title: I18n.tr("Screenshot fenêtre"), description: I18n.tr("Prefix: > | Capture fenêtre active"), group: "capture", cmd: "sleep 0.5 && geom=$(hyprctl activewindow -j | jq -r '\"\\(.at[0]),\\(.at[1]) \\(.size[0])x\\(.size[1])\"'); grim -g \"$geom\" ~/Pictures/Screenshots/$(date +%Y%m%d_%H%M%S).png", icon: "screenshot/monitor.svg", keywords: ["screenshot", "capture", "fenetre", "window", "active"], instantClose: true},
        {title: I18n.tr("Sélecteur de couleur"), description: I18n.tr("Prefix: > | Copier une couleur (hex)"), group: "capture", cmd: "sleep 0.5 && hyprpicker -a", icon: "color-picker", keywords: ["color", "couleur", "picker", "hex", "pipette"], instantClose: true},
        {title: I18n.tr("Google Lens"), description: I18n.tr("Prefix: > | Recherche visuelle"), group: "search", cmd: "sleep 0.5 && ${QUICKINTOSH_CLI:-quickintosh} ipc call capture lens", icon: "search.svg", keywords: ["lens", "image", "visuelle"], instantClose: true},
        {title: I18n.tr("Lock"), description: I18n.tr("Prefix: > | Verrouiller"), group: "power", cmd: "hyprlock", icon: "lock.svg", keywords: ["lock", "verrouiller", "verrou"]},
        {title: I18n.tr("Sleep"), description: I18n.tr("Prefix: > | Veille"), group: "power", cmd: "systemctl suspend", icon: "indicator.svg", keywords: ["sleep", "veille", "suspend"]},
        {title: I18n.tr("Hibernate"), description: I18n.tr("Prefix: > | Veille prolongée"), group: "power", cmd: "systemctl hibernate", icon: "system-suspend-hibernate", keywords: ["hibernate", "hiberner", "veille prolongee"]},
        {title: I18n.tr("Reboot"), description: I18n.tr("Prefix: > | Redémarrer (fermeture propre des apps)"), group: "power", cmd: I18n.tr("hyprshutdown -t 'Redémarrage...' --post-cmd 'systemctl reboot'"), icon: "arrow-counterclockwise.svg", keywords: ["reboot", "redemarrer", "restart"], powerAction: "reboot"},
        {title: I18n.tr("Redémarrer vers le BIOS"), description: I18n.tr("Prefix: > | Reboot vers le firmware/UEFI (fermeture propre des apps)"), group: "power", cmd: I18n.tr("hyprshutdown -t 'Redémarrage vers le BIOS...' --post-cmd 'systemctl reboot --firmware-setup'"), icon: "system-reboot", keywords: ["bios", "uefi", "firmware", "reboot"], powerAction: "bios"},
        {title: I18n.tr("Shutdown"), description: I18n.tr("Prefix: > | Éteindre (fermeture propre des apps)"), group: "power", cmd: "hyprshutdown -t 'Extinction...' --post-cmd 'systemctl poweroff'", icon: "system-shutdown", keywords: ["shutdown", "eteindre", "poweroff", "arret"], powerAction: "poweroff"},
        {title: I18n.tr("Déconnexion"), description: I18n.tr("Prefix: > | Quitter la session (fermeture propre des apps)"), group: "power", cmd: I18n.tr("hyprshutdown -t 'Déconnexion...'"), icon: "system-log-out", keywords: ["logout", "deconnexion", "exit", "session"], powerAction: "logout"},
        {title: I18n.tr("Vider le presse-papier"), description: I18n.tr("Prefix: > | Efface tout l'historique"), group: "productivity", clearClipboard: true, icon: "edit-clear-all", keywords: ["wipe", "vider", "clipboard", "presse-papier", "clear"]},
        {title: I18n.tr("Fond d'écran aléatoire"), description: I18n.tr("Prefix: > | Change le fond d'écran au hasard"), icon: "media-playlist-shuffle", group: "appearance", randomWallpaper: true, keywords: ["random", "aleatoire", "wallpaper", "hasard", "wall"]},
        {title: I18n.tr("Réindexer les fichiers"), description: I18n.tr("Prefix: > | Actualiser l'index de recherche"), icon: "view-refresh", reindex: true, keywords: ["reindex", "index", "actualiser", "refresh"]}
    ]
}
// An executable file of the user, in ~/.config/quickintosh/spotlight/actions.
function userAction(file) {
    const name = file.replace(/\.[^.]+$/, ""), word = name.toLowerCase()
    return {title: name, description: I18n.tr("Action perso: >") + word, group: "custom", icon: "system-run",
        cmd: "~/.config/quickintosh/spotlight/actions/" + file, keywords: [word]}
}

// Applications grouped as in their menu. The first group that names one of an entry's categories takes it.
function appCategory(entry) {
    const own = Array.from(entry.categories || [], category => category.toLowerCase())
    const groups = [
        [I18n.tr("Réseaux sociaux"), "chat", "instantmessaging"],
        ["Internet", "network", "webbrowser", "email", "filetransfer", "videoconference"],
        ["Finance", "finance"],
        ["Bureautique", "office"],
        [I18n.tr("Développement"), "development"],
        ["Graphisme", "graphics", "photography"],
        ["Audio", "audio"],
        [I18n.tr("Vidéo"), "video", "audiovideo"],
        ["Jeux", "game"],
        [I18n.tr("Éducation"), "education"],
        ["Science", "science"],
        [I18n.tr("Système"), "settings", "system"],
        [I18n.tr("Accessibilité"), "accessibility"],
        ["Utilitaires", "utility"]
    ]
    const group = groups.find(([, ...names]) => names.some(name => own.includes(name)))
    return group ? group[0] : I18n.tr("Autres")
}
function appCategories() {
    return [I18n.tr("Réseaux sociaux"), "Internet", "Bureautique", "Finance", I18n.tr("Développement"),
        "Graphisme", "Audio", I18n.tr("Vidéo"), "Jeux", I18n.tr("Éducation"), "Science",
        I18n.tr("Système"), "Utilitaires", I18n.tr("Accessibilité"), I18n.tr("Autres")]
}
