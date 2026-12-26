.pragma library

// Commands shared by several keyboard-only applications. The popup resolves
// these existing icon names through its normal themed asset lookup.
const file = "Fichier", edit = "Édition", view = "Affichage", go = "Aller à"
const commands = {
    create: ["Nouveau", "plus", "CTRL N"],
    open: ["Ouvrir", "file", "CTRL O"],
    openFile: ["Ouvrir fichier", "file", "CTRL O"],
    save: ["Enregistrer", "save", "CTRL S"],
    saveAs: ["Enregistrer sous", "save", "CTRL SHIFT S"],
    print: ["Imprimer", "file-text", "CTRL P"],
    close: ["Fermer", "x", "CTRL W"],
    closeTab: ["Fermer l'onglet", "x", "CTRL W"],
    quit: ["Quitter", "power", "CTRL Q"],
    undo: ["Annuler", "rotate-ccw", "CTRL Z"],
    redo: ["Rétablir", "rotate-cw", "CTRL SHIFT Z"],
    cut: ["Couper", "crop", "CTRL X"],
    copy: ["Copier", "copy", "CTRL C"],
    paste: ["Coller", "clipboard", "CTRL V"],
    all: ["Tout sélectionner", "check", "CTRL A"],
    find: ["Rechercher", "search", "CTRL F"],
    replace: ["Remplacer", "refresh-cw", "CTRL H"],
    line: ["Aller à la ligne", "corner-down-right", "CTRL G"],
    zoomIn: ["Zoom avant", "zoom-in", "CTRL plus"],
    zoomOut: ["Zoom arrière", "zoom-out", "CTRL minus"],
    actual: ["Taille réelle", "maximize-2", "CTRL 0"],
    fit: ["Ajuster à la fenêtre", "maximize-2", "CTRL 0"],
    fullscreen: ["Plein écran", "maximize", "F11"],
    nextPage: ["Page suivante", "skip-forward", "Page_Down"],
    prevPage: ["Page précédente", "skip-back", "Page_Up"]
}

function action(name, keys) {
    const [title, image, shortcut] = commands[name]
    return [title, image, keys === undefined ? shortcut : keys]
}

const clipboard = ["cut", "copy", "paste"]
const zoom = ["zoomIn", "zoomOut"]
const sizing = [...zoom, "actual"]
const standardView = [view, ...sizing, null, "fullscreen"]
const closing = ["close", "quit"]
const editing = [...clipboard, null, "all", "find"]
const documentStart = ["create", "open", "save"]

