.pragma library

// Desktop IDs are case-insensitive. Keep aliases separate from families
// that accept a suffix (release channel, window class or tool name).
const exact = Object.create(null)
const families = Object.create(null)

function register(category, aliases, prefixes = []) {
    for (const name of aliases) exact[name] = category
    for (const prefix of prefixes) {
        const initial = prefix[0]
        if (!families[initial]) families[initial] = []
        families[initial].push({ prefix, category })
    }
}

function lookup(id) {
    const name = String(id).toLowerCase()
    if (exact[name]) return exact[name]
    const candidates = families[name[0]]
    if (candidates && !/[\n\r\u2028\u2029]/.test(name)) {
        for (const match of candidates)
            if (name.startsWith(match.prefix)) return match.category
    }
    return "fallback"
}

register("browser", [
    "app.zen_browser.zen", "badwolf", "brave", "chromium", "chromium-browser", "com.brave.browser",
    "dooble", "epiphany", "falkon", "firefox", "firefox-developer-edition", "firefox-esr",
    "firefoxdeveloperedition", "floorp", "helium", "io.gitlab.librewolf-community", "konqueror",
    "ladybird", "librewolf", "luakit", "midori", "msedge", "mullvad-browser", "nyxt", "opera",
    "opera-developer", "org.chromium.chromium", "org.gnome.epiphany", "org.kde.falkon",
    "org.kde.konqueror", "org.mozilla.firefox", "org.qutebrowser.qutebrowser", "palemoon", "qutebrowser",
    "tor browser", "torbrowser", "ungoogled-chromium", "waterfox", "zen", "zen-alpha", "zen-beta",
    "zen-browser"
], [
    "brave-browser", "chrome-", "google-chrome", "microsoft-edge", "thorium", "vivaldi"
])

register("chat", [
    "armcord", "com.rtosta.zapzap", "com.slack.slack", "dev.vencord.vesktop", "discord", "element",
    "element-desktop", "fractal", "hexchat", "im.riot.riot", "io.github.nheko_reborn.nheko", "legcord",
    "mumble", "nheko", "org.gnome.fractal", "org.hexchat.hexchat", "org.pidgin.pidgin",
    "org.signal.signal", "org.telegram.desktop", "pidgin", "revolt", "signal", "signal-desktop", "skype",
    "slack", "telegram-desktop", "telegramdesktop", "us.zoom.zoom", "vesktop", "webcord", "zapzap", "zoom"
], [
    "ayugram", "teams", "teamspeak", "whatsapp"
])

register("design", [
    "aseprite", "audacity", "blender", "com.github.maoschanz.drawing", "com.github.pintaproject.pinta",
    "com.obsproject.studio", "com.rawtherapee.rawtherapee", "darktable", "digikam", "drawing",
    "fr.handbrake.ghb", "freecad", "glaxnimate", "handbrake", "inkscape", "kdenlive", "krita", "lmms",
    "lunacy", "mypaint", "natron", "obs", "openscad", "org.blender.blender", "org.darktable.darktable",
    "org.freecad.freecad", "org.gimp.gimp", "org.inkscape.inkscape", "org.kde.digikam", "org.kde.kdenlive",
    "org.kde.krita", "org.mypaint.mypaint", "org.openscad.openscad", "org.pitivi.pitivi",
    "org.scribus.scribus", "org.shotcut.shotcut", "pinta", "pitivi", "pixelorama", "rawtherapee",
    "resolve", "scribus", "shotcut"
], [
    "ardour", "davinci", "figma", "gimp", "kicad", "olive", "openshot", "org.kicad.", "penpot", "synfig"
])

register("filemanager", [
    "caja", "com.system76.cosmicfiles", "cosmic-files", "dde-file-manager", "dolphin", "doublecmd",
    "io.elementary.files", "krusader", "nautilus", "nemo", "org.gnome.files", "org.gnome.nautilus",
    "org.kde.dolphin", "org.kde.filelight", "org.kde.krusader", "org.xfce.thunar", "pcmanfm", "pcmanfm-qt",
    "peony", "qdirstat", "spacefm", "thunar", "xplorer"
])

register("ide", [
    "android-studio", "beekeeper-studio", "bruno", "codeblocks", "dbeaver", "dev.zed.zed", "eclipse",
    "emacs", "geany", "github desktop", "gitkraken", "gnome-builder", "insomnia", "kdevelop", "lapce",
    "neovide", "netbeans", "org.gnome.builder", "org.gnu.emacs", "org.kde.kdevelop",
    "org.qt-project.qtcreator", "postman", "qtcreator", "sublime_merge", "sublime_text", "zed"
], [
    "arduino", "godot", "jetbrains-", "org.godotengine.godot"
])

