const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.join(__dirname, '..');
const context = vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(root, 'shell/src/tahoedock/DockMenuModel.js'), 'utf8').replace(/^\.pragma library\r?\n/, ''), context);
const build = input => JSON.parse(JSON.stringify(context.build(input)));
const find = (items, id) => items.flatMap(i => [i, ...(i.submenu || [])]).find(i => i.id === id);
const labels = items => items.map(i => i.separator ? '-' : i.label);
const win = (title, extra) => ({address: '0x' + title.length + 'a', title, wsName: '1', focusOrder: 3, pinned: false, ...extra});

// A closed application offers to open, not a list of disabled commands.
let menu = build({key: 'spotify', name: 'Spotify', pinned: true, desktopId: 'com.spotify.Client'});
assert.deepEqual(labels(menu), ['Options', '-', 'Open']);
assert.equal(find(menu, 'keep').checked, true);
assert.equal(find(menu, 'login').enabled, true);
assert.equal(find(menu, 'assign'), undefined);

// The application's own declared actions appear with their given names.
menu = build({key: 'google-chrome', name: 'Chrome', desktopId: 'google-chrome', actions: [{id: 'new-window', name: 'New Window'}, {id: 'new-private-window', name: 'New Incognito Window'}]});
assert.deepEqual(labels(menu), ['New Window', 'New Incognito Window', '-', 'Options', '-', 'Open']);
assert.equal(menu[0].literal, true);
assert.equal(find(menu, 'login').enabled, false, 'only Dock items are remembered');

// Windows are listed, with the focused and minimized ones marked.
const windows = [win('Notes', {focusOrder: 0}), win('Archive', {wsName: 'special:hidden_qimin_17_1'}), win('')];
menu = build({key: 'kitty', name: 'Terminal', windows, newWindow: true});
assert.deepEqual(menu.slice(0, 3).map(i => [i.label, i.mark]), [['Terminal', ''], ['Archive', 'minimized'], ['Notes', 'active']]);
assert.deepEqual(labels(menu).slice(3), ['-', 'New Window', '-', 'Options', '-', 'Show All Windows', 'Hide', 'Quit']);
assert.ok(menu.slice(0, 3).every(i => i.literal), 'titles are data, never translated');
assert.equal(find(menu, 'assign').value, 'all');

// Hiding is reversible from the same place.
menu = build({key: 'kitty', name: 'Terminal', windows: [win('a', {wsName: 'special:hidden_kitty'})]});
assert.ok(find(menu, 'show') && !find(menu, 'hide'));
menu = build({key: 'kitty', name: 'Terminal', windows: [win('a', {wsName: 'special:hidden_qimin_1_1'})]});
assert.equal(find(menu, 'hide').enabled, false, 'a minimized window is already out of the way');

// A title bar is offered under Options only, and not to applications that draw their own controls.
menu = build({key: 'spotify', name: 'Spotify', titleBar: true, windows: [win('Song')]});
assert.ok(!menu.some(i => i.id === 'title-bar') && find(menu, 'options').submenu.find(i => i.id === 'title-bar').checked);
assert.equal(find(build({key: 'kitty', name: 'Terminal'}), 'title-bar').checked, false);
for (const key of ['launchpad', 'settings-app', 'org.gnome.nautilus', 'org.quickintosh.calculator', 'ardia'])
    assert.equal(find(build({key, name: key, windows: [win('a')]}), 'title-bar'), undefined, key);
// Liquid Glass can be taken off every application that has windows of its own.
menu = build({key: 'spotify', name: 'Spotify', glass: true, windows: [win('Song')]});
assert.ok(!menu.some(i => i.id === 'glass') && find(menu, 'options').submenu.find(i => i.id === 'glass').checked);
for (const key of ['settings-app', 'org.gnome.nautilus', 'kitty'])
    assert.equal(find(build({key, name: key}), 'glass').checked, false, key);
assert.equal(find(build({key: 'launchpad', name: 'Launchpad'}), 'glass'), undefined);

