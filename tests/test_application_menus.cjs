// Exercise keyboard fallback data without a compositor or an installed reference.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function load(name) {
    const filename = path.join(__dirname, '../shell/src/ui/topbar/menubar/globalmenu/data', name);
    const source = fs.readFileSync(filename, 'utf8').replace(/^\.pragma library/, '');
    const context = vm.createContext({});
    vm.runInContext(source, context, {filename});
    return context;
}

const {lookup} = load('ApplicationIds.js');
const {build} = load('ApplicationMenus.js');
const examples = {
    browser: ['Firefox', 'org.mozilla.firefox', 'google-chrome-beta', 'Tor Browser'],
    ide: ['jetbrains-idea', 'org.godotengine.Godot4', 'github desktop'],
    vscode: ['code-oss', 'VSCodium', 'code-insiders'],
    terminal: ['gnome-terminal-server', 'org.kde.konsole'],
    filemanager: ['org.gnome.Nautilus', 'com.system76.CosmicFiles'],
    chat: ['org.telegram.desktop', 'teams-for-linux'],
    mail: ['kmail', 'KMail2', 'org.kde.kmail', 'org.kde.kmail2'],
    office: ['org.libreoffice.Writer', 'wps-office'],
    design: ['org.kicad.pcbnew', 'gimp-3.0'],
    pdf: ['org.gnome.Papers', 'MasterPDFEditor5'],
    imageviewer: ['org.gnome.Loupe'],
    media: ['vlc', 'org.kde.elisa'],
    texteditor: ['org.gnome.TextEditor'],
    zathura: ['org.pwmt.zathura'],
    fallback: ['__proto__', 'constructor', 'orgXmozillaXfirefox', 'kmail3', 'code-extra',
               'org.libreoffice', 'prefix.vlc', 'google-chrome\napp', '']
};
for (const [kind, names] of Object.entries(examples)) {
    for (const id of names) assert.equal(lookup(id), kind, id);
}

const menus = build('vscode', text => 'translated/' + text);
const file = menus[0].items;
const item = (items, label) => items.find(entry => entry.label === 'translated/' + label);
const chord = entry => Array.from(entry.chord, part => [part.mods, part.key]);
assert.equal(menus.length, 8);
assert.deepEqual(chord(item(file, 'Close Folder')), [['CTRL', 'K'], ['', 'F']]);
assert.deepEqual(chord(item(item(file, 'Preferences').submenu, 'Keyboard Shortcuts')),
                 [['CTRL', 'K'], ['CTRL', 'S']]);
assert.equal(item(file, 'New Window with Profile').disabled, true);
assert.equal(item(file, 'Open File...').icon, 'notch/folder.svg');
assert.equal(build('vscode', text => text)[0].label, 'Fichier');
assert.deepEqual(build('__proto__', String), build('fallback', String));