register("imageviewer", [
    "ahoviewer", "eog", "feh", "flameshot", "geeqie", "gthumb", "gwenview", "imv", "loupe", "lximage-qt",
    "nomacs", "nsxiv", "oculante", "org.geeqie.geeqie", "org.gnome.eog", "org.gnome.gthumb",
    "org.gnome.loupe", "org.gnome.shotwell", "org.kde.gwenview", "org.nomacs.imagelounge",
    "org.xfce.ristretto", "photoqt", "qimgv", "ristretto", "satty", "shotwell", "swappy", "swayimg",
    "sxiv", "viewnior", "xviewer"
])

register("mail", [
    "balsa", "betterbird", "claws-mail", "com.protonmail.desktop", "eu.betterbird.betterbird", "evolution",
    "geary", "kmail", "kmail2", "mailspring", "net.thunderbird.thunderbird", "org.gnome.evolution",
    "org.gnome.geary", "org.kde.kmail", "org.kde.kmail2", "proton-mail", "thunderbird"
], [
    "tuta"
])

register("media", [
    "amberol", "audacious", "celluloid", "cider", "clementine", "com.spotify.client", "deadbeef", "elisa",
    "feishin", "freetube", "haruna", "io.bassi.amberol", "io.freetubeapp.freetube",
    "io.github.celluloid_player.celluloid", "io.mpv.mpv", "kodi", "lollypop", "mplayer", "mpv",
    "org.gnome.lollypop", "org.gnome.music", "org.gnome.rhythmbox3", "org.gnome.showtime",
    "org.gnome.totem", "org.kde.dragonplayer", "org.kde.elisa", "org.kde.haruna",
    "org.strawberrymusicplayer.strawberry", "org.videolan.vlc", "org.xbmc.kodi", "parole", "quodlibet",
    "rhythmbox", "showtime", "smplayer", "spotify", "spotube", "strawberry", "stremio", "tidal-hifi",
    "totem", "vlc", "ytmdesktop"
], [
    "apple-music", "deezer", "jellyfin", "plex", "tauon", "youtube-music"
])

register("office", [
    "abiword", "anytype", "calibre", "com.github.xournalpp.xournalpp", "desktopeditors", "et", "gnumeric",
    "joplin", "logseq", "marktext", "obsidian", "org.gnome.gnumeric", "org.joplinapp.joplin", "planmaker",
    "soffice", "standard-notes", "textmaker", "typora", "wpp", "xournalpp", "zettlr"
], [
    "calligra", "freeoffice", "libreoffice", "notion", "onlyoffice", "org.libreoffice.", "wps"
])

register("pdf", [
    "apvlv", "atril", "calibre-ebook-viewer", "com.github.ahrm.sioyek",
    "com.github.jeromerobert.pdfarranger", "com.github.johnfactotum.foliate", "ebook-viewer", "epdfview",
    "evince", "foliate", "llpp", "mupdf", "okular", "org.gnome.evince", "org.gnome.papers",
    "org.kde.okular", "org.mate.atril", "papers", "pdfarranger", "qpdfview", "sioyek", "xreader"
], [
    "masterpdfeditor"
])

register("terminal", [
    "alacritty", "com.gexperts.tilix", "com.mitchellh.ghostty", "com.raggesilver.blackbox",
    "com.system76.cosmicterm", "contour", "cosmic-term", "foot", "footclient", "ghostty", "hyper", "kgx",
    "kitty", "konsole", "lxterminal", "org.alacritty", "org.contourterminal.contour", "org.gnome.console",
    "org.gnome.ptyxis", "org.gnome.terminal", "org.kde.konsole", "org.kde.yakuake",
    "org.wezfurlong.wezterm", "ptyxis", "qterminal", "rio", "st", "st-256color", "tabby", "terminator",
    "termite", "tilix", "urxvt", "uxterm", "waveterm", "wezterm", "xfce4-terminal", "xterm", "yakuake"
], [
    "gnome-terminal"
])

register("texteditor", [
    "featherpad", "focuswriter", "gedit", "gnome-text-editor", "gvim", "kate", "kwrite", "l3afpad",
    "leafpad", "mousepad", "notepadnext", "notepadqq", "nvim-qt", "org.gnome.gedit",
    "org.gnome.texteditor", "org.kde.ghostwriter", "org.kde.kate", "org.kde.kwrite", "org.x.editor",
    "org.xfce.mousepad", "pluma", "xed"
])

register("vscode", [
    "antigravity", "code", "code-insiders", "code-oss", "code-url-handler", "codium", "cursor", "kiro",
    "positron", "trae", "visual-studio-code", "void", "vscode", "vscodium", "windsurf"
])

register("zathura", [
    "org.pwmt.zathura", "zathura"
])