const apps = vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(root, 'shell/src/services/AppClasses.js'), 'utf8').replace(/^\.pragma library\r?\n/, ''), apps);
const plain = value => JSON.parse(JSON.stringify(value));
const none = {}, one = apps.choose(none, 'spotify', true, ['Spotify', undefined, 'Spotify', '']);
assert.deepEqual([none, plain(one)], [{}, {spotify: ['Spotify']}], 'a new object, or the change is not saved');
const two = apps.choose(one, 'gimp', true, []);
assert.equal(apps.learn(two, 'gimp', 'Gimp; 2.10').gimp[0], 'Gimp; 2.10');
assert.equal(apps.learn(two, 'spotify', 'Spotify'), null);
assert.equal(apps.learn(two, 'other', 'other'), null, 'only applications that were chosen');
assert.equal(apps.has(two, 'constructor'), false);
assert.equal(apps.command('quickintosh:titlebars', apps.learn(two, 'gimp', 'Gimp; 2.10')), 'quickintosh:titlebars set Gimp%3B%202.10 Spotify');
assert.deepEqual(plain(apps.choose(two, 'spotify', false)), {gimp: []}, 'each application on its own');
assert.equal(apps.command('quickintosh:titlebars', {}), 'quickintosh:titlebars set');
// The terminals with a title bar of their own share one switch; the compositor plugin knows the same ones.
const plugin = fs.readFileSync(path.join(root, 'modules/quickintosh/window-manager/terminal.cpp'), 'utf8').match(/bool isTerminal[^]*?names\{([^}]*)\}/)[1];
for (const name of plugin.match(/[^",]+/g)) assert.ok(apps.isTerminal(name.toLowerCase()), name);
assert.equal(apps.isTerminal('spotify'), false);

// Finder stays open by design and is not given its window command twice.
menu = build({key: 'org.gnome.nautilus', name: 'Finder', windows: [win('Home')], actions: [{id: 'new-window', name: 'New Window'}]});
assert.ok(labels(menu).includes('New Finder Window') && !labels(menu).includes('New Window'));
assert.equal(find(menu, 'quit').label, 'Close All Windows');

menu = build({key: 'settings-app', name: 'Settings', settingsPages: [{id: 'sound', title: 'Som'}]});
assert.deepEqual(find(menu, 'settings'), {id: 'settings', label: 'Som', enabled: true, literal: true, value: 'sound'});
assert.deepEqual(labels(build({key: 'launchpad', name: 'Launchpad', pinned: true})), ['Options', '-', 'Open Launchpad']);

// Ardia answers its commands only while it is running.
assert.equal(find(build({key: 'ardia', name: 'Ardia'}), 'ardia'), undefined);
assert.ok(find(build({key: 'ardia', name: 'Ardia', windows: [win('Page')]}), 'ardia'));

menu = build({key: 'spotify', name: 'Spotify', windows: [win('Song')], player: {playing: true, canToggle: true, canNext: true, canPrevious: false}});
assert.deepEqual(menu.filter(i => i.id === 'player').map(i => [i.label, i.enabled]), [['Pause', true], ['Next Track', true], ['Previous Track', false]]);

menu = build({key: 'feh', name: 'feh', recent: true});
assert.ok(find(menu, 'forget') && find(menu, 'block'));
assert.equal(find(build({mode: 'trash', trashCount: 0}), 'trash-empty').enabled, false);
assert.equal(find(build({mode: 'trash', trashCount: 2}), 'trash-empty').enabled, true);
assert.deepEqual(labels(build({mode: 'file'})), ['Open', 'Show in Finder', 'Copy Path', '-', 'Remove from Dock']);

// Dividers only ever stand between two groups, and every label is translated.
const known = new Set(Object.keys(JSON.parse(fs.readFileSync(path.join(root, 'shell/src/assets/i18n/pt_BR.json')))));
const keys = ['launchpad', 'settings-app', 'org.gnome.nautilus', 'org.quickintosh.calculator', 'ardia', 'other'];
for (const key of keys) for (const list of [[], windows]) for (const recent of [false, true]) {
    const items = build({key, name: 'X', windows: list, recent, newWindow: true, desktopId: 'x', player: {playing: false}});
    const check = rows => rows.forEach((row, i) => {
        if (row.separator) assert.ok(i > 0 && i < rows.length - 1 && !rows[i - 1].separator);
        else if (!row.literal) assert.ok(known.has(row.label) || known.has(row.context + '::' + row.label), row.label);
        if (row.submenu) { assert.ok(row.submenu.length); check(row.submenu); }
    });
    check(items);
}

for (const [assignment,expected] of [[null,'none'],[3,'this'],['all','all']]) {
    const result = build({key:'kitty',windows,assignment,currentSpace:3})
    const choices = find(result,'options').submenu.filter(i=>i.id==='assign')
    assert.deepEqual(choices.map(i=>i.value),['all','this','none'])
    assert.deepEqual(choices.filter(i=>i.checked).map(i=>i.value),[expected])
}

// A separator always reflects the current settings when the menu reopens.
for (const position of ['left', 'bottom', 'right']) for (const enabled of [true, false]) {
    const minimizeEffect = enabled ? 'scale' : 'genie';
    const rows = JSON.parse(JSON.stringify(context.separatorMenu({
        position, hoverToReveal: enabled, magnificationEnabled: !enabled, minimizeEffect
    })));
    assert.deepEqual(labels(rows), [
        enabled ? 'Turn Hiding Off' : 'Turn Hiding On',
        enabled ? 'Turn Magnification On' : 'Turn Magnification Off',
        'Position on Screen', 'Minimize Using', '-', 'Dock Settings…'
    ]);
    assert.equal(find(rows, 'settings').value, 'desktop');
    for (const [id, values, checked] of [
        ['positions', ['left', 'bottom', 'right'], position],
        ['effects', ['genie', 'scale'], minimizeEffect]
    ]) {
        const choices = find(rows, id).submenu;
        assert.deepEqual(choices.map(x => x.value), values);
        assert.deepEqual(choices.filter(x => x.checked).map(x => x.value), [checked]);
    }
    for (const row of rows.flatMap(r => [r, ...(r.submenu || [])])) {
        if (!row.separator) assert.ok(known.has(row.context ? row.context + '::' + row.label : row.label), row.label);
    }
}
console.log('PASS dock menu');