// A row is a shared command, a local [label, icon, shortcut] or a separator.
// Unavailable commands retain their shortcut for display.
const profiles = {
    vscode: [
        ["Fichier",
            ["New Text File", "plus", "CTRL N"], ["New File...", "plus", "CTRL ALT SUPER N"],
            ["New Window", "layout", "CTRL SHIFT N"], ["New Window with Profile"], null,
            ["Open File...", "folder", "CTRL O"], {title: "Open Folder...", sequence: ["CTRL K", "CTRL O"]},
            ["Open Workspace from File..."], ["Open Recent"], null, ["Add Folder to Workspace..."],
            ["Save Workspace As..."], ["Duplicate Workspace"], null, ["Save", "save", "CTRL S"],
            ["Save As...", "save", "CTRL SHIFT S"], ["Save All"], null, ["Share"], null, ["Auto Save"],
            {title: "Preferences", submenu: [
                ["Settings", "settings", "CTRL comma"], ["Extensions", "package", "CTRL SHIFT X"],
                {title: "Keyboard Shortcuts", sequence: ["CTRL K", "CTRL S"]},
                null, ["Profiles"], ["Turn on Settings Sync..."]
            ]},
            null, ["Revert File"], ["Close Editor", "x", "CTRL W"],
            {title: "Close Folder", sequence: ["CTRL K", "F"]}, ["Close Window", "x", "ALT F4"], null,
            ["Exit", "power", "CTRL Q"]],
        ["Édition",
            ["Undo", "rotate-ccw", "CTRL Z"], ["Redo", "rotate-cw", "CTRL Y"], null, ["Cut", "crop", "CTRL X"],
            ["Copy", "copy", "CTRL C"], ["Paste", "clipboard", "CTRL V"], null, ["Find", "search", "CTRL F"],
            ["Replace", "refresh-cw", "CTRL H"], null, ["Find in Files", "search", "CTRL SHIFT F"],
            ["Replace in Files", "refresh-cw", "CTRL SHIFT H"], null,
            ["Toggle Line Comment", "code", "CTRL SHIFT 7"], ["Toggle Block Comment", "code", "CTRL SHIFT A"],
            ["Emmet: Expand Abbreviation", "code", "Tab"]],
        ["Sélection",
            ["Select All", "check", "CTRL A"], ["Expand Selection", "check", "SHIFT ALT Right"],
            ["Shrink Selection", "check", "SHIFT ALT Left"], null, ["Copy Line Up", "copy", "CTRL SHIFT ALT Up"],
            ["Copy Line Down", "copy", "CTRL SHIFT ALT Down"], ["Move Line Up", "move", "ALT Up"],
            ["Move Line Down", "move", "ALT Down"], ["Duplicate Selection"], null,
            ["Add Cursor Above", "plus-circle", "SHIFT ALT Up"],
            ["Add Cursor Below", "plus-circle", "SHIFT ALT Down"],
            ["Add Cursors to Line Ends", "plus-circle", "SHIFT ALT I"],
            ["Add Next Occurrence", "plus-circle", "CTRL D"], ["Add Previous Occurrence"],
            ["Select All Occurrences", "check", "CTRL SHIFT L"], null, ["Switch to Ctrl+Click for Multi-Cursor"],
            ["Column Selection Mode"]],
        ["Affichage",
            ["Command Palette...", "search", "CTRL SHIFT P"], ["Open View..."], null, ["Appearance"],
            ["Editor Layout"], null, ["Explorer", "folder", "CTRL SHIFT E"], ["Search", "search", "CTRL SHIFT F"],
            ["Source Control", "git-commit", "CTRL SHIFT G"], ["Run", "play", "CTRL SHIFT D"],
            ["Extensions", "package", "CTRL SHIFT X"], ["Testing"], null, ["Chat", "message-square", "CTRL ALT I"],
            ["Browser", "globe", "CTRL SHIFT ALT 7"], null, ["Problems", "alert-triangle", "CTRL SHIFT M"],
            {title: "Output", sequence: ["CTRL K", "CTRL H"]}, ["Debug Console", "tool", "CTRL SHIFT Y"],
            ["Terminal", "terminal", "CTRL SHIFT grave"], null, ["Word Wrap", "type", "ALT Z"]],
        ["Aller à",
            ["Back", "corner-down-left", "CTRL ALT minus"], ["Forward", "corner-down-right", "CTRL SHIFT minus"],
            ["Last Edit Location"], null, ["Switch Editor"], ["Switch Group"], null,
            ["Go to File...", "search", "CTRL P"], ["Go to Symbol in Workspace...", "search", "CTRL T"],
            ["Go to Symbol in Editor...", "search", "CTRL SHIFT O"],
            ["Go to Definition", "corner-down-right", "F12"], ["Go to Declaration"], ["Go to Type Definition"],
            ["Go to Implementations", "corner-down-right", "CTRL F12"],
            ["Go to References", "corner-down-right", "SHIFT F12"], null,
            ["Go to Line/Column...", "corner-down-right", "CTRL G"],
            ["Go to Bracket", "corner-down-right", "CTRL bar"], null, ["Next Problem", "alert-triangle", "F8"],
            ["Previous Problem", "alert-triangle", "SHIFT F8"], null, ["Next Change", "skip-forward", "ALT F3"],
            ["Previous Change", "skip-back", "SHIFT ALT F3"]],
        ["Exécuter",
            ["Start Debugging", "tool", "F5"], ["Run Without Debugging", "tool", "CTRL F5"],
            ["Stop Debugging", "tool", "SHIFT F5"], ["Restart Debugging", "tool", "CTRL SHIFT F5"], null,
            ["Open Configurations"], ["Add Configuration..."], null, ["Step Over", "skip-forward", "F10"],
            ["Step Into", "skip-forward", "F11"], ["Step Out", "skip-forward", "SHIFT F11"],
            ["Continue", "play", "F5"], null, ["Toggle Breakpoint", "circle", "F9"], ["New Breakpoint"], null,
            ["Enable All Breakpoints"], ["Disable All Breakpoints"], ["Remove All Breakpoints"], null,
            ["Install Additional Debuggers..."]],
        ["Terminal",
            ["New Terminal"], ["Split Terminal", "terminal", "CTRL SHIFT 5"], ["New Terminal Window"], null,
            ["Run Task..."], ["Run Build Task...", "play", "CTRL SHIFT B"], ["Run Active File"],
            ["Run Selected Text"], null, ["Show Running Tasks..."], ["Restart Running Task..."],
            ["Terminate Task..."], null, ["Configure Tasks..."], ["Configure Default Build Task..."]],
        ["Help",
            ["Welcome"], ["Show All Commands", "sidebar", "CTRL SHIFT P"], ["Documentation"],
            ["Editor Playground"], ["Open Walkthrough..."], ["Show Release Notes"],
            ["Get Started with Accessibility Features"], ["Ask @vscode"], null,
            {title: "Keyboard Shortcuts Reference", sequence: ["CTRL K", "CTRL R"]}, ["Video Tutorials"],
            ["Tips and Tricks"], null, ["Join Us on YouTube"], ["Search Feature Requests"], ["Report Issue"],
            null, ["View License"], ["Privacy Statement"], null, ["Toggle Developer Tools"],
            ["Open Process Explorer"], null, ["About"]],
    ],
    fallback: [
        [file, ...closing],
        [edit, "copy", "paste", "all"]
    ],
    texteditor: [
        [file, "create", ["Nouvelle fenêtre", "layout", "CTRL SHIFT N"], "open", null,
            "save", "saveAs", null, "print", null, ...closing],
        [edit, "undo", "redo", null, ...editing, "replace", "line"],
        standardView
    ],
    office: [
        [file, ...documentStart, "print"],
        [edit, "undo", action("redo", "CTRL Y"), "copy", "paste", "find"],
        ["Insertion", ["Lien", "link", "CTRL K"]],
        [view, ...zoom]
    ],
    pdf: [
        [file, "open", "print", "saveAs"],
        [edit, "copy", "find"],
        [view, ...zoom, "nextPage", "prevPage"]
    ],
    zathura: [
        ["Zathura", action("find", "slash"), action("nextPage", "J"), action("prevPage", "K"),
            ["Aller à la fin", "corner-down-right", "SHIFT G"], action("zoomIn", "I"),
            action("zoomOut", "O"), ["Index", "list", "Tab"]]
    ],
    chat: [
        [file, action("find", "CTRL K"), null, ["Fermer la fenêtre", "x", "CTRL W"], "quit"],
        [edit, "undo", null, ...clipboard, "all", "find"],
        standardView
    ],
    design: [
        [file, ...documentStart, ["Exporter", "save", "CTRL SHIFT E"]],
        [edit, "undo", "copy", "paste"],
        ["Sélection", "all", ["Désélectionner", "check", "CTRL SHIFT A"]],
        [view, action("zoomIn", "plus"), action("zoomOut", "minus"), action("fit", "SHIFT CTRL J")]
    ],
    media: [
        [file, "openFile", ["Ouvrir URL", "link", "CTRL U"]],
        ["Lecture", ["Lecture/Pause", "play", "space"], ["Suivant", "skip-forward", "N"],
            ["Précédent", "skip-back", "P"], ["Muet", "volume-x", "M"], null,
            ["Avancer", "fast-forward", "Right"], ["Reculer", "rewind", "Left"]],
        [view, action("fullscreen", "F"), ["Sous-titres", "type", "V"]]
    ],
    imageviewer: [
        [file, "open", ["Copier l'image", "copy", "CTRL C"], "saveAs", "print", null, ...closing],
        ["Image", ["Pivoter à gauche", "rotate-ccw", "CTRL Left"],
            ["Pivoter à droite", "rotate-cw", "CTRL Right"], null,
            ["Définir comme fond d'écran", "image", "", true]],
        [view, ...zoom, action("actual", "CTRL 1"), "fit", null, "fullscreen", ["Diaporama", "play-circle", "F5"]],
        [go, ["Image précédente", "skip-back", "Left"], ["Image suivante", "skip-forward", "Right"],
            ["Première image", "image", "Home"], ["Dernière image", "image", "End"]]
    ],
    mail: [
        [file, ["Nouveau message", "edit-2", "CTRL N"], ["Relever les messages", "refresh-cw", "F5"],
            null, "print", null, ...closing],
        [edit, "undo", "redo", null, ...editing, ["Recherche globale", "search", "CTRL K"]],
        [view, "fullscreen", null, ...sizing],
        ["Message", ["Répondre", "corner-down-left", "CTRL R"], ["Répondre à tous", "users", "CTRL SHIFT R"],
            ["Transférer", "send", "CTRL L"], null, ["Archiver", "inbox", "A"],
            ["Marquer comme lu", "check-circle", "M"], ["Supprimer", "trash-2", "Delete"], null,
            ["Message suivant non lu", "skip-forward", "F"], ["Message précédent", "skip-back", "B"]]
    ],
    browser: [
        [file, ["Nouvel onglet", "plus-square", "CTRL T"], ["Nouvelle fenêtre", "layout", "CTRL N"],
            ["Fenêtre privée", "eye-off", "CTRL SHIFT N"], "openFile", null, "closeTab",
            ["Fermer la fenêtre", "x", "CTRL SHIFT W"], null, ["Enregistrer la page", "save", "CTRL S", true], "print"],
        [edit, "undo", [...commands.redo, true], null, ...editing],
        [view, ["Recharger", "refresh-cw", "CTRL R"], null, ...sizing, null, "fullscreen"],
        ["Historique", ["Afficher tout l'historique", "clock", "CTRL H"], null,
            ["Précédent", "chevron-left.svg", "ALT Left"], ["Suivant", "chevron-right.svg", "ALT Right"],
            ["Accueil", "home", "ALT Home"], ["Résultats de recherche", "search.svg", "", true], null,
            ["Onglets récemment fermés", "x", "", true], ["Rouvrir l'onglet fermé", "folder", "CTRL SHIFT T"],
            ["Rouvrir la session", "layers", "", true]],
        ["Favoris", ["Ajouter aux favoris", "plus", "CTRL D"], ["Afficher les favoris", "eye", "CTRL SHIFT O"]]
    ],
    ide: [
        [file, ["Nouveau fichier", "plus", "CTRL N"], "open", ["Ouvrir dossier", "folder", "CTRL K"],
            "save", "saveAs", "closeTab"],
        [edit, "undo", action("redo", "CTRL Y"), ...clipboard, "find", "replace"],
        ["Sélection", "all", ["Sélection suivante", "skip-forward", "CTRL D"],
            ["Développer la sélection", "check", "SHIFT ALT Right"]],
        [view, ["Palette de commandes", "search", "CTRL SHIFT P"], ["Explorateur", "folder", "CTRL SHIFT E"],
            ["Terminal intégré", "terminal", "CTRL grave"], ...zoom],
        [go, ["Aller au fichier", "corner-down-right", "CTRL P"], "line",
            ["Aller à la définition", "corner-down-right", "F12"]],
        ["Exécuter", ["Démarrer le débogage", "tool", "F5"], ["Exécuter sans débogage", "tool", "CTRL F5"],
            ["Arrêter", "stop-circle", "SHIFT F5"]]
    ]
}

function keystroke(binding) {
    const split = binding.lastIndexOf(" ")
    return {mods: binding.substring(0, split), key: binding.substring(split + 1)}
}

function build(category, translate) {
    function row(spec) {
        if (spec === null) return {separator: true}
        if (spec.submenu)
            return {label: translate(spec.title), submenu: spec.submenu.map(row)}
        if (spec.sequence)
            return {label: translate(spec.title), chord: spec.sequence.map(keystroke)}
        const definition = typeof spec === "string" ? commands[spec] : spec
        const [title, image, shortcut, disabled] = definition
        const label = translate(title)
        // Entries without a binding are displayed as unavailable, without an icon.
        if (definition.length === 1) return {label, disabled: true}
        const icon = image.endsWith(".svg") ? image : "notch/" + image + ".svg"
        const item = keystroke(shortcut)
        item.label = label
        item.icon = icon
        if (disabled) item.disabled = true
        return item
    }
    const groups = Object.prototype.hasOwnProperty.call(profiles, category) ? profiles[category] : profiles.fallback
    return groups.map(group => ({label: translate(group[0]), items: group.slice(1).map(row)}))
}
